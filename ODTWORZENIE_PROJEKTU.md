# Odtworzenie Gaming CMS od pustego katalogu

Ta instrukcja zawiera kompletny kod aplikacji, szablony HTML, arkusz CSS, zależności i testy. Możesz tworzyć pliki po kolei z bloków w rozdziałach 2–7 albo zapisać całą kopię jednym poleceniem w rozdziale 1. Po imporcie zobaczysz ten sam układ i trzy gry demonstracyjne.

Do przejrzenia przed zajęciami służy [przewodnik do pierwszego pokazu](PRZEWODNIK_DO_POKAZU.md).

## Spis treści

1. [Pusty katalog i zapis plików](#1-pusty-katalog-i-zapis-plików)
2. [Pliki początkowe i instalacja](#2-pliki-początkowe-i-instalacja)
3. [SQLite, modele i przykładowe gry](#3-sqlite-modele-i-przykładowe-gry)
4. [FastAPI i języki](#4-fastapi-i-języki)
5. [HTML i wygląd krok po kroku](#5-html-i-wygląd-krok-po-kroku)
6. [Zapis gier, promocji i kategorii](#6-zapis-gier-promocji-i-kategorii)
7. [Testy, README i przewodnik](#7-testy-readme-i-przewodnik)
8. [Uruchomienie i demonstracja](#8-uruchomienie-i-demonstracja)
9. [Pokaz i pytania prowadzącego](#9-pokaz-i-pytania-prowadzącego)

## 1. Pusty katalog i zapis plików

Przykłady poleceń są dla PowerShella i natywnego CPythona 3.14 na Windows. Wpisz `py -3.14 --version`, żeby sprawdzić interpreter. Do ręcznego odtworzenia utwórz pusty katalog i zapisuj każdy pełny blok do pliku o nazwie podanej nad nim. Zachowaj podkatalogi, np. `app/templates/admin/`. Użyj kodowania UTF-8.

Aby odtworzyć wszystkie pliki naraz, uruchom poniższy blok z katalogu zawierającego tę instrukcję. Powstanie sąsiedni katalog `gaming-cms-odtworzenie`. Skrypt sprawdza sumę SHA-256 każdego bloku, zapisuje pliki i kopiuje do projektu tę instrukcję. Gdy katalog docelowy zawiera już pliki, skrypt przerywa pracę.

<!-- polecenie: pliki -->
```powershell
$instruction = (Resolve-Path -LiteralPath '.\ODTWORZENIE_PROJEKTU.md').Path
$target = Join-Path (Split-Path -Parent (Get-Location).Path) 'gaming-cms-odtworzenie'
@'
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re
import sys

instruction = Path(sys.argv[1])
target = Path(sys.argv[2])
pattern = (
    r"^<!-- plik: (?P<path>[a-zA-Z0-9_./-]+)"
    r" sha256=(?P<digest>[a-f0-9]{64}) eol=(?P<eol>lf|crlf) eof=(?P<eof>[01]) -->\n"
    r"(?P<fence>\x60{3,})[a-z0-9]*\n(?P<body>.*?)^(?P=fence)$"
)
matches = re.finditer(pattern, instruction.read_text(encoding="utf-8-sig"), re.M | re.S)
files = {}

for match in matches:
    path = PurePosixPath(match["path"])
    if path.is_absolute() or ".." in path.parts or path in files:
        raise SystemExit(f"Invalid file path: {path}")
    body = match["body"]
    if match["eof"] == "0":
        body = body.removesuffix("\n")
    if match["eol"] == "crlf":
        body = body.replace("\n", "\r\n")
    content = body.encode("utf-8")
    if sha256(content).hexdigest() != match["digest"]:
        raise SystemExit(f"Checksum mismatch: {path}")
    files[path] = content

if len(files) != 31:
    raise SystemExit(f"Expected 31 project files, found {len(files)}")
if target.exists() and any(target.iterdir()):
    raise SystemExit(f"Target directory is not empty: {target}")

target.mkdir(parents=True, exist_ok=True)
for path, content in files.items():
    destination = target.joinpath(*path.parts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as output:
        output.write(content)

with (target / instruction.name).open("xb") as output:
    output.write(instruction.read_bytes())

print(f"Restored {len(files)} project files in {target}")
'@ | py -3.14 - $instruction $target
if ($LASTEXITCODE -ne 0) { throw 'Odtworzenie plików przerwane.' }
Set-Location -LiteralPath $target
```

Po automatycznym zapisie wykonaj polecenia instalacji z rozdziału 2, a potem przejdź do uruchomienia z rozdziału 8. Rozdziały po drodze pokazują, jak zbudowane są poszczególne części.

## 2. Pliki początkowe i instalacja

Utwórz pliki `.gitignore`, `requirements.txt` oraz `requirements-dev.txt` w głównym katalogu. Pierwszy plik wyklucza środowisko Pythona i lokalną bazę. Drugi zawiera pakiety używane przy starcie aplikacji. Trzeci dodaje klienta testowego i pytest.

### .gitignore

<!-- plik: .gitignore sha256=fe867488ec3753aa6d0c71ba4d4be33cc4d64215c5cf719ccbf6d0d10fe61365 eol=lf eof=1 -->
```text
.venv/
.venv.msys2*/
.venv.backup*/
__pycache__/
.pytest_cache/
.env
.env.*
*.db
*.db-*
*.sqlite
*.sqlite-*
*.sqlite3
*.sqlite3-*
!/catalog.pokaz.sqlite3
```

### requirements.txt

<!-- plik: requirements.txt sha256=eefe5500e79599be19d74c1a284b664755af596a1213153a90319c121f963372 eol=lf eof=1 -->
```text
fastapi>=0.165,<1
SQLAlchemy>=2.0,<2.1
Jinja2>=3.1,<4
python-multipart>=0.0.27,<1
uvicorn>=0.34,<1
```

### requirements-dev.txt

<!-- plik: requirements-dev.txt sha256=7dfdd82ba51570f308a103b95e945ed93e3d733cf2fa283482885ad184e20783 eol=lf eof=1 -->
```text
-r requirements.txt
httpx2>=2.16,<3
pytest>=8,<10
```

### app/__init__.py

Utwórz pusty plik `app/__init__.py`, żeby Python traktował `app` jako pakiet.

<!-- plik: app/__init__.py sha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 eol=lf eof=0 -->
```python
```

### Instalacja tych samych wersji pakietów

Polecenie poniżej tworzy nowe `.venv` i instaluje wersje, na których sprawdzono tę kopię. Lista wersji jest używana jako tymczasowe ograniczenie dla `pip`.

<!-- polecenie: pakiety -->
```powershell
py -3.14 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Nie udało się utworzyć .venv.' }
$packages = @'
annotated-doc==0.0.7
annotated-types==0.8.0
anyio==4.16.0
click==8.5.1
colorama==0.4.6
fastapi==0.165.0
greenlet==3.5.6
h11==0.16.0
httpcore2==2.16.2
httpx2==2.16.2
idna==3.20
iniconfig==2.3.1
Jinja2==3.1.6
MarkupSafe==3.0.4
opentelemetry-api==1.45.2
packaging==26.3
pluggy==1.7.0
pydantic==2.14.4
pydantic_core==2.50.5
Pygments==2.21.0
pytest==9.2.0
python-multipart==0.0.34
SQLAlchemy==2.0.58
starlette==1.10.0
truststore==0.10.5
typing-inspection==0.4.5
typing_extensions==4.16.0
uvicorn==0.54.0
'@
$constraints = New-TemporaryFile
try {
    [System.IO.File]::WriteAllText(
        $constraints.FullName, $packages, [System.Text.UTF8Encoding]::new($false)
    )
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -c $constraints.FullName -r requirements-dev.txt
    if ($LASTEXITCODE -ne 0) { throw 'Instalacja pakietów przerwana.' }
} finally {
    Remove-Item -LiteralPath $constraints.FullName
}
```

## 3. SQLite, modele i przykładowe gry

1. W `database.py` utwórz silnik dla `catalog.sqlite3` i funkcję `get_session()`, która otwiera sesję na czas obsługi żądania. Na każdym połączeniu włącz klucze obce przez `PRAGMA foreign_keys=ON` i zarejestruj funkcję `casefold`. Dzięki niej wyszukiwanie pomija wielkość liter także dla polskich znaków.
2. W `models.py` odtwórz tabele katalogu. `games` ma ceny, kolejność i widoczność. `categories` i `languages` przechowują kategorie i języki. Nazwy i opisy są w `game_translations`, a nazwy kategorii w `category_translations`. `parent_id` wskazuje kategorię nadrzędną.
3. Tabela `game_categories` ma klucz złożony z `game_id` i `category_id`. Przypisanie dwóch kategorii to dwa wiersze z tym samym ID gry i różnymi ID kategorii. W Pythonie odpowiada temu lista `Game.categories`.
4. Dodaj modele `PageTemplate`, `Page`, `PageTranslation` i `Configuration`. Rekord podstrony ma adres `slug`, informacje o publikacji, menu i rodzicu. Tytuł i treść są w tabeli `page.translations`. Wspólne ustawienia są w `configurations`.
5. W `seed.py` zapisz przykładową stronę „O nas”, ustawienia witryny i trzy gry w PL i EN. Wiedźmin 3 ma listę `categories=[rpg, adventure]`. Przy istniejącym katalogu skrypt uzupełnia brakujące ustawienia i podstrony.

### app/database.py

<!-- plik: app/database.py sha256=265edc4f66d94f86d01fb2fe37f8ea2427caa559e05affb25c4755e8092595fc eol=lf eof=1 -->
```python
import os
from collections.abc import Iterator
from pathlib import Path

from fastapi import Request
from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.orm import Session

PROJECT_DIR = Path(__file__).resolve().parent.parent


def create_sqlite_engine(path: Path) -> Engine:
    database_engine = create_engine(URL.create("sqlite", database=str(path.resolve())))

    @event.listens_for(database_engine, "connect")
    def configure_connection(connection, _connection_record):
        connection.execute("PRAGMA foreign_keys=ON").close()
        connection.create_function("casefold", 1, str.casefold, deterministic=True)

    return database_engine


database_path = Path(os.environ.get("CMS_DB_PATH", PROJECT_DIR / "catalog.sqlite3"))
engine = create_sqlite_engine(database_path)


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.db_engine) as session:
        yield session
```

### app/models.py

<!-- plik: app/models.py sha256=9bbca27f91857ab1965dda2a9915fa2c5c7c104217cfad6d4bb950e77b3a303e eol=crlf eof=1 -->
```python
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

    parent: Mapped["Category | None"] = relationship(remote_side=[category_id], back_populates="children")

    children: Mapped[list["Category"]] = relationship(
        back_populates="parent",
        order_by="Category.display_order, Category.category_id",
    )

    translations: Mapped[list["CategoryTranslation"]] = relationship(cascade="all, delete-orphan")


class CategoryTranslation(Timestamps, Base):
    __tablename__ = "category_translations"

    category_id: Mapped[int] = mapped_column(ForeignKey("categories.category_id", ondelete="CASCADE"), primary_key=True)
    language_code: Mapped[str] = mapped_column(ForeignKey("languages.language_code"), primary_key=True)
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
    translations: Mapped[list["GameTranslation"]] = relationship(back_populates="game", cascade="all, delete-orphan")


class GameTranslation(Timestamps, Base):
    __tablename__ = "game_translations"

    game_id: Mapped[int] = mapped_column(ForeignKey("games.game_id", ondelete="CASCADE"), primary_key=True)
    language_code: Mapped[str] = mapped_column(ForeignKey("languages.language_code"), primary_key=True)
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
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("pages.page_id", ondelete="RESTRICT"))

    template: Mapped[PageTemplate] = relationship(back_populates="pages")
    parent: Mapped["Page | None"] = relationship(remote_side=[page_id], back_populates="children")
    children: Mapped[list["Page"]] = relationship(back_populates="parent", order_by="Page.menu_order, Page.page_id")
    translations: Mapped[list["PageTranslation"]] = relationship(back_populates="page", cascade="all, delete-orphan")


class PageTranslation(Timestamps, Base):
    __tablename__ = "page.translations"

    page_id: Mapped[int] = mapped_column(ForeignKey("pages.page_id", ondelete="CASCADE"), primary_key=True)
    language_code: Mapped[str] = mapped_column(ForeignKey("languages.language_code"), primary_key=True)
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

```

### app/seed.py

<!-- plik: app/seed.py sha256=59bae02c6af32a01def793b6186648792ab3fe91f360a151c29d95e5193e4783 eol=crlf eof=1 -->
```python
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
        existing_setting = session.scalar(select(Configuration).where(Configuration.config_key == key))
        if existing_setting is None:
            session.add(Configuration(config_key=key, config_value=value, description=description))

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

        role_playing = Category(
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
                    categories=[role_playing, adventure],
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
                    categories=[role_playing],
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
```

## 4. FastAPI i języki

W `main.py` utwórz aplikację, połącz routery, skonfiguruj Jinja2 i przypnij katalog `app/static/` do adresu `/static`. Przy uruchomieniu `Base.metadata.create_all()` tworzy brakujące tabele.

W `site.py` umieść wspólną obsługę języka, menu oraz konfiguracji. `layout_context()` zbiera dane, których potrzebują nagłówek i stopka. W `public.py` umieść funkcje obsługujące adresy publiczne. `home()` renderuje stronę główną, a `catalog()` pobiera widoczne gry w wybranym języku i przekazuje je do Jinja2 jako `game_translations`. Obie funkcje używają `visible_game_translations()`, podobnie jak sekcja powiązanych gier. Parametr `q` w adresie jest aliasem argumentu `search_query`.

Filtr `category` sprawdza relację gry z kategorią. Parametr `q` dopasowuje fragment nazwy w dowolnym zapisanym tłumaczeniu gry. Dopasowanie nie ogranicza się do języka widoku, ale wynik nadal korzysta z tłumaczenia dla wybranego języka. Gdy podasz oba parametry, gra musi spełniać oba warunki.

Stronicowanie liczy wyniki po zastosowaniu filtrów i pobiera do ośmiu gier na stronę. Trasy `/games/{game_id}`, `/contact` i `/pages/{slug}` odpowiadają za szczegóły, dane kontaktowe i opublikowane podstrony. Trasy panelu znajdziesz w rozdziale 6.

### app/main.py

<!-- plik: app/main.py sha256=b2cb92200e225bdd3c2dae1492d5086690d62d0dec91f8f160496421a91a24f0 eol=lf eof=1 -->
```python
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
from app.site import discount_percent, get_config, resolve_image_url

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
```

### app/public.py

<!-- plik: app/public.py sha256=da3adcd964d8e1e7340c9a80c0b910d2c8ef2878019f6255574271db7d36d7fa eol=lf eof=1 -->
```python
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

    categories = session.scalars(
        select(CategoryTranslation)
        .join(Category, CategoryTranslation.category_id == Category.category_id)
        .where(CategoryTranslation.language_code == language)
        .order_by(Category.display_order, Category.category_id)
    ).all()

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
```

### app/site.py

<!-- plik: app/site.py sha256=cfb062c1aba18e2756c898b595348c8ce101670808082e145316db1820f4951f eol=lf eof=1 -->
```python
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


def pick_translation(translations: list, language: str):
    for translation in translations:
        if translation.language_code == language:
            return translation
    return translations[0] if translations else None


def load_site_config(session: Session) -> dict[str, str]:
    settings = session.scalars(select(Configuration)).all()
    return {setting.config_key: setting.config_value for setting in settings}


def get_config(site_config: dict[str, str], key: str, language: str | None = None, default: str = "") -> str:
    """Pobiera parametr konfiguracyjny z bazy: najpierw `<key>.<lang>`, potem `<key>_<lang>`, potem `<key>`."""
    if language:
        for localized_key in (f"{key}.{language}", f"{key}_{language}"):
            if localized_key in site_config and site_config[localized_key] != "":
                return site_config[localized_key]
    if key in site_config and site_config[key] != "":
        return site_config[key]
    return default


def resolve_ui_text(site_config: dict[str, str], language: str) -> dict[str, str]:
    """Łączy domyślne etykiety z nadpisaniami `ui.<klucz>.<lang>` zapisanymi w bazie."""
    ui_text = dict(DEFAULT_UI_TEXT.get(language) or DEFAULT_UI_TEXT["en"])
    suffix = f".{language}"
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
```

## 5. HTML i wygląd krok po kroku

### 5.1 Wspólny pasek i układ strony

W `base.html` zbuduj nagłówek `.lugx-header` z logo, linkami do katalogu i kontaktu, pozycjami podstron z bazy oraz przełącznikiem języka. Lokalnie pokaż też **Panel CMS**. Na mniejszych ekranach przycisk **Menu** rozwija nawigację. Link językowy zmienia parametr `lang` w aktualnym adresie.

Pod nagłówkiem umieść blok `public_content` dla witryny oraz `section_nav` i `content` dla panelu. W stopce pobierz adres, telefon i e-mail przez `get_config()`. Przeglądarka ładuje kolejno Bootstrap 5.3.9, `site.css` i `lugx.css`. Selektory z prefiksem `.lugx-` tworzą wygląd publiczny.

### app/templates/base.html

<!-- plik: app/templates/base.html sha256=03d710c593bd0e9001259af0a05684e8450095897eeb02b8efa6f8d6c638e12f eol=crlf eof=1 -->
```html
<!doctype html>
<html lang="{{ lang }}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {% set is_admin_view = (page == 'admin_games') or (admin_section is defined) %}
    {% set nav = text %}
    {% set brand_name = get_config(site_config, 'site_name', lang, 'LUGX') %}
    <title>{% block title %}{{ nav[page] if page in nav else brand_name }} · {{ brand_name }}{% endblock %}</title>
    <link rel="stylesheet"
          href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/css/bootstrap.min.css"
          integrity="sha384-yEPZ7jP9S0QKiUQ0m3jjsO4ProIW7wvR9gXkI7JOGa2XVsw53Yke2bsdkBbjmmiX"
          crossorigin="anonymous">
    <link rel="stylesheet" href="{{ url_for('static', path='site.css') }}">
    <link rel="stylesheet" href="{{ url_for('static', path='lugx.css') }}">
</head>
<body class="lugx-body">
    <header class="lugx-header">
        <div class="container lugx-header-inner">
            <a class="lugx-brand" href="{{ url_for('home').include_query_params(lang=lang) }}">
                <span class="lugx-brand-icon" aria-hidden="true">
                    <svg viewBox="0 0 40 40" width="36" height="36" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <circle cx="20" cy="20" r="18" fill="#ffffff"/>
                        <path d="M12 12L28 28M28 12L12 28" stroke="#0071f8" stroke-width="4.5" stroke-linecap="round"/>
                    </svg>
                </span>
                <span>{{ brand_name }}</span>
            </a>

            <button class="lugx-nav-toggle" type="button" aria-expanded="false" aria-controls="primary-nav-group">
                Menu
            </button>

            <div class="lugx-nav-group" id="primary-nav-group">
                <nav aria-label="{{ nav.navigation }}">
                    <ul class="lugx-nav">
                        <li>
                            <a class="lugx-nav-link"
                               href="{{ url_for('home').include_query_params(lang=lang) }}"
                               {% if page == 'home' %}aria-current="page"{% endif %}>{{ nav.home }}</a>
                        </li>
                        <li>
                            <a class="lugx-nav-link"
                               href="{{ url_for('catalog').include_query_params(lang=lang) }}"
                               {% if page == 'catalog' %}aria-current="page"{% endif %}>{{ nav.catalog }}</a>
                        </li>
                        {% for item in nav_pages %}
                            <li class="{% if item.children %}lugx-nav-dropdown{% endif %}">
                                <a class="lugx-nav-link"
                                   href="{{ url_for('page_detail', slug=item.slug).include_query_params(lang=lang) }}"
                                   {% if page == 'page:' ~ item.slug %}aria-current="page"{% endif %}>
                                    {{ item.title }}
                                    {% if item.children %}<span aria-hidden="true">▾</span>{% endif %}
                                </a>
                                {% if item.children %}
                                    <div class="lugx-dropdown-menu">
                                        {% for child in item.children %}
                                            <a href="{{ url_for('page_detail', slug=child.slug).include_query_params(lang=lang) }}"
                                               {% if page == 'page:' ~ child.slug %}aria-current="page"{% endif %}>
                                                {{ child.title }}
                                            </a>
                                        {% endfor %}
                                    </div>
                                {% endif %}
                            </li>
                        {% endfor %}
                        <li>
                            <a class="lugx-nav-link"
                               href="{{ url_for('contact').include_query_params(lang=lang) }}"
                               {% if page == 'contact' %}aria-current="page"{% endif %}>{{ nav.contact }}</a>
                        </li>
                    </ul>
                </nav>

                <nav class="lugx-lang-switch" aria-label="{{ nav.language }}">
                    {% for code, label in available_languages %}
                        <a href="{{ request.url.include_query_params(lang=code) }}"
                           lang="{{ code }}" hreflang="{{ code }}" aria-label="{{ label }}"
                           {% if lang == code %}aria-current="true"{% endif %}>{{ code | upper }}</a>
                    {% endfor %}
                </nav>

                {% if is_local(request) %}
                    <a class="lugx-btn-accent ms-lg-2"
                       href="{{ url_for('admin_games').include_query_params(lang=lang) }}"
                       {% if is_admin_view %}aria-current="page"{% endif %}>
                        {{ nav.manage }}
                    </a>
                {% endif %}
            </div>
        </div>
    </header>

    <main class="lugx-main">
        {% if is_admin_view %}
            <div class="container">
                <div class="lugx-admin-surface">
                    {% block section_nav %}{% endblock %}
                    {% block content %}{% endblock %}
                </div>
            </div>
        {% else %}
            {% block public_content %}{% endblock %}
        {% endif %}
    </main>

    <footer class="lugx-footer">
        <div class="container">
            {% set contact_address = get_config(site_config, 'contact_address', lang) %}
            {% set contact_phone = get_config(site_config, 'contact_phone', lang) %}
            {% set contact_email = get_config(site_config, 'contact_email', lang) %}
            {% if contact_address or contact_phone or contact_email %}
                <div class="lugx-footer-contact">
                    {% if contact_address %}
                        <span>{{ contact_address }}</span>
                    {% endif %}
                    {% if contact_phone %}
                        <a href="tel:{{ contact_phone | replace(' ', '') }}">{{ contact_phone }}</a>
                    {% endif %}
                    {% if contact_email %}
                        <a href="mailto:{{ contact_email }}">{{ contact_email }}</a>
                    {% endif %}
                </div>
            {% endif %}
            <p class="lugx-footer-copy">
                {{ get_config(site_config, 'footer_copyright', lang, 'Copyright © 2026 ' ~ brand_name) }}
            </p>
        </div>
    </footer>

    <script>
        (function () {
            const toggle = document.querySelector(".lugx-nav-toggle");
            const group = document.getElementById("primary-nav-group");
            if (!toggle || !group) return;
            toggle.addEventListener("click", function () {
                const isOpen = group.classList.toggle("is-open");
                toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
            });
        })();
    </script>
</body>
</html>
```

### 5.2 Blok powitalny na stronie głównej

W `home.html` rozszerz `base.html` i użyj bloku `public_content`. W sekcji `.lugx-hero` pobierz tytuł, podtytuł i opcjonalną grafikę z `configurations`. Formularz wysyła `q` do katalogu. Po prawej umieść kartę wybranej gry z ceną. Niżej wyrenderuj wyróżnione gry i kategorie przekazane przez `home()`. Układ, kolory oraz karty dostarcza `lugx.css`.

### app/templates/home.html

<!-- plik: app/templates/home.html sha256=b561a27c573a862c1bdcc8718ec4c89cd26de3880dd97fb54194a8d694c48336 eol=crlf eof=0 -->
```html
{% extends "base.html" %}

{% block public_content %}
    {% set hero_kicker = get_config(site_config, 'hero_kicker', lang, get_config(site_config, 'site_name', lang, 'LUGX')) %}
    {% set hero_title = get_config(site_config, 'hero_title', lang, text.catalog) %}
    {% set hero_subtitle = get_config(site_config, 'hero_subtitle', lang, text.intro) %}
    {% set hero_image_url = resolve_image_url(request, get_config(site_config, 'hero_image', lang)) %}
    {% if not hero_image_url and hero_game %}
        {% set hero_image_url = resolve_image_url(request, hero_game.game.image_path) %}
    {% endif %}

    <section class="lugx-hero">
        <div class="container">
            <div class="row align-items-center g-4">
                <div class="col-lg-6">
                    <span class="lugx-hero-kicker">{{ hero_kicker }}</span>
                    <h1 class="lugx-hero-title">{{ hero_title }}</h1>
                    <p class="lugx-hero-subtitle">{{ hero_subtitle }}</p>
                    <form class="lugx-hero-search" action="{{ url_for('catalog') }}" method="get" role="search">
                        <input type="hidden" name="lang" value="{{ lang }}">
                        <label class="visually-hidden" for="hero-search-input">{{ text.search_games }}</label>
                        <input id="hero-search-input"
                               name="q"
                               type="search"
                               placeholder="{{ text.search_hint }}">
                        <button class="lugx-btn-accent" type="submit">{{ text.search }}</button>
                    </form>
                </div>

                <div class="col-lg-5 offset-lg-1">
                    <div class="lugx-hero-card-wrap">
                        {% if hero_game %}
                            <a class="lugx-hero-card"
                               href="{{ url_for('game_detail', game_id=hero_game.game_id).include_query_params(lang=lang) }}"
                               aria-label="{{ hero_game.name }}">
                                {% if hero_image_url %}
                                    <img src="{{ hero_image_url }}" alt="{{ hero_game.name }}">
                                {% else %}
                                    <div class="lugx-placeholder-art">
                                        <svg viewBox="0 0 24 24" width="54" height="54" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                                            <rect x="2" y="6" width="20" height="12" rx="4"/>
                                            <path d="M6 12h4M8 10v4M15 11h.01M18 13h.01"/>
                                        </svg>
                                        <span>{{ hero_game.name }}</span>
                                    </div>
                                {% endif %}
                                <span class="lugx-hero-price">
                                    {{ hero_game.game.promotional_price if hero_game.game.promotional_price is not none else hero_game.game.price }} PLN
                                </span>
                            </a>
                            {% set discount = discount_percent(hero_game.game) %}
                            {% if discount %}
                                <span class="lugx-hero-discount">-{{ discount }}%</span>
                            {% endif %}
                        {% else %}
                            <div class="lugx-hero-card">
                                {% if hero_image_url %}
                                    <img src="{{ hero_image_url }}" alt="{{ hero_title }}">
                                {% else %}
                                    <div class="lugx-placeholder-art">
                                        <span>{{ site_config.get('site_name', 'LUGX') }}</span>
                                    </div>
                                {% endif %}
                            </div>
                        {% endif %}
                    </div>
                </div>
            </div>
        </div>
    </section>

    <section class="lugx-features">
        <div class="container">
            <div class="row g-4">
                <div class="col-sm-6 col-lg-3">
                    <div class="lugx-feature-card">
                        <div class="lugx-feature-icon" aria-hidden="true">
                            <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="3" y="4" width="18" height="14" rx="3"/>
                                <path d="M8 20h8M12 18v2"/>
                            </svg>
                        </div>
                        <h2 class="lugx-feature-title">{{ text.feature_1 }}</h2>
                    </div>
                </div>
                <div class="col-sm-6 col-lg-3">
                    <div class="lugx-feature-card">
                        <div class="lugx-feature-icon" aria-hidden="true">
                            <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M20.59 13.41 13.42 20.58a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/>
                                <circle cx="7" cy="7" r="1.5"/>
                            </svg>
                        </div>
                        <h2 class="lugx-feature-title">{{ text.feature_2 }}</h2>
                    </div>
                </div>
                <div class="col-sm-6 col-lg-3">
                    <div class="lugx-feature-card">
                        <div class="lugx-feature-icon" aria-hidden="true">
                            <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2">
                                <circle cx="12" cy="12" r="9"/>
                                <path d="M3.6 9h16.8M3.6 15h16.8M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>
                            </svg>
                        </div>
                        <h2 class="lugx-feature-title">{{ text.feature_3 }}</h2>
                    </div>
                </div>
                <div class="col-sm-6 col-lg-3">
                    <div class="lugx-feature-card">
                        <div class="lugx-feature-icon" aria-hidden="true">
                            <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M4 6h16M7 12h10M10 18h4"/>
                            </svg>
                        </div>
                        <h2 class="lugx-feature-title">{{ text.feature_4 }}</h2>
                    </div>
                </div>
            </div>
        </div>
    </section>

    <section class="lugx-section">
        <div class="container">
            <div class="lugx-section-head">
                <div>
                    <div class="lugx-kicker">{{ text.trending_kicker }}</div>
                    <h2 class="lugx-section-title">{{ text.trending_title }}</h2>
                </div>
                <a class="lugx-btn-accent" href="{{ url_for('catalog').include_query_params(lang=lang) }}">
                    {{ text.view_all }}
                </a>
            </div>

            {% if featured_games %}
                <div class="row g-4">
                    {% for game_translation in featured_games %}
                        {% set cover_url = resolve_image_url(request, game_translation.game.image_path) %}
                        {% set detail_url = url_for('game_detail', game_id=game_translation.game_id).include_query_params(lang=lang) %}
                        <div class="col-sm-6 col-lg-3">
                            <article class="lugx-game-card">
                                <a class="lugx-game-thumb" href="{{ detail_url }}">
                                    {% if cover_url %}
                                        <img src="{{ cover_url }}" alt="{{ game_translation.name }}">
                                    {% else %}
                                        <div class="lugx-placeholder-art">
                                            <span>{{ game_translation.name }}</span>
                                        </div>
                                    {% endif %}
                                    <span class="lugx-price-badge">
                                        {% if game_translation.game.promotional_price is not none %}
                                            <del>{{ game_translation.game.price }} PLN</del>
                                            {{ game_translation.game.promotional_price }} PLN
                                        {% else %}
                                            {{ game_translation.game.price }} PLN
                                        {% endif %}
                                    </span>
                                </a>
                                <div class="lugx-game-body">
                                    <div class="lugx-game-meta">
                                        <div class="lugx-game-cat">
                                            {% if game_translation.game.categories and game_translation.game.categories[0].translations %}
                                                {{ game_translation.game.categories[0].translations[0].name }}
                                            {% else %}
                                                {{ text.uncategorized }}
                                            {% endif %}
                                        </div>
                                        <h3 class="lugx-game-title">
                                            <a href="{{ detail_url }}">{{ game_translation.name }}</a>
                                        </h3>
                                    </div>
                                    <a class="lugx-card-action" href="{{ detail_url }}" aria-label="{{ text.view_details }}: {{ game_translation.name }}">
                                        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
                                            <path d="M5 12h14M13 6l6 6-6 6"/>
                                        </svg>
                                    </a>
                                </div>
                            </article>
                        </div>
                    {% endfor %}
                </div>
            {% else %}
                <div class="lugx-empty-state">{{ text.empty }}</div>
            {% endif %}
        </div>
    </section>

    {% if featured_categories %}
        <section class="lugx-section pt-0">
            <div class="container">
                <div class="text-center mb-4">
                    <div class="lugx-kicker">{{ text.top_categories_kicker }}</div>
                    <h2 class="lugx-section-title">{{ text.top_categories_title }}</h2>
                </div>
                <div class="row g-4 justify-content-center">
                    {% for category, category_name in featured_categories %}
                        {% set category_image_url = resolve_image_url(request, category.image_path) %}
                        <div class="col-6 col-md-4 col-lg">
                            <a class="lugx-category-card"
                               href="{{ url_for('catalog').include_query_params(lang=lang, category=category.category_id) }}">
                                <div class="lugx-category-card-head">{{ category_name }}</div>
                                <div class="lugx-category-card-media">
                                    {% if category_image_url %}
                                        <img src="{{ category_image_url }}" alt="{{ category_name }}">
                                    {% else %}
                                        <div class="lugx-placeholder-art">
                                            <span>{{ category_name }}</span>
                                        </div>
                                    {% endif %}
                                </div>
                            </a>
                        </div>
                    {% endfor %}
                </div>
            </div>
        </section>
    {% endif %}

    <section class="lugx-section pt-2">
        <div class="container">
            <div class="lugx-cta-card">
                <div>
                    <div class="lugx-kicker">{{ text.cta_kicker }}</div>
                    <h2 class="lugx-cta-title">
                        {{ text.cta_title_before }}
                        <span>{{ text.cta_title_highlight }}</span>
                        {{ text.cta_title_after }}
                    </h2>
                    <p class="lugx-prose mb-4">{{ text.cta_body }}</p>
                    <a class="lugx-btn-accent" href="{{ url_for('catalog').include_query_params(lang=lang) }}">
                        {{ text.shop_now }}
                    </a>
                </div>
                <div class="lugx-cta-visual">
                    {% if hero_image_url %}
                        <img src="{{ hero_image_url }}" alt="{{ text.catalog }}">
                    {% else %}
                        <div class="lugx-placeholder-art">
                            <span>{{ site_config.get('site_name', 'LUGX') }} · {{ text.catalog }}</span>
                        </div>
                    {% endif %}
                </div>
            </div>
        </div>
    </section>
{% endblock %}
```

### 5.3 Wyszukiwarka i karty katalogu

1. W `catalog.html` dodaj nagłówek, formularz `GET` i pasek kategorii. Linki podmieniają `category` i zachowują `lang` oraz `q`. **Pokaż wszystkie** prowadzi do adresu z samym `lang`.
2. Dla każdego tłumaczenia z `game_translations` utwórz kartę `.lugx-game-card` w kolumnie Bootstrap `col-sm-6 col-lg-3`. Karta zawiera grafikę lub zastępnik, cenę, tytuł, opis i kategorie. Tytuł oraz strzałka prowadzą do szczegółów gry. Lokalnie karta ma też odnośnik **Edytuj**.
3. Gdy wyników jest więcej niż osiem, wyrenderuj `.lugx-pagination`. Linki podmieniają `page`, zachowując pozostałe parametry. Przy promocji `<del>` przekreśla cenę regularną.

### app/templates/catalog.html

<!-- plik: app/templates/catalog.html sha256=fdb70f4d295c57af201736e48fae2f9f5fd8bd56c1ae03f4534a2e9e77058ced eol=crlf eof=1 -->
```html
{% extends "base.html" %}

{% block public_content %}
    {% set catalog_url = url_for('catalog').include_query_params(lang=lang) %}
    {% set filter_url = catalog_url.include_query_params(q=search_query) if search_query else catalog_url %}

    <section class="lugx-page-heading">
        <div class="container">
            <h1>{{ text.catalog }}</h1>
            <div class="lugx-breadcrumb">
                <a href="{{ url_for('home').include_query_params(lang=lang) }}">{{ text.home }}</a>
                <span aria-hidden="true">&gt;</span>
                <span>{{ text.catalog }}</span>
            </div>
        </div>
    </section>

    <section class="lugx-section">
        <div class="container">
            <div class="lugx-shop-toolbar">
                <form class="lugx-shop-search" action="{{ url_for('catalog') }}" method="get" role="search">
                    <input type="hidden" name="lang" value="{{ lang }}">
                    {% if selected_category_id %}
                        <input type="hidden" name="category" value="{{ selected_category_id }}">
                    {% endif %}
                    <label class="visually-hidden" for="game-search">{{ text.search_games }}</label>
                    <input id="game-search"
                           name="q"
                           type="search"
                           value="{{ search_query }}"
                           placeholder="{{ text.search_hint }}">
                    <button class="lugx-btn-accent" type="submit">{{ text.search }}</button>
                </form>

                <nav class="lugx-filter-pills" aria-label="{{ text.categories }}">
                    <a class="lugx-filter-pill"
                       href="{{ catalog_url }}"
                       {% if not selected_category_id and not search_query %}aria-current="true"{% endif %}>
                        {{ text.all }}
                    </a>
                    {% for category in categories %}
                        <a class="lugx-filter-pill"
                           href="{{ filter_url.include_query_params(category=category.category_id) }}"
                           {% if selected_category_id == category.category_id %}aria-current="true"{% endif %}>
                            {{ category.name }}
                        </a>
                    {% endfor %}
                </nav>
            </div>

            {% if game_translations %}
                <div class="row g-4">
                    {% for game_translation in game_translations %}
                        {% set cover_url = resolve_image_url(request, game_translation.game.image_path) %}
                        {% set detail_url = url_for('game_detail', game_id=game_translation.game_id).include_query_params(lang=lang) %}
                        {% set category_labels = namespace(names=[]) %}
                        {% for category in game_translation.game.categories %}
                            {% for translation in category.translations %}
                                {% set category_labels.names = category_labels.names + [translation.name] %}
                            {% endfor %}
                        {% endfor %}
                        <div class="col-sm-6 col-lg-3">
                            <article class="lugx-game-card">
                                <a class="lugx-game-thumb" href="{{ detail_url }}">
                                    {% if cover_url %}
                                        <img src="{{ cover_url }}" alt="{{ game_translation.name }}">
                                    {% else %}
                                        <div class="lugx-placeholder-art">
                                            <span>{{ game_translation.name }}</span>
                                        </div>
                                    {% endif %}
                                    <span class="lugx-price-badge">
                                        {% if game_translation.game.promotional_price is not none %}
                                            <del>{{ game_translation.game.price }} PLN</del>
                                            {{ game_translation.game.promotional_price }} PLN
                                        {% else %}
                                            {{ game_translation.game.price }} PLN
                                        {% endif %}
                                    </span>
                                </a>
                                <div class="lugx-game-body">
                                    <div class="lugx-game-meta">
                                        <div class="lugx-game-cat">
                                            {{ category_labels.names | join(', ') if category_labels.names else text.uncategorized }}
                                        </div>
                                        <h2 class="lugx-game-title">
                                            <a href="{{ detail_url }}">{{ game_translation.name }}</a>
                                        </h2>
                                        {% if game_translation.description %}
                                            <p class="small text-secondary mt-1 mb-0 text-truncate">
                                                {{ game_translation.description }}
                                            </p>
                                        {% endif %}
                                        {% if is_local(request) %}
                                            <a class="lugx-card-edit-link"
                                               href="{{ url_for('admin_game_edit', game_id=game_translation.game_id).include_query_params(lang=lang) }}"
                                               aria-label="{{ text.edit_game }} {{ game_translation.name }}">
                                                {{ text.edit_game }}
                                            </a>
                                        {% endif %}
                                    </div>
                                    <a class="lugx-card-action" href="{{ detail_url }}" aria-label="{{ text.view_details }}: {{ game_translation.name }}">
                                        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true">
                                            <path d="M5 12h14M13 6l6 6-6 6"/>
                                        </svg>
                                    </a>
                                </div>
                            </article>
                        </div>
                    {% endfor %}
                </div>

                {% if total_pages > 1 %}
                    <nav aria-label="{{ text.pagination }}">
                        <ul class="lugx-pagination">
                            <li>
                                {% if current_page > 1 %}
                                    <a href="{{ request.url.include_query_params(page=current_page - 1) }}"
                                       aria-label="{{ text.previous_page }}">&lt;</a>
                                {% else %}
                                    <span class="is-disabled" aria-hidden="true">&lt;</span>
                                {% endif %}
                            </li>
                            {% for page_number in range(1, total_pages + 1) %}
                                <li>
                                    {% if page_number == current_page %}
                                        <span class="is-active" aria-current="page">{{ page_number }}</span>
                                    {% else %}
                                        <a href="{{ request.url.include_query_params(page=page_number) }}">{{ page_number }}</a>
                                    {% endif %}
                                </li>
                            {% endfor %}
                            <li>
                                {% if current_page < total_pages %}
                                    <a href="{{ request.url.include_query_params(page=current_page + 1) }}"
                                       aria-label="{{ text.next_page }}">&gt;</a>
                                {% else %}
                                    <span class="is-disabled" aria-hidden="true">&gt;</span>
                                {% endif %}
                            </li>
                        </ul>
                    </nav>
                {% endif %}
            {% else %}
                <div class="lugx-empty-state">
                    {{ text.no_results if search_query or selected_category_id else text.empty }}
                </div>
            {% endif %}
        </div>
    </section>
{% endblock %}
```

### 5.4 Szczegóły gry, Kontakt i podstrony

W `product_details.html` pokaż okładkę lub zastępnik, cenę, opis, kategorie oraz powiązane gry. W `contact.html` odczytaj adres, telefon i e-mail z tej samej konfiguracji co stopka. `page.html` renderuje opublikowaną podstronę, jej akapity i odnośniki do powiązanych podstron.

### app/templates/product_details.html

<!-- plik: app/templates/product_details.html sha256=0a82ea041aa1d488677350dd8e0939eb12ef7aa94784c2cbefcd59cee065b178 eol=crlf eof=0 -->
```html
{% extends "base.html" %}

{% block title %}{{ game_translation.name }} · {{ site_config.get('site_name', 'LUGX') }}{% endblock %}

{% block public_content %}
    {% set cover_url = resolve_image_url(request, game.image_path) %}

    <section class="lugx-page-heading">
        <div class="container">
            <h1>{{ game_translation.name }}</h1>
            <div class="lugx-breadcrumb">
                <a href="{{ url_for('home').include_query_params(lang=lang) }}">{{ text.home }}</a>
                <span aria-hidden="true">&gt;</span>
                <a href="{{ url_for('catalog').include_query_params(lang=lang) }}">{{ text.catalog }}</a>
                <span aria-hidden="true">&gt;</span>
                <span>{{ game_translation.name }}</span>
            </div>
        </div>
    </section>

    <section class="lugx-section">
        <div class="container">
            <div class="row g-5 align-items-center">
                <div class="col-lg-6">
                    <div class="lugx-detail-cover">
                        {% if cover_url %}
                            <img src="{{ cover_url }}" alt="{{ game_translation.name }}">
                        {% else %}
                            <div class="lugx-placeholder-art">
                                <svg viewBox="0 0 24 24" width="60" height="60" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
                                    <rect x="2" y="6" width="20" height="12" rx="4"/>
                                    <path d="M6 12h4M8 10v4M15 11h.01M18 13h.01"/>
                                </svg>
                                <span>{{ game_translation.name }}</span>
                            </div>
                        {% endif %}
                    </div>
                </div>

                <div class="col-lg-6">
                    <h2 class="lugx-section-title">{{ game_translation.name }}</h2>
                    <div class="lugx-detail-price">
                        {% if game.promotional_price is not none %}
                            <del>{{ game.price }} PLN</del>
                            <strong>{{ game.promotional_price }} PLN</strong>
                        {% else %}
                            <strong>{{ game.price }} PLN</strong>
                        {% endif %}
                    </div>

                    <div class="lugx-prose">
                        <p>{{ game_translation.description or text.no_description }}</p>
                    </div>

                    <div class="d-flex flex-wrap gap-2 mt-4">
                        <a class="lugx-btn-accent" href="{{ url_for('catalog').include_query_params(lang=lang) }}">
                            {{ text.back_to_shop }}
                        </a>
                        {% if is_local(request) %}
                            <a class="lugx-filter-pill"
                               href="{{ url_for('admin_game_edit', game_id=game.game_id).include_query_params(lang=lang) }}">
                                {{ text.edit_game }}
                            </a>
                        {% endif %}
                    </div>

                    <ul class="lugx-detail-meta">
                        <li>
                            <span class="meta-label">{{ text.game_id_label }}:</span>
                            <span>#{{ game.game_id }}</span>
                        </li>
                        <li>
                            <span class="meta-label">{{ text.genre_label }}:</span>
                            <span>
                                {% if category_labels %}
                                    {% for category_id, category_name in category_labels %}
                                        <a href="{{ url_for('catalog').include_query_params(lang=lang, category=category_id) }}">{{ category_name }}</a>{% if not loop.last %}, {% endif %}
                                    {% endfor %}
                                {% else %}
                                    {{ text.uncategorized }}
                                {% endif %}
                            </span>
                        </li>
                    </ul>
                </div>
            </div>

            <div class="lugx-panel-card mt-5">
                <span class="lugx-panel-tab">{{ text.description_tab }}</span>
                <div class="lugx-prose">
                    <p>{{ game_translation.description or text.no_description }}</p>
                </div>
            </div>
        </div>
    </section>

    {% if related_games %}
        <section class="lugx-section pt-0">
            <div class="container">
                <div class="lugx-section-head">
                    <div>
                        <div class="lugx-kicker">{{ text.related_kicker }}</div>
                        <h2 class="lugx-section-title">{{ text.related_title }}</h2>
                    </div>
                    <a class="lugx-btn-accent" href="{{ url_for('catalog').include_query_params(lang=lang) }}">
                        {{ text.view_all }}
                    </a>
                </div>
                <div class="row g-4">
                    {% for related_translation in related_games %}
                        {% set related_cover_url = resolve_image_url(request, related_translation.game.image_path) %}
                        <div class="col-6 col-md-4 col-lg">
                            <a class="lugx-category-card"
                               href="{{ url_for('game_detail', game_id=related_translation.game_id).include_query_params(lang=lang) }}">
                                <div class="lugx-category-card-head">
                                    {% if related_translation.game.categories and related_translation.game.categories[0].translations %}
                                        {{ related_translation.game.categories[0].translations[0].name }}
                                    {% else %}
                                        {{ text.uncategorized }}
                                    {% endif %}
                                </div>
                                <div class="lugx-category-card-media">
                                    {% if related_cover_url %}
                                        <img src="{{ related_cover_url }}" alt="{{ related_translation.name }}">
                                    {% else %}
                                        <div class="lugx-placeholder-art">
                                            <span>{{ related_translation.name }}</span>
                                        </div>
                                    {% endif %}
                                </div>
                            </a>
                        </div>
                    {% endfor %}
                </div>
            </div>
        </section>
    {% endif %}
{% endblock %}
```

### app/templates/contact.html

<!-- plik: app/templates/contact.html sha256=de9b06d4bc7739050fef09ea3ad5418f296704189f469df85eab687e0355044a eol=crlf eof=0 -->
```html
{% extends "base.html" %}

{% block public_content %}
    {% set contact_intro = get_config(site_config, 'contact_intro', lang) %}
    {% set contact_address = get_config(site_config, 'contact_address', lang) %}
    {% set contact_phone = get_config(site_config, 'contact_phone', lang) %}
    {% set contact_email = get_config(site_config, 'contact_email', lang) %}

    <section class="lugx-page-heading">
        <div class="container">
            <h1>{{ text.contact }}</h1>
            <div class="lugx-breadcrumb">
                <a href="{{ url_for('home').include_query_params(lang=lang) }}">{{ text.home }}</a>
                <span aria-hidden="true">&gt;</span>
                <span>{{ text.contact }}</span>
            </div>
        </div>
    </section>

    <section class="lugx-section">
        <div class="container">
            <div class="row justify-content-center">
                <div class="col-lg-8">
                    <div class="lugx-panel-card">
                        <div class="lugx-kicker">{{ text.contact_kicker }}</div>
                        <h2 class="lugx-section-title mb-3">{{ text.contact_heading }}</h2>
                        {% if contact_intro %}
                            <div class="lugx-prose">
                                <p>{{ contact_intro }}</p>
                            </div>
                        {% endif %}

                        <ul class="lugx-contact-list">
                            {% if contact_address %}
                                <li>
                                    <strong>{{ text.address_label }}</strong>
                                    <span>{{ contact_address }}</span>
                                </li>
                            {% endif %}
                            {% if contact_phone %}
                                <li>
                                    <strong>{{ text.phone_label }}</strong>
                                    <a href="tel:{{ contact_phone | replace(' ', '') }}">
                                        {{ contact_phone }}
                                    </a>
                                </li>
                            {% endif %}
                            {% if contact_email %}
                                <li>
                                    <strong>{{ text.email_label }}</strong>
                                    <a href="mailto:{{ contact_email }}">
                                        {{ contact_email }}
                                    </a>
                                </li>
                            {% endif %}
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    </section>
{% endblock %}
```

### app/templates/page.html

<!-- plik: app/templates/page.html sha256=867c91cb0532812a937e8c03fc6428f48ed5b82bda67b83d1b3bf04f276627b0 eol=crlf eof=0 -->
```html
{% extends "base.html" %}

{% block title %}{{ page_translation.title }} · {{ site_config.get('site_name', 'LUGX') }}{% endblock %}

{% block public_content %}
    {% set page_image_url = resolve_image_url(request, cms_page.image_path) %}

    <section class="lugx-page-heading">
        <div class="container">
            <h1>{{ page_translation.title }}</h1>
            <div class="lugx-breadcrumb">
                <a href="{{ url_for('home').include_query_params(lang=lang) }}">{{ text.home }}</a>
                {% if parent_page %}
                    <span aria-hidden="true">&gt;</span>
                    <a href="{{ url_for('page_detail', slug=parent_page.slug).include_query_params(lang=lang) }}">
                        {{ parent_page.title }}
                    </a>
                {% endif %}
                <span aria-hidden="true">&gt;</span>
                <span>{{ page_translation.title }}</span>
            </div>
        </div>
    </section>

    <section class="lugx-section">
        <div class="container">
            <div class="row justify-content-center">
                <div class="col-lg-9">
                    <article class="lugx-panel-card">
                        {% if page_translation.subtitle %}
                            <div class="lugx-kicker">{{ page_translation.subtitle }}</div>
                        {% endif %}
                        <h2 class="lugx-section-title mb-4">{{ page_translation.title }}</h2>

                        {% if page_image_url %}
                            <div class="lugx-detail-cover mb-4">
                                <img src="{{ page_image_url }}" alt="{{ page_translation.title }}">
                            </div>
                        {% endif %}

                        <div class="lugx-prose">
                            {% for paragraph in paragraphs %}
                                <p>{{ paragraph }}</p>
                            {% endfor %}
                        </div>
                    </article>

                    {% if child_pages %}
                        <div class="mt-5">
                            <h3 class="lugx-section-title fs-4 mb-3">{{ text.subpages_heading }}</h3>
                            <div class="row g-3">
                                {% for child in child_pages %}
                                    <div class="col-md-6">
                                        <a class="lugx-feature-card d-block text-start"
                                           href="{{ url_for('page_detail', slug=child.slug).include_query_params(lang=lang) }}">
                                            <div class="lugx-game-title">{{ child.title }}</div>
                                            {% if child.subtitle %}
                                                <p class="small text-secondary mb-0 mt-1">{{ child.subtitle }}</p>
                                            {% endif %}
                                        </a>
                                    </div>
                                {% endfor %}
                            </div>
                        </div>
                    {% endif %}
                </div>
            </div>
        </div>
    </section>
{% endblock %}
```

### 5.5 Lista zarządzania i bloki formularza

1. W `admin/base.html` rozszerz wspólny szablon i ustaw tytuł widoku. Menu i przełącznik PL/EN pochodzą z tego samego `base.html` co publiczny katalog. Pod nagłówkiem blok `section_nav` pokazuje zakładki **Gry** i **Kategorie**. Przekaż do szablonów słownik `admin_text` wybrany według `lang`, żeby przetłumaczyć także nagłówki, przyciski i pola formularza.
2. W `admin/games.html` zbuduj wiersz nagłówka z przyciskiem **Dodaj grę** oraz tabelę z kolumnami **Gra**, **Cena**, **Widoczność** i **Akcje**. Kontener `.manage-table` pozwala przewijać tabelę w poziomie na małej szerokości.
3. W `admin/editor.html` dodaj jeden formularz `POST` używany zarówno do dodawania, jak i edycji. Każda grupa pól jest osobnym `<fieldset>`. Bloki w kolejności źródłowej to **Wersja polska**, **Wersja angielska**, **Ceny**, **Kategorie** i **Widoczność w katalogu**. Poniżej siatki jest wiersz z przyciskami **Zapisz grę** i **Anuluj**.
4. W CSS ustaw `.form-grid` jako grid z `repeat(auto-fit, minmax(min(100%, 21rem), 1fr))`. Na typowym ekranie desktopowym mieszczą się dwa bloki obok siebie, a na wąskim ekranie bloki układają się jeden pod drugim. `.manage-form fieldset` nadaje białe tło, obramowanie, odstęp i zaokrąglenie. `.check-field` układa kratkę i etykietę kategorii w jednej linii.
5. W `admin/delete.html` dodaj nazwę gry, przycisk **Usuń grę** i odnośnik **Anuluj**. `.manage-danger` koloruje przycisk potwierdzenia na czerwono.

### app/templates/admin/base.html

<!-- plik: app/templates/admin/base.html sha256=55c5be88471c76b29a5c66c0238da2e396da0cf411db7b587e05eaaf8ae9e7d3 eol=lf eof=1 -->
```html
{% extends "base.html" %}

{% block title %}{{ title }} · Gaming CMS{% endblock %}

{% block section_nav %}
    <nav class="admin-nav" aria-label="{{ admin_text.sections }}">
        {% for section in ('games', 'categories') %}
            <a href="{{ url_for('admin_' ~ section).include_query_params(lang=lang) }}"
               {% if admin_section == section %}aria-current="page"{% endif %}>{{ admin_text[section] }}</a>
        {% endfor %}
    </nav>
{% endblock %}
```

### app/templates/admin/games.html

<!-- plik: app/templates/admin/games.html sha256=d3a88608aa63930cd2391da26096c936923be1724e8823001342e13aa6be5dc5 eol=lf eof=1 -->
```html
{% extends "admin/base.html" %}

{% block content %}
    <div class="manage-heading">
        <h1>{{ title }}</h1>
        <a class="manage-button" href="{{ url_for('admin_game_new').include_query_params(lang=lang) }}">{{ admin_text.add_game }}</a>
    </div>
    {% if message %}
        <p class="manage-status" role="status">{{ message }}</p>
    {% endif %}
    {% if games %}
        <div class="manage-table">
            <table>
                <thead>
                    <tr>
                        <th scope="col">{{ admin_text.game }}</th>
                        <th scope="col">{{ admin_text.price }}</th>
                        <th scope="col">{{ admin_text.visibility }}</th>
                        <th scope="col">{{ admin_text.actions }}</th>
                    </tr>
                </thead>
                <tbody>
                    {% for game, name in games %}
                        <tr>
                            <th scope="row">{{ name }}</th>
                            <td>
                                {% if game.promotional_price is not none %}
                                    <del>{{ game.price }} PLN</del>
                                    <strong>{{ game.promotional_price }} PLN</strong>
                                {% else %}
                                    {{ game.price }} PLN
                                {% endif %}
                            </td>
                            <td>{{ admin_text.visible if game.is_visible else admin_text.hidden }}</td>
                            <td class="manage-row-actions">
                                <a href="{{ url_for('admin_game_edit', game_id=game.game_id).include_query_params(lang=lang) }}"
                                   aria-label="{{ admin_text.edit }} {{ name }}">{{ admin_text.edit }}</a>
                                <a href="{{ url_for('admin_game_confirm_delete', game_id=game.game_id).include_query_params(lang=lang) }}"
                                   aria-label="{{ admin_text.delete }} {{ name }}">{{ admin_text.delete }}</a>
                            </td>
                        </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    {% else %}
        <p>{{ admin_text.empty }}</p>
    {% endif %}
{% endblock %}
```

### app/templates/admin/editor.html

<!-- plik: app/templates/admin/editor.html sha256=8f8b084671d711a675f20f82d384597f144b58f2ce6a1ed24186453eac0315c1 eol=lf eof=1 -->
```html
{% extends "admin/base.html" %}

{% block content %}
    <h1>{{ title }}</h1>
    {% if error %}
        <p class="manage-error" role="alert">{{ error }}</p>
    {% endif %}
    <form class="manage-form" method="post" action="{{ action }}">
        <p class="form-hint">{{ admin_text.name_required }}</p>
        <div class="form-grid">
            {% for code in ('pl', 'en') %}
                <fieldset>
                    <legend>{{ admin_text['version_' ~ code] }}</legend>
                    <label for="name_{{ code }}">{{ admin_text.name }} ({{ code | upper }})</label>
                    <input id="name_{{ code }}" name="name_{{ code }}" type="text"
                           maxlength="50" value="{{ form_values['name_' ~ code] }}">
                    <label for="description_{{ code }}">{{ admin_text.description }} ({{ code | upper }})</label>
                    <textarea id="description_{{ code }}" name="description_{{ code }}"
                              rows="3">{{ form_values['description_' ~ code] }}</textarea>
                </fieldset>
            {% endfor %}
            <fieldset>
                <legend>{{ admin_text.prices }}</legend>
                <label for="price">{{ admin_text.regular_price }} (PLN)</label>
                <input id="price" name="price" type="text" inputmode="decimal"
                       required value="{{ form_values.price }}">
                <label for="promotional_price">{{ admin_text.promotional_price }} (PLN)</label>
                <input id="promotional_price" name="promotional_price" type="text"
                       inputmode="decimal" value="{{ form_values.promotional_price }}"
                       aria-describedby="promotion-hint">
                <p class="form-hint" id="promotion-hint">
                    {{ admin_text.promotion_hint }}
                </p>
            </fieldset>
            <fieldset>
                <legend>{{ admin_text.categories }}</legend>
                {% for category_id, category_name in categories %}
                    <label class="check-field">
                        <input type="checkbox" name="category_ids" value="{{ category_id }}"
                               {% if category_id in form_values.category_ids %}checked{% endif %}>
                        {{ category_name }}
                    </label>
                {% else %}
                    <p class="form-hint">{{ admin_text.no_categories }}</p>
                {% endfor %}
            </fieldset>
            <fieldset>
                <legend>{{ admin_text.catalog_visibility }}</legend>
                <label class="check-field">
                    <input type="checkbox" name="is_visible" value="true"
                           {% if form_values.is_visible %}checked{% endif %}>
                    {{ admin_text.show_in_catalog }}
                </label>
                <label for="display_order">{{ admin_text.display_order }}</label>
                <input id="display_order" name="display_order" type="number" step="1"
                       value="{{ form_values.display_order }}">
                <p class="form-hint">{{ admin_text.order_hint }}</p>
            </fieldset>
        </div>
        <div class="manage-actions">
            <button class="manage-button" type="submit">{{ admin_text.save }}</button>
            <a href="{{ url_for('admin_games').include_query_params(lang=lang) }}">{{ admin_text.cancel }}</a>
        </div>
    </form>
{% endblock %}
```

### app/templates/admin/delete.html

<!-- plik: app/templates/admin/delete.html sha256=43498f31a6914ce3261f0d847b45bd989c8668d073d8fc39c8f129bff0f2fa7f eol=lf eof=1 -->
```html
{% extends "admin/base.html" %}

{% block content %}
    <h1>{{ title }}</h1>
    <p>{{ admin_text.confirm_delete.format(name=game_name) }}</p>
    <form class="manage-actions" method="post"
          action="{{ url_for('admin_game_delete', game_id=game.game_id).include_query_params(lang=lang) }}">
        <button class="manage-button manage-danger" type="submit">{{ admin_text.delete_game }}</button>
        <a href="{{ url_for('admin_games').include_query_params(lang=lang) }}">{{ admin_text.cancel }}</a>
    </form>
{% endblock %}
```

### 5.6 Lista i formularz kategorii

1. W `admin/categories.html` użyj stylu tabeli `.manage-table`. Pokaż nazwę wyłącznie w bieżącym języku, liczbę przypisanych gier oraz odnośniki do edycji i usunięcia.
2. W `admin/category_editor.html` umieść dwa bloki `fieldset` w kontenerze `.form-grid`. Każdy zawiera jedno pole nazwy dla własnego języka. Przyciski zapisu i anulowania używają tych samych stylów co formularz gry.
3. W `admin/category_delete.html` pokaż potwierdzenie z nazwą kategorii. Jeśli kategoria ma gry lub podkategorie, pokaż komunikat zamiast przycisku usuwania.

### app/templates/admin/categories.html

<!-- plik: app/templates/admin/categories.html sha256=b0294a26be2318020edcf023c234650761001823ed090307371e8753635b15d4 eol=lf eof=1 -->
```html
{% extends "admin/base.html" %}

{% block content %}
    <div class="manage-heading">
        <h1>{{ title }}</h1>
        <a class="manage-button" href="{{ url_for('admin_category_new').include_query_params(lang=lang) }}">{{ admin_text.add_category }}</a>
    </div>
    {% if message %}
        <p class="manage-status" role="status">{{ message }}</p>
    {% endif %}
    {% if categories %}
        <div class="manage-table">
            <table>
                <thead>
                    <tr>
                        <th scope="col">{{ admin_text.name }}</th>
                        <th scope="col">{{ admin_text.games }}</th>
                        <th scope="col">{{ admin_text.actions }}</th>
                    </tr>
                </thead>
                <tbody>
                    {% for category_id, name, game_count in categories %}
                        {% set category_name = name or (admin_text.category ~ ' #' ~ category_id) %}
                        <tr>
                            <th scope="row">{{ category_name }}</th>
                            <td>{{ game_count }}</td>
                            <td class="manage-row-actions">
                                <a href="{{ url_for('admin_category_edit', category_id=category_id).include_query_params(lang=lang) }}"
                                   aria-label="{{ admin_text.edit }} {{ category_name }}">{{ admin_text.edit }}</a>
                                <a href="{{ url_for('admin_category_confirm_delete', category_id=category_id).include_query_params(lang=lang) }}"
                                   aria-label="{{ admin_text.delete }} {{ category_name }}">{{ admin_text.delete }}</a>
                            </td>
                        </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    {% else %}
        <p>{{ admin_text.empty_categories }}</p>
    {% endif %}
{% endblock %}
```

### app/templates/admin/category_editor.html

<!-- plik: app/templates/admin/category_editor.html sha256=89cf35a274487b15b3c006ae1a90f8d85c20a63ab61e50b2949e6688562077a9 eol=lf eof=1 -->
```html
{% extends "admin/base.html" %}

{% block content %}
    <h1>{{ title }}</h1>
    {% if error %}
        <p class="manage-error" role="alert">{{ error }}</p>
    {% endif %}
    <form class="manage-form" method="post" action="{{ action }}">
        <div class="form-grid">
            {% for code in ('pl', 'en') %}
                <fieldset>
                    <legend>{{ admin_text['version_' ~ code] }}</legend>
                    <label for="name_{{ code }}">{{ admin_text.name }} ({{ code | upper }})</label>
                    <input id="name_{{ code }}" name="name_{{ code }}" type="text"
                           required maxlength="255" lang="{{ code }}" value="{{ names.get(code, '') }}">
                </fieldset>
            {% endfor %}
        </div>
        <div class="manage-actions">
            <button class="manage-button" type="submit">{{ admin_text.save_category }}</button>
            <a href="{{ url_for('admin_categories').include_query_params(lang=lang) }}">{{ admin_text.cancel }}</a>
        </div>
    </form>
{% endblock %}
```

### app/templates/admin/category_delete.html

<!-- plik: app/templates/admin/category_delete.html sha256=d20d850c85458af28e9e4f1746dfe60c7124c15680b818c0d47126bef63cd217 eol=lf eof=1 -->
```html
{% extends "admin/base.html" %}

{% block content %}
    <h1>{{ title }}</h1>
    {% if error %}
        <p><strong>{{ category_name }}</strong></p>
        <p class="manage-error" role="alert">{{ error }}</p>
        <a href="{{ url_for('admin_categories').include_query_params(lang=lang) }}">{{ admin_text.cancel }}</a>
    {% else %}
        <p>{{ admin_text.confirm_delete_category.format(name=category_name) }}</p>
        <form class="manage-actions" method="post"
              action="{{ url_for('admin_category_delete', category_id=category_id).include_query_params(lang=lang) }}">
            <button class="manage-button manage-danger" type="submit">{{ admin_text.delete_category }}</button>
            <a href="{{ url_for('admin_categories').include_query_params(lang=lang) }}">{{ admin_text.cancel }}</a>
        </form>
    {% endif %}
{% endblock %}
```

### 5.7 Arkusze wyglądu

W `lugx.css` znajdziesz style sekcji powitalnej `.lugx-hero`, kart `.lugx-game-card`, nawigacji, stopki i widoków szczegółowych. `site.css` zawiera style bazowe i reguły dla panelu, np. `.form-grid`, tabele i przyciski.

### app/static/lugx.css

<!-- plik: app/static/lugx.css sha256=38bb406e1545b88e3ccf236bdb1ced8e9408216b114fd867fdc18403074c9354 eol=crlf eof=0 -->
```css
:root {
    --lugx-bg: #141417;
    --lugx-surface: #1f1f24;
    --lugx-surface-elevated: #27272e;
    --lugx-border: rgba(255, 255, 255, 0.08);
    --lugx-blue: #0071f8;
    --lugx-blue-light: #008af8;
    --lugx-red: #ee626b;
    --lugx-red-hover: #d94c56;
    --lugx-text: #f3f4f6;
    --lugx-muted: #a1a1aa;
}

* {
    box-sizing: border-box;
}

body.lugx-body {
    background-color: var(--lugx-bg);
    color: var(--lugx-text);
    font-family: "Poppins", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    margin: 0;
}

a {
    color: inherit;
    text-decoration: none;
}

.lugx-main {
    flex: 1 0 auto;
}

/* Header & Navigation */
.lugx-header {
    background: linear-gradient(135deg, var(--lugx-blue) 0%, var(--lugx-blue-light) 100%);
    position: sticky;
    top: 0;
    z-index: 1000;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
}

.lugx-header-inner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    min-height: 76px;
    padding: 0.75rem 0;
}

.lugx-brand {
    display: inline-flex;
    align-items: center;
    gap: 0.65rem;
    font-size: 1.5rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: #ffffff;
}

.lugx-brand:hover {
    color: #ffffff;
}

.lugx-brand-icon {
    width: 38px;
    height: 38px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.lugx-nav-toggle {
    display: none;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.25);
    color: #ffffff;
    border-radius: 12px;
    padding: 0.45rem 0.75rem;
    font-weight: 600;
    cursor: pointer;
}

.lugx-nav-group {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}

.lugx-nav {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    list-style: none;
    margin: 0;
    padding: 0;
}

.lugx-nav-link {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.55rem 1.05rem;
    border-radius: 999px;
    font-size: 0.94rem;
    font-weight: 500;
    color: rgba(255, 255, 255, 0.92);
    transition: background-color 0.2s ease, color 0.2s ease;
}

.lugx-nav-link:hover,
.lugx-nav-link[aria-current="page"] {
    background-color: rgba(255, 255, 255, 0.16);
    color: #ffffff;
}

.lugx-nav-dropdown {
    position: relative;
}

.lugx-dropdown-menu {
    display: none;
    position: absolute;
    top: calc(100% + 0.35rem);
    left: 0;
    min-width: 190px;
    background-color: var(--lugx-surface-elevated);
    border: 1px solid var(--lugx-border);
    border-radius: 16px;
    padding: 0.4rem;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.4);
    z-index: 1020;
}

.lugx-nav-dropdown:hover .lugx-dropdown-menu,
.lugx-nav-dropdown:focus-within .lugx-dropdown-menu {
    display: block;
}

.lugx-dropdown-menu a {
    display: block;
    padding: 0.5rem 0.85rem;
    border-radius: 10px;
    font-size: 0.9rem;
    color: var(--lugx-text);
}

.lugx-dropdown-menu a:hover {
    background-color: rgba(0, 113, 248, 0.22);
    color: #ffffff;
}

.lugx-lang-switch {
    display: inline-flex;
    align-items: center;
    background-color: rgba(0, 0, 0, 0.18);
    border-radius: 999px;
    padding: 0.2rem;
    margin-left: 0.35rem;
}

.lugx-lang-switch a {
    padding: 0.3rem 0.7rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 700;
    color: rgba(255, 255, 255, 0.85);
}

.lugx-lang-switch a[aria-current="true"] {
    background-color: #ffffff;
    color: var(--lugx-blue);
}

.lugx-btn-accent {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.45rem;
    background-color: var(--lugx-red);
    color: #ffffff;
    border: none;
    border-radius: 999px;
    padding: 0.6rem 1.35rem;
    font-size: 0.86rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    cursor: pointer;
    transition: background-color 0.2s ease, transform 0.15s ease;
}

.lugx-btn-accent:hover {
    background-color: var(--lugx-red-hover);
    color: #ffffff;
    transform: translateY(-1px);
}

/* Hero Banner (Home) */
.lugx-hero {
    background: radial-gradient(circle at 80% 25%, #1d9bf0 0%, var(--lugx-blue) 55%, #005ed1 100%);
    border-radius: 0 0 120px 120px;
    padding: 4.5rem 0 8.5rem;
    position: relative;
    overflow: hidden;
}

.lugx-hero-kicker {
    display: inline-block;
    font-size: 0.95rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: rgba(255, 255, 255, 0.92);
    margin-bottom: 1rem;
}

.lugx-hero-title {
    font-size: clamp(2.15rem, 4vw, 3.25rem);
    font-weight: 800;
    line-height: 1.15;
    color: #ffffff;
    text-transform: uppercase;
    margin-bottom: 1.4rem;
    position: relative;
}

.lugx-hero-title::after {
    content: "";
    display: block;
    width: 145px;
    height: 5px;
    background-color: var(--lugx-red);
    border-radius: 999px;
    margin-top: 0.85rem;
}

.lugx-hero-subtitle {
    color: rgba(255, 255, 255, 0.9);
    font-size: 0.98rem;
    line-height: 1.75;
    max-width: 540px;
    margin-bottom: 2.25rem;
}

.lugx-hero-search {
    display: flex;
    align-items: center;
    max-width: 470px;
    background-color: #17171b;
    border-radius: 999px;
    padding: 0.3rem;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.28);
}

.lugx-hero-search input {
    flex: 1;
    background: transparent;
    border: none;
    color: #ffffff;
    padding: 0.7rem 1.25rem;
    font-size: 0.95rem;
    outline: none;
}

.lugx-hero-search input::placeholder {
    color: var(--lugx-muted);
}

.lugx-hero-card-wrap {
    position: relative;
    max-width: 390px;
    margin-left: auto;
}

.lugx-hero-card {
    display: block;
    border-radius: 28px;
    overflow: hidden;
    background: linear-gradient(155deg, #272731 0%, #15151a 100%);
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 24px 50px rgba(0, 0, 0, 0.35);
    aspect-ratio: 4 / 4.7;
    position: relative;
}

.lugx-hero-card img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

.lugx-hero-price {
    position: absolute;
    top: 18px;
    right: 18px;
    background-color: var(--lugx-blue-light);
    color: #ffffff;
    border-radius: 999px;
    padding: 0.4rem 1rem;
    font-size: 1.15rem;
    font-weight: 800;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
}

.lugx-hero-discount {
    position: absolute;
    left: -18px;
    bottom: -18px;
    width: 86px;
    height: 86px;
    border-radius: 50%;
    background-color: var(--lugx-red);
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.4rem;
    font-weight: 800;
    box-shadow: 0 12px 26px rgba(0, 0, 0, 0.35);
}

/* Feature Cards Row */
.lugx-features {
    margin-top: -4.25rem;
    position: relative;
    z-index: 10;
}

.lugx-feature-card {
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    border-radius: 24px;
    padding: 1.85rem 1.25rem;
    text-align: center;
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.28);
    height: 100%;
    transition: transform 0.2s ease, border-color 0.2s ease;
}

.lugx-feature-card:hover {
    transform: translateY(-4px);
    border-color: rgba(0, 138, 248, 0.45);
}

.lugx-feature-icon {
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background-color: var(--lugx-blue);
    color: #ffffff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 1rem;
    transition: background-color 0.2s ease;
}

.lugx-feature-card:hover .lugx-feature-icon {
    background-color: var(--lugx-red);
}

.lugx-feature-title {
    font-size: 0.92rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #ffffff;
    margin: 0;
}

/* Subpage Header Banner */
.lugx-page-heading {
    background: radial-gradient(circle at 80% 25%, #1d9bf0 0%, var(--lugx-blue) 55%, #005ed1 100%);
    border-radius: 0 0 110px 110px;
    padding: 4.5rem 0 4.25rem;
    text-align: center;
}

.lugx-page-heading h1 {
    font-size: clamp(2rem, 4vw, 3rem);
    font-weight: 800;
    text-transform: uppercase;
    color: #ffffff;
    margin-bottom: 0.75rem;
}

.lugx-breadcrumb {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background-color: rgba(0, 0, 0, 0.22);
    padding: 0.35rem 1rem;
    border-radius: 999px;
    font-size: 0.9rem;
    color: rgba(255, 255, 255, 0.92);
}

.lugx-breadcrumb a:hover {
    text-decoration: underline;
    color: #ffffff;
}

/* Sections */
.lugx-section {
    padding: 4.5rem 0;
}

.lugx-section-head {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 2.5rem;
    flex-wrap: wrap;
}

.lugx-kicker {
    color: var(--lugx-red);
    font-size: 0.85rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 0.45rem;
}

.lugx-section-title {
    font-size: clamp(1.65rem, 3vw, 2.25rem);
    font-weight: 800;
    color: #ffffff;
    margin: 0;
}

/* Game Cards */
.lugx-game-card {
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    border-radius: 24px;
    overflow: hidden;
    height: 100%;
    display: flex;
    flex-direction: column;
    transition: transform 0.2s ease, border-color 0.2s ease;
}

.lugx-game-card:hover {
    transform: translateY(-4px);
    border-color: rgba(0, 138, 248, 0.45);
}

.lugx-game-thumb {
    position: relative;
    display: block;
    aspect-ratio: 16 / 10;
    overflow: hidden;
    background: linear-gradient(135deg, #252b3b 0%, #1b1d24 100%);
}

.lugx-game-thumb img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.3s ease;
}

.lugx-game-card:hover .lugx-game-thumb img {
    transform: scale(1.04);
}

.lugx-placeholder-art {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.6rem;
    padding: 1.25rem;
    text-align: center;
    background: linear-gradient(135deg, rgba(0, 113, 248, 0.32) 0%, rgba(238, 98, 107, 0.22) 100%);
    color: #ffffff;
}

.lugx-placeholder-art span {
    font-weight: 700;
    font-size: 1.05rem;
    line-height: 1.3;
    opacity: 0.92;
}

.lugx-price-badge {
    position: absolute;
    top: 14px;
    right: 14px;
    background-color: var(--lugx-blue-light);
    color: #ffffff;
    border-radius: 14px;
    padding: 0.35rem 0.75rem;
    text-align: right;
    line-height: 1.2;
    font-weight: 800;
    font-size: 0.95rem;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.28);
}

.lugx-price-badge del {
    display: block;
    font-size: 0.75rem;
    font-weight: 500;
    opacity: 0.82;
}

.lugx-game-body {
    padding: 1.15rem 1.25rem 1.25rem;
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 0.75rem;
    flex: 1;
}

.lugx-game-meta {
    min-width: 0;
}

.lugx-game-cat {
    font-size: 0.8rem;
    color: var(--lugx-muted);
    margin-bottom: 0.25rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.lugx-game-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0;
}

.lugx-game-title a:hover {
    color: var(--lugx-blue-light);
}

.lugx-card-action {
    flex: 0 0 auto;
    width: 40px;
    height: 40px;
    border-radius: 50%;
    background-color: var(--lugx-red);
    color: #ffffff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: background-color 0.2s ease;
}

.lugx-card-action:hover {
    background-color: var(--lugx-blue);
    color: #ffffff;
}

.lugx-card-edit-link {
    display: inline-block;
    margin-top: 0.5rem;
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--lugx-blue-light);
}

.lugx-card-edit-link:hover {
    text-decoration: underline;
    color: #ffffff;
}

/* Category & Related Cards (Lugx blue header style) */
.lugx-category-card {
    display: flex;
    flex-direction: column;
    background-color: var(--lugx-blue);
    border-radius: 24px;
    overflow: hidden;
    height: 100%;
    transition: transform 0.2s ease;
}

.lugx-category-card:hover {
    transform: translateY(-4px);
}

.lugx-category-card-head {
    padding: 1rem 1rem 0.9rem;
    text-align: center;
    font-size: 1rem;
    font-weight: 700;
    color: #ffffff;
}

.lugx-category-card-media {
    aspect-ratio: 4 / 3;
    border-radius: 22px 22px 0 0;
    overflow: hidden;
    background-color: var(--lugx-surface-elevated);
}

.lugx-category-card-media img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

/* CTA Banner (Home - without Newsletter) */
.lugx-cta-card {
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    border-radius: 28px;
    padding: 3rem;
    display: grid;
    grid-template-columns: 1.25fr 0.75fr;
    gap: 2rem;
    align-items: center;
}

.lugx-cta-title {
    font-size: clamp(1.65rem, 3vw, 2.35rem);
    font-weight: 800;
    line-height: 1.25;
    margin-bottom: 1rem;
}

.lugx-cta-title span {
    color: var(--lugx-blue-light);
}

.lugx-cta-visual {
    border-radius: 22px;
    overflow: hidden;
    aspect-ratio: 16 / 11;
    background: linear-gradient(135deg, rgba(0, 113, 248, 0.25), rgba(238, 98, 107, 0.25));
}

.lugx-cta-visual img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

/* Shop Filters & Pagination */
.lugx-shop-toolbar {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 1.5rem;
    margin-bottom: 2.75rem;
}

.lugx-shop-search {
    display: flex;
    align-items: center;
    width: 100%;
    max-width: 520px;
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    border-radius: 999px;
    padding: 0.3rem;
}

.lugx-shop-search input {
    flex: 1;
    background: transparent;
    border: none;
    color: #ffffff;
    padding: 0.65rem 1.2rem;
    outline: none;
}

.lugx-shop-search input::placeholder {
    color: var(--lugx-muted);
}

.lugx-filter-pills {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.65rem;
}

.lugx-filter-pill {
    padding: 0.55rem 1.25rem;
    border-radius: 999px;
    background-color: var(--lugx-surface-elevated);
    color: var(--lugx-text);
    font-size: 0.84rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    border: 1px solid var(--lugx-border);
    transition: background-color 0.2s ease, color 0.2s ease;
}

.lugx-filter-pill:hover {
    color: var(--lugx-red);
}

.lugx-filter-pill[aria-current="true"] {
    background-color: var(--lugx-red);
    border-color: var(--lugx-red);
    color: #ffffff;
}

.lugx-pagination {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 0.55rem;
    list-style: none;
    padding: 0;
    margin: 3rem 0 0;
}

.lugx-pagination a,
.lugx-pagination span {
    width: 42px;
    height: 42px;
    border-radius: 50%;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background-color: var(--lugx-surface-elevated);
    color: var(--lugx-text);
    font-weight: 700;
    font-size: 0.92rem;
    transition: background-color 0.2s ease;
}

.lugx-pagination a:hover {
    background-color: var(--lugx-blue);
    color: #ffffff;
}

.lugx-pagination .is-active {
    background-color: var(--lugx-blue);
    color: #ffffff;
}

.lugx-pagination .is-disabled {
    opacity: 0.4;
    pointer-events: none;
}

/* Product Details */
.lugx-detail-cover {
    border-radius: 26px;
    overflow: hidden;
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    aspect-ratio: 4 / 3;
}

.lugx-detail-cover img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

.lugx-detail-price {
    display: flex;
    align-items: baseline;
    gap: 0.75rem;
    margin: 1rem 0 1.5rem;
}

.lugx-detail-price del {
    color: var(--lugx-muted);
    font-size: 1.1rem;
    font-weight: 600;
}

.lugx-detail-price strong {
    color: var(--lugx-blue-light);
    font-size: 1.75rem;
    font-weight: 800;
}

.lugx-detail-meta {
    list-style: none;
    padding: 1.25rem 0 0;
    margin: 1.5rem 0 0;
    border-top: 1px solid var(--lugx-border);
    display: grid;
    gap: 0.65rem;
}

.lugx-detail-meta li {
    display: flex;
    gap: 1rem;
    font-size: 0.95rem;
}

.lugx-detail-meta .meta-label {
    color: var(--lugx-muted);
    min-width: 110px;
}

.lugx-detail-meta a {
    color: var(--lugx-blue-light);
    font-weight: 600;
}

.lugx-detail-meta a:hover {
    text-decoration: underline;
}

.lugx-panel-card {
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    border-radius: 26px;
    padding: 2.25rem;
}

.lugx-panel-tab {
    display: inline-block;
    color: var(--lugx-blue-light);
    font-size: 1.15rem;
    font-weight: 700;
    margin-bottom: 1rem;
}

.lugx-prose {
    color: #d4d4d8;
    line-height: 1.8;
    font-size: 0.98rem;
}

.lugx-prose p:last-child {
    margin-bottom: 0;
}

/* Contact Info List */
.lugx-contact-list {
    list-style: none;
    padding: 0;
    margin: 2rem 0 0;
    display: grid;
    gap: 1.25rem;
}

.lugx-contact-list strong {
    display: block;
    font-size: 0.86rem;
    color: var(--lugx-muted);
    margin-bottom: 0.2rem;
}

.lugx-contact-list span,
.lugx-contact-list a {
    font-size: 1.05rem;
    font-weight: 600;
    color: #ffffff;
}

.lugx-contact-list a:hover {
    color: var(--lugx-blue-light);
}

/* Empty State */
.lugx-empty-state {
    background-color: var(--lugx-surface);
    border: 1px solid var(--lugx-border);
    border-radius: 22px;
    padding: 2.5rem;
    text-align: center;
    color: var(--lugx-muted);
}

/* Footer */
.lugx-footer {
    margin-top: 4rem;
    background: linear-gradient(135deg, var(--lugx-blue) 0%, var(--lugx-blue-light) 100%);
    border-radius: 120px 120px 0 0;
    padding: 2.75rem 0 2.25rem;
    color: #ffffff;
    text-align: center;
}

.lugx-footer-contact {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.75rem 1.75rem;
    font-size: 0.92rem;
    margin-bottom: 0.85rem;
    color: rgba(255, 255, 255, 0.94);
}

.lugx-footer-contact a:hover {
    text-decoration: underline;
    color: #ffffff;
}

.lugx-footer-copy {
    margin: 0;
    font-size: 0.88rem;
    color: rgba(255, 255, 255, 0.85);
}

/* Compatibility surface for existing /admin/* templates using site.css */
.lugx-admin-surface {
    background-color: #ffffff;
    color: #111827;
    border-radius: 20px;
    padding: 2rem;
    margin: 2.5rem auto;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.3);
}

.lugx-admin-surface a {
    color: #0b5ed7;
}

@media (max-width: 991.98px) {
    .lugx-nav-toggle {
        display: inline-flex;
        align-items: center;
    }

    .lugx-nav-group {
        display: none;
        width: 100%;
        flex-direction: column;
        align-items: stretch;
        padding: 0.75rem 0 0.5rem;
        border-top: 1px solid rgba(255, 255, 255, 0.18);
    }

    .lugx-nav-group.is-open {
        display: flex;
    }

    .lugx-header-inner {
        flex-wrap: wrap;
    }

    .lugx-nav {
        flex-direction: column;
        align-items: stretch;
    }

    .lugx-dropdown-menu {
        position: static;
        box-shadow: none;
        margin-top: 0.25rem;
    }

    .lugx-hero {
        border-radius: 0 0 60px 60px;
        padding: 3rem 0 6.5rem;
    }

    .lugx-hero-card-wrap {
        margin: 2.5rem auto 0;
    }

    .lugx-page-heading {
        border-radius: 0 0 60px 60px;
        padding: 3rem 0;
    }

    .lugx-cta-card {
        grid-template-columns: 1fr;
        padding: 2rem;
    }

    .lugx-footer {
        border-radius: 60px 60px 0 0;
    }
}
```

### app/static/site.css

<!-- plik: app/static/site.css sha256=af6823444ef6db2e9206a550102118b3af66727fd4a2465802fe786e5f021f4a eol=lf eof=1 -->
```css
body {
    margin: 0;
    background: #f5f6fb;
    color: #202137;
    font: 1rem/1.6 system-ui, sans-serif;
}

* {
    box-sizing: border-box;
}

.page-width {
    width: min(100% - 2rem, 68rem);
    margin-inline: auto;
    padding-inline: 0;
}

.site-header {
    background: #fff;
    border-bottom: 1px solid #dfe0eb;
}

.header-content, .site-nav {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: .5rem 1rem;
}

.header-content {
    justify-content: space-between;
    padding-block: .8rem;
}

.site-header a {
    color: #35365b;
    text-decoration-thickness: .12em;
    text-underline-offset: .2em;
}

.site-header a:not([aria-current]):not(:hover) {
    text-decoration: none;
}

.site-brand, .site-header a[aria-current] {
    font-weight: 700;
}

main {
    padding-block: clamp(2rem, 6vw, 4.5rem);
}

h1 {
    margin: 0 0 1.25rem;
    font-size: clamp(2rem, 6vw, 3rem);
    font-weight: 700;
}

.welcome {
    padding: clamp(1.25rem, 6vw, 4rem);
    border-radius: .9rem;
    background: #242447;
    color: #fff;
}

.welcome p {
    margin: 0 0 1.5rem;
}

.browse-link {
    display: inline-block;
    padding: .65rem 1rem;
    border-radius: .4rem;
    background: #fff;
    color: #242447;
    text-decoration: none;
    font-weight: 600;
}

.browse-link:hover, .browse-link:focus-visible {
    background: #e5e3ff;
    color: #242447;
}

.catalog-list, .catalog-filters {
    max-width: 58rem;
}

.catalog-search {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: .6rem;
    margin-bottom: 1rem;
}

.catalog-search-field {
    flex: 1 1 16rem;
    max-width: 23rem;
}

.catalog-search label {
    display: block;
    margin-bottom: .25rem;
    font-weight: 600;
}

.catalog-search input {
    display: block;
    width: 100%;
    padding: .5rem .65rem;
    border: 1px solid #afb1c5;
    border-radius: .4rem;
    background: #fff;
    color: inherit;
    font: inherit;
}

.catalog-list {
    display: flex;
    flex-direction: column;
    gap: .85rem;
}

.game-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: .75rem 1.5rem;
    padding: 1rem 1.2rem;
    border: 1px solid #dfe0eb;
    border-radius: .65rem;
    background: #fff;
}

.game-details {
    flex: 1 1 23rem;
    min-width: 0;
    overflow-wrap: anywhere;
}

.game-details h2 {
    margin: 0;
    font-size: 1.25rem;
    font-weight: 700;
}

.game-details p {
    margin: .35rem 0 0;
}

.categories {
    display: flex;
    flex-wrap: wrap;
    gap: .35rem;
}

.categories a {
    margin-top: .55rem;
    padding: .15rem .55rem;
    border-radius: .35rem;
    background: #efeff8;
    color: #35365b;
    font-size: .875rem;
    text-decoration: none;
}

.categories a:hover, .categories a:focus-visible {
    text-decoration: underline;
}

.game-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: .5rem 1rem;
}

.game-price {
    margin: 0;
}

.game-price del {
    margin-right: .3rem;
    color: #55566e;
}

.admin-nav, .category-filters {
    display: flex;
    flex-wrap: wrap;
    gap: .5rem;
    margin-bottom: 1.25rem;
}

.admin-nav a, .category-filters a {
    padding: .35rem .75rem;
    border: 1px solid #dfe0eb;
    border-radius: .4rem;
    color: #35365b;
    background: #fff;
    text-decoration: none;
}

.admin-nav a:hover, .admin-nav a:focus-visible,
.category-filters a:hover, .category-filters a:focus-visible {
    border-color: #35365b;
}

.admin-nav a[aria-current], .category-filters a[aria-current] {
    border-color: #35365b;
    color: #fff;
    background: #35365b;
    font-weight: 600;
}

.manage-heading, .manage-actions {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
}

.manage-heading {
    justify-content: space-between;
    margin-bottom: 1rem;
}

.manage-heading h1 {
    margin: 0;
}

.manage-actions {
    margin-top: 1.25rem;
}

.manage-button {
    display: inline-block;
    border: 0;
    border-radius: .4rem;
    padding: .55rem .9rem;
    background: #35365b;
    color: #fff;
    font: inherit;
    font-weight: 600;
    text-decoration: none;
}

.manage-button:hover, .manage-button:focus-visible {
    background: #242447;
    color: #fff;
}

.manage-danger {
    background: #a12836;
}

.manage-danger:hover, .manage-danger:focus-visible {
    background: #841b28;
}

.manage-table {
    overflow-x: auto;
    background: #fff;
    border: 1px solid #dfe0eb;
    border-radius: .65rem;
}

.manage-table table {
    width: 100%;
    border-collapse: collapse;
    text-align: left;
}

.manage-table th, .manage-table td {
    padding: .75rem 1rem;
    border-bottom: 1px solid #dfe0eb;
}

.manage-table tr:last-child > * {
    border-bottom: 0;
}

.manage-table thead th {
    background: #efeff8;
}

.manage-row-actions {
    white-space: nowrap;
}

.manage-row-actions a + a {
    margin-left: .75rem;
}

.manage-status, .manage-error {
    padding: .75rem 1rem;
    border-radius: .4rem;
}

.manage-status {
    background: #eaf5ec;
    color: #235238;
}

.manage-error {
    background: #fbeaec;
    color: #841b28;
}

.form-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 21rem), 1fr));
    gap: 1rem;
}

.manage-form fieldset {
    min-width: 0;
    margin: 0;
    padding: 1rem;
    border: 1px solid #dfe0eb;
    border-radius: .65rem;
    background: #fff;
}

.manage-form legend {
    float: none;
    width: auto;
    margin: 0;
    padding-inline: .3rem;
    font-size: 1.125rem;
    font-weight: 700;
}

.manage-form label {
    display: block;
    margin-bottom: .25rem;
}

.manage-form input:not([type="checkbox"]), .manage-form textarea {
    display: block;
    width: 100%;
    margin-bottom: .75rem;
    border: 1px solid #afb1c5;
    border-radius: .35rem;
    padding: .45rem .65rem;
    color: inherit;
    font: inherit;
}

.manage-form .check-field {
    display: flex;
    align-items: baseline;
    gap: .55rem;
    margin-bottom: .5rem;
}

.form-hint {
    margin: 0 0 .75rem;
    color: #55566e;
}
```

## 6. Zapis gier, promocji i kategorii

1. W `admin.py` skonfiguruj router pod `/admin/games` dostępny z adresu lokalnego. `GET /admin/games` wyświetla tabelę. `GET /admin/games/new` i `GET /admin/games/{game_id}/edit` wyświetlają ten sam formularz z różnymi wartościami początkowymi.
2. Użyj tras `POST`, żeby odebrać pola z formularza. `save_game()` sprawdza cenę, promocję, kolejność i zaznaczone kategorie. Kropka i przecinek są akceptowane jako separator dziesiętny. Pole promocji może być puste. Podana kwota musi być niższa od regularnej.
3. Przypisz obiekty kategorii do `game.categories` i zapisz tłumaczenia PL/EN. `session.commit()` zapisuje zmiany w pliku SQLite, więc gra i jej edycje są widoczne także po ponownym starcie z tą samą bazą. Po udanym zapisie przekieruj na listę. Przy błędzie ponownie wyświetl formularz wraz z komunikatem i danymi do poprawienia.
4. Dla `/admin/games/{game_id}/delete` obsłuż `GET` pokazujący potwierdzenie i `POST` zapisujący usunięcie. Relacje bazy usuwają razem z grą jej tłumaczenia i przypisania do kategorii.
5. W `admin_text.py` umieść polskie i angielskie etykiety, potwierdzenia oraz błędy walidacji. Wybieraj nazwy gier i kategorii z bazy dla bieżącego języka. Jeśli dostępna jest tylko druga wersja językowa, użyj jej w tabeli i formularzu.

### app/admin_text.py

<!-- plik: app/admin_text.py sha256=7d18a0dab2f405a5b52163a4a1af5e35275b2756b94aaf8f48a2ba287fcc74e4 eol=lf eof=1 -->
```python
ADMIN_TEXT = {
    "pl": {
        "manage_games": "Zarządzanie grami",
        "add_game": "Dodaj grę",
        "edit_game": "Edytuj grę",
        "delete_game": "Usuń grę",
        "created": "Dodano grę.",
        "updated": "Zapisano zmiany.",
        "deleted": "Usunięto grę.",
        "game": "Gra",
        "price": "Cena",
        "visibility": "Widoczność",
        "actions": "Akcje",
        "visible": "Widoczna",
        "hidden": "Ukryta",
        "edit": "Edytuj",
        "delete": "Usuń",
        "empty": "Nie ma jeszcze gier w katalogu.",
        "version_pl": "Wersja polska",
        "version_en": "Wersja angielska",
        "name": "Nazwa",
        "description": "Opis",
        "prices": "Ceny",
        "regular_price": "Cena regularna",
        "promotional_price": "Cena promocyjna",
        "promotion_hint": "Podaj kwotę niższą od ceny regularnej. Puste pole usuwa promocję.",
        "categories": "Kategorie",
        "no_categories": "Brak kategorii do przypisania.",
        "category": "Kategoria",
        "games": "Gry",
        "sections": "Sekcje zarządzania",
        "add_category": "Dodaj kategorię",
        "edit_category": "Edytuj kategorię",
        "delete_category": "Usuń kategorię",
        "save_category": "Zapisz kategorię",
        "empty_categories": "Nie ma jeszcze kategorii.",
        "category_created": "Dodano kategorię.",
        "category_updated": "Zapisano zmiany kategorii.",
        "category_deleted": "Usunięto kategorię.",
        "category_not_found": "Nie znaleziono kategorii.",
        "category_names_required": "Podaj nazwy kategorii po polsku i po angielsku.",
        "category_name_length": "Nazwa kategorii może mieć maksymalnie 255 znaków.",
        "confirm_delete_category": "Czy chcesz trwale usunąć kategorię „{name}”?",
        "category_has_games": "Odłącz tę kategorię od wszystkich gier przed usunięciem.",
        "category_has_children": "Ta kategoria ma podkategorie. Najpierw usuń podkategorie.",
        "category_delete_conflict": "Nie można usunąć tej kategorii, ponieważ jest używana.",
        "catalog_visibility": "Widoczność w katalogu",
        "show_in_catalog": "Pokaż grę w katalogu",
        "display_order": "Kolejność",
        "order_hint": "Mniejsze liczby wyświetlają się wcześniej.",
        "save": "Zapisz grę",
        "cancel": "Anuluj",
        "confirm_delete": "Czy chcesz trwale usunąć grę „{name}”?",
        "name_required": "Podaj nazwę gry w co najmniej jednym języku.",
        "name_length": "Nazwa gry ({code}) może mieć maksymalnie 50 znaków.",
        "description_needs_name": "Podaj nazwę gry ({code}) do wpisanego opisu.",
        "invalid_price": "{label} musi być nieujemną kwotą z maksymalnie dwiema cyframi po przecinku.",
        "invalid_order": "Podaj liczbę całkowitą w polu Kolejność.",
        "order_out_of_range": "Wartość w polu Kolejność jest poza zakresem.",
        "promotion_lower": "Cena promocyjna musi być niższa od ceny regularnej.",
        "invalid_categories": "Wybierz kategorie dostępne w formularzu.",
        "not_found": "Nie znaleziono gry.",
        "local_only": "Panel zarządzania jest dostępny lokalnie.",
        "wrong_origin": "Formularz musi pochodzić z tej witryny.",
    },
    "en": {
        "manage_games": "Manage games",
        "add_game": "Add game",
        "edit_game": "Edit game",
        "delete_game": "Delete game",
        "created": "Game added.",
        "updated": "Changes saved.",
        "deleted": "Game deleted.",
        "game": "Game",
        "price": "Price",
        "visibility": "Visibility",
        "actions": "Actions",
        "visible": "Visible",
        "hidden": "Hidden",
        "edit": "Edit",
        "delete": "Delete",
        "empty": "There are no games in the catalog yet.",
        "version_pl": "Polish version",
        "version_en": "English version",
        "name": "Name",
        "description": "Description",
        "prices": "Prices",
        "regular_price": "Regular price",
        "promotional_price": "Promotional price",
        "promotion_hint": "Enter an amount below the regular price. Clear the field to remove the promotion.",
        "categories": "Categories",
        "no_categories": "There are no categories to assign.",
        "category": "Category",
        "games": "Games",
        "sections": "Management sections",
        "add_category": "Add category",
        "edit_category": "Edit category",
        "delete_category": "Delete category",
        "save_category": "Save category",
        "empty_categories": "There are no categories yet.",
        "category_created": "Category added.",
        "category_updated": "Category changes saved.",
        "category_deleted": "Category deleted.",
        "category_not_found": "Category not found.",
        "category_names_required": "Enter the category name in Polish and English.",
        "category_name_length": "The category name can be at most 255 characters long.",
        "confirm_delete_category": "Permanently delete the category “{name}”?",
        "category_has_games": "Remove this category from all games before deleting it.",
        "category_has_children": "This category has subcategories. Delete them before deleting this category.",
        "category_delete_conflict": "This category is in use and cannot be deleted.",
        "catalog_visibility": "Catalog visibility",
        "show_in_catalog": "Show the game in the catalog",
        "display_order": "Display order",
        "order_hint": "Lower numbers appear first.",
        "save": "Save game",
        "cancel": "Cancel",
        "confirm_delete": "Permanently delete “{name}”?",
        "name_required": "Enter a game name in at least one language.",
        "name_length": "The game name ({code}) can be at most 50 characters long.",
        "description_needs_name": "Enter a game name ({code}) for this description.",
        "invalid_price": "{label} must be a non-negative amount with up to two decimal places.",
        "invalid_order": "Enter a whole number for the display order.",
        "order_out_of_range": "The display order is out of range.",
        "promotion_lower": "The promotional price must be lower than the regular price.",
        "invalid_categories": "Choose categories available in the form.",
        "not_found": "Game not found.",
        "local_only": "The management panel is available locally.",
        "wrong_origin": "The form must come from this site.",
    },
}
```

### app/admin.py

<!-- plik: app/admin.py sha256=7bf04ea802d49b34f8f2b68c6e165d3483c156ecd0c784bbbb5172564a938fc0 eol=lf eof=1 -->
```python
import re
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session, selectinload
from starlette.datastructures import FormData

from app.admin_text import ADMIN_TEXT
from app.database import get_session
from app.models import Category, Game, GameTranslation, Language
from app.site import admin_layout_context

LANGUAGES = {"pl": "Polski", "en": "English"}
GAME_TEXT_FIELDS = (
    "name_pl",
    "description_pl",
    "name_en",
    "description_en",
    "price",
    "promotional_price",
    "display_order",
)
SAVED_STATUSES = {"created", "updated", "deleted"}
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def selected_language(request: Request) -> str:
    return "en" if request.query_params.get("lang") == "en" else "pl"


def is_local(request: Request) -> bool:
    return (
        request.client is not None
        and request.client.host in LOCAL_HOSTS
        and request.url.hostname in LOCAL_HOSTS
    )


def require_local(request: Request):
    if not is_local(request):
        raise HTTPException(403, ADMIN_TEXT[selected_language(request)]["local_only"])
    form_origin = request.headers.get("origin")
    site_origin = f"{request.url.scheme}://{request.url.netloc}"
    if request.method == "POST" and form_origin is not None and form_origin != site_origin:
        raise HTTPException(403, ADMIN_TEXT[selected_language(request)]["wrong_origin"])


async def read_form(request: Request) -> FormData:
    async with request.form(max_files=0) as form:
        return form


router = APIRouter(
    prefix="/admin/games",
    dependencies=[Depends(require_local)],
    default_response_class=HTMLResponse,
)
DatabaseSession = Annotated[Session, Depends(get_session)]
AdminForm = Annotated[FormData, Depends(read_form)]


def display_name(game_or_category: Game | Category, language: str, fallback: str) -> str:
    names = {translation.language_code: translation.name for translation in game_or_category.translations}
    other_language = "pl" if language == "en" else "en"
    return names.get(language) or names.get(other_language) or fallback


def find_game(request: Request, session: Session, game_id: int) -> Game:
    game = session.get(Game, game_id)
    if game is None:
        raise HTTPException(404, ADMIN_TEXT[selected_language(request)]["not_found"])
    return game


def render_admin_page(
    request: Request,
    template: str,
    title: str,
    *,
    status_code: int = 200,
    section: str = "games",
    **view_data,
):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    return request.app.state.templates.TemplateResponse(
        request=request,
        name=f"admin/{template}.html",
        context={
            **admin_layout_context(request, lang),
            "admin_section": section,
            "admin_text": text,
            "title": text[title],
            **view_data,
        },
        status_code=status_code,
    )


def back_to_list(request: Request, status: str, route: str = "admin_games") -> RedirectResponse:
    url = request.url_for(route).include_query_params(lang=selected_language(request), status=status)
    return RedirectResponse(url, status_code=303)


def ensure_languages(session: Session) -> None:
    session.execute(
        insert(Language)
        .values([{"language_code": code, "name": name} for code, name in LANGUAGES.items()])
        .on_conflict_do_nothing(index_elements=[Language.language_code])
    )


def render_game_editor(
    request: Request,
    session: Session,
    game: Game | None = None,
    form: FormData | None = None,
    error: str | None = None,
):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    categories = session.scalars(
        select(Category)
        .order_by(Category.display_order, Category.category_id)
        .options(selectinload(Category.translations))
    ).all()
    if form is None:
        form_values = dict.fromkeys(GAME_TEXT_FIELDS, "")
        form_values.update(display_order=0, is_visible=True, category_ids=set())
        if game is not None:
            form_values.update(
                price=game.price,
                promotional_price=game.promotional_price if game.promotional_price is not None else "",
                display_order=game.display_order,
                is_visible=game.is_visible,
                category_ids={str(category.category_id) for category in game.categories},
            )
            for translation in game.translations:
                language_code = translation.language_code
                form_values[f"name_{language_code}"] = translation.name
                form_values[f"description_{language_code}"] = translation.description
    else:
        form_values = {key: form.get(key, "") for key in GAME_TEXT_FIELDS}
        form_values.update(is_visible="is_visible" in form, category_ids=set(form.getlist("category_ids")))

    action = (
        request.url_for("admin_game_create")
        if game is None
        else request.url_for("admin_game_update", game_id=game.game_id)
    )
    return render_admin_page(
        request,
        "editor",
        status_code=422 if error else 200,
        title="add_game" if game is None else "edit_game",
        action=action.include_query_params(lang=lang),
        form_values=form_values,
        error=error,
        categories=[
            (
                str(category.category_id),
                display_name(category, lang, f"{text['category']} #{category.category_id}"),
            )
            for category in categories
        ],
    )


def parse_price(value: str, error_message: str) -> Decimal:
    if not re.fullmatch(r"[0-9]{1,8}(?:[.,][0-9]{1,2})?", value):
        raise ValueError(error_message)
    return Decimal(value.replace(",", "."))


def parse_display_order(value: str, text: dict[str, str]) -> int:
    try:
        display_order = int(value)
    except ValueError:
        raise ValueError(text["invalid_order"]) from None
    if not -(2**63) <= display_order < 2**63:
        raise ValueError(text["order_out_of_range"])
    return display_order


def save_game(request: Request, session: Session, form: FormData, game: Game | None = None):
    text = ADMIN_TEXT[selected_language(request)]
    submitted_values = {key: str(form.get(key, "")).strip() for key in GAME_TEXT_FIELDS}
    category_ids = set(form.getlist("category_ids"))
    categories = session.scalars(select(Category).where(Category.category_id.in_(category_ids))).all()
    try:
        price = parse_price(submitted_values["price"], text["invalid_price"].format(label=text["regular_price"]))
        promotion_input = submitted_values["promotional_price"]
        promotional_price = None
        if promotion_input:
            promotion_error = text["invalid_price"].format(label=text["promotional_price"])
            promotional_price = parse_price(promotion_input, promotion_error)
        if promotional_price is not None and promotional_price >= price:
            raise ValueError(text["promotion_lower"])
        display_order = parse_display_order(submitted_values["display_order"] or "0", text)
        if category_ids != {str(category.category_id) for category in categories}:
            raise ValueError(text["invalid_categories"])
        for code in LANGUAGES:
            name, description = submitted_values[f"name_{code}"], submitted_values[f"description_{code}"]
            if len(name) > 50:
                raise ValueError(text["name_length"].format(code=code.upper()))
            if description and not name:
                raise ValueError(text["description_needs_name"].format(code=code.upper()))
        if not any(submitted_values[f"name_{code}"] for code in LANGUAGES):
            raise ValueError(text["name_required"])
    except ValueError as error:
        return render_game_editor(request, session, game, form, str(error))

    is_new = game is None
    ensure_languages(session)
    if game is None:
        game = Game()
        session.add(game)
    game.price = price
    game.promotional_price = promotional_price
    game.display_order = display_order
    game.is_visible = "is_visible" in form
    game.categories = categories

    translations = {translation.language_code: translation for translation in game.translations}
    for code in LANGUAGES:
        name, description = submitted_values[f"name_{code}"], submitted_values[f"description_{code}"]
        existing_translation = translations.get(code)
        if name:
            if existing_translation is None:
                game.translations.append(GameTranslation(language_code=code, name=name, description=description))
            else:
                existing_translation.name = name
                existing_translation.description = description
        elif existing_translation is not None:
            game.translations.remove(existing_translation)

    session.commit()
    return back_to_list(request, "created" if is_new else "updated")


@router.get("", name="admin_games")
def list_games(request: Request, session: DatabaseSession, status: str = ""):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    games = session.scalars(
        select(Game).order_by(Game.display_order, Game.game_id)
        .options(selectinload(Game.translations))
    ).all()
    return render_admin_page(
        request,
        "games",
        title="manage_games",
        message=text[status] if status in SAVED_STATUSES else None,
        games=[(game, display_name(game, lang, f"{text['game']} #{game.game_id}")) for game in games],
    )


@router.get("/new", name="admin_game_new")
def new_game(request: Request, session: DatabaseSession):
    return render_game_editor(request, session)


@router.post("/new", name="admin_game_create")
def create_game(request: Request, session: DatabaseSession, form: AdminForm):
    return save_game(request, session, form)


@router.get("/{game_id}/edit", name="admin_game_edit")
def edit_game(request: Request, session: DatabaseSession, game_id: int):
    return render_game_editor(request, session, find_game(request, session, game_id))


@router.post("/{game_id}/edit", name="admin_game_update")
def update_game(request: Request, session: DatabaseSession, game_id: int, form: AdminForm):
    return save_game(request, session, form, find_game(request, session, game_id))


@router.get("/{game_id}/delete", name="admin_game_confirm_delete")
def confirm_delete(request: Request, session: DatabaseSession, game_id: int):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    game = find_game(request, session, game_id)
    return render_admin_page(
        request,
        "delete",
        title="delete_game",
        game=game,
        game_name=display_name(game, lang, f"{text['game']} #{game_id}"),
    )


@router.post("/{game_id}/delete", name="admin_game_delete")
def delete_game(request: Request, session: DatabaseSession, game_id: int):
    session.delete(find_game(request, session, game_id))
    session.commit()
    return back_to_list(request, "deleted")
```

### Zarządzanie kategoriami

1. W `admin_categories.py` dodaj router dla `/admin/categories` i podepnij go w `main.py`. Użyj tych samych reguł lokalnego dostępu i tego samego mechanizmu językowego co przy grach.
2. Przy dodawaniu i edycji zapisz obie nazwy w `category_translations`. Formularz gry pobiera aktualne kategorie z bazy przy otwarciu, więc nowe pozycje można od razu zaznaczyć. Zmiana nazwy wpływa na istniejące przypisania po odświeżeniu katalogu.
3. Przed usunięciem sprawdź `game_categories` oraz `categories.parent_id`. Potwierdzenie i zapis usunięcia są osobnymi żądaniami. Klucze obce chronią powiązania także wtedy, gdy kategoria zostanie przypisana po wyświetleniu potwierdzenia.

### app/admin_categories.py

<!-- plik: app/admin_categories.py sha256=c6ce13ba83680611b902dde2402b1dded8c049751072f205733ca41cc5295b38 eol=lf eof=1 -->
```python
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.datastructures import FormData

from app.admin import (
    LANGUAGES,
    SAVED_STATUSES,
    AdminForm,
    DatabaseSession,
    back_to_list,
    display_name,
    ensure_languages,
    render_admin_page,
    require_local,
    selected_language,
)
from app.admin_text import ADMIN_TEXT
from app.models import Category, CategoryTranslation, game_categories

router = APIRouter(
    prefix="/admin/categories",
    dependencies=[Depends(require_local)],
    default_response_class=HTMLResponse,
)


def find_category(request: Request, session: Session, category_id: int) -> Category:
    category = session.get(Category, category_id)
    if category is None:
        raise HTTPException(404, ADMIN_TEXT[selected_language(request)]["category_not_found"])
    return category


def category_editor(
    request: Request,
    category: Category | None = None,
    names: dict[str, str] | None = None,
    error: str | None = None,
):
    if names is None:
        names = (
            {translation.language_code: translation.name for translation in category.translations}
            if category is not None else {}
        )
    action = (
        request.url_for("admin_category_create")
        if category is None
        else request.url_for("admin_category_update", category_id=category.category_id)
    )
    return render_admin_page(
        request,
        "category_editor",
        title="add_category" if category is None else "edit_category",
        section="categories",
        status_code=422 if error else 200,
        action=action.include_query_params(lang=selected_language(request)),
        names=names,
        error=error,
    )


def save_category(request: Request, session: Session, form: FormData, category: Category | None = None):
    text = ADMIN_TEXT[selected_language(request)]
    names = {code: str(form.get(f"name_{code}", "")).strip() for code in LANGUAGES}
    if not all(names.values()):
        return category_editor(request, category, names, text["category_names_required"])
    if any(len(name) > 255 for name in names.values()):
        return category_editor(request, category, names, text["category_name_length"])

    ensure_languages(session)
    is_new = category is None
    if category is None:
        category = Category()
        session.add(category)
    translations = {translation.language_code: translation for translation in category.translations}
    for code, name in names.items():
        if code in translations:
            translations[code].name = name
        else:
            category.translations.append(CategoryTranslation(language_code=code, name=name))
    session.commit()
    return back_to_list(request, "created" if is_new else "updated", route="admin_categories")


def category_deletion_reason(session: Session, category_id: int) -> str | None:
    linked_games = select(game_categories.c.game_id).where(game_categories.c.category_id == category_id)
    child_categories = select(Category.category_id).where(Category.parent_id == category_id)
    has_games, has_children = session.execute(select(linked_games.exists(), child_categories.exists())).one()
    if has_games:
        return "category_has_games"
    if has_children:
        return "category_has_children"
    return None


def category_delete_page(request: Request, category: Category, reason: str | None = None, status_code: int = 200):
    language = selected_language(request)
    text = ADMIN_TEXT[language]
    return render_admin_page(
        request,
        "category_delete",
        title="delete_category",
        section="categories",
        status_code=status_code,
        category_id=category.category_id,
        category_name=display_name(category, language, f"{text['category']} #{category.category_id}"),
        error=text[reason] if reason else None,
    )


@router.get("", name="admin_categories")
def list_categories(request: Request, session: DatabaseSession, status: str = ""):
    language = selected_language(request)
    text = ADMIN_TEXT[language]
    game_count = (
        select(func.count())
        .where(game_categories.c.category_id == Category.category_id)
        .scalar_subquery()
    )
    category_rows = session.execute(
        select(Category.category_id, CategoryTranslation.name, game_count)
        .outerjoin(Category.translations.and_(CategoryTranslation.language_code == language))
        .order_by(Category.display_order, Category.category_id)
    ).all()
    return render_admin_page(
        request,
        "categories",
        title="categories",
        section="categories",
        message=text[f"category_{status}"] if status in SAVED_STATUSES else None,
        categories=category_rows,
    )


@router.get("/new", name="admin_category_new")
def new_category(request: Request):
    return category_editor(request)


@router.post("/new", name="admin_category_create")
def create_category(request: Request, session: DatabaseSession, form: AdminForm):
    return save_category(request, session, form)


@router.get("/{category_id}/edit", name="admin_category_edit")
def edit_category(request: Request, session: DatabaseSession, category_id: int):
    return category_editor(request, find_category(request, session, category_id))


@router.post("/{category_id}/edit", name="admin_category_update")
def update_category(request: Request, session: DatabaseSession, category_id: int, form: AdminForm):
    return save_category(request, session, form, find_category(request, session, category_id))


@router.get("/{category_id}/delete", name="admin_category_confirm_delete")
def confirm_category_delete(request: Request, session: DatabaseSession, category_id: int):
    category = find_category(request, session, category_id)
    return category_delete_page(request, category, category_deletion_reason(session, category_id))


@router.post("/{category_id}/delete", name="admin_category_delete")
def delete_category(request: Request, session: DatabaseSession, category_id: int):
    category = find_category(request, session, category_id)
    reason = category_deletion_reason(session, category_id)
    if reason:
        return category_delete_page(request, category, reason, status_code=409)
    session.delete(category)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        reason = category_deletion_reason(session, category_id) or "category_delete_conflict"
        return category_delete_page(request, category, reason, status_code=409)
    return back_to_list(request, "deleted", route="admin_categories")
```

## 7. Testy, README i przewodnik

Utwórz `tests/test_catalog.py`. Testy sprawdzają SSR, stronicowanie, filtrowanie po podkategoriach, wyszukiwanie między językami, szczegóły gry, kontakt z konfiguracji, „O nas” oraz operacje panelu. Korzystają z tymczasowych plików SQLite.

### tests/test_catalog.py

<!-- plik: tests/test_catalog.py sha256=647633399c04af24453c676aa63375b72f4bee36039ce4dcd33a7e4d0bbe91a6 eol=lf eof=1 -->
```python
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import create_sqlite_engine
from app.main import create_app
from app.models import Category, CategoryTranslation, Configuration, Game, GameTranslation, game_categories
from app.seed import seed_demo


@pytest.fixture
def db_engine(tmp_path):
    engine = create_sqlite_engine(tmp_path / "test.sqlite3")
    yield engine
    engine.dispose()


@pytest.fixture
def client(db_engine):
    with TestClient(create_app(db_engine)) as test_client:
        yield test_client


def catalog_titles(response):
    return [translation.name for translation in response.context["game_translations"]]


def test_home_preserves_language_in_navigation(client):
    response = client.get("/", params={"lang": "en"})

    assert response.status_code == 200
    assert '<html lang="en">' in response.text
    assert 'href="http://testserver/catalog?lang=en"' in response.text
    assert 'href="http://testserver/?lang=pl"' in response.text
    assert client.get("/static/site.css").status_code == 200


def test_empty_catalog_and_invalid_language(client):
    response = client.get("/catalog")

    assert response.status_code == 200
    assert "W tej wersji językowej nie ma jeszcze gier." in response.text
    assert client.get("/catalog", params={"lang": "de"}).status_code == 422


def test_seed_is_repeatable_and_catalog_lists_translated_categories(client, db_engine):
    assert seed_demo(db_engine) is True
    assert seed_demo(db_engine) is False

    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(Game)) == 3
        assert session.scalar(select(func.count()).select_from(GameTranslation)) == 6
        assert session.scalar(select(func.count()).select_from(game_categories)) == 4

    polish = client.get("/catalog")
    english = client.get("/catalog", params={"lang": "en"})

    assert polish.status_code == english.status_code == 200
    assert '<html lang="pl">' in polish.text
    assert '<html lang="en">' in english.text
    assert "Cywilizacja VI" in polish.text
    assert "Civilization VI" in english.text
    assert "Cyberpunk 2077" in polish.text and "Cyberpunk 2077" in english.text
    assert "The Witcher 3" not in polish.text
    assert "Wiedźmin 3" not in english.text

    polish_card = polish.text.split("<article", 2)[1]
    assert "Wiedźmin 3" in polish_card
    assert "Gry fabularne" in polish_card and "Przygodowe" in polish_card
    english_card = english.text.split("<article", 2)[1]
    assert "The Witcher 3" in english_card
    assert "Role-playing" in english_card and "Adventure" in english_card
    assert 'href="http://testserver/catalog?lang=pl"' in english.text


def test_catalog_reflects_database_changes_on_next_request(client, db_engine):
    assert seed_demo(db_engine)
    assert "Wiedźmin 3" in client.get("/catalog").text

    with Session(db_engine) as session, session.begin():
        renamed = session.scalar(
            select(GameTranslation).where(GameTranslation.name == "Wiedźmin 3")
        )
        hidden = session.scalar(select(Game).where(Game.display_order == 2))
        renamed.name = "Nowy tytuł <demo>"
        hidden.is_visible = False

    response = client.get("/catalog")
    assert response.status_code == 200
    assert "Nowy tytuł &lt;demo&gt;" in response.text
    assert "Wiedźmin 3" not in response.text
    assert "Cyberpunk 2077" not in response.text
    assert "Cyberpunk 2077" not in client.get("/catalog?lang=en").text


def test_game_requires_translation_for_selected_language(client, db_engine):
    assert seed_demo(db_engine)

    with Session(db_engine) as session, session.begin():
        translation = session.scalar(
            select(GameTranslation).where(GameTranslation.name == "The Witcher 3")
        )
        session.delete(translation)

    assert "Wiedźmin 3" in client.get("/catalog?lang=pl").text
    assert "Wiedźmin 3" not in client.get("/catalog?lang=en").text
    assert "The Witcher 3" not in client.get("/catalog?lang=en").text


def test_sqlite_enforces_foreign_keys_and_unique_translations(client, db_engine):
    assert seed_demo(db_engine)

    with Session(db_engine) as session:
        game_id = session.scalar(select(Game.game_id).limit(1))
        for code in ("pl", "xx"):
            session.add(
                GameTranslation(
                    game_id=game_id, language_code=code, name="Tytuł", description="Opis"
                )
            )
            with pytest.raises(IntegrityError):
                session.flush()
            session.rollback()

        game = Game(price=Decimal("25.00"), promotional_price=Decimal("30.00"))
        session.add(game)
        with pytest.raises(IntegrityError):
            session.flush()


@pytest.fixture
def admin_client(db_engine):
    with TestClient(
        create_app(db_engine), base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)
    ) as test_client:
        yield test_client


@pytest.fixture
def game_fields():
    return {
        "name_pl": "Sygnał północy",
        "description_pl": "Przygoda na północy.",
        "name_en": "Midnight Signal",
        "description_en": "An adventure in the north.",
        "price": "50.00",
        "promotional_price": "",
        "is_visible": "true",
        "display_order": "5",
    }


def test_admin_adds_edits_and_deletes_game(admin_client, db_engine, game_fields):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        category_ids = list(session.scalars(select(Category.category_id).order_by(Category.display_order)))
    game_fields["category_ids"] = [str(category_id) for category_id in category_ids[:2]]

    assert 'href="http://127.0.0.1:8000/admin/games?lang=pl"' in admin_client.get("/catalog").text
    assert "Cena promocyjna" in admin_client.get("/admin/games/new").text
    created = admin_client.post("/admin/games/new", data=game_fields, follow_redirects=False)
    assert created.status_code == 303
    assert "Dodano grę." in admin_client.get(created.headers["location"]).text

    with Session(db_engine) as session:
        game = session.scalar(select(Game).where(Game.display_order == 5))
        game_id = game.game_id
        assert [category.category_id for category in game.categories] == category_ids[:2]

    edit_path = f"/admin/games/{game_id}/edit"
    edit_page = admin_client.get(edit_path)
    assert 'value="Sygnał północy"' in edit_page.text
    assert 'value="50.00"' in edit_page.text
    updated = admin_client.post(
        f"{edit_path}?lang=en",
        data={
            **game_fields, "name_pl": "Polarny sygnał", "promotional_price": "29,90",
            "category_ids": [str(category_ids[-1])],
        },
        follow_redirects=False,
    )
    assert updated.status_code == 303
    assert "lang=en" in updated.headers["location"]
    assert "Changes saved." in admin_client.get(updated.headers["location"]).text

    pl_catalog = admin_client.get("/catalog?lang=pl").text
    en_catalog = admin_client.get("/catalog?lang=en").text
    assert "Polarny sygnał" in pl_catalog and "Sygnał północy" not in pl_catalog
    assert "Midnight Signal" in en_catalog
    assert "<del>50.00 PLN</del>" in pl_catalog
    assert "29.90 PLN" in pl_catalog
    assert "29.90 PLN" in en_catalog

    invalid = admin_client.post(edit_path, data={**game_fields, "promotional_price": "50"})
    assert invalid.status_code == 422
    assert "Cena promocyjna musi być niższa od ceny regularnej." in invalid.text
    assert "Polarny sygnał" in admin_client.get("/catalog?lang=pl").text

    with Session(db_engine) as session:
        game = session.get(Game, game_id)
        assert game.promotional_price == Decimal("29.90")
        assert [category.category_id for category in game.categories] == category_ids[-1:]

    removed_promotion = admin_client.post(
        edit_path, data=game_fields, follow_redirects=False
    )
    assert removed_promotion.status_code == 303
    assert "<del>50.00 PLN</del>" not in admin_client.get("/catalog?lang=pl").text

    delete_path = f"/admin/games/{game_id}/delete"
    assert "Czy chcesz trwale usunąć" in admin_client.get(delete_path).text
    assert "Sygnał północy" in admin_client.get("/catalog?lang=pl").text
    deleted = admin_client.post(delete_path, follow_redirects=False)
    assert deleted.status_code == 303
    assert "Usunięto grę." in admin_client.get(deleted.headers["location"]).text
    assert admin_client.get(edit_path).status_code == 404
    assert "Sygnał północy" not in admin_client.get("/catalog?lang=pl").text
    with Session(db_engine) as session:
        assert session.get(Game, game_id) is None
        assert session.get(GameTranslation, (game_id, "pl")) is None
        assert session.scalar(
            select(func.count()).select_from(game_categories).where(game_categories.c.game_id == game_id)
        ) == 0


def test_admin_adds_game_to_fresh_database(admin_client, game_fields):
    invalid = admin_client.post("/admin/games/new", data={**game_fields, "category_ids": ["99"]})
    assert invalid.status_code == 422
    assert "Wybierz kategorie dostępne w formularzu." in invalid.text

    game_fields.update(name_en="", description_en="", promotional_price="0")
    created = admin_client.post("/admin/games/new", data=game_fields, follow_redirects=False)
    assert created.status_code == 303
    assert "0.00 PLN" in admin_client.get("/catalog?lang=pl").text
    assert "There are no games in this language yet." in admin_client.get("/catalog?lang=en").text


def test_admin_is_local_and_rejects_cross_origin_posts(client, admin_client, game_fields):
    assert client.get("/admin/games").status_code == 403
    blocked = admin_client.post(
        "/admin/games/new", data=game_fields, headers={"origin": "https://example.com"}
    )
    assert blocked.status_code == 403
    assert "Sygnał północy" not in admin_client.get("/catalog").text


def test_admin_translates_navigation_forms_names_and_errors(admin_client, db_engine, game_fields):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        game_id = session.scalar(
            select(GameTranslation.game_id).where(GameTranslation.name == "The Witcher 3")
        )

    edit_path = f"/admin/games/{game_id}/edit"
    delete_path = f"/admin/games/{game_id}/delete"
    for path, heading, label in (
        ("/admin/games", "Manage games", "The Witcher 3"),
        ("/admin/games/new", "Add game", "Promotional price (PLN)"),
        (edit_path, "Edit game", "Role-playing"),
        (delete_path, "Delete game", "Permanently delete “The Witcher 3”?"),
    ):
        response = admin_client.get(f"{path}?lang=en")
        assert response.status_code == 200
        assert f"<h1>{heading}</h1>" in response.text
        assert label in response.text
        assert 'href="http://127.0.0.1:8000/?lang=en"' in response.text
        assert 'href="http://127.0.0.1:8000/catalog?lang=en"' in response.text
        assert response.context["page"] == "admin_games"
        assert "CMS Panel" in response.text
        assert f'href="http://127.0.0.1:8000{path}?lang=pl"' in response.text

    response = admin_client.post(
        f"{edit_path}?lang=en", data={**game_fields, "promotional_price": "50"}
    )
    assert response.status_code == 422
    assert "The promotional price must be lower than the regular price." in response.text
    assert 'value="Sygnał północy"' in response.text
    assert admin_client.get("/admin/games/999/edit?lang=en").json()["detail"] == "Game not found."


def test_catalog_links_to_local_game_editor(client, admin_client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        game_id = session.scalar(
            select(GameTranslation.game_id).where(GameTranslation.name == "The Witcher 3")
        )

    local_catalog = admin_client.get("/catalog?lang=en")
    assert len(catalog_titles(local_catalog)) == 3
    assert f'/admin/games/{game_id}/edit?lang=en' in local_catalog.text
    assert 'aria-label="Edit The Witcher 3"' in local_catalog.text
    assert admin_client.get(f"/admin/games/{game_id}/edit?lang=en").status_code == 200
    assert "/admin/games" not in client.get("/catalog?lang=en").text


def test_catalog_filters_category_and_all_resets_it(client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        category_id = session.scalar(
            select(CategoryTranslation.category_id).where(CategoryTranslation.name == "Adventure")
        )

    catalog = client.get("/catalog").text
    assert f'href="http://testserver/catalog?lang=pl&amp;category={category_id}"' in catalog
    filtered = client.get("/catalog", params={"category": category_id})
    assert filtered.status_code == 200
    assert catalog_titles(filtered) == ["Wiedźmin 3"]
    assert f'href="http://testserver/catalog?category={category_id}&amp;lang=en"' in filtered.text
    assert 'href="http://testserver/catalog?lang=pl"' in filtered.text
    assert len(catalog_titles(client.get("/catalog?lang=pl"))) == 3


@pytest.mark.parametrize(
    ("lang", "query", "title"),
    [("pl", "THE Witcher", "Wiedźmin 3"), ("en", " WIEDŹMIN ", "The Witcher 3")],
)
def test_catalog_searches_both_language_names(client, db_engine, lang, query, title):
    assert seed_demo(db_engine)
    response = client.get("/catalog", params={"lang": lang, "q": query})

    assert response.status_code == 200
    assert catalog_titles(response) == [title]


def test_catalog_combines_search_and_category_and_treats_search_as_literal(client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        category_id = session.scalar(
            select(CategoryTranslation.category_id).where(CategoryTranslation.name == "Adventure")
        )

    matching = client.get("/catalog", params={"lang": "en", "q": "Wiedźmin", "category": category_id})
    assert catalog_titles(matching) == ["The Witcher 3"]
    assert f'name="category" value="{category_id}"' in matching.text
    assert "q=Wied%C5%BAmin&amp;category=" in matching.text

    for query in ("Cyberpunk", "%"):
        params = {"lang": "en", "q": query}
        if query == "Cyberpunk":
            params["category"] = category_id
        response = client.get("/catalog", params=params)
        assert "No games match your filters." in response.text
        assert catalog_titles(response) == []


def test_catalog_paginates_games_from_parent_category_and_descendants(client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session, session.begin():
        adventure = session.scalar(
            select(Category).join(Category.translations).where(CategoryTranslation.name == "Adventure")
        )
        parent = Category(translations=[CategoryTranslation(language_code="pl", name="Gatunki")])
        adventure.parent = parent
        for number in range(1, 9):
            session.add(
                Game(
                    price=Decimal("10.00"),
                    display_order=number + 3,
                    categories=[adventure],
                    translations=[
                        GameTranslation(language_code="pl", name=f"Gra {number}", description="")
                    ],
                )
            )
        session.flush()
        parent_id = parent.category_id

    first_page = client.get("/catalog", params={"lang": "pl", "category": parent_id})
    assert catalog_titles(first_page) == ["Wiedźmin 3"] + [f"Gra {n}" for n in range(1, 8)]
    assert first_page.context["total_pages"] == 2
    second_page = client.get("/catalog", params={"lang": "pl", "category": parent_id, "page": 2})
    assert catalog_titles(second_page) == ["Gra 8"]


def test_lugx_game_contact_and_about_views_use_database_content(client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session, session.begin():
        game_id = session.scalar(
            select(GameTranslation.game_id).where(GameTranslation.name == "The Witcher 3")
        )
        phone = session.scalar(
            select(Configuration).where(Configuration.config_key == "contact_phone")
        )
        phone.config_value = "+48 111 222 333"

    home = client.get("/?lang=pl")
    assert "Wyróżnione gry" in home.text
    assert 'href="tel:+48111222333"' in home.text
    contact = client.get("/contact?lang=en")
    assert contact.status_code == 200 and 'href="tel:+48111222333"' in contact.text
    about = client.get("/pages/about-us?lang=en")
    assert about.status_code == 200 and "<h1>About Us</h1>" in about.text

    details = client.get(f"/games/{game_id}?lang=en")
    assert details.status_code == 200 and "<h1>The Witcher 3</h1>" in details.text
    assert "Related Games" in details.text and "Cyberpunk 2077" in details.text
    with Session(db_engine) as session, session.begin():
        session.get(Game, game_id).is_visible = False
    assert client.get(f"/games/{game_id}?lang=en").status_code == 404


def test_category_crud_updates_game_forms_and_both_catalogs(admin_client, db_engine, game_fields):
    assert seed_demo(db_engine)
    games_page = admin_client.get("/admin/games?lang=en").text
    assert 'href="http://127.0.0.1:8000/admin/categories?lang=en"' in games_page
    added = admin_client.post(
        "/admin/categories/new?lang=en",
        data={"name_pl": "Zagadki", "name_en": "Puzzle"},
        follow_redirects=False,
    )
    assert added.status_code == 303
    categories_page = admin_client.get(added.headers["location"]).text
    assert "<h1>Categories</h1>" in categories_page
    assert "Category added." in categories_page
    assert '<th scope="row">Puzzle</th>' in categories_page
    assert "Zagadki" not in categories_page
    polish_categories = admin_client.get("/admin/categories?lang=pl").text
    assert '<th scope="row">Zagadki</th>' in polish_categories
    assert "Puzzle" not in polish_categories

    with Session(db_engine) as session:
        category_id = session.scalar(
            select(CategoryTranslation.category_id).where(CategoryTranslation.name == "Puzzle")
        )

    new_game_page = admin_client.get("/admin/games/new?lang=en").text
    assert "Puzzle" in new_game_page
    assert admin_client.post(
        "/admin/games/new",
        data={**game_fields, "category_ids": [str(category_id)]},
        follow_redirects=False,
    ).status_code == 303

    with Session(db_engine) as session:
        game_id = session.scalar(
            select(GameTranslation.game_id).where(GameTranslation.name == "Midnight Signal")
        )

    edit_path = f"/admin/categories/{category_id}/edit"
    assert 'value="Puzzle"' in admin_client.get(f"{edit_path}?lang=en").text
    updated = admin_client.post(
        edit_path,
        data={"name_pl": "Gry logiczne", "name_en": "Puzzle games"},
        follow_redirects=False,
    )
    assert updated.status_code == 303
    assert "Zapisano zmiany kategorii." in admin_client.get(updated.headers["location"]).text
    assert "Gry logiczne" in admin_client.get("/catalog?lang=pl").text
    assert "Puzzle games" in admin_client.get("/catalog?lang=en").text

    delete_path = f"/admin/categories/{category_id}/delete?lang=en"
    blocked = admin_client.post(delete_path, follow_redirects=False)
    assert blocked.status_code == 409
    assert "Remove this category from all games before deleting it." in blocked.text
    assert "Puzzle games" in admin_client.get("/catalog?lang=en").text
    assert admin_client.post(
        f"/admin/games/{game_id}/edit", data=game_fields, follow_redirects=False
    ).status_code == 303
    assert "Permanently delete the category" in admin_client.get(delete_path).text
    assert admin_client.get(edit_path).status_code == 200
    deleted = admin_client.post(delete_path, follow_redirects=False)
    assert deleted.status_code == 303
    assert "Category deleted." in admin_client.get(deleted.headers["location"]).text
    assert admin_client.get(edit_path).status_code == 404
    assert "Midnight Signal" in admin_client.get("/catalog?lang=en").text
    with Session(db_engine) as session:
        assert session.get(CategoryTranslation, (category_id, "pl")) is None
        assert session.get(CategoryTranslation, (category_id, "en")) is None


def test_category_creation_validates_both_names_in_an_empty_database(admin_client):
    assert admin_client.get("/admin/categories/new?lang=en").status_code == 200
    invalid = admin_client.post(
        "/admin/categories/new?lang=en", data={"name_pl": "Nowa", "name_en": "  "}
    )
    assert invalid.status_code == 422
    assert 'value="Nowa"' in invalid.text
    assert "Enter the category name in Polish and English." in invalid.text
    too_long = admin_client.post(
        "/admin/categories/new", data={"name_pl": "a" * 256, "name_en": "New"}
    )
    assert too_long.status_code == 422
    assert "Nazwa kategorii może mieć maksymalnie 255 znaków." in too_long.text

    added = admin_client.post(
        "/admin/categories/new",
        data={"name_pl": " Nowa ", "name_en": " New "},
        follow_redirects=False,
    )
    assert added.status_code == 303
    assert '<th scope="row">Nowa</th>' in admin_client.get(added.headers["location"]).text
    assert '<th scope="row">New</th>' in admin_client.get("/admin/categories?lang=en").text


def test_category_with_a_subcategory_cannot_be_deleted(admin_client, db_engine):
    with Session(db_engine) as session, session.begin():
        parent = Category()
        session.add(parent)
        session.flush()
        parent_id = parent.category_id
        session.add(Category(parent_id=parent_id))

    path = f"/admin/categories/{parent_id}/delete"
    confirmation = admin_client.get(path)
    assert confirmation.status_code == 200
    assert "Ta kategoria ma podkategorie." in confirmation.text
    assert 'method="post"' not in confirmation.text
    assert admin_client.post(path, follow_redirects=False).status_code == 409
    with Session(db_engine) as session:
        assert session.get(Category, parent_id) is not None
```

### README.md

README zawiera krótszą instrukcję obsługi gotowego projektu i przykład dopisania gry przez SQLAlchemy.

<!-- plik: README.md sha256=74daeee2c8e11b993b76c71c5c67a90cdb0c79e4fd954eb26f86ff672faa9f28 eol=lf eof=1 -->
````markdown
# Gaming CMS

Etap projektu semestralnego. FastAPI i Jinja2 renderują stronę główną, katalog, szczegóły gier, Kontakt i podstrony w stylu LUGX. Lokalny panel zapisuje gry i kategorie w SQLite.

## Uruchomienie lokalne

Wymagany jest CPython 3.12 lub nowszy z modułem `pip`. Na Windows polecenie `py --list-paths` pokazuje dostępne interpretery. Poniższy przykład używa natywnego Pythona 3.14.

Przy pierwszej instalacji uruchom w PowerShellu w katalogu projektu:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m app.seed
```

Przy zmianie wersji Pythona lub naprawie błędów takich jak `Unable to copy ... venvlauncher.exe` albo błędny import z `pydantic_core`, zatrzymaj Uvicorna przez **Ctrl+C** i zmień nazwę istniejącego folderu `.venv`, np. na `.venv.backup`. Następnie wykonaj instalację od początku. Środowisko dla nowej wersji Pythona powinno powstać w pustym katalogu.

Po instalacji do kolejnych uruchomień wystarczy:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --reload-dir app
```

Zatrzymaj serwer klawiszami **Ctrl+C** w terminalu, w którym go uruchomiono.

W systemie macOS lub Linux użyj `python3 -m venv .venv` i `.venv/bin/python` w kolejnych poleceniach.

- [Strona główna](http://127.0.0.1:8000/)
- [Katalog po polsku](http://127.0.0.1:8000/catalog?lang=pl)
- [Katalog po angielsku](http://127.0.0.1:8000/catalog?lang=en)
- [O nas](http://127.0.0.1:8000/pages/about-us?lang=pl)
- [Kontakt](http://127.0.0.1:8000/contact?lang=pl)
- [Zarządzanie grami](http://127.0.0.1:8000/admin/games)
- [Zarządzanie kategoriami](http://127.0.0.1:8000/admin/categories)

Domyślna lokalizacja bazy to `catalog.sqlite3` w katalogu projektu. Dodawanie, edycja i usuwanie zapisują w nim zmiany, które zobaczysz również po ponownym uruchomieniu serwera. Plik jest ignorowany przez Git. Możesz wskazać inny plik zmienną środowiskową `CMS_DB_PATH`. Ustaw ją przed importem i startem serwera.

Tabele powstają przy starcie aplikacji lub przy imporcie. Polecenie `python -m app.seed` wstawia do pustego katalogu trzy gry z kategoriami i tłumaczeniami, domyślną konfigurację oraz podstronę „O nas”. Jeśli baza zawiera już gry lub kategorie, polecenie uzupełnia brakujące ustawienia i podstronę. Uruchom je także po aktualizacji starszej bazy, żeby menu i Kontakt miały przykładową treść.

### Uruchomienie bazy pokazowej

`catalog.pokaz.sqlite3` zawiera dziewięć gier z opisami PL/EN oraz podkategorię **Japońskie RPG**. Po instalacji zależności wskaż ten plik przy starcie serwera. Panel zapisuje zmiany do wybranego pliku.

```powershell
$env:CMS_DB_PATH = Join-Path (Get-Location).Path 'catalog.pokaz.sqlite3'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001
```

Otwórz [stronę główną bazy pokazowej](http://127.0.0.1:8001/).

## Co działa

- Katalog czyta widoczne gry z SQLite przez SQLAlchemy, według kolejności zapisanej w bazie. Wyświetla nazwy, krótkie opisy, ceny i kategorie.
- Kliknięcie kategorii filtruje katalog według niej i jej podkategorii. Wyszukiwarka dopasowuje fragment nazwy zapisanej po polsku lub po angielsku, niezależnie od języka widoku. Katalog pokazuje do ośmiu gier na stronę.
- Przełącznik PL/EN zachowuje bieżącą podstronę. Domyślnym językiem jest polski. W danej wersji wyświetlane są gry oraz etykiety kategorii z tłumaczeniem w wybranym języku.
- Wiedźmin 3 należy do kategorii „Gry fabularne” i „Przygodowe”. Kategoria „Gry fabularne” zawiera także Cyberpunk 2077.
- Lokalny ekran zarządzania grami umożliwia dodawanie, edycję i usuwanie gier oraz ustawianie cen promocyjnych.
- W panelu można dodawać i edytować kategorie z nazwami PL/EN, przypisywać je do gier oraz usuwać nieużywane kategorie.
- Strona główna pokazuje wyróżnione gry i kategorie. Szczegóły gry pokazują cenę, opis, kategorie i gry o wspólnych kategoriach.
- „O nas” jest podstroną zapisaną w bazie. Kontakt i stopka korzystają z tych samych ustawień kontaktowych z SQLite.
- Widoki publiczne mają oprawę w stylu LUGX z lokalnym arkuszem `lugx.css` i Bootstrapem 5 ładowanym z CDN. Przykładowe gry z pustym polem grafiki wyświetlają graficzne zastępniki.

## Struktura projektu

| Plik | Co w nim zmienisz |
| --- | --- |
| [app/main.py](app/main.py) | Uruchomienie FastAPI, połączenie routerów, konfigurację Jinja2 i adres `/static`. |
| [app/public.py](app/public.py) | Trasy publiczne, filtrowanie, wyszukiwanie i stronicowanie katalogu. |
| [app/site.py](app/site.py) | Domyślne etykiety, wybór języka, pobieranie konfiguracji i budowanie menu podstron. |
| [app/admin.py](app/admin.py) | Listę gier do zarządzania, formularze zapisu, walidację cen i usuwanie gier. |
| [app/admin_categories.py](app/admin_categories.py) | Listę kategorii, zapis ich nazw PL/EN i sprawdzanie powiązań przed usunięciem. |
| [app/admin_text.py](app/admin_text.py) | Tłumaczenia panelu zarządzania, formularzy, komunikatów i błędów walidacji. |
| [app/database.py](app/database.py) | Lokalizację pliku SQLite, konfigurację połączenia i sesje używane w żądaniach. |
| [app/models.py](app/models.py) | Tabele, kolumny i relacje, np. `Game.categories` i `Game.translations`. |
| [app/seed.py](app/seed.py) | Dane demonstracyjne, domyślne ustawienia i podstronę „O nas”. |
| [app/templates/base.html](app/templates/base.html) | Wspólny układ stron, nazwę witryny, menu, przełącznik języka i odnośnik do arkusza CSS. |
| [app/templates/home.html](app/templates/home.html) | Treść i sekcje strony głównej. |
| [app/templates/catalog.html](app/templates/catalog.html) | Wyszukiwarkę, filtry, siatkę kart i linki do stron katalogu. |
| [app/templates/product_details.html](app/templates/product_details.html) | Szczegóły gry i sekcję powiązanych gier. |
| [app/templates/contact.html](app/templates/contact.html) | Dane kontaktowe prezentowane na podstronie Kontakt. |
| [app/templates/page.html](app/templates/page.html) | Wspólny widok podstron CMS, np. „O nas”. |
| [app/templates/admin/](app/templates/admin/) | Widoki zarządzania grami i kategoriami, w tym formularze i potwierdzenia usunięcia. |
| [app/static/lugx.css](app/static/lugx.css) | Układ publiczny LUGX, karty, nawigację, stopkę i widoki szczegółowe. |
| [app/static/site.css](app/static/site.css) | Podstawowe style i pola, przyciski oraz tabele panelu zarządzania. |
| [tests/test_catalog.py](tests/test_catalog.py) | Testy katalogu, zapisu danych i wersji językowych. |

Po wejściu na `/catalog?lang=pl` funkcja `catalog()` z `public.py` pobiera z SQLite widoczne gry z polskim tłumaczeniem. Przekazuje wynik jako `game_translations` do `catalog.html`. Pętla `{% for game_translation in game_translations %}` tworzy po jednej karcie dla każdej gry, a `base.html` dodaje wspólny nagłówek, nawigację i stopkę. Jeśli formularz wysyła frazę w parametrze URL `q`, funkcja otrzymuje ją jako `search_query`.

## Filtrowanie i wyszukiwanie w katalogu

1. Kliknij kategorię nad kartami gier lub w metryce na stronie szczegółów. Katalog pokaże gry z tej kategorii i jej podkategorii.
2. W polu wyszukiwania wpisz fragment polskiej albo angielskiej nazwy. Przykładowo wyszukanie `The Witcher` w widoku PL pokaże **Wiedźmina 3**. Wyszukiwanie ignoruje wielkość liter.
3. Możesz używać obu filtrów naraz. Przełącznik PL/EN zachowuje kategorię i frazę, a tytuły i etykiety pokazuje w wybranym języku. Przycisk **Pokaż wszystkie** usuwa oba filtry.

## Zarządzanie grami w przeglądarce

W lokalnej nawigacji wybierz **Panel CMS**. Ekran jest dostępny z komputera, na którym działa serwer. Korzysta z tego samego nagłówka co część publiczna. Przełącznik PL/EN zachowuje bieżący widok oraz zmienia język tabeli, formularzy, komunikatów i etykiet.

1. Kliknij **Dodaj grę**. Wpisz nazwę w co najmniej jednym języku, podaj cenę regularną, wybierz kategorie i zapisz. Nazwa danego języka włącza grę w odpowiedniej wersji katalogu, jeśli zaznaczono widoczność.
2. Wybierz **Edytuj** z listy zarządzania, karty gry lub jej szczegółów w lokalnym katalogu. Wpisz cenę promocyjną niższą od regularnej, np. `29,90`, i zapisz. Aby zakończyć promocję, wyczyść pole ceny promocyjnej i zapisz ponownie.
3. Z listy wybierz **Usuń**, a potem potwierdź przyciskiem **Usuń grę**. Z bazy znikają gra, jej tłumaczenia i przypisania do kategorii.

Jeśli aktualizujesz wcześniejszą wersję projektu, doinstaluj zależność formularzy poleceniem `.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt` i uruchom serwer ponownie.

## Zarządzanie kategoriami

Lista kategorii pokazuje jedną nazwę na wiersz, zgodną z językiem panelu. W formularzu edycji możesz zmienić obie wersje.

1. W panelu wybierz **Kategorie**, a potem **Dodaj kategorię**. Wpisz polską i angielską nazwę, a następnie zapisz.
2. Wybierz **Gry**, otwórz formularz dodawania lub edycji gry i zaznacz nową kategorię. Do gry możesz przypisać kilka kategorii.
3. Zmień nazwę z listy **Kategorie** przez **Edytuj**. Katalog pokaże zmienioną nazwę przy wszystkich przypisanych grach w odpowiedniej wersji językowej.
4. Aby usunąć kategorię, odłącz ją najpierw od wszystkich gier. Usunięcie jest możliwe, gdy kategoria nie ma również podkategorii.

## Dodawanie gier przez SQLAlchemy

Zmiana listy w `app/seed.py` wpłynie na następny import do pustej bazy. Do katalogu z zaimportowanymi grami możesz też dopisać nowy rekord poniższym poleceniem.

Wklej cały blok do PowerShella w katalogu projektu. Przykład dodaje grę „Nocny szlak” w obu językach i przypisuje ją do istniejących kategorii „Gry fabularne” oraz „Przygodowe”. Ustawienie kodowania pierwszą linią pozwala wkleić również polskie znaki.

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
@'
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Category, CategoryTranslation, Game, GameTranslation

with Session(engine) as session, session.begin():
    categories = []
    for name in ("Gry fabularne", "Przygodowe"):
        category = session.scalars(
            select(Category)
            .join(Category.translations)
            .where(CategoryTranslation.language_code == "pl",
                   CategoryTranslation.name == name)
        ).one()
        categories.append(category)

    game = Game(
        price=Decimal("39.90"),
        is_visible=True,
        display_order=4,
        categories=categories,
        translations=[
            GameTranslation(
                language_code="pl",
                name="Nocny szlak",
                description="Wędrówka przez las po zmroku.",
            ),
            GameTranslation(
                language_code="en",
                name="Night Trail",
                description="A walk through the forest after dark.",
            ),
        ],
    )
    session.add(game)
    session.flush()
    game_id = game.game_id

print(f"Zapisano grę z ID {game_id}.")
'@ | .\.venv\Scripts\python.exe -
```

Przykład zakłada, że import demonstracyjny został już wykonany i obie kategorie mają podane polskie nazwy. Każde wykonanie dodaje osobną grę. Po zapisie odśwież katalog. Jeśli używasz `CMS_DB_PATH`, ustaw tę samą wartość w terminalu serwera i terminalu zapisu.

- **Relacja N:M.** `categories=categories` zapisuje po jednym wierszu w `game_categories` dla każdej pary gry i kategorii. Obie kategorie mogą też zawierać inne gry.
- **Zmiana przypisania.** W transakcji pobierz istniejącą grę przez `session.get(Game, game_id)`, podstawiając wypisane ID, a następnie ustaw `game.categories = categories` z wybraną listą obiektów `Category`. Pusta lista usuwa wszystkie przypisania tej gry.
- **Nowa kategoria.** Utwórz obiekt `Category` z `translations=[CategoryTranslation(language_code="pl", name="Symulatory"), CategoryTranslation(language_code="en", name="Simulation")]` i dołącz go do listy `categories` przed zapisem gry.
- **Ukrywanie i kolejność.** Dla istniejącej gry ustaw w transakcji `game.is_visible = False`, aby ukryć ją w obu wersjach katalogu, lub zmień `game.display_order`. Mniejsze wartości są wyświetlane wcześniej.

## Zmiana wyglądu i elementów strony

- **Elementy wspólne.** Edytuj nagłówek lub stopkę w `base.html`. Menu podstron pobiera opublikowane pozycje z bazy przez `load_nav_pages()`.
- **Elementy strony głównej.** W `home.html` edytuj sekcje wewnątrz `{% block public_content %}`. Teksty powitalne pobierają wartości `hero_title_pl`, `hero_title_en` i powiązane klucze z `configurations`.
- **Zawartość karty gry.** W `catalog.html` edytuj `<article class="lugx-game-card">`. Element `.lugx-price-badge` odpowiada za ceny, a `.lugx-card-edit-link` prowadzi do edycji.
- **Kolory i układ.** Edytuj `lugx.css` dla części publicznej, np. tło `.lugx-hero` lub odstępy karty `.lugx-game-card`. Większość stylów formularzy panelu jest w `site.css`.
- **Obrazki i inne pliki statyczne.** Dodaj plik pod `app/static/` i podłącz go w szablonie przez `url_for('static', path='images/logo.png')`, jeśli leży w `app/static/images/logo.png`.

W szablonach zapis `{{ ... }}` wstawia wartość danych, a `{% ... %}` steruje renderowaniem, np. rozpoczyna pętlę lub warunek. Etykiety publiczne są w `DEFAULT_UI_TEXT` z `site.py`, a etykiety panelu w `admin_text.py`. Po zapisaniu zmian odśwież stronę. Jeśli przeglądarka pokazuje poprzedni CSS, użyj **Ctrl+F5**.

## Model danych

Checkpoint obejmuje `games`, `categories`, `languages`, `game_translations`, `category_translations` i `game_categories`. Tabele tłumaczeń mają złożone klucze główne z identyfikatora obiektu i kodu języka. Tabela łącząca ma złożony klucz z identyfikatorów gry i kategorii.

Nazwa `game_categories` pochodzi z rozdziału 4.2 raportu. Diagram używa wariantu `games_categories`. Kolumna `parent_id` pozwala filtrować katalog po kategorii i jej potomkach. Dalsze etapy obejmują edycję hierarchii w panelu i powiązania audytowe z kontami administratorów.

Podstrony wykorzystują `pages`, `page_templates` i tabelę tłumaczeń o nazwie `page.translations`. `configurations` przechowuje wspólne ustawienia jako pary klucz i wartość. Aktualny panel edycji obejmuje gry i kategorie. Edytory podstron oraz konfiguracji są kolejnym etapem.

## Testy

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Testy używają osobnych plików SQLite w katalogu tymczasowym. Sprawdzają m.in. oba języki, wyszukiwanie, stronicowanie, filtrowanie z podkategoriami, szczegóły gry, treści kontaktowe z bazy oraz zapis gier i kategorii.

[Przewodnik do pierwszego pokazu](PRZEWODNIK_DO_POKAZU.md) wyjaśnia architekturę, wyszukiwanie i zapis w panelu. Zawiera też scenariusz demonstracji i pytania prowadzącego. Pełny kod i instrukcję instalacji od zera znajdziesz w [krokach odtworzenia projektu](ODTWORZENIE_PROJEKTU.md).
````

### PRZEWODNIK_DO_POKAZU.md

Zapisz ten plik obok README jako podręczną instrukcję do pierwszej prezentacji.

<!-- plik: PRZEWODNIK_DO_POKAZU.md sha256=6a70c78d221e891bb905bc881533d18bc6b18beedbc5315b009a4983c037b81c eol=lf eof=1 -->
```markdown
# Gaming CMS. Przygotowanie do pierwszego pokazu

W obu częściach pracy zbudowaliśmy **pierwszy inkrement**. Najpierw powstały baza, dwujęzyczny katalog i panel gier oraz kategorii. Kolega dołożył oprawę publiczną w stylu LUGX, stronę główną z wyróżnieniami, szczegóły gier, stronicowanie, Kontakt i obsługę podstron z bazy. Na pokazie prezentujemy je razem.

> Zrobiliśmy CMS do prowadzenia katalogu gier. Użytkownik może przeglądać, wyszukiwać i filtrować gry po polsku i angielsku. W lokalnym panelu można zmieniać gry, kategorie oraz promocje. Pokażemy, jak zmiana zapisana w panelu pojawia się w publicznym katalogu.

Jeśli masz mało czasu, przeczytaj [mapę projektu](#gdzie-szukać-w-kodzie), przejdź przez [wyszukiwanie](#od-przycisku-szukaj-do-wiedźmina-3) i wykonaj [scenariusz pokazu](#co-pokazać-prowadzącemu) w przeglądarce.

## Jak jest zbudowana strona

Część publiczna ma stronę główną `/`, katalog `/catalog`, szczegóły gry `/games/{game_id}`, Kontakt `/contact` i podstrony w rodzaju `/pages/about-us`. W panelu są listy i formularze pod `/admin/games` oraz `/admin/categories`. Obie części korzystają z tej samej bazy i wspólnego nagłówka. Panel zarządzania otwiera się lokalnie i ma własne formularze.

1. **Przeglądarka wysyła żądanie.** Kliknięcie linku lub wysłanie wyszukiwarki zazwyczaj robi `GET`. Zapis formularza edycji robi `POST`.
2. **FastAPI wybiera funkcję do obsługi.** Adres i metoda wskazują, co wykonać. Na przykład `GET /catalog` uruchamia `catalog()`.
3. **Python odczytuje dane albo zapisuje zmianę.** Funkcja korzysta z sesji SQLAlchemy, która komunikuje się z SQLite.
4. **Jinja2 składa stronę.** Funkcja przekazuje dane do szablonu. Szablon dodaje HTML dla każdej gry i osadza go we wspólnym układzie. Przeglądarka wyświetla otrzymany HTML z CSS.

## Technologie i ich rola

| Technologia | Co robi u nas |
| --- | --- |
| Python | Zawiera logikę katalogu, zapisu formularzy, walidacji i danych demonstracyjnych. |
| Uvicorn | Uruchamia aplikację i przyjmuje żądania HTTP. W poleceniu `app.main:app` wskazujemy obiekt `app` z pliku `app/main.py`. |
| FastAPI | Łączy adresy i metody HTTP z funkcjami Pythona. Odczytuje parametry URL i dostarcza sesję bazy funkcjom, które jej potrzebują. |
| SQLite | Przechowuje gry, tłumaczenia, kategorie, strony i ustawienia w pliku. Domyślna baza to `catalog.sqlite3`. |
| SQLAlchemy | ORM, czyli warstwa mapująca klasy na tabele. Przez nią układamy zapytania i zapisujemy transakcje. |
| Jinja2 | Składa gotowy HTML na serwerze. `{{ ... }}` wstawia wartość, a `{% ... %}` obsługuje m.in. pętle, warunki i dziedziczenie szablonów. |
| HTML, CSS i Bootstrap 5 | HTML opisuje elementy strony. CSS ustawia ich wygląd. Bootstrap dostarcza m.in. klasy siatki, które dopasowują układ kart do rozmiaru ekranu. |
| LUGX i JavaScript | LUGX nadaje styl publicznej części. Mały skrypt w nagłówku obsługuje rozwijanie menu. Wyszukiwanie i zapis formularzy obsługuje backend. |
| `python-multipart`, `pytest` i `httpx2` | Pierwszy pakiet pozwala odczytać formularze. Dwa pozostałe służą do uruchamiania testów i symulowania żądań HTTP. |

## Gdzie szukać w kodzie

| Plik lub katalog | Co otworzyć i co tam znajdziesz |
| --- | --- |
| [app/main.py](app/main.py) | `create_app()` łączy trasy publiczne, panel gier i panel kategorii. Podpina Jinja2, pliki statyczne i silnik bazy. |
| [app/database.py](app/database.py) | `create_sqlite_engine()` otwiera plik SQLite i ustawia m.in. sprawdzanie kluczy obcych. `get_session()` udostępnia sesję na czas obsługi żądania. |
| [app/models.py](app/models.py) | `Game`, `GameTranslation`, `Category` i pozostałe modele opisują tabele i ich związki. Tu zobaczysz, które dane są wspólne dla gry, a które zależą od języka. |
| [app/public.py](app/public.py) | `home()` obsługuje stronę główną, `catalog()` listę gier, `game_detail()` szczegóły, `contact()` Kontakt, a `page_detail()` podstrony z bazy. `visible_game_translations()` daje wspólny punkt wyjścia dla zapytań o publiczne gry. |
| [app/site.py](app/site.py) | `resolve_language()` wybiera język, `load_nav_pages()` buduje menu z opublikowanych podstron, a `layout_context()` zbiera wspólne dane widoków, np. teksty, menu i ustawienia kontaktowe. |
| [app/admin.py](app/admin.py) | `list_games()` wyświetla listę. `render_game_editor()` buduje formularz. `save_game()` waliduje i zapisuje dodanie albo edycję, a `delete_game()` usuwa grę. |
| [app/admin_categories.py](app/admin_categories.py) | `list_categories()` pobiera kategorie z liczbą przypisanych gier, `save_category()` zapisuje nazwy PL/EN, a `category_deletion_reason()` sprawdza, czy da się usunąć kategorię. |
| [app/admin_text.py](app/admin_text.py) | Teksty interfejsu panelu. Etykieta pola, komunikat po zapisie i nazwa gry pochodzą z różnych miejsc. Nazwa gry to tłumaczenie w bazie. |
| [app/seed.py](app/seed.py) | `seed_demo()` tworzy dane demonstracyjne w pustym katalogu. Polecenie `python -m app.seed` w istniejącym katalogu uzupełnia brakujące ustawienia i „O nas”. |
| [app/templates/](app/templates/) | `base.html` daje nagłówek, menu, przełącznik języka i stopkę. `home.html`, `catalog.html`, `product_details.html`, `contact.html` i `page.html` wypełniają środek. `admin/` zawiera szablony list, formularzy i potwierdzeń. |
| [app/static/](app/static/) | `lugx.css` odpowiada za publiczną oprawę, m.in. baner i karty. `site.css` zawiera podstawowe style oraz style panelu. |
| [tests/test_catalog.py](tests/test_catalog.py) | Testy sprawdzają katalog, wyszukiwanie, języki, kategorie, podstrony i zapis w panelu. Każdy test wymagający bazy korzysta z pliku tymczasowego. |

Gdy chcesz zmienić **które gry się pokazują**, zajrzyj do `catalog()`. Gdy chcesz dodać **pole na karcie**, zacznij od `catalog.html`. Gdy chcesz zmienić **rozmiar lub kolor karty**, szukaj jej klasy w `lugx.css`.

## Jak baza przechowuje jedną grę

- **`games`** ma jeden rekord na grę. Tu są identyfikator, cena, promocja, widoczność i kolejność.
- **`game_translations`** ma po jednym rekordzie na parę gry i języka. Ten sam `game_id` wiąże tytuły **Wiedźmin 3** oraz **The Witcher 3** z jedną grą. Opis jest w tej samej tabeli co tytuł. `languages` przechowuje kody języków.
- **`categories`** opisuje kategorie, a **`category_translations`** ich nazwy w poszczególnych językach. `parent_id` wskazuje kategorię nadrzędną.
- **`game_categories`** łączy gry z kategoriami. Wiedźmin ma jedno przypisanie do „Gier fabularnych” i drugie do „Przygodowych”. Cyberpunk też może być przypisany do „Gier fabularnych”. Na tym polega relacja wiele do wielu.
- **`pages`**, jej tabela tłumaczeń i **`page_templates`** opisują podstrony informacyjne. **`configurations`** przechowuje wspólne ustawienia jako pary klucz i wartość, np. adres e-mail do Kontaktu i stopki.

## Od przycisku Szukaj do Wiedźmina 3

1. Na polskiej stronie wpisujesz `The Witcher` i klikasz **Szukaj**. Formularz w [catalog.html](app/templates/catalog.html) wysyła `GET /catalog?lang=pl&q=The+Witcher`. `+` koduje spację.
2. FastAPI uruchamia [`catalog()`](app/public.py). Przekazuje `pl` jako `requested_language`, a frazę jako `search_query`. `Query(alias="q")` łączy nazwę parametru w adresie z czytelną nazwą w Pythonie.
3. `visible_game_translations(language)` ogranicza wynik do widocznych gier, które mają tłumaczenie po polsku. Warunek wyszukiwania sprawdza, czy **którykolwiek z tytułów tej samej gry** zawiera wpisaną frazę. Pasuje angielski tytuł i dlatego gra trafia do wyniku.
4. Jeśli wybrano kategorię, zapytanie uwzględnia ją i podkategorie. Po filtrach aplikacja liczy wyniki i pobiera maksymalnie osiem pozycji na aktualną stronę.
5. Jinja2 dostaje polskie rekordy w `game_translations`. `catalog.html` tworzy dla nich karty, a `{{ game_translation.name }}` wstawia **Wiedźmin 3**. Po przełączeniu na EN fraza zostaje, a w karcie pojawia się **The Witcher 3**.

**Szukamy po wszystkich tytułach danej gry, a wyświetlamy tytuł w języku strony.**

## Od edycji promocji do zapisu

1. **Edytuj** wysyła `GET /admin/games/{game_id}/edit`. `edit_game()` pobiera grę po ID i przekazuje ją do `render_game_editor()`, które uzupełnia formularz.
2. **Zapisz** wysyła `POST` pod ten sam adres. `update_game()` przekazuje pola i grę do `save_game()`.
3. `save_game()` sprawdza dane. Promocja musi być tańsza od ceny regularnej, wybrane kategorie muszą istnieć, a przynajmniej jedna wersja językowa musi mieć nazwę. Błędy wracają do formularza z komunikatem.
4. `session.commit()` zapisuje cenę, tłumaczenia i przypisania w jednej transakcji. Po sukcesie odpowiedź `303` kieruje na listę gier. Odświeżenie listy wykonuje odczyt. Publiczny katalog przy kolejnym wejściu widzi już zapisaną cenę, także po restarcie na tym samym pliku bazy.

## Co pokazać prowadzącemu

Uruchom aplikację z plikiem `catalog.pokaz.sqlite3`, żeby pokazać dziewięć gier, stronicowanie i podkategorię. Polecenia są w [README](README.md#uruchomienie-bazy-pokazowej).

1. **Strona główna i katalog.** Otwórz drugą stronę katalogu i pokaż **słabagiera5**. Kliknij **Gry fabularne**, żeby pokazać m.in. **Persona 5** z podkategorii **Japońskie RPG**. Wróć do pełnej listy. W PL wyszukaj `The Witcher`, a potem przełącz EN i pokaż tę samą grę z angielską nazwą.
2. **Szczegóły gry.** Pokaż cenę, opis, dwie kategorie Wiedźmina i Cyberpunka w powiązanych grach. Łączy je kategoria gier fabularnych.
3. **Panel.** Zmień promocję Wiedźmina, np. z 69,90 na 59,90. Wróć do szczegółów i pokaż nową kwotę. Jeśli będzie czas, dodaj kategorię PL/EN i przypisz ją do gry.
4. **O nas i Kontakt.** Pokaż treść z bazy i te same dane kontaktowe w stopce. Zarządzanie podstronami i ustawieniami w panelu jest kolejnym etapem. Wygląd publiczny opiera się na LUGX, a najważniejszy punkt pokazu to przepływ danych między panelem a katalogiem.

## Pytania prowadzącego

**Po co SQLAlchemy, skoro mamy SQLite?** SQLite przechowuje dane i wykonuje SQL. SQLAlchemy daje nam klasy `Game` i `Category`, relacje, budowanie zapytań oraz sesję do wspólnego zapisu zmian.

**Czy zmiana języka tłumaczy tekst podczas ładowania?** Przełącznik wybiera istniejący rekord z docelowym językiem. Model obsługuje osobny rekord na język. Formularze zarządzania są obecnie przygotowane dla PL i EN.

**Dlaczego w PL mogę szukać po angielsku?** Warunek wyszukiwania bierze pod uwagę wszystkie tłumaczenia gry. Warunek języka strony ustala, które tłumaczenie trafi do HTML.

**Czy kategoria może trafić do więcej niż jednej gry?** Tak. Każde przypisanie jest osobnym wierszem w `game_categories`. Usunięcie kategorii z panelu jest blokowane, jeśli ma przypisane gry albo podkategorie.

**Co się stanie po ponownym uruchomieniu?** Aplikacja otworzy ten sam plik SQLite i odczyta zapisane zmiany. `create_all()` tworzy brakujące tabele. Dane demonstracyjne dodaje osobne polecenie importu.

**Gdzie działa wyszukiwarka?** W `catalog()` na serwerze. Przeglądarka wysyła frazę w URL, a SQLite filtruje dane. Z serwera wraca gotowa strona HTML.

**Jak panel jest zabezpieczony?** Ten etap przewiduje dostęp lokalny. Kod kontroluje adres klienta, adres żądania i przesłany nagłówek `Origin` przy zapisie. Konta, logowanie i role są do zrobienia.

**Czym różnią się podstrona i miejsce w menu?** `is_published` pozwala otworzyć podstronę. `is_visible` pozwala dodać opublikowaną podstronę do menu. Obecnie strony korzystają z jednego widoku `page.html`, chociaż model przechowuje informację o typie szablonu.

**Po co cena i promocja w katalogu?** Są informacjami widocznymi na kartach i w szczegółach gry. Zakres projektu to prezentacja i zarządzanie treścią katalogu.
```

## 8. Uruchomienie i demonstracja

W katalogu odtworzonej kopii wykonaj import i testy. Usuń ustawienie `CMS_DB_PATH` z bieżącej sesji PowerShella, jeśli ma zostać utworzona domyślna baza tej kopii.

<!-- polecenie: dane-testy -->
```powershell
Remove-Item Env:CMS_DB_PATH -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m app.seed
if ($LASTEXITCODE -ne 0) { throw 'Import danych przerwany.' }
.\.venv\Scripts\python.exe -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Testy nie przeszły.' }
```

Uruchom kopię na porcie `8001`, jeśli pierwotna aplikacja zajmuje `8000`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --reload-dir app --port 8001
```

1. Otwórz [stronę główną](http://127.0.0.1:8001/). Sprawdź sekcję powitalną, wyróżnione gry i kategorie oraz menu z odnośnikiem „O nas”.
2. Otwórz [katalog](http://127.0.0.1:8001/catalog?lang=pl). W świeżej kopii zobaczysz trzy karty. Kliknij Wiedźmina 3, żeby przejść do szczegółów i sekcji powiązanych gier.
3. W katalogu kliknij **Przygodowe**, a potem **Pokaż wszystkie**. Nadal w PL wyszukaj `The Witcher`, a następnie przełącz na EN. Wynik zmieni tytuł z **Wiedźmin 3** na **The Witcher 3**.
4. Otwórz [„O nas”](http://127.0.0.1:8001/pages/about-us?lang=pl) i [Kontakt](http://127.0.0.1:8001/contact?lang=pl). Porównaj dane w stopce z danymi na stronie kontaktowej.
5. W [Panelu CMS](http://127.0.0.1:8001/admin/games) dodaj kategorię PL/EN i przypisz ją do gry z promocją. Sprawdź zapis w katalogu. Po restarcie Uvicorna otwórz tę samą bazę, aby potwierdzić trwałość zmiany.

Skrypt odtwarza kod i domyślne dane testowe. Aby przenieść własne gry, zatrzymaj serwery i skopiuj swój `catalog.sqlite3` do nowego katalogu. Jeśli obie kopie mają działać równolegle, użyj osobnych plików bazy.

Gotową bazę pokazową z dziewięcioma grami przeniesiesz, kopiując `catalog.pokaz.sqlite3` z repozytorium do odtworzonego katalogu. Uruchom ją według [poleceń z README](README.md#uruchomienie-bazy-pokazowej).

## 9. Pokaz i pytania prowadzącego

Katalog, panel i zmiany publiczne pokazujemy razem jako pierwszy inkrement. Mapę kodu, dwa przykłady przepływu danych i gotowy scenariusz znajdziesz w [przewodniku do pierwszego pokazu](PRZEWODNIK_DO_POKAZU.md).

### Co zmienił commit d68e74c

| Obszar | Co dodał kolega |
| --- | --- |
| Część publiczna | Wygląd w stylu LUGX, nową stronę główną z sekcjami wyróżnionymi, siatkę gier, nawigację i stopkę. |
| Katalog | Stronicowanie po osiem gier, uwzględnianie podkategorii przy filtrowaniu oraz odnośniki do szczegółów. Wyszukiwanie w obu językach było już w poprzedniej wersji. |
| Szczegóły i podstrony | Trasę `/games/{game_id}` z ceną, opisem i powiązanymi grami, Kontakt oraz trasę `/pages/{slug}` z demonstracyjną stroną „O nas”. |
| Baza i konfiguracja | Modele podstron, ich tłumaczeń, szablonów i ustawień. Dodał też odczyt języków z bazy i uzupełnianie danych startowych w seederze. |

Panel gier i kategorii, ich tłumaczenia, relacja wielu do wielu i promocje istniały wcześniej. Po pobraniu zmian publiczne trasy przeniesiono do `public.py`, wspólną konfigurację widoków do `site.py`, a `main.py` zostawiono jako punkt startowy aplikacji.

### Wypowiedź na początek

> W projekcie mamy lokalny CMS dwujęzycznego katalogu gier. Katalog pobiera dane z SQLite przez SQLAlchemy, a FastAPI renderuje HTML przez Jinja2. Można wyszukiwać gry po obu wersjach nazwy, filtrować je i otwierać szczegóły. W panelu można zmieniać gry, kategorie, przypisania oraz ceny promocyjne. Kolega dodał publiczną oprawę w stylu LUGX, Kontakt i modele podstron z przykładową stroną „O nas”. Na pokazie zobaczymy zmianę ceny w panelu i jej efekt w publicznym katalogu.

### Co pokazać na ekranie

1. Z domu przejdź do katalogu. Wpisz `The Witcher` przy ustawionym PL i pokaż **Wiedźmin 3**. Przełącz EN i pokaż ten sam wynik pod nazwą **The Witcher 3**.
2. Otwórz tę grę. Pokaż regularną i promocyjną cenę, kategorie oraz **Cyberpunk 2077** w powiązanych, bo te gry mają wspólną kategorię.
3. W panelu zmień promocję na bazie demonstracyjnej, np. z 69,90 na 59,90. Wróć do szczegółów. Wyjaśnij, że po zapisie formularza widok pobiera nową cenę z SQLite.
4. Pokaż „O nas” i Kontakt. Wyjaśnij, że treść „O nas” została zapisana jako podstrona, a Kontakt i stopka odczytują te same ustawienia. Edycja tych danych z panelu należy do kolejnych etapów.

### Od czego zacząć czytanie kodu

1. **Start** · W `main.py` znajdź `create_app()`. Łączy publiczne trasy i dwa routery panelu, podpina szablony i połączenie z bazą.
2. **Odczyt** · W `public.py` otwórz `catalog()`. Czytaj w kolejności parametry adresu, warunki w zapytaniu, stronicowanie, a potem przekazanie `game_translations` do HTML.
3. **Powiązania** · W `models.py` znajdź `Game`, `GameTranslation` i `game_categories`. Prześledź jedną grę z dwoma tłumaczeniami i dwoma kategoriami.
4. **Zapis** · W `admin.py` zacznij od `update_game()`, potem otwórz `save_game()`. Odszukaj walidację, przypisanie pól i `session.commit()`. `admin_categories.py` działa podobnie dla kategorii.
5. **Wygląd i treść** · W `catalog.html` znajdź pętlę po `game_translations`. W `site.py` sprawdź skąd bierze się menu i konfiguracja, a w `base.html` gdzie są używane.

### Pytania, które warto przećwiczyć

**Co się dzieje, gdy wchodzę na `/catalog?lang=pl&q=The+Witcher`?** FastAPI czyta parametry URL. `catalog()` ogranicza wynik do widocznych gier z polskim tłumaczeniem. Osobny warunek wyszukiwania sprawdza dowolne tłumaczenie tytułu tej samej gry. SQLAlchemy wysyła zapytanie do SQLite. Jinja2 wstawia wybrany polski tytuł w kartę HTML.

**Dlaczego są oddzielne tabele tłumaczeń?** Cena, widoczność i przypisania są wspólne dla gry, więc mają jeden rekord w `games`. Para `game_id` i `language_code` wskazuje jeden tytuł i opis w konkretnym języku. Dodanie języka do modelu danych sprowadza się do dodania wierszy. Formularze panelu obecnie obsługują PL i EN.

**Po co `game_categories`?** To tabela łącząca. Każdy wiersz wiąże jedną grę z jedną kategorią. Dwa takie wiersze pozwalają przypisać grę do dwóch kategorii, a tę samą kategorię można przypisać wielu grom. `parent_id` odpowiada osobno za hierarchię kategorii.

**Na czym polega zapis w panelu?** `GET` wyświetla formularz. `POST` przekazuje pola, które aplikacja waliduje, w tym ceny i identyfikatory kategorii. `commit()` zapisuje całą zmianę w jednej transakcji. Po sukcesie odpowiedź 303 przekierowuje na listę, dzięki czemu odświeżenie listy jej nie zapisuje ponownie.

**Dlaczego SQLite i SQLAlchemy?** SQLite pozwala uruchomić projekt lokalnie z jednym plikiem bazy. SQLAlchemy mapuje klasy na tabele i relacje, buduje zapytania i obsługuje sesję oraz transakcje. Ta sama baza zasila panel i widoki publiczne.

**Czym różnią się `is_published` i `is_visible` podstrony?** `is_published` pozwala otworzyć podstronę po adresie. `is_visible` decyduje, które opublikowane podstrony pojawią się w głównym menu. Widoczność gry jest osobnym polem w `games`.

**Czy już można edytować „O nas”, Kontakt i wygląd z panelu?** Panel obsługuje gry i kategorie. „O nas” oraz Kontakt są odczytywane z bazy i inicjalizowane przez `seed.py`. Edytory podstron, ustawień i wyróżnień z poziomu panelu są kolejnym etapem. Obecny schemat przechowuje rodziców kategorii, a zarządzanie hierarchią kategorii przez formularz również jest kolejnym etapem.

**Po co `PageTemplate`?** Tabela daje podstronom odniesienie do typu szablonu. Na tym etapie trasa `page_detail()` renderuje wszystkie podstrony w `page.html`. Edytor i przełączanie layoutu według typu szablonu można zbudować na tym modelu.

**Czy to aplikacja do sprzedaży?** Na tym etapie jest to katalog. Ceny i promocje to informacje wyświetlane przy grze. Kontakt pokazuje dane kontaktowe i odnośniki do telefonu i poczty. Panel jest przeznaczony do pracy lokalnej. Konta, logowanie i role przewidziano na dalszy etap.
