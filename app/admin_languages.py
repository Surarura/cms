import re

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from app.admin import AdminForm, CurrentAdmin, DatabaseSession, back_to_list, ensure_languages, render_admin_page, selected_language
from app.admin_text import ADMIN_TEXT
from app.auth import require_admin
from app.models import Category, CategoryTranslation, Game, GameTranslation, Language, Page, PageTranslation
from app.site import load_languages, pick_translation

router = APIRouter(prefix="/admin/languages", dependencies=[Depends(require_admin)])

#wyświetlenie szablonu
def render_languages(request, session, error=None, message=None):
    return render_admin_page(request, "languages", title="languages", section="languages", languages=load_languages(session), error=error, message=message, status_code=422 if error else 200)

#wejście do zakłądki z językami
@router.get("", name="admin_languages")
def list_languages(request: Request, session: DatabaseSession, status: str = ""):
    text = ADMIN_TEXT.get(selected_language(request), ADMIN_TEXT["en"])
    message = text["language_added"] if status == "created" else None
    return render_languages(request, session, message=message)

#kopiuje angielskie tłumaczenia bazowo a jak nie ma ang to bierze pierwsze aviailable
def copy_translations(session, code, admin_id):
    for game in session.scalars(select(Game).options(selectinload(Game.translations))).all():
        source = pick_translation(game.translations, "en")
        if source:
            game.translations.append(GameTranslation(language_code=code, name=source.name, description=source.description, created_by=admin_id))

    for category in session.scalars(select(Category).options(selectinload(Category.translations))).all():
        source = pick_translation(category.translations, "en")
        if source:
            category.translations.append(CategoryTranslation(language_code=code, name=source.name, created_by=admin_id))

    for page in session.scalars(select(Page).options(selectinload(Page.translations))).all():
        source = pick_translation(page.translations, "en")
        if source:
            page.translations.append(PageTranslation(language_code=code, title=source.title, subtitle=source.subtitle, body=source.body, created_by=admin_id))


@router.post("", name="admin_language_create")
def add_language(request: Request, session: DatabaseSession, admin: CurrentAdmin, form: AdminForm):
    text = ADMIN_TEXT.get(selected_language(request), ADMIN_TEXT["en"])
    code = str(form.get("language_code", "")).strip().lower()
    name = str(form.get("language_name", "")).strip()
    if not re.fullmatch(r"[a-z]{2}", code) or not 1 <= len(name) <= 60:
        return render_languages(request, session, error=text["language_invalid"])

    ensure_languages(session, admin.administrator_id)
    if session.get(Language, code) is not None:
        return render_languages(request, session, error=text["language_exists"])
    try:
        session.add(Language(language_code=code, name=name, created_by=admin.administrator_id))
        session.flush()
        copy_translations(session, code, admin.administrator_id)
        session.commit()
    except IntegrityError:
        session.rollback()
        return render_languages(request, session, error=text["language_save_error"])

    return back_to_list(request, "created", route="admin_languages")
