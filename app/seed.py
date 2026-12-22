from decimal import Decimal

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.database import engine
from app.models import (
    Administrator,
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

DEFAULT_ADMIN_EMAIL = "admin@gmail.com"
DEFAULT_ADMIN_PASSWORD = "admin123"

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


def _ensure_default_admin(session: Session) -> Administrator:
    admin = session.scalar(select(Administrator).order_by(Administrator.administrator_id).limit(1))
    if admin is None:
        admin = Administrator(
            email=DEFAULT_ADMIN_EMAIL,
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            session_version=1,
            is_active=True
        )
        session.add(admin)
        session.flush()
    return admin


def _seed_site_defaults_in_session(session: Session) -> Administrator:
    admin = _ensure_default_admin(session)
    admin_id = admin.administrator_id
    
    for code, name in DEMO_LANGUAGES:
        if session.get(Language, code) is None:
            session.add(Language(language_code=code, name=name, created_by=admin_id))
    session.flush()

    for key, value, description in DEMO_CONFIGS:
        existing_setting = session.scalar(select(Configuration).where(Configuration.config_key == key))
        if existing_setting is None:
            session.add(
                Configuration(
                    config_key=key, 
                    config_value=value, 
                    description=description,
                    created_by=admin_id
                )
            )

    default_template = session.scalar(select(PageTemplate).where(PageTemplate.template_key == "default"))
    if default_template is None:
        default_template = PageTemplate(template_key="default", display_name="Standardowa podstrona / Standard page")
        session.add(default_template)

    about_template = session.scalar(select(PageTemplate).where(PageTemplate.template_key == "about"))
    if about_template is None:
        about_template = PageTemplate(template_key="about", display_name="O nas / About Us")
        session.add(about_template)
    session.flush()

    about_page = session.scalar(select(Page).where(Page.slug == "about-us"))
    if about_page is None:
        session.add(
            Page(
                template_id=about_template.template_id,
                slug="about-us",
                is_published=True,
                is_visible=True,
                menu_order=1,
                created_by=admin_id,
                translations=[
                    PageTranslation(
                        language_code="pl",
                        title="O nas",
                        subtitle="Kim jesteśmy i jak działa nasz katalog gier",
                        body=(
                            "LUGX Gaming Store to katalog gier komputerowych zbudowany w oparciu "
                            "o dedykowany system zarządzania treścią (CMS). Gry, kategorie i ceny "
                            "promocyjne można edytować w panelu. Podstrony informacyjne i dane "
                            "kontaktowe są odczytywane z bazy.\n\n"
                            "Dbamy o przejrzysty podział na gatunki, szybkie wyszukiwanie oraz "
                            "obsługę wielu wersji językowych."
                        ),
                        created_by=admin_id
                    ),
                    PageTranslation(
                        language_code="en",
                        title="About Us",
                        subtitle="Who we are and how our game catalog works",
                        body=(
                            "LUGX Gaming Store is a PC game catalog powered by a custom Content "
                            "Management System (CMS). The admin panel manages games, categories, "
                            "and promotional prices. Public pages and contact details are loaded "
                            "from the database.\n\n"
                            "We focus on clear genre organization, fast filtering, and full "
                            "multi-language support."
                        ),
                        created_by=admin_id
                    ),
                ],
            )
        )
    return admin


def ensure_site_defaults(db_engine: Engine) -> None:
    with Session(db_engine) as session, session.begin():
        session.execute(text("BEGIN IMMEDIATE"))
        Base.metadata.create_all(session.connection())
        _seed_site_defaults_in_session(session)


def seed_demo(db_engine: Engine) -> bool:
    with Session(db_engine) as session, session.begin():
        session.execute(text("BEGIN IMMEDIATE"))
        Base.metadata.create_all(session.connection())
        admin = _seed_site_defaults_in_session(session)
        admin_id = admin.administrator_id

        if session.scalar(select(Game.game_id).limit(1)) is not None:
            return False
        if session.scalar(select(Category.category_id).limit(1)) is not None:
            return False

        role_playing = Category(
            display_order=1,
            is_featured=True,
            created_by=admin_id,
            translations=[
                CategoryTranslation(language_code="pl", name="Gry fabularne", created_by=admin_id),
                CategoryTranslation(language_code="en", name="Role-playing", created_by=admin_id),
            ],
        )
        adventure = Category(
            display_order=2,
            is_featured=True,
            created_by=admin_id,
            translations=[
                CategoryTranslation(language_code="pl", name="Przygodowe", created_by=admin_id),
                CategoryTranslation(language_code="en", name="Adventure", created_by=admin_id),
            ],
        )
        strategy = Category(
            display_order=3,
            is_featured=True,
            created_by=admin_id,
            translations=[
                CategoryTranslation(language_code="pl", name="Strategiczne", created_by=admin_id),
                CategoryTranslation(language_code="en", name="Strategy", created_by=admin_id),
            ],
        )
        session.add_all(
            [
                Game(
                    price=Decimal("99.90"),
                    promotional_price=Decimal("69.90"),
                    display_order=1,
                    is_featured=True,
                    created_by=admin_id,
                    categories=[role_playing, adventure],
                    translations=[
                        GameTranslation(
                            language_code="pl",
                            name="Wiedźmin 3",
                            description="Fabularna przygoda w otwartym świecie fantasy.",
                            created_by=admin_id,
                        ),
                        GameTranslation(
                            language_code="en",
                            name="The Witcher 3",
                            description="A role-playing adventure in an open fantasy world.",
                            created_by=admin_id,
                        ),
                    ],
                ),
                Game(
                    price=Decimal("129.90"),
                    display_order=2,
                    is_featured=True,
                    created_by=admin_id,
                    categories=[role_playing],
                    translations=[
                        GameTranslation(
                            language_code="pl",
                            name="Cyberpunk 2077",
                            description="Opowieść fabularna rozgrywająca się w Night City.",
                            created_by=admin_id,
                        ),
                        GameTranslation(
                            language_code="en",
                            name="Cyberpunk 2077",
                            description="A role-playing story set in Night City.",
                            created_by=admin_id,
                        ),
                    ],
                ),
                Game(
                    price=Decimal("59.90"),
                    display_order=3,
                    is_featured=True,
                    created_by=admin_id,
                    categories=[strategy],
                    translations=[
                        GameTranslation(
                            language_code="pl",
                            name="Cywilizacja VI",
                            description="Turowa strategia o rozwoju cywilizacji.",
                            created_by=admin_id,
                        ),
                        GameTranslation(
                            language_code="en",
                            name="Civilization VI",
                            description="A turn-based strategy game about building a civilization.",
                            created_by=admin_id,
                        ),
                    ],
                ),
            ]
        )
    return True


if __name__ == "__main__":
    if seed_demo(engine):
        print(f"Zapisano dane demonstracyjne. Admin: {DEFAULT_ADMIN_EMAIL} / {DEFAULT_ADMIN_PASSWORD}")
    else:
        ensure_site_defaults(engine)
        print("Katalog zawiera już gry lub kategorie. Uzupełniono brakujące domyślne dane.")