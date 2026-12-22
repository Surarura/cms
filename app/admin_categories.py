from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from starlette.datastructures import FormData, UploadFile

from app.admin import (
    SAVED_STATUSES,
    AdminForm,
    CurrentAdmin,
    DatabaseSession,
    back_to_list,
    default_language_code,
    display_name,
    ensure_languages,
    parse_display_order,
    render_admin_page,
    selected_language,
)
from app.admin_text import ADMIN_TEXT
from app.auth import require_admin
from app.media import remove_uploaded_image, save_uploaded_image
from app.models import Administrator, Category, CategoryTranslation, game_categories

router = APIRouter(
    prefix="/admin/categories",
    dependencies=[Depends(require_admin)],
    default_response_class=HTMLResponse,
)


def find_category(request: Request, session: Session, category_id: int) -> Category:
    category = session.get(Category, category_id)
    if category is None:
        raise HTTPException(404, ADMIN_TEXT.get(selected_language(request), ADMIN_TEXT["en"])["category_not_found"])
    return category


def descendant_category_ids(
    all_categories: list[Category], 
    root_id: int
) -> set[int]:
    children_map: dict[int | None, list[int]] = {}
    for cat in all_categories:
        children_map.setdefault(cat.parent_id, []).append(cat.category_id)
    blocked: set[int] = set()
    stack = [root_id]
    
    while stack: 
        current = stack.pop()
        if current in blocked:
            continue
        blocked.add(current)
        stack.extend(children_map.get(current, []))
    return blocked

def category_editor(
    request: Request,
    session: Session,
    admin: Administrator,
    category: Category | None = None,
    form: FormData | None = None,
    error: str | None = None,
):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    languages = ensure_languages(session, admin.administrator_id)
    language_codes = [code for code, _ in languages]
    
    all_categories = session.scalars(
        select(Category)
        .order_by(Category.display_order, Category.category_id)
        .options(selectinload(Category.translations))
    ).all()
    
    blocked_parent_ids = (
        descendant_category_ids(all_categories, category.category_id) if category is not None else set()
    )
    
    parent_options = [
        (
            str(cat.category_id),
            display_name(cat, lang, f"{text['category']} #{cat.category_id}"),
        )
        for cat in all_categories if cat.category_id not in blocked_parent_ids
    ]
    
    if form is None:
        names = (
            {translation.language_code: translation.name for translation in category.translations}
            if category is not None else {}
        )
        form_values = {
            "parent_id": str(category.parent_id) if (category and category.parent_id) else "",
            "display_order": category.display_order if category is not None else 0,
            "is_featured": category.is_featured if category is not None else False,
            "image_path": category.image_path if category is not None else None,
        }
    else:
        names = {
            code: str(form.get(f"name_{code}", "")) for code in language_codes
        }
        form_values = {
            "parent_id": str(form.get("parent_id", "")),
            "display_order": str(form.get("display_order", "0")),
            "is_featured": "is_featured" in form,
            "image_path": category.image_path if category is not None else None,
        }
    
    active_edit_lang = str(form.get("active_edit_lang", "")) if form is not None else ""
    if active_edit_lang not in language_codes:
        active_edit_lang = lang if lang in language_codes else language_codes[0]
        
    action = (
        request.url_for("admin_category_create")
        if category is None
        else request.url_for("admin_category_update", category_id=category.category_id)
    )
    return render_admin_page(
        request,
        "category_editor",
        title="add_category" if category is None else "edit_category",
        section="categories",
        status_code=422 if error else 200,
        action=action.include_query_params(lang=lang),
        names=names,
        form_values=form_values,
        parent_options=parent_options,
        languages=languages,
        default_language_code=default_language_code(languages, lang),
        active_edit_lang=active_edit_lang,
        error=error,
    )


async def save_category(
    request: Request, 
    session: Session, 
    admin: Administrator,
    form: FormData, 
    category: Category | None = None
):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    admin_id = admin.administrator_id
    languages = ensure_languages(session, admin_id)
    language_codes = [code for code, _ in languages]
    fallback_code = default_language_code(languages, lang)
    
    names = {code: str(form.get(f"name_{code}", "")).strip() for code in language_codes}
    
    donor_code = fallback_code if names.get(fallback_code) else next(
        (code for code in language_codes if names.get(code)),
        None,
    )
        
    if donor_code is not None and len(language_codes) > 2:
        for code in language_codes:
            if not names[code]:
                names[code] = names[donor_code]

    all_categories = session.scalars(select(Category)).all()
    
    blocked_parent_ids = (
        descendant_category_ids(all_categories, category.category_id)
        if category is not None else set()
    )
    
    valid_parent_ids = {
        cat.category_id for cat in all_categories if cat.category_id not in blocked_parent_ids
    }
    
    new_image_path: str | None = None
    
    try:
        if not any(names.values()):
            raise ValueError(text["category_names_required"])
        for code, name in names.items():
            if len(name) > 255:
                raise ValueError(text["category_name_length"].format(code=code.upper()))
        
        raw_parent = str(form.get("parent_id", "")).strip()
        parent_id: int | None = None
        if raw_parent:
            try:
                parent_id = int(raw_parent)
            except ValueError:
                raise ValueError(text["invalid_parent_category"]) from None
            if parent_id not in valid_parent_ids:
                raise ValueError(text["invalid_parent_category"])
            
        display_order = parse_display_order(str(form.get("display_order", "")).strip() or "0", text)
        
        upload = form.get("image_file")
        if isinstance(upload, UploadFile):
            new_image_path = await save_uploaded_image(
                upload,
                invalid_format_error=text["invalid_image_format"],
                too_large_error=text["image_too_large"],
            )
    except ValueError as error:
        if new_image_path:
            remove_uploaded_image(new_image_path)
        return category_editor(request, session, admin, category, form, str(error))
    
    is_new = category is None
    if category is None:
        category = Category(created_by=admin_id)
        session.add(category)
    else:
        category.updated_by = admin_id
        
    old_image_path = category.image_path
    if new_image_path is not None:
        category.image_path = new_image_path
    elif "remove_image" in form:
        category.image_path = None
    
    category.parent_id = parent_id
    category.display_order = display_order
    category.is_featured = "is_featured" in form
        
    translations = {translation.language_code: translation for translation in category.translations}
    for code, name in names.items():
        existing = translations.get(code)
        if name:
            if existing is not None:
                existing.name = name
                existing.updated_by = admin_id
            else:
                category.translations.append(CategoryTranslation(language_code=code, name=name, created_by=admin_id))
        elif existing is not None:
            category.translations.remove(existing)
            
    session.commit()
    if old_image_path and old_image_path != category.image_path:
        remove_uploaded_image(old_image_path)
    return back_to_list(request, "created" if is_new else "updated", route="admin_categories")


def category_deletion_reason(session: Session, category_id: int) -> str | None:
    linked_games = select(game_categories.c.game_id).where(game_categories.c.category_id == category_id)
    child_categories = select(Category.category_id).where(Category.parent_id == category_id)
    has_games, has_children = session.execute(select(linked_games.exists(), child_categories.exists())).one()
    if has_games:
        return "category_has_games"
    if has_children:
        return "category_has_children"
    return None


def category_delete_page(request: Request, category: Category, reason: str | None = None, status_code: int = 200):
    language = selected_language(request)
    text = ADMIN_TEXT.get(language, ADMIN_TEXT["en"])
    return render_admin_page(
        request,
        "category_delete",
        title="delete_category",
        section="categories",
        status_code=status_code,
        category_id=category.category_id,
        category_name=display_name(category, language, f"{text['category']} #{category.category_id}"),
        error=text[reason] if reason else None,
    )


@router.get("", name="admin_categories")
def list_categories(request: Request, session: DatabaseSession, status: str = ""):
    language = selected_language(request)
    text = ADMIN_TEXT.get(language, ADMIN_TEXT["en"])
    game_count = (
        select(func.count())
        .where(game_categories.c.category_id == Category.category_id)
        .scalar_subquery()
    )
    all_categories = session.scalars(
        select(Category)
        .order_by(Category.display_order, Category.category_id)
        .options(selectinload(Category.translations))
    ).all()
    
    counts = dict(
        session.execute(
            select(Category.category_id, game_count)
        ).all()
    )
    
    names_by_id = {
        cat.category_id: display_name(cat, language, f"{text['category']} #{cat.category_id}")
        for cat in all_categories
    }
    
    category_rows = [
        (
            cat.category_id,
            names_by_id[cat.category_id],
            names_by_id.get(cat.parent_id) if cat.parent_id else None,
            cat.is_featured,
            counts.get(cat.category_id, 0),
        )
        for cat in all_categories
    ]
    return render_admin_page(
        request,
        "categories",
        title="categories",
        section="categories",
        message=text[f"category_{status}"] if status in SAVED_STATUSES else None,
        categories=category_rows,
    )


@router.get("/new", name="admin_category_new")
def new_category(request: Request, session: DatabaseSession, admin: CurrentAdmin):
    return category_editor(request, session, admin)


@router.post("/new", name="admin_category_create")
async def create_category(request: Request, session: DatabaseSession, admin: CurrentAdmin, form: AdminForm):
    return await save_category(request, session, admin, form)


@router.get("/{category_id}/edit", name="admin_category_edit")
def edit_category(request: Request, session: DatabaseSession, admin: CurrentAdmin, category_id: int):
    return category_editor(request, session, admin, find_category(request, session, category_id))


@router.post("/{category_id}/edit", name="admin_category_update")
async def update_category(request: Request, session: DatabaseSession, admin: CurrentAdmin, category_id: int, form: AdminForm):
    return await save_category(request, session, admin, form, find_category(request, session, category_id))


@router.get("/{category_id}/delete", name="admin_category_confirm_delete")
def confirm_category_delete(request: Request, session: DatabaseSession, category_id: int):
    category = find_category(request, session, category_id)
    return category_delete_page(request, category, category_deletion_reason(session, category_id))


@router.post("/{category_id}/delete", name="admin_category_delete")
def delete_category(request: Request, session: DatabaseSession, category_id: int):
    category = find_category(request, session, category_id)
    reason = category_deletion_reason(session, category_id)
    if reason:
        return category_delete_page(request, category, reason, status_code=409)
    old_image_path = category.image_path
    session.delete(category)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        reason = category_deletion_reason(session, category_id) or "category_delete_conflict"
        return category_delete_page(request, category, reason, status_code=409)
    remove_uploaded_image(old_image_path)
    return back_to_list(request, "deleted", route="admin_categories")
