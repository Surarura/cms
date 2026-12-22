from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, selectinload

from app.models import Configuration, Game, Language, Page

DEFAULT_LANGUAGES = (("pl", "Polski"), ("en", "English"))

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
    language_rows = session.execute(
        select(Language.language_code, Language.name).order_by(Language.language_code)
    ).all()
    if language_rows:
        return [(code, name) for code, name in language_rows]
    return list(DEFAULT_LANGUAGES)


def resolve_language(session: Session, requested_language: str | None) -> tuple[str, list[tuple[str, str]]]:
    languages = load_languages(session)
    language_codes = [code for code, _ in languages]
    if requested_language is None:
        default_code = "pl" if "pl" in language_codes else language_codes[0]
        return default_code, languages
    if requested_language not in language_codes:
        fallback_text = DEFAULT_UI_TEXT.get(language_codes[0], DEFAULT_UI_TEXT["en"])
        raise HTTPException(422, fallback_text["language_not_supported"])
    return requested_language, languages

def resolve_request_language(request: Request) -> str:
    with Session(request.app.state.db_engine) as session:
        language, _ = resolve_language(session, request.query_params.get("lang"))
    return language


def pick_translation(translations: list, language: str):
    for translation in translations:
        if translation.language_code == language:
            return translation
    for translation in translations:
        if translation.language_code == "en":
            return translation
    return translations[0] if translations else None


def load_site_config(session: Session) -> dict[str, str]:
    settings = session.scalars(select(Configuration)).all()
    return {setting.config_key: setting.config_value for setting in settings}


def get_config(site_config: dict[str, str], key: str, language: str | None = None, default: str = "") -> str:
    """Pobiera ustawienie w wybranym języku, z angielską wersją domyślną dla dodatkowych języków."""
    if language:
        languages = [language]
        if language not in DEFAULT_UI_TEXT:
            languages.append("en")
        for translation_language in languages:
            for localized_key in (f"{key}.{translation_language}", f"{key}_{translation_language}"):
                if localized_key in site_config and site_config[localized_key] != "":
                    return site_config[localized_key]
    if key in site_config and site_config[key] != "":
        return site_config[key]
    return default


def resolve_ui_text(site_config: dict[str, str], language: str) -> dict[str, str]:
    """Łączy domyślne etykiety z nadpisaniami `ui.<klucz>.<lang>` zapisanymi w bazie."""
    base_language = language if language in DEFAULT_UI_TEXT else "en"
    ui_text = dict(DEFAULT_UI_TEXT[base_language])
    languages = [base_language]
    if language != base_language:
        languages.append(language)
    for translation_language in languages:
        suffix = f".{translation_language}"
        for key, value in site_config.items():
            if key.startswith("ui.") and key.endswith(suffix):
                ui_key = key[3 : -len(suffix)]
                if ui_key and value:
                    ui_text[ui_key] = value
    return ui_text


def load_nav_pages(session: Session, language: str) -> list[dict]:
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

    menu_items = []
    for page in pages:
        translation = pick_translation(page.translations, language)
        if translation is None:
            continue
        visible_children = []
        for child in page.children:
            if not (child.is_published and child.is_visible):
                continue
            child_translation = pick_translation(child.translations, language)
            if child_translation is not None:
                visible_children.append({"slug": child.slug, "title": child_translation.title})
        menu_items.append({"slug": page.slug, "title": translation.title, "children": visible_children})
    return menu_items

def layout_context(
    session: Session,
    language: str,
    available_languages: list[tuple[str, str]],
    page: str,
    **view_data,
) -> dict:
    site_config = load_site_config(session)
    return {
        "lang": language,
        "available_languages": available_languages,
        "text": resolve_ui_text(site_config, language),
        "site_config": site_config,
        "nav_pages": load_nav_pages(session, language),
        "page": page,
        **view_data,
    }


def admin_layout_context(request: Request, language: str) -> dict:
    db_engine = getattr(request.app.state, "db_engine", None)
    if db_engine is not None:
        try:
            with Session(db_engine) as session:
                return layout_context(session, language, load_languages(session), "admin_games")
        except OperationalError:
            pass
    return {
        "lang": language,
        "available_languages": list(DEFAULT_LANGUAGES),
        "text": resolve_ui_text({}, language),
        "site_config": {},
        "nav_pages": [],
        "page": "admin_games",
    }
