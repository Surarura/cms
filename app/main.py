from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine

from app.admin import is_local, router as game_admin_router
from app.admin_categories import router as category_router
from app.database import engine
from app.models import Base
from app.public import router as public_router
from app.site import admin_layout_context, discount_percent, get_config, resolve_image_url

APP_DIR = Path(__file__).resolve().parent


def create_app(db_engine: Engine = engine) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(db_engine)
        yield

    templates = Jinja2Templates(directory=APP_DIR / "templates")
    templates.env.globals.update(
        is_local=is_local,
        resolve_image_url=resolve_image_url,
        discount_percent=discount_percent,
        get_config=get_config,
        admin_layout_context=admin_layout_context
    )

    application = FastAPI(title="Gaming CMS", lifespan=lifespan)
    application.state.db_engine = db_engine
    application.state.templates = templates
    application.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
    application.include_router(public_router)
    application.include_router(game_admin_router)
    application.include_router(category_router)
    return application


app = create_app()
