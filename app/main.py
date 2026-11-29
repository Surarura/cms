from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from math import ceil
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, contains_eager, selectinload

from app.admin import is_local, router as admin_router
from app.admin_categories import router as category_router
from app.database import engine, get_session
from app.models import (
    Base,
    Category,
    CategoryTranslation,
    Configuration,
    Game,
    GameTranslation,
    Language,
    Page,
)
from app.seed import DEMO_CONFIGS

APP_DIR = Path(__file__).resolve().parent
PER_PAGE = 8

templates = Jinja2Templates(directory=APP_DIR / "templates")
templates.env.globals["is_local"] = is_local
router = APIRouter()

DEFAULT_UI_TEXT: dict[str, dict[str, str]] = {
    "pl": {
        "home": "Strona główna",
        "catalog": "Nasz sklep",
        "contact": "Kontakt",
        "about": "O nas",
        "manage": "Panel CMS",
        "edit_game": "Edytuj",
        "navigation": "Nawigacja główna",
        "language": "Język",
        "intro": "Przeglądaj gry i ich kategorie.",
        "browse": "Przejdź do katalogu",
        "search_games": "Szukaj gier",
        "search_hint": "Wpisz tytuł gry...",
        "search": "Szukaj",
        "categories": "Kategorie",
        "all": "Pokaż wszystkie",
        "empty": "W tej wersji językowej nie ma jeszcze gier.",
        "no_results": "Nie znaleziono gier pasujących do filtrów.",
        "trending_kicker": "Na topie",
        "trending_title": "Wyróżnione gry",
        "view_all": "Zobacz wszystkie",
        "top_categories_kicker": "Kategorie",
        "top_categories_title": "Najpopularniejsze gatunki",
        "cta_kicker": "Nasz sklep",
        "cta_title_before": "Odkrywaj promocje i wybierz",
        "cta_title_highlight": "Najlepsze ceny",
        "cta_title_after": "dla siebie!",
        "cta_body": "Sprawdź pełny katalog gier komputerowych z podziałem na kategorie, opisami oraz aktualnymi obniżkami.",
        "shop_now": "Zobacz sklep",
        "feature_1": "Aktualny katalog",
        "feature_2": "Najlepsze promocje",
        "feature_3": "Wielojęzyczność",
        "feature_4": "Szybkie filtrowanie",
        "game_id_label": "ID gry",
        "genre_label": "Kategorie",
        "description_tab": "Opis",
        "related_kicker": "Podobne",
        "related_title": "Powiązane gry",
        "view_details": "Szczegóły",
        "back_to_shop": "Wróć do sklepu",
        "contact_kicker": "Kontakt",
        "contact_heading": "Skontaktuj się z nami!",
        "address_label": "Adres",
        "phone_label": "Telefon",
        "email_label": "E-mail",
        "subpages_heading": "Powiązane podstrony",
        "game_not_found": "Nie znaleziono gry.",
        "page_not_found": "Nie znaleziono podstrony.",
        "language_not_supported": "Wybrany język nie jest dostępny.",
        "pagination": "Stronicowanie katalogu",
        "previous_page": "Poprzednia strona",
        "next_page": "Następna strona",
        "no_description": "Brak opisu dla tej wersji językowej.",
        "uncategorized": "Ogólne",
    },
    "en": {
        "home": "Home",
        "catalog": "Our Shop",
        "contact": "Contact Us",
        "about": "About Us",
        "manage": "CMS Panel",
        "edit_game": "Edit",
        "navigation": "Main navigation",
        "language": "Language",
        "intro": "Browse games and their categories.",
        "browse": "Browse the catalog",
        "search_games": "Search games",
        "search_hint": "Type something...",
        "search": "Search Now",
        "categories": "Categories",
        "all": "Show All",
        "empty": "There are no games in this language yet.",
        "no_results": "No games match your filters.",
        "trending_kicker": "Trending",
        "trending_title": "Trending Games",
        "view_all": "View All",
        "top_categories_kicker": "Categories",
        "top_categories_title": "Top Categories",
        "cta_kicker": "Our Shop",
        "cta_title_before": "Explore Deals & Get Best",
        "cta_title_highlight": "Prices",
        "cta_title_after": "For You!",
        "cta_body": "Explore the complete PC game catalog with category filters, full descriptions, and active promotional offers.",
        "shop_now": "Shop Now",
        "feature_1": "Curated Catalog",
        "feature_2": "Active Deals",
        "feature_3": "Multi-language",
        "feature_4": "Easy Filtering",
        "game_id_label": "Game ID",
        "genre_label": "Genre",
        "description_tab": "Description",
        "related_kicker": "Related",
        "related_title": "Related Games",
        "view_details": "View Details",
        "back_to_shop": "Back to shop",
        "contact_kicker": "Contact Us",
        "contact_heading": "Say Hello!",
        "address_label": "Address",
        "phone_label": "Phone",
        "email_label": "Email",
        "subpages_heading": "Subpages",
        "game_not_found": "Game not found.",
        "page_not_found": "Page not found.",
        "language_not_supported": "Selected language is not available.",
        "pagination": "Catalog pagination",
        "previous_page": "Previous page",
        "next_page": "Next page",
        "no_description": "No description available in this language.",
        "uncategorized": "General",
    },
}

def resolve_image_url(request: Request, image_path: str | None) -> str | None:
    if not image_path:
        return None
    if image_path.startswith(("http://", "https://", "/")):
        return image_path
    return str(request.url_for("static", path=image_path))


def discount_percent(game: Game) -> int | None:
    if game.promotional_price is None or game.price <= 0:
        return None
    percent = round((1 - (game.promotional_price / game.price)) * 100)
    return percent if percent > 0 else None


def load_languages(session: Session) -> list[tuple[str, str]]:
    rows = session.execute(
        select(Language.language_code, Language.name).order_by(Language.language_code)
    ).all()
    if rows:
        return [(code, name) for code, name in rows]
    return [("pl", "Polski"), ("en", "English")]


def resolve_language(
    session: Session, requested: str | None
) -> tuple[str, list[tuple[str, str]]]:
    languages = load_languages(session)
    codes = [code for code, _ in languages]
    if requested is None:
        default_code = "pl" if "pl" in codes else codes[0]
        return default_code, languages
    if requested not in codes:
        fallback_ui = DEFAULT_UI_TEXT.get(codes[0], DEFAULT_UI_TEXT["en"])
        raise HTTPException(422, fallback_ui["language_not_supported"])
    return requested, languages


def pick_translation(translations: list, lang: str, fallback_lang: str | None = None):
    if not translations:
        return None
    by_lang = {item.language_code: item for item in translations}
    if lang in by_lang:
        return by_lang[lang]
    if fallback_lang and fallback_lang in by_lang:
        return by_lang[fallback_lang]
    return translations[0]


def load_site_config(session: Session) -> dict[str, str]:
    rows = session.scalars(select(Configuration)).all()
    return {row.config_key: row.config_value for row in rows}


def get_config(
    site_config: dict[str, str],
    key: str,
    lang: str | None = None,
    default: str = "",
) -> str:
    """Pobiera parametr konfiguracyjny z bazy: najpierw `<key>.<lang>`, potem `<key>_<lang>`, potem `<key>`."""
    if lang:
        for candidate in (f"{key}.{lang}", f"{key}_{lang}"):
            if candidate in site_config and site_config[candidate] != "":
                return site_config[candidate]
    if key in site_config and site_config[key] != "":
        return site_config[key]
    return default


def resolve_ui_text(site_config: dict[str, str], lang: str) -> dict[str, str]:
    """Łączy domyślne etykiety z nadpisaniami `ui.<klucz>.<lang>` zapisanymi w bazie."""
    base = dict(DEFAULT_UI_TEXT.get(lang) or DEFAULT_UI_TEXT["en"])
    suffix = f".{lang}"
    for key, value in site_config.items():
        if key.startswith("ui.") and key.endswith(suffix):
            ui_key = key[3 : -len(suffix)]
            if ui_key and value:
                base[ui_key] = value
    return base


def load_nav_pages(session: Session, lang: str) -> list[dict]:
    pages = session.scalars(
        select(Page)
        .where(
            Page.is_published.is_(True),
            Page.is_visible.is_(True),
            Page.parent_id.is_(None),
        )
        .order_by(Page.menu_order, Page.page_id)
        .options(
            selectinload(Page.translations),
            selectinload(Page.children).selectinload(Page.translations)
        )
    ).all()

    items = []

    for page in pages:
        translation = pick_translation(page.translations, lang)
        if translation is None:
            continue
        visible_children = []
        for child in page.children:
            if not (child.is_published and child.is_visible):
                continue
            child_translation = pick_translation(child.translations, lang)
            if child_translation is not None:
                visible_children.append(
                    {"slug": child.slug, "title": child_translation.title}
                )
        items.append(
            {
                "slug": page.slug,
                "title": translation.title,
                "children": visible_children
            }
        )
    return items

# Fallback for admin view with no config passed in context
def fallback_layout_data(
    request: Request, lang: str
) -> tuple[dict[str, str], list[dict], list[tuple[str, str]], dict[str, str]]:
    db_engine = getattr(request.app.state, "db_engine", None)
    if db_engine is None:
        return {}, [], [("pl", "Polski"), ("en", "English")], resolve_ui_text({}, lang)
    try:
        with Session(db_engine) as session:
            site_config = load_site_config(session)
            nav_pages = load_nav_pages(session, lang)
            available_languages = load_languages(session)
            return (
                site_config,
                nav_pages,
                available_languages,
                resolve_ui_text(site_config, lang),
            )
    except OperationalError:
        return {}, [], [("pl", "Polski"), ("en", "English")], resolve_ui_text({}, lang)

# Returns ID of choosen category and its subcategories
def collect_category_tree_ids(session: Session, root_id: int) -> set[int]:
    rows = session.execute(select(Category.category_id, Category.parent_id)).all()
    children_map: dict[int | None, list[int]] = {}
    for category_id, parent_id in rows:
        children_map.setdefault(parent_id, []).append(category_id)

    result: set[int] = set()
    stack = [root_id]
    while stack:
        current = stack.pop()
        if current in result:
            continue
        result.add(current)
        stack.extend(children_map.get(current, []))
    return result

templates.env.globals["resolve_image_url"] = resolve_image_url
templates.env.globals["discount_percent"] = discount_percent
templates.env.globals["get_config"] = get_config
templates.env.globals["fallback_layout_data"] = fallback_layout_data


def layout_context(
    session: Session,
    lang: str,
    available_languages: list[tuple[str, str]],
    page: str,
    **extra,
) -> dict:
    site_config = load_site_config(session)
    return {
        "lang": lang,
        "available_languages": available_languages,
        "text": resolve_ui_text(site_config, lang),
        "site_config": site_config,
        "nav_pages": load_nav_pages(session, lang),
        "page": page,
        **extra,
    }


@router.get("/", response_class=HTMLResponse, name="home")
def home(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    lang: str | None = None,
):
    active_lang, available_languages = resolve_language(session, lang)

    featured_games = session.scalars(
        select(GameTranslation)
        .join(GameTranslation.game)
        .where(
            Game.is_visible.is_(True),
            Game.is_featured.is_(True),
            GameTranslation.language_code == active_lang,
        )
        .order_by(Game.display_order, Game.game_id)
        .limit(4)
        .options(
            contains_eager(GameTranslation.game)
            .selectinload(Game.categories)
            .selectinload(
                Category.translations.and_(CategoryTranslation.language_code == active_lang)
            )
        )
    ).all()

    if not featured_games:
        featured_games = session.scalars(
            select(GameTranslation)
            .join(GameTranslation.game)
            .where(Game.is_visible.is_(True), GameTranslation.language_code == active_lang)
            .order_by(Game.display_order, Game.game_id)
            .limit(4)
            .options(
                contains_eager(GameTranslation.game)
                .selectinload(Game.categories)
                .selectinload(
                    Category.translations.and_(CategoryTranslation.language_code == active_lang)
                )
            )
        ).all()

    featured_categories = session.execute(
        select(Category, CategoryTranslation.name)
        .join(CategoryTranslation, CategoryTranslation.category_id == Category.category_id)
        .where(
            Category.is_featured.is_(True),
            CategoryTranslation.language_code == active_lang,
        )
        .order_by(Category.display_order, Category.category_id)
        .limit(5)
    ).all()

    if not featured_categories:
        featured_categories = session.execute(
            select(Category, CategoryTranslation.name)
            .join(CategoryTranslation, CategoryTranslation.category_id == Category.category_id)
            .where(CategoryTranslation.language_code == active_lang)
            .order_by(Category.display_order, Category.category_id)
            .limit(5)
        ).all()

    hero_game = next(
        (entry for entry in featured_games if entry.game.promotional_price is not None),
        featured_games[0] if featured_games else None,
    )

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context=layout_context(
            session,
            active_lang,
            available_languages,
            "home",
            featured_games=featured_games,
            featured_categories=featured_categories,
            hero_game=hero_game,
        ),
    )


@router.get("/catalog", response_class=HTMLResponse, name="catalog")
def catalog(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    lang: str | None = None,
    category: Annotated[int | None, Query(ge=1)] = None,
    q: str = "",
    page: Annotated[int, Query(ge=1)] = 1,
):
    active_lang, available_languages = resolve_language(session, lang)
    q = q.strip()

    base_statement = (
        select(GameTranslation)
        .join(GameTranslation.game)
        .where(Game.is_visible.is_(True), GameTranslation.language_code == active_lang)
    )
    if category is not None:
        category_ids = collect_category_tree_ids(session, category)
        base_statement = base_statement.where(
            Game.categories.any(Category.category_id.in_(category_ids))
        )
    if q:
        name_matches = func.casefold(GameTranslation.name).contains(q.casefold(), autoescape=True)
        base_statement = base_statement.where(Game.translations.any(name_matches))

    total_count = session.scalar(
        select(func.count()).select_from(base_statement.subquery())
    ) or 0
    total_pages = max(1, ceil(total_count / PER_PAGE))
    current_page = min(page, total_pages)
    offset = (current_page - 1) * PER_PAGE

    statement = (
        base_statement.order_by(Game.display_order, Game.game_id)
        .offset(offset)
        .limit(PER_PAGE)
        .options(
            contains_eager(GameTranslation.game)
            .selectinload(Game.categories)
            .selectinload(
                Category.translations.and_(CategoryTranslation.language_code == active_lang)
            )
        )
    )

    categories = session.scalars(
        select(CategoryTranslation)
        .join(Category, CategoryTranslation.category_id == Category.category_id)
        .where(CategoryTranslation.language_code == active_lang)
        .order_by(Category.display_order, Category.category_id)
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context=layout_context(
            session,
            active_lang,
            available_languages,
            "catalog",
            entries=session.scalars(statement).all(),
            categories=categories,
            selected_category=category,
            query=q,
            current_page=current_page,
            total_pages=total_pages,
            total_count=total_count,
        ),
    )


@router.get("/games/{game_id}", response_class=HTMLResponse, name="game_detail")
def game_detail(
    request: Request,
    game_id: int,
    session: Annotated[Session, Depends(get_session)],
    lang: str | None = None,
):
    active_lang, available_languages = resolve_language(session, lang)
    site_config = load_site_config(session)
    ui_text = resolve_ui_text(site_config, active_lang)

    game = session.scalar(
        select(Game)
        .where(Game.game_id == game_id, Game.is_visible.is_(True))
        .options(
            selectinload(Game.translations),
            selectinload(Game.categories).selectinload(Category.translations),
        )
    )
    if game is None:
        raise HTTPException(404, ui_text["game_not_found"])

    translation = pick_translation(game.translations, active_lang)
    if translation is None:
        raise HTTPException(404, ui_text["game_not_found"])

    game_categories_list = []
    category_ids = []
    for cat in game.categories:
        category_ids.append(cat.category_id)
        cat_translation = pick_translation(cat.translations, active_lang)
        if cat_translation is not None:
            game_categories_list.append((cat.category_id, cat_translation.name))

    related_games = []
    if category_ids:
        related_games = session.scalars(
            select(GameTranslation)
            .join(GameTranslation.game)
            .where(
                Game.is_visible.is_(True),
                Game.game_id != game.game_id,
                GameTranslation.language_code == active_lang,
                Game.categories.any(Category.category_id.in_(category_ids)),
            )
            .order_by(Game.display_order, Game.game_id)
            .limit(5)
            .options(
                contains_eager(GameTranslation.game)
                .selectinload(Game.categories)
                .selectinload(
                    Category.translations.and_(CategoryTranslation.language_code == active_lang)
                )
            )
        ).all()

    return templates.TemplateResponse(
        request=request,
        name="product_details.html",
        context=layout_context(
            session,
            active_lang,
            available_languages,
            "catalog",
            game=game,
            entry=translation,
            game_categories=game_categories_list,
            related_games=related_games,
        ),
    )


@router.get("/contact", response_class=HTMLResponse, name="contact")
def contact(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    lang: str | None = None,
):
    active_lang, available_languages = resolve_language(session, lang)
    return templates.TemplateResponse(
        request=request,
        name="contact.html",
        context=layout_context(session, active_lang, available_languages, "contact"),
    )


@router.get("/pages/{slug}", response_class=HTMLResponse, name="page_detail")
def page_detail(
    request: Request,
    slug: str,
    session: Annotated[Session, Depends(get_session)],
    lang: str | None = None,
):
    active_lang, available_languages = resolve_language(session, lang)
    site_config = load_site_config(session)
    ui_text = resolve_ui_text(site_config, active_lang)

    cms_page = session.scalar(
        select(Page)
        .where(Page.slug == slug, Page.is_published.is_(True))
        .options(
            selectinload(Page.translations),
            selectinload(Page.parent).selectinload(Page.translations),
            selectinload(Page.children).selectinload(Page.translations),
        )
    )
    if cms_page is None:
        raise HTTPException(404, ui_text["page_not_found"])

    translation = pick_translation(cms_page.translations, active_lang)
    if translation is None:
        raise HTTPException(404, ui_text["page_not_found"])

    parent_info = None
    if cms_page.parent is not None and cms_page.parent.is_published:
        parent_tr = pick_translation(cms_page.parent.translations, active_lang)
        if parent_tr is not None:
            parent_info = {"slug": cms_page.parent.slug, "title": parent_tr.title}

    child_pages = []
    for child in cms_page.children:
        if not child.is_published:
            continue
        child_tr = pick_translation(child.translations, active_lang)
        if child_tr is not None:
            child_pages.append(
                {
                    "slug": child.slug,
                    "title": child_tr.title,
                    "subtitle": child_tr.subtitle,
                }
            )

    paragraphs = [
        block.strip()
        for block in (translation.body or "").split("\n\n")
        if block.strip()
    ]

    return templates.TemplateResponse(
        request=request,
        name="page.html",
        context=layout_context(
            session,
            active_lang,
            available_languages,
            f"page:{cms_page.slug}",
            cms_page=cms_page,
            page_translation=translation,
            paragraphs=paragraphs,
            parent_page=parent_info,
            child_pages=child_pages,
        ),
    )


def create_app(db_engine: Engine = engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(db_engine)
        yield

    application = FastAPI(title="Gaming CMS", lifespan=lifespan)
    application.state.db_engine = db_engine
    application.state.templates = templates
    application.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
    application.include_router(router)
    application.include_router(admin_router)
    application.include_router(category_router)
    return application


app = create_app()
