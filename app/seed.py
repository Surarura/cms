from decimal import Decimal

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from app.database import engine
from app.models import (
    Base,
    Category,
    CategoryTranslation,
    Configuration,
    Game,
    GameTranslation,
    Language,
    Page,
    PageTemplate,
    PageTranslation,
)

DEMO_LANGUAGES: list[tuple[str, str]] = [
    ("pl", "Polski"),
    ("en", "English"),
]


DEMO_CONFIGS: list[tuple[str, str, str]] = [
    ("site_name", "LUGX", "Nazwa sklepu wyświetlana w logo i stopce."),
    ("hero_kicker_pl", "Witamy w LUGX", "Mały nagłówek sekcji powitalnej (PL)."),
    ("hero_kicker_en", "Welcome to LUGX", "Small eyebrow heading in hero banner (EN)."),
    ("hero_title_pl", "Najlepszy sklep z grami!", "Główny tytuł sekcji powitalnej (PL)."),
    ("hero_title_en", "Best Gaming Site Ever!", "Main title in hero banner (EN)."),
    (
        "hero_subtitle_pl",
        "Przeglądaj starannie dobrany katalog gier PC, sprawdzaj aktualne promocje i odkrywaj nowe tytuły w wersjach polskiej oraz angielskiej.",
        "Opis sekcji powitalnej (PL).",
    ),
    (
        "hero_subtitle_en",
        "Browse a curated catalog of PC games, check current deals, and discover new titles in both Polish and English.",
        "Hero banner description (EN).",
    ),
    ("hero_image", "", "Ścieżka do wyróżnionej grafiki w sekcji powitalnej."),
    ("contact_address", "ul. Piotrowo 2, 60-965 Poznań, Polska", "Adres siedziby sklepu."),
    ("contact_phone", "+48 61 665 34 00", "Numer telefonu kontaktowego."),
    ("contact_email", "kontakt@lugx-gaming.pl", "Adres e-mail sklepu."),
    (
        "contact_intro_pl",
        "Masz pytania dotyczące oferty katalogu, dostępności wydań albo współpracy? Skorzystaj z poniższych danych kontaktowych.",
        "Tekst powitalny na podstronie Kontakt (PL).",
    ),
    (
        "contact_intro_en",
        "Have questions about our game catalog, editions, or partnerships? Reach out using the contact details below.",
        "Intro text on the Contact page (EN).",
    ),
    (
        "footer_copyright_pl",
        "Copyright © 2026 LUGX Gaming Store. Wszelkie prawa zastrzeżone.",
        "Tekst praw autorskich w stopce (PL).",
    ),
    (
        "footer_copyright_en",
        "Copyright © 2026 LUGX Gaming Store. All rights reserved.",
        "Footer copyright notice (EN).",
    ),
]


def _seed_site_defaults_in_session(session: Session) -> None:
    for code, name in DEMO_LANGUAGES:
        if session.get(Language, code) is None:
            session.add(Language(language_code=code, name=name))
    session.flush()

    for key, value, description in DEMO_CONFIGS:
        existing = session.scalar(
            select(Configuration).where(Configuration.config_key == key)
        )
        if existing is None:
            session.add(
                Configuration(
                    config_key=key,
                    config_value=value,
                    description=description,
                )
            )

    default_tpl = session.scalar(
        select(PageTemplate).where(PageTemplate.template_key == "default")
    )
    if default_tpl is None:
        default_tpl = PageTemplate(
            template_key="default",
            display_name="Standardowa podstrona / Standard page",
        )
        session.add(default_tpl)

    about_tpl = session.scalar(
        select(PageTemplate).where(PageTemplate.template_key == "about")
    )
    if about_tpl is None:
        about_tpl = PageTemplate(
            template_key="about",
            display_name="O nas / About Us",
        )
        session.add(about_tpl)
    session.flush()

    about_page = session.scalar(select(Page).where(Page.slug == "about-us"))
    if about_page is None:
        session.add(
            Page(
                template_id=about_tpl.template_id,
                slug="about-us",
                is_published=True,
                is_visible=True,
                menu_order=1,
                translations=[
                    PageTranslation(
                        language_code="pl",
                        title="O nas",
                        subtitle="Kim jesteśmy i jak działa nasz katalog gier",
                        body=(
                            "LUGX Gaming Store to katalog gier komputerowych zbudowany w oparciu "
                            "o dedykowany system zarządzania treścią (CMS). Wszystkie widoczne tutaj "
                            "tytuły, kategorie, ceny promocyjne, podstrony oraz dane kontaktowe "
                            "są zarządzane z poziomu panelu administracyjnego.\n\n"
                            "Dbamy o przejrzysty podział na gatunki, szybkie wyszukiwanie oraz "
                            "obsługę wielu wersji językowych."
                        ),
                    ),
                    PageTranslation(
                        language_code="en",
                        title="About Us",
                        subtitle="Who we are and how our game catalog works",
                        body=(
                            "LUGX Gaming Store is a PC game catalog powered by a custom Content "
                            "Management System (CMS). Every game listing, category, promotional "
                            "price, subpage, and store contact detail is managed directly from "
                            "the administration panel.\n\n"
                            "We focus on clear genre organization, fast filtering, and full "
                            "multi-language support."
                        ),
                    ),
                ],
            )
        )


def ensure_site_defaults(db_engine: Engine) -> None:
    with Session(db_engine) as session, session.begin():
        session.execute(text("BEGIN IMMEDIATE"))
        Base.metadata.create_all(session.connection())
        _seed_site_defaults_in_session(session)


def seed_demo(db_engine: Engine) -> bool:
    with Session(db_engine) as session, session.begin():
        session.execute(text("BEGIN IMMEDIATE"))
        Base.metadata.create_all(session.connection())
        if session.scalar(select(Game.game_id).limit(1)) is not None:
            return False
        if session.scalar(select(Category.category_id).limit(1)) is not None:
            return False

        _seed_site_defaults_in_session(session)

        rpg = Category(
            display_order=1,
            is_featured=True,
            translations=[
                CategoryTranslation(language_code="pl", name="Gry fabularne"),
                CategoryTranslation(language_code="en", name="Role-playing"),
            ],
        )
        adventure = Category(
            display_order=2,
            is_featured=True,
            translations=[
                CategoryTranslation(language_code="pl", name="Przygodowe"),
                CategoryTranslation(language_code="en", name="Adventure"),
            ],
        )
        strategy = Category(
            display_order=3,
            is_featured=True,
            translations=[
                CategoryTranslation(language_code="pl", name="Strategiczne"),
                CategoryTranslation(language_code="en", name="Strategy"),
            ],
        )
        session.add_all(
            [
                Game(
                    price=Decimal("99.90"),
                    promotional_price=Decimal("69.90"),
                    display_order=1,
                    is_featured=True,
                    categories=[rpg, adventure],
                    translations=[
                        GameTranslation(
                            language_code="pl",
                            name="Wiedźmin 3",
                            description="Fabularna przygoda w otwartym świecie fantasy.",
                        ),
                        GameTranslation(
                            language_code="en",
                            name="The Witcher 3",
                            description="A role-playing adventure in an open fantasy world.",
                        ),
                    ],
                ),
                Game(
                    price=Decimal("129.90"),
                    display_order=2,
                    is_featured=True,
                    categories=[rpg],
                    translations=[
                        GameTranslation(
                            language_code="pl",
                            name="Cyberpunk 2077",
                            description="Opowieść fabularna rozgrywająca się w Night City.",
                        ),
                        GameTranslation(
                            language_code="en",
                            name="Cyberpunk 2077",
                            description="A role-playing story set in Night City.",
                        ),
                    ],
                ),
                Game(
                    price=Decimal("59.90"),
                    display_order=3,
                    is_featured=True,
                    categories=[strategy],
                    translations=[
                        GameTranslation(
                            language_code="pl",
                            name="Cywilizacja VI",
                            description="Turowa strategia o rozwoju cywilizacji.",
                        ),
                        GameTranslation(
                            language_code="en",
                            name="Civilization VI",
                            description="A turn-based strategy game about building a civilization.",
                        ),
                    ],
                ),
            ]
        )
    return True


if __name__ == "__main__":
    if seed_demo(engine):
        print("Zapisano trzy gry demonstracyjne oraz domyślną konfigurację i podstronę O nas.")
    else:
        ensure_site_defaults(engine)
        print("Katalog zawiera już gry lub kategorie. Uzupełniono brakującą konfigurację i podstrony.")