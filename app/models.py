from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Column,
    ForeignKey,
    Numeric,
    String,
    Table,
    Text,
    false,
    func,
    true,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Timestamps:
    created_at: Mapped[datetime] = mapped_column(server_default=func.current_timestamp())
    updated_at: Mapped[datetime | None] = mapped_column(onupdate=func.current_timestamp())


game_categories = Table(
    "game_categories",
    Base.metadata,
    Column("game_id", ForeignKey("games.game_id", ondelete="CASCADE"), primary_key=True),
    Column(
        "category_id",
        ForeignKey("categories.category_id", ondelete="RESTRICT"),
        primary_key=True,
        index=True,
    ),
)


class Language(Timestamps, Base):
    __tablename__ = "languages"

    language_code: Mapped[str] = mapped_column(CHAR(2), primary_key=True)
    name: Mapped[str] = mapped_column(String(50))


class Category(Timestamps, Base):
    __tablename__ = "categories"

    category_id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.category_id", ondelete="RESTRICT")
    )
    image_path: Mapped[str | None] = mapped_column(String(255))
    is_featured: Mapped[bool] = mapped_column(server_default=false())
    display_order: Mapped[int] = mapped_column(server_default="0")

    parent: Mapped["Category | None"] = relationship(
        remote_side=[category_id],
        back_populates="children",
    )

    children: Mapped[list["Category"]] = relationship(
        back_populates="parent",
        order_by="Category.display_order, Category.category_id",
    )

    translations: Mapped[list["CategoryTranslation"]] = relationship(
        cascade="all, delete-orphan"
    )


class CategoryTranslation(Timestamps, Base):
    __tablename__ = "category_translations"

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.category_id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        ForeignKey("languages.language_code"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(255))


class Game(Timestamps, Base):
    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_games_price"),
        CheckConstraint(
            "promotional_price IS NULL OR (promotional_price >= 0 AND promotional_price < price)",
            name="ck_games_promotional_price",
        ),
    )

    game_id: Mapped[int] = mapped_column(primary_key=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    promotional_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    image_path: Mapped[str | None] = mapped_column(String(255))
    is_visible: Mapped[bool] = mapped_column(server_default=true())
    is_featured: Mapped[bool] = mapped_column(server_default=false())
    display_order: Mapped[int] = mapped_column(server_default="0")

    categories: Mapped[list[Category]] = relationship(
        secondary=game_categories,
        order_by=(Category.display_order, Category.category_id),
        passive_deletes=True,
    )
    translations: Mapped[list["GameTranslation"]] = relationship(
        back_populates="game", cascade="all, delete-orphan"
    )


class GameTranslation(Timestamps, Base):
    __tablename__ = "game_translations"

    game_id: Mapped[int] = mapped_column(
        ForeignKey("games.game_id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        ForeignKey("languages.language_code"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(Text)

    game: Mapped[Game] = relationship(back_populates="translations")


class PageTemplate(Base):
    __tablename__ = "page_templates"

    template_id: Mapped[int] = mapped_column(primary_key=True)
    template_key: Mapped[str] = mapped_column(String(255), unique=True)
    display_name: Mapped[str] = mapped_column(String(255))

    pages: Mapped[list["Page"]] = relationship(back_populates="template")


class Page(Timestamps, Base):
    __tablename__ = "pages"

    page_id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(
        ForeignKey("page_templates.template_id", ondelete="RESTRICT")
    )
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    is_published: Mapped[bool] = mapped_column(server_default=false())
    is_visible: Mapped[bool] = mapped_column(server_default=false())
    menu_order: Mapped[int] = mapped_column(server_default="0")
    image_path: Mapped[str | None] = mapped_column(String(255))
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("pages.page_id", ondelete="RESTRICT")
    )

    template: Mapped[PageTemplate] = relationship(back_populates="pages")
    parent: Mapped["Page | None"] = relationship(
        remote_side=[page_id],
        back_populates="children",
    )
    children: Mapped[list["Page"]] = relationship(
        back_populates="parent",
        order_by="Page.menu_order, Page.page_id"
    )
    translations: Mapped[list["PageTranslation"]] = relationship(
        back_populates="page", cascade="all, delete-orphan"
    )


class PageTranslation(Timestamps, Base):
    __tablename__ = "page.translations"

    page_id: Mapped[int] = mapped_column(
        ForeignKey("pages.page_id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        ForeignKey("languages.language_code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(255))
    subtitle: Mapped[str | None] = mapped_column(String(255))
    body: Mapped[str | None] = mapped_column(Text)

    page: Mapped[Page] = relationship(back_populates="translations")


class Configuration(Timestamps, Base):
    __tablename__ = "configurations"

    parameter_id: Mapped[int] = mapped_column(primary_key=True)
    config_key: Mapped[str] = mapped_column(String(255), unique=True)
    config_value: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)

