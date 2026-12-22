import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine
from starlette.middleware.sessions import SessionMiddleware

from app.admin import router as game_admin_router
from app.admin_categories import router as category_router
from app.auth import is_admin_authenticated, router as auth_router
from app.database import engine
from app.models import Base
from app.public import router as public_router
from app.site import admin_layout_context, discount_percent, get_config, resolve_image_url
from app.admin_languages import router as language_router

APP_DIR = Path(__file__).resolve().parent
SESSION_SECRET = os.environ.get("CMS_SESSION_SECRET", "dev-local-cms-secret-change-in-prod")


def create_app(db_engine: Engine = engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(db_engine)
        yield

    templates = Jinja2Templates(directory=APP_DIR / "templates")
    templates.env.globals.update(
        is_admin_authenticated=is_admin_authenticated,
        resolve_image_url=resolve_image_url,
        discount_percent=discount_percent,
        get_config=get_config,
        admin_layout_context=admin_layout_context
    )

    application = FastAPI(title="Gaming CMS", lifespan=lifespan)
    application.add_middleware(
        SessionMiddleware,
        secret_key=SESSION_SECRET,
        same_site="lax",
        https_only=False
    )
    application.state.db_engine = db_engine
    application.state.templates = templates
    application.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
    application.include_router(public_router)
    application.include_router(auth_router)
    application.include_router(game_admin_router)
    application.include_router(category_router)
    application.include_router(language_router)
    return application


app = create_app()
