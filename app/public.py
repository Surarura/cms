from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, contains_eager, selectinload

from app.database import get_session
from app.models import Category, CategoryTranslation, Game, GameTranslation, Page
from app.site import layout_context, pick_translation, resolve_language

router = APIRouter()
GAMES_PER_PAGE = 8


def visible_game_translations(language: str):
    """Gry publiczne z tytułem i etykietami kategorii w wybranym języku."""
    return (
        select(GameTranslation)
        .join(GameTranslation.game)
        .where(Game.is_visible.is_(True), GameTranslation.language_code == language)
        .options(
            contains_eager(GameTranslation.game)
            .selectinload(Game.categories)
            .selectinload(Category.translations.and_(CategoryTranslation.language_code == language))
        )
    )


def collect_category_tree_ids(session: Session, root_category_id: int) -> set[int]:
    """Zbiera identyfikator kategorii i wszystkich jej podkategorii."""
    category_rows = session.execute(select(Category.category_id, Category.parent_id)).all()
    children_by_parent: dict[int | None, list[int]] = {}
    for category_id, parent_id in category_rows:
        children_by_parent.setdefault(parent_id, []).append(category_id)

    matching_ids: set[int] = set()
    pending_ids = [root_category_id]
    while pending_ids:
        category_id = pending_ids.pop()
        if category_id in matching_ids:
            continue
        matching_ids.add(category_id)
        pending_ids.extend(children_by_parent.get(category_id, []))
    return matching_ids


@router.get("/", response_class=HTMLResponse, name="home")
def home(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    requested_language: Annotated[str | None, Query(alias="lang")] = None,
):
    language, available_languages = resolve_language(session, requested_language)

    home_games_query = visible_game_translations(language).order_by(Game.display_order, Game.game_id).limit(4)
    featured_games = session.scalars(home_games_query.where(Game.is_featured.is_(True))).all()
    if not featured_games:
        featured_games = session.scalars(home_games_query).all()

    home_categories_query = (
        select(Category, CategoryTranslation.name)
        .join(CategoryTranslation, CategoryTranslation.category_id == Category.category_id)
        .where(CategoryTranslation.language_code == language)
        .order_by(Category.display_order, Category.category_id)
        .limit(5)
    )
    featured_categories = session.execute(home_categories_query.where(Category.is_featured.is_(True))).all()
    if not featured_categories:
        featured_categories = session.execute(home_categories_query).all()

    hero_game = next(
        (translation for translation in featured_games if translation.game.promotional_price is not None),
        featured_games[0] if featured_games else None,
    )

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="home.html",
        context=layout_context(
            session,
            language,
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
    requested_language: Annotated[str | None, Query(alias="lang")] = None,
    category_id: Annotated[int | None, Query(alias="category", ge=1)] = None,
    search_query: Annotated[str, Query(alias="q")] = "",
    page_number: Annotated[int, Query(alias="page", ge=1)] = 1,
):
    language, available_languages = resolve_language(session, requested_language)
    search_query = search_query.strip()

    filtered_games_query = visible_game_translations(language)
    if category_id is not None:
        category_ids = collect_category_tree_ids(session, category_id)
        category_matches = Game.categories.any(Category.category_id.in_(category_ids))
        filtered_games_query = filtered_games_query.where(category_matches)
    if search_query:
        title_matches = func.casefold(GameTranslation.name).contains(search_query.casefold(), autoescape=True)
        filtered_games_query = filtered_games_query.where(Game.translations.any(title_matches))

    total_games = session.scalar(select(func.count()).select_from(filtered_games_query.subquery())) or 0
    total_pages = max(1, ceil(total_games / GAMES_PER_PAGE))
    current_page = min(page_number, total_pages)
    offset = (current_page - 1) * GAMES_PER_PAGE

    paginated_games_query = (
        filtered_games_query.order_by(Game.display_order, Game.game_id)
        .offset(offset)
        .limit(GAMES_PER_PAGE)
    )

    category_rows = session.execute(
        select(Category.category_id, Category.parent_id, CategoryTranslation.name)
        .join(CategoryTranslation, CategoryTranslation.category_id == Category.category_id)
        .where(CategoryTranslation.language_code == language)
        .order_by(Category.display_order, Category.category_id)
    ).all()
    
    by_parent: dict[int | None, list[tuple[int, str]]] = {}
    known_ids = {row.category_id for row in category_rows}
    for row in category_rows:
        parent_key = row.parent_id if row.parent_id in known_ids else None
        by_parent.setdefault(parent_key, []).append((row.category_id, row.name))
        
    categories: list[dict] = []
    
    def append_category_branch(parent_id: int | None, depth: int) -> None:
        for cat_id, cat_name in by_parent.get(parent_id, []):
            categories.append(
                {
                    "category_id": cat_id,
                    "name": cat_name,
                    "is_subcategory": depth > 0
                }
                
            )
            append_category_branch(cat_id, depth + 1)
    
    append_category_branch(None, 0)

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context=layout_context(
            session,
            language,
            available_languages,
            "catalog",
            game_translations=session.scalars(paginated_games_query).all(),
            categories=categories,
            selected_category_id=category_id,
            search_query=search_query,
            current_page=current_page,
            total_pages=total_pages,
        ),
    )


@router.get("/games/{game_id}", response_class=HTMLResponse, name="game_detail")
def game_detail(
    request: Request,
    game_id: int,
    session: Annotated[Session, Depends(get_session)],
    requested_language: Annotated[str | None, Query(alias="lang")] = None,
):
    language, available_languages = resolve_language(session, requested_language)
    layout = layout_context(session, language, available_languages, "catalog")
    ui_text = layout["text"]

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

    game_translation = pick_translation(game.translations, language)
    if game_translation is None:
        raise HTTPException(404, ui_text["game_not_found"])

    category_labels = []
    category_ids = []
    for category in game.categories:
        category_ids.append(category.category_id)
        category_translation = pick_translation(category.translations, language)
        if category_translation is not None:
            category_labels.append((category.category_id, category_translation.name))

    related_games = []
    if category_ids:
        related_games = session.scalars(
            visible_game_translations(language)
            .where(
                Game.game_id != game.game_id,
                Game.categories.any(Category.category_id.in_(category_ids)),
            )
            .order_by(Game.display_order, Game.game_id)
            .limit(5)
        ).all()

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="product_details.html",
        context={
            **layout,
            "game": game,
            "game_translation": game_translation,
            "category_labels": category_labels,
            "related_games": related_games,
        },
    )


@router.get("/contact", response_class=HTMLResponse, name="contact")
def contact(
    request: Request,
    session: Annotated[Session, Depends(get_session)],
    requested_language: Annotated[str | None, Query(alias="lang")] = None,
):
    language, available_languages = resolve_language(session, requested_language)
    return request.app.state.templates.TemplateResponse(
        request=request,
        name="contact.html",
        context=layout_context(session, language, available_languages, "contact"),
    )


@router.get("/pages/{slug}", response_class=HTMLResponse, name="page_detail")
def page_detail(
    request: Request,
    slug: str,
    session: Annotated[Session, Depends(get_session)],
    requested_language: Annotated[str | None, Query(alias="lang")] = None,
):
    language, available_languages = resolve_language(session, requested_language)
    layout = layout_context(session, language, available_languages, f"page:{slug}")
    ui_text = layout["text"]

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

    page_translation = pick_translation(cms_page.translations, language)
    if page_translation is None:
        raise HTTPException(404, ui_text["page_not_found"])

    parent_summary = None
    if cms_page.parent is not None and cms_page.parent.is_published:
        parent_translation = pick_translation(cms_page.parent.translations, language)
        if parent_translation is not None:
            parent_summary = {"slug": cms_page.parent.slug, "title": parent_translation.title}

    child_pages = []
    for child in cms_page.children:
        if not child.is_published:
            continue
        child_translation = pick_translation(child.translations, language)
        if child_translation is not None:
            child_pages.append(
                {
                    "slug": child.slug,
                    "title": child_translation.title,
                    "subtitle": child_translation.subtitle,
                }
            )

    paragraphs = [
        paragraph.strip()
        for paragraph in (page_translation.body or "").split("\n\n")
        if paragraph.strip()
    ]

    return request.app.state.templates.TemplateResponse(
        request=request,
        name="page.html",
        context={
            **layout,
            "cms_page": cms_page,
            "page_translation": page_translation,
            "paragraphs": paragraphs,
            "parent_page": parent_summary,
            "child_pages": child_pages,
        },
    )
