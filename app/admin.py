import re
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session, selectinload
from starlette.datastructures import FormData

from app.admin_text import ADMIN_TEXT
from app.database import get_session
from app.models import Category, Game, GameTranslation, Language
from app.site import admin_layout_context

LANGUAGES = {"pl": "Polski", "en": "English"}
GAME_TEXT_FIELDS = (
    "name_pl",
    "description_pl",
    "name_en",
    "description_en",
    "price",
    "promotional_price",
    "display_order",
)
SAVED_STATUSES = {"created", "updated", "deleted"}
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def selected_language(request: Request) -> str:
    return "en" if request.query_params.get("lang") == "en" else "pl"


def is_local(request: Request) -> bool:
    return (
        request.client is not None
        and request.client.host in LOCAL_HOSTS
        and request.url.hostname in LOCAL_HOSTS
    )


def require_local(request: Request):
    if not is_local(request):
        raise HTTPException(403, ADMIN_TEXT[selected_language(request)]["local_only"])
    form_origin = request.headers.get("origin")
    site_origin = f"{request.url.scheme}://{request.url.netloc}"
    if request.method == "POST" and form_origin is not None and form_origin != site_origin:
        raise HTTPException(403, ADMIN_TEXT[selected_language(request)]["wrong_origin"])


async def read_form(request: Request) -> FormData:
    async with request.form(max_files=0) as form:
        return form


router = APIRouter(
    prefix="/admin/games",
    dependencies=[Depends(require_local)],
    default_response_class=HTMLResponse,
)
DatabaseSession = Annotated[Session, Depends(get_session)]
AdminForm = Annotated[FormData, Depends(read_form)]


def display_name(game_or_category: Game | Category, language: str, fallback: str) -> str:
    names = {translation.language_code: translation.name for translation in game_or_category.translations}
    other_language = "pl" if language == "en" else "en"
    return names.get(language) or names.get(other_language) or fallback


def find_game(request: Request, session: Session, game_id: int) -> Game:
    game = session.get(Game, game_id)
    if game is None:
        raise HTTPException(404, ADMIN_TEXT[selected_language(request)]["not_found"])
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
    text = ADMIN_TEXT[lang]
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


def ensure_languages(session: Session) -> None:
    session.execute(
        insert(Language)
        .values([{"language_code": code, "name": name} for code, name in LANGUAGES.items()])
        .on_conflict_do_nothing(index_elements=[Language.language_code])
    )


def render_game_editor(
    request: Request,
    session: Session,
    game: Game | None = None,
    form: FormData | None = None,
    error: str | None = None,
):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    categories = session.scalars(
        select(Category)
        .order_by(Category.display_order, Category.category_id)
        .options(selectinload(Category.translations))
    ).all()
    if form is None:
        form_values = dict.fromkeys(GAME_TEXT_FIELDS, "")
        form_values.update(display_order=0, is_visible=True, category_ids=set())
        if game is not None:
            form_values.update(
                price=game.price,
                promotional_price=game.promotional_price if game.promotional_price is not None else "",
                display_order=game.display_order,
                is_visible=game.is_visible,
                category_ids={str(category.category_id) for category in game.categories},
            )
            for translation in game.translations:
                language_code = translation.language_code
                form_values[f"name_{language_code}"] = translation.name
                form_values[f"description_{language_code}"] = translation.description
    else:
        form_values = {key: form.get(key, "") for key in GAME_TEXT_FIELDS}
        form_values.update(is_visible="is_visible" in form, category_ids=set(form.getlist("category_ids")))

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


def save_game(request: Request, session: Session, form: FormData, game: Game | None = None):
    text = ADMIN_TEXT[selected_language(request)]
    submitted_values = {key: str(form.get(key, "")).strip() for key in GAME_TEXT_FIELDS}
    category_ids = set(form.getlist("category_ids"))
    categories = session.scalars(select(Category).where(Category.category_id.in_(category_ids))).all()
    try:
        price = parse_price(submitted_values["price"], text["invalid_price"].format(label=text["regular_price"]))
        promotion_input = submitted_values["promotional_price"]
        promotional_price = None
        if promotion_input:
            promotion_error = text["invalid_price"].format(label=text["promotional_price"])
            promotional_price = parse_price(promotion_input, promotion_error)
        if promotional_price is not None and promotional_price >= price:
            raise ValueError(text["promotion_lower"])
        display_order = parse_display_order(submitted_values["display_order"] or "0", text)
        if category_ids != {str(category.category_id) for category in categories}:
            raise ValueError(text["invalid_categories"])
        for code in LANGUAGES:
            name, description = submitted_values[f"name_{code}"], submitted_values[f"description_{code}"]
            if len(name) > 50:
                raise ValueError(text["name_length"].format(code=code.upper()))
            if description and not name:
                raise ValueError(text["description_needs_name"].format(code=code.upper()))
        if not any(submitted_values[f"name_{code}"] for code in LANGUAGES):
            raise ValueError(text["name_required"])
    except ValueError as error:
        return render_game_editor(request, session, game, form, str(error))

    is_new = game is None
    ensure_languages(session)
    if game is None:
        game = Game()
        session.add(game)
    game.price = price
    game.promotional_price = promotional_price
    game.display_order = display_order
    game.is_visible = "is_visible" in form
    game.categories = categories

    translations = {translation.language_code: translation for translation in game.translations}
    for code in LANGUAGES:
        name, description = submitted_values[f"name_{code}"], submitted_values[f"description_{code}"]
        existing_translation = translations.get(code)
        if name:
            if existing_translation is None:
                game.translations.append(GameTranslation(language_code=code, name=name, description=description))
            else:
                existing_translation.name = name
                existing_translation.description = description
        elif existing_translation is not None:
            game.translations.remove(existing_translation)

    session.commit()
    return back_to_list(request, "created" if is_new else "updated")


@router.get("", name="admin_games")
def list_games(request: Request, session: DatabaseSession, status: str = ""):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    games = session.scalars(
        select(Game).order_by(Game.display_order, Game.game_id)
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
def new_game(request: Request, session: DatabaseSession):
    return render_game_editor(request, session)


@router.post("/new", name="admin_game_create")
def create_game(request: Request, session: DatabaseSession, form: AdminForm):
    return save_game(request, session, form)


@router.get("/{game_id}/edit", name="admin_game_edit")
def edit_game(request: Request, session: DatabaseSession, game_id: int):
    return render_game_editor(request, session, find_game(request, session, game_id))


@router.post("/{game_id}/edit", name="admin_game_update")
def update_game(request: Request, session: DatabaseSession, game_id: int, form: AdminForm):
    return save_game(request, session, form, find_game(request, session, game_id))


@router.get("/{game_id}/delete", name="admin_game_confirm_delete")
def confirm_delete(request: Request, session: DatabaseSession, game_id: int):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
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
    session.delete(find_game(request, session, game_id))
    session.commit()
    return back_to_list(request, "deleted")
