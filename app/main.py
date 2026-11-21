from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, contains_eager

from app.admin import is_local, router as admin_router
from app.admin_categories import router as category_router
from app.database import engine, get_session
from app.models import Base, Category, CategoryTranslation, Game, GameTranslation

APP_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=APP_DIR / "templates")
templates.env.globals["is_local"] = is_local
router = APIRouter()
LanguageCode = Literal["pl", "en"]
COPY = {
    "pl": {
        "home": "Strona główna",
        "catalog": "Katalog gier",
        "manage": "Zarządzaj grami",
        "edit_game": "Edytuj",
        "navigation": "Nawigacja główna",
        "language": "Język",
        "intro": "Przeglądaj gry i ich kategorie po polsku lub po angielsku.",
        "browse": "Przejdź do katalogu",
        "search_games": "Szukaj gier",
        "search_hint": "Nazwa polska lub angielska",
        "search": "Szukaj",
        "categories": "Kategorie",
        "all": "Wszystkie",
        "empty": "W tej wersji językowej nie ma jeszcze gier.",
        "no_results": "Nie znaleziono gier pasujących do filtrów.",
    },
    "en": {
        "home": "Home",
        "catalog": "Game catalog",
        "manage": "Manage games",
        "edit_game": "Edit",
        "navigation": "Main navigation",
        "language": "Language",
        "intro": "Browse games and their categories in Polish or English.",
        "browse": "Browse the catalog",
        "search_games": "Search games",
        "search_hint": "Polish or English title",
        "search": "Search",
        "categories": "Categories",
        "all": "All",
        "empty": "There are no games in this language yet.",
        "no_results": "No games match your filters.",
    },
}
templates.env.globals["site_copy"] = COPY


@router.get("/", response_class=HTMLResponse)
def home(request: Request, lang: LanguageCode = "pl"):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={"lang": lang, "text": COPY[lang], "page": "home"},
    )


@router.get("/catalog", response_class=HTMLResponse)
def catalog(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    lang: LanguageCode = "pl",
    category: Annotated[int | None, Query(ge=1)] = None,
    q: str = "",
):
    q = q.strip()
    statement = (
        select(GameTranslation)
        .join(GameTranslation.game)
        .where(Game.is_visible.is_(True), GameTranslation.language_code == lang)
        .order_by(Game.display_order, Game.game_id)
        .options(
            contains_eager(GameTranslation.game)
            .selectinload(Game.categories)
            .selectinload(
                Category.translations.and_(CategoryTranslation.language_code == lang)
            )
        )
    )
    if category is not None:
        statement = statement.where(Game.categories.any(Category.category_id == category))
    if q:
        name_matches = func.casefold(GameTranslation.name).contains(q.casefold(), autoescape=True)
        statement = statement.where(Game.translations.any(name_matches))

    categories = session.scalars(
        select(CategoryTranslation)
        .join(Category, CategoryTranslation.category_id == Category.category_id)
        .where(CategoryTranslation.language_code == lang)
        .order_by(Category.display_order, Category.category_id)
    ).all()
    return templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context={
            "lang": lang,
            "text": COPY[lang],
            "page": "catalog",
            "entries": session.scalars(statement).all(),
            "categories": categories,
            "selected_category": category,
            "query": q,
        },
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
