from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.datastructures import FormData

from app.admin import (
    LANGUAGES,
    SAVED_STATUSES,
    AdminForm,
    DatabaseSession,
    back_to_list,
    display_name,
    ensure_languages,
    render_admin_page,
    require_local,
    selected_language,
)
from app.admin_text import ADMIN_TEXT
from app.models import Category, CategoryTranslation, game_categories

router = APIRouter(
    prefix="/admin/categories",
    dependencies=[Depends(require_local)],
    default_response_class=HTMLResponse,
)


def find_category(request: Request, session: Session, category_id: int) -> Category:
    category = session.get(Category, category_id)
    if category is None:
        raise HTTPException(404, ADMIN_TEXT[selected_language(request)]["category_not_found"])
    return category


def category_editor(
    request: Request,
    category: Category | None = None,
    names: dict[str, str] | None = None,
    error: str | None = None,
):
    if names is None:
        names = (
            {translation.language_code: translation.name for translation in category.translations}
            if category is not None else {}
        )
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
        action=action.include_query_params(lang=selected_language(request)),
        names=names,
        error=error,
    )


def save_category(request: Request, session: Session, form: FormData, category: Category | None = None):
    text = ADMIN_TEXT[selected_language(request)]
    names = {code: str(form.get(f"name_{code}", "")).strip() for code in LANGUAGES}
    if not all(names.values()):
        return category_editor(request, category, names, text["category_names_required"])
    if any(len(name) > 255 for name in names.values()):
        return category_editor(request, category, names, text["category_name_length"])

    ensure_languages(session)
    is_new = category is None
    if category is None:
        category = Category()
        session.add(category)
    translations = {translation.language_code: translation for translation in category.translations}
    for code, name in names.items():
        if code in translations:
            translations[code].name = name
        else:
            category.translations.append(CategoryTranslation(language_code=code, name=name))
    session.commit()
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
    text = ADMIN_TEXT[language]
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
    text = ADMIN_TEXT[language]
    game_count = (
        select(func.count())
        .where(game_categories.c.category_id == Category.category_id)
        .scalar_subquery()
    )
    category_rows = session.execute(
        select(Category.category_id, CategoryTranslation.name, game_count)
        .outerjoin(Category.translations.and_(CategoryTranslation.language_code == language))
        .order_by(Category.display_order, Category.category_id)
    ).all()
    return render_admin_page(
        request,
        "categories",
        title="categories",
        section="categories",
        message=text[f"category_{status}"] if status in SAVED_STATUSES else None,
        categories=category_rows,
    )


@router.get("/new", name="admin_category_new")
def new_category(request: Request):
    return category_editor(request)


@router.post("/new", name="admin_category_create")
def create_category(request: Request, session: DatabaseSession, form: AdminForm):
    return save_category(request, session, form)


@router.get("/{category_id}/edit", name="admin_category_edit")
def edit_category(request: Request, session: DatabaseSession, category_id: int):
    return category_editor(request, find_category(request, session, category_id))


@router.post("/{category_id}/edit", name="admin_category_update")
def update_category(request: Request, session: DatabaseSession, category_id: int, form: AdminForm):
    return save_category(request, session, form, find_category(request, session, category_id))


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
    session.delete(category)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        reason = category_deletion_reason(session, category_id) or "category_delete_conflict"
        return category_delete_page(request, category, reason, status_code=409)
    return back_to_list(request, "deleted", route="admin_categories")
