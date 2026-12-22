import re
from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session, selectinload
from starlette.datastructures import FormData, UploadFile

from app.admin_text import ADMIN_TEXT
from app.auth import require_admin
from app.database import get_session
from app.media import remove_uploaded_image, sanitize_description_html, save_uploaded_image
from app.models import Administrator, Category, Game, GameTranslation, Language
from app.site import DEFAULT_LANGUAGES, admin_layout_context, load_languages, resolve_request_language

GAME_SCALAR_FIELDS = ("price", "promotional_price", "display_order")
SAVED_STATUSES = {"created", "updated", "deleted"}


def selected_language(request: Request) -> str:
    return resolve_request_language(request)


async def read_form(request: Request) -> AsyncIterator[FormData]:
    async with request.form(max_files=1, max_part_size=6 * 1024 * 1024) as form:
        yield form


router = APIRouter(
    prefix="/admin/games",
    dependencies=[Depends(require_admin)],
    default_response_class=HTMLResponse,
)
DatabaseSession = Annotated[Session, Depends(get_session)]
CurrentAdmin = Annotated[Administrator, Depends(require_admin)]
AdminForm = Annotated[FormData, Depends(read_form)]


def display_name(game_or_category: Game | Category, language: str, fallback: str) -> str:
    names = {translation.language_code: translation.name for translation in game_or_category.translations}
    other_language = "pl" if language == "en" else "en"
    if names.get(language):
        return names[language]
    if names.get(other_language):
        return names[other_language]
    for name in names.values():
        if name:
            return name
    return fallback


def find_game(request: Request, session: Session, game_id: int) -> Game:
    game = session.get(Game, game_id)
    if game is None:
        raise HTTPException(404, ADMIN_TEXT.get(selected_language(request), ADMIN_TEXT["en"])["not_found"])
    return game


def render_admin_page(
    request: Request,
    template: str,
    title: str,
    *,
    status_code: int = 200,
    section: str = "games",
    **view_data,
):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    return request.app.state.templates.TemplateResponse(
        request=request,
        name=f"admin/{template}.html",
        context={
            **admin_layout_context(request, lang),
            "admin_section": section,
            "admin_text": text,
            "title": text[title],
            **view_data,
        },
        status_code=status_code,
    )


def back_to_list(request: Request, status: str, route: str = "admin_games") -> RedirectResponse:
    url = request.url_for(route).include_query_params(lang=selected_language(request), status=status)
    return RedirectResponse(url, status_code=303)


def ensure_languages(session: Session, admin_id: int) -> list[tuple[str, str]]:
    languages = load_languages(session)
    if not session.scalars(select(Language.language_code).limit(1)).first():
        session.execute(
            insert(Language)
            .values([{"language_code": code, "name": name, "created_by": admin_id} for code, name in DEFAULT_LANGUAGES])
            .on_conflict_do_nothing(index_elements=[Language.language_code])
        )
        languages = load_languages(session)
    return languages


def default_language_code(languages: list[tuple[str, str]], ui_lang: str) -> str:
    codes = [code for code, _ in languages]
    if "en" in codes:
        return "en"
    if ui_lang in codes:
        return ui_lang
    return codes[0]


def render_game_editor(
    request: Request,
    session: Session,
    admin: Administrator,
    game: Game | None = None,
    form: FormData | None = None,
    error: str | None = None,
):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    languages = ensure_languages(session, admin.administrator_id)
    language_codes = [code for code, _ in languages]
    categories = session.scalars(
        select(Category)
        .order_by(Category.display_order, Category.category_id)
        .options(selectinload(Category.translations))
    ).all()
    
    if form is None:
        form_values: dict[str, object] = {
            "price": "",
            "promotional_price": "",
            "display_order": 0,
            "is_visible": True,
            "is_featured": False,
            "category_ids": set(),
            "image_path": game.image_path if game is not None else None
        }
        for code in language_codes:
            form_values[f"name_{code}"] = ""
            form_values[f"description_{code}"] = ""
        if game is not None:
            form_values.update(
                price=game.price,
                promotional_price=game.promotional_price if game.promotional_price is not None else "",
                display_order=game.display_order,
                is_visible=game.is_visible,
                is_featured=game.is_featured,
                category_ids={str(category.category_id) for category in game.categories},
            )
            for translation in game.translations:
                language_code = translation.language_code
                form_values[f"name_{language_code}"] = translation.name
                form_values[f"description_{language_code}"] = translation.description
    else:
        form_values = {key: form.get(key, "") for key in GAME_SCALAR_FIELDS}
        for code in language_codes:
            form_values[f"name_{code}"] = str(form.get(f"name_{code}", ""))
            form_values[f"description_{code}"] = str(form.get(f"description_{code}", ""))
        form_values.update(
            is_visible="is_visible" in form,
            is_featured="is_featured" in form,
            category_ids=set(form.getlist("category_ids")),
            image_path=game.image_path if game is not None else None,
        )

    active_edit_lang = str(form.get("active_edit_lang", "")) if form is not None else ""
    if active_edit_lang not in language_codes:
        active_edit_lang = lang if lang in language_codes else language_codes[0]
    
    action = (
        request.url_for("admin_game_create")
        if game is None
        else request.url_for("admin_game_update", game_id=game.game_id)
    )
    return render_admin_page(
        request,
        "editor",
        status_code=422 if error else 200,
        title="add_game" if game is None else "edit_game",
        action=action.include_query_params(lang=lang),
        form_values=form_values,
        languages=languages,
        default_language_code=default_language_code(languages, lang),
        active_edit_lang=active_edit_lang,
        error=error,
        categories=[
            (
                str(category.category_id),
                display_name(category, lang, f"{text['category']} #{category.category_id}"),
            )
            for category in categories
        ],
    )


def parse_price(value: str, error_message: str) -> Decimal:
    if not re.fullmatch(r"[0-9]{1,8}(?:[.,][0-9]{1,2})?", value):
        raise ValueError(error_message)
    return Decimal(value.replace(",", "."))


def parse_display_order(value: str, text: dict[str, str]) -> int:
    try:
        display_order = int(value)
    except ValueError:
        raise ValueError(text["invalid_order"]) from None
    if not -(2**63) <= display_order < 2**63:
        raise ValueError(text["order_out_of_range"])
    return display_order


async def save_game(
    request: Request,
    session: Session,
    admin: Administrator,
    form: FormData,
    game: Game | None = None
):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    admin_id = admin.administrator_id
    languages = ensure_languages(session, admin_id)
    language_codes = [code for code, _ in languages]
    fallback_code = default_language_code(languages, lang)
    
    submitted_scalars = {key: str(form.get(key, "")).strip() for key in GAME_SCALAR_FIELDS}
    raw_names = {code: str(form.get(f"name_{code}", "")).strip() for code in language_codes}
    raw_description = {
        code: sanitize_description_html(str(form.get(f"description_{code}", "")))
        for code in language_codes
    }
    
    donor_code = fallback_code if raw_names.get(fallback_code) else next(
        (code for code in language_codes if raw_names.get(code)),
        None,
    )
    
    if donor_code is not None and len(language_codes) > 2:
        for code in language_codes:
            if not raw_names[code] and not raw_description[code]:
                raw_names[code] = raw_names[donor_code]
                raw_description[code] = raw_description[donor_code]
                
    category_ids = set(form.getlist("category_ids"))
    categories = session.scalars(select(Category).where(Category.category_id.in_(category_ids))).all()
    new_image_path: str | None = None
    try:
        price = parse_price(
            submitted_scalars["price"], 
            text["invalid_price"].format(label=text["regular_price"])
        )
        promotion_input = submitted_scalars["promotional_price"]
        promotional_price = None
        if promotion_input:
            promotion_error = text["invalid_price"].format(label=text["promotional_price"])
            promotional_price = parse_price(promotion_input, promotion_error)
        if promotional_price is not None and promotional_price >= price:
            raise ValueError(text["promotion_lower"])
        display_order = parse_display_order(submitted_scalars["display_order"] or "0", text)
        if category_ids != {str(category.category_id) for category in categories}:
            raise ValueError(text["invalid_categories"])
        for code in language_codes:
            name, description = raw_names[code], raw_description[code]
            if len(name) > 60:
                raise ValueError(text["name_length"].format(code=code.upper()))
            if description and not name:
                raise ValueError(text["description_needs_name"].format(code=code.upper()))
        if not any(raw_names.values()):
            raise ValueError(text["name_required"])
        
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
        return render_game_editor(request, session, admin, game, form, str(error))

    is_new = game is None
    if game is None:
        game = Game(created_by=admin_id)
        session.add(game)
    else:
        game.updated_by = admin_id
    
    old_image_path = game.image_path
    if new_image_path is not None:
        game.image_path = new_image_path
    elif "remove_image" in form:
        game.image_path = None
        
    game.price = price
    game.promotional_price = promotional_price
    game.display_order = display_order
    game.is_visible = "is_visible" in form
    game.is_featured = "is_featured" in form
    game.categories = categories

    translations = {translation.language_code: translation for translation in game.translations}
    for code in language_codes:
        name, description = raw_names[code], raw_description[code]
        existing_translation = translations.get(code)
        if name:
            if existing_translation is None:
                game.translations.append(
                    GameTranslation(
                        language_code=code, 
                        name=name, 
                        description=description,
                        created_by=admin_id
                    )
                )
            else:
                existing_translation.name = name
                existing_translation.description = description
                existing_translation.updated_by = admin_id
        elif existing_translation is not None:
            game.translations.remove(existing_translation)

    session.commit()
    if old_image_path and old_image_path != game.image_path:
        remove_uploaded_image(old_image_path)
    return back_to_list(request, "created" if is_new else "updated")


@router.get("", name="admin_games")
def list_games(request: Request, session: DatabaseSession, status: str = ""):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    games = session.scalars(
        select(Game)
        .order_by(Game.display_order, Game.game_id)
        .options(selectinload(Game.translations))
    ).all()
    return render_admin_page(
        request,
        "games",
        title="manage_games",
        message=text[status] if status in SAVED_STATUSES else None,
        games=[(game, display_name(game, lang, f"{text['game']} #{game.game_id}")) for game in games],
    )


@router.get("/new", name="admin_game_new")
def new_game(request: Request, session: DatabaseSession, admin: CurrentAdmin):
    return render_game_editor(request, session, admin)


@router.post("/new", name="admin_game_create")
async def create_game(request: Request, session: DatabaseSession, admin: CurrentAdmin, form: AdminForm):
    return await save_game(request, session, admin, form)


@router.get("/{game_id}/edit", name="admin_game_edit")
def edit_game(request: Request, session: DatabaseSession, admin: CurrentAdmin, game_id: int):
    return render_game_editor(request, session, admin, find_game(request, session, game_id))


@router.post("/{game_id}/edit", name="admin_game_update")
async def update_game(request: Request, session: DatabaseSession, admin: CurrentAdmin, game_id: int, form: AdminForm):
    return await save_game(request, session, admin, form, find_game(request, session, game_id))


@router.get("/{game_id}/delete", name="admin_game_confirm_delete")
def confirm_delete(request: Request, session: DatabaseSession, game_id: int):
    lang = selected_language(request)
    text = ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])
    game = find_game(request, session, game_id)
    return render_admin_page(
        request,
        "delete",
        title="delete_game",
        game=game,
        game_name=display_name(game, lang, f"{text['game']} #{game_id}"),
    )


@router.post("/{game_id}/delete", name="admin_game_delete")
def delete_game(request: Request, session: DatabaseSession, game_id: int):
    game = find_game(request, session, game_id)
    old_image_path = game.image_path
    session.delete(game)
    session.commit()
    remove_uploaded_image(old_image_path)
    return back_to_list(request, "deleted")
