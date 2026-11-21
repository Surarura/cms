# Odtworzenie Gaming CMS od pustego katalogu

Ta instrukcja zawiera kompletny kod aplikacji, szablony HTML, arkusz CSS, zależności i testy. Możesz tworzyć pliki po kolei z bloków w rozdziałach 2–7 albo zapisać całą kopię jednym poleceniem w rozdziale 1. Po imporcie zobaczysz ten sam układ i trzy gry demonstracyjne.

## Spis treści

1. [Pusty katalog i zapis plików](#1-pusty-katalog-i-zapis-plików)
2. [Pliki początkowe i instalacja](#2-pliki-początkowe-i-instalacja)
3. [SQLite, modele i przykładowe gry](#3-sqlite-modele-i-przykładowe-gry)
4. [FastAPI i języki](#4-fastapi-i-języki)
5. [HTML i wygląd krok po kroku](#5-html-i-wygląd-krok-po-kroku)
6. [Zapis gier, promocji i kategorii](#6-zapis-gier-promocji-i-kategorii)
7. [Testy i README](#7-testy-i-readme)
8. [Uruchomienie i demonstracja](#8-uruchomienie-i-demonstracja)
9. [Co powiedzieć prowadzącemu](#9-co-powiedzieć-prowadzącemu)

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
    r" sha256=(?P<digest>[a-f0-9]{64}) -->\n"
    r"(?P<fence>\x60{3,})[a-z0-9]*\n(?P<body>.*?)^(?P=fence)$"
)
matches = re.finditer(pattern, instruction.read_text(encoding="utf-8-sig"), re.M | re.S)
files = {}

for match in matches:
    path = PurePosixPath(match["path"])
    if path.is_absolute() or ".." in path.parts or path in files:
        raise SystemExit(f"Invalid file path: {path}")
    content = match["body"].encode("utf-8")
    if sha256(content).hexdigest() != match["digest"]:
        raise SystemExit(f"Checksum mismatch: {path}")
    files[path] = content

if len(files) != 24:
    raise SystemExit(f"Expected 24 project files, found {len(files)}")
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

<!-- plik: .gitignore sha256=e1bcc04b5b1e8890993c51a25ca969106e6a99b7d885858f8aa47747b00cee90 -->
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
```

### requirements.txt

<!-- plik: requirements.txt sha256=eefe5500e79599be19d74c1a284b664755af596a1213153a90319c121f963372 -->
```text
fastapi>=0.165,<1
SQLAlchemy>=2.0,<2.1
Jinja2>=3.1,<4
python-multipart>=0.0.27,<1
uvicorn>=0.34,<1
```

### requirements-dev.txt

<!-- plik: requirements-dev.txt sha256=7dfdd82ba51570f308a103b95e945ed93e3d733cf2fa283482885ad184e20783 -->
```text
-r requirements.txt
httpx2>=2.16,<3
pytest>=8,<10
```

### app/__init__.py

Utwórz pusty plik `app/__init__.py`, żeby Python traktował `app` jako pakiet.

<!-- plik: app/__init__.py sha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 -->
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
2. W `models.py` odtwórz sześć tabel. `games` ma ceny, kolejność i widoczność. `categories` i `languages` przechowują kategorie i języki. Nazwy i opisy są w `game_translations`, a nazwy kategorii w `category_translations`.
3. Tabela `game_categories` ma klucz złożony z `game_id` i `category_id`. Przypisanie dwóch kategorii to dwa wiersze z tym samym ID gry i różnymi ID kategorii. W Pythonie odpowiada temu lista `Game.categories`.
4. W `seed.py` zapisz trzy gry z tłumaczeniami PL i EN. Wiedźmin 3 ma listę `categories=[rpg, adventure]`. Import działa w jednej transakcji i pomija zapis, jeśli katalog ma już gry lub kategorie.

### app/database.py

<!-- plik: app/database.py sha256=8838daca89a86a49465c23d208659148200c7585ed4252216138b73154ab252f -->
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


engine = create_sqlite_engine(
    Path(os.environ.get("CMS_DB_PATH", PROJECT_DIR / "catalog.sqlite3"))
)


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.db_engine) as session:
        yield session
```

### app/models.py

<!-- plik: app/models.py sha256=f2fe28ffd27d1c93e6206ccbd58c124392cfed509fec7502ea8d4764000418a3 -->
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
```

### app/seed.py

<!-- plik: app/seed.py sha256=b8543df756fa1704d814503f5301f3661c29796e8b5820b1d42b32e2a31e7e62 -->
```python
from decimal import Decimal

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Base, Category, CategoryTranslation, Game, GameTranslation, Language


def seed_demo(db_engine: Engine) -> bool:
    with Session(db_engine) as session, session.begin():
        # Blokada zapisu chroni sprawdzenie pustego katalogu przed równoległym importem.
        session.execute(text("BEGIN IMMEDIATE"))
        Base.metadata.create_all(session.connection())
        if session.scalar(select(Game.game_id).limit(1)) is not None:
            return False
        if session.scalar(select(Category.category_id).limit(1)) is not None:
            return False

        for code, name in (("pl", "Polski"), ("en", "English")):
            if session.get(Language, code) is None:
                session.add(Language(language_code=code, name=name))
        session.flush()

        rpg = Category(
            display_order=1,
            translations=[
                CategoryTranslation(language_code="pl", name="Gry fabularne"),
                CategoryTranslation(language_code="en", name="Role-playing"),
            ],
        )
        adventure = Category(
            display_order=2,
            translations=[
                CategoryTranslation(language_code="pl", name="Przygodowe"),
                CategoryTranslation(language_code="en", name="Adventure"),
            ],
        )
        strategy = Category(
            display_order=3,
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
        print("Zapisano trzy gry demonstracyjne.")
    else:
        print("Katalog zawiera już gry lub kategorie. Pominięto import.")
```

## 4. FastAPI i języki

Zapisz `main.py`. Funkcja `home()` renderuje stronę główną, a `catalog()` pobiera tłumaczenia widocznych gier dla `?lang=pl` albo `?lang=en`. Zapytanie dołącza kategorie, a wynik przekazuje do Jinja2 jako `entries`. Klucze w `COPY` dostarczają nazwy zakładek, przycisków i tekst powitalny.

Filtr `category` sprawdza relację gry z kategorią. Parametr `q` dopasowuje fragment nazwy w dowolnym zapisanym tłumaczeniu gry. Dopasowanie nie ogranicza się do języka widoku, ale wynik nadal korzysta z tłumaczenia dla wybranego języka. Gdy podasz oba parametry, gra musi spełniać oba warunki.

Funkcja `create_app()` podpina adres `/static` do katalogu `app/static/` oraz dodaje trasy publiczne i trasy zarządzania. Na starcie `Base.metadata.create_all()` tworzy brakujące tabele. Do uruchomienia potrzebujesz także `admin.py` z rozdziału 6.

### app/main.py

<!-- plik: app/main.py sha256=32f00d12b38247b82296ea78c8f23a6172368dc374887a1aee895325f858a6c5 -->
```python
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
```

## 5. HTML i wygląd krok po kroku

### 5.1 Wspólny pasek i układ strony

W `base.html` zbuduj nagłówek z trzema grupami. Link **Gaming CMS** jest po lewej. Środkowa nawigacja zawiera **Stronę główną**, **Katalog gier** i lokalnie **Zarządzaj grami**. Osobna grupa po prawej ma **PL** i **EN**. Pod paskiem umieść `<main>` z blokiem Jinja2 `{% block content %}`. Każdy widok wstawia w ten blok własną treść.

W `site.css` ustaw `.header-content` jako flex z `justify-content: space-between`. Grupy linków również używają flexa i mogą zawinąć się na wąskim ekranie. `.page-width` ogranicza elementy do `68rem`, zostawia łącznie `2rem` zapasu po bokach i centruje obszar treści w oknie. Aktywna zakładka ma `aria-current="page"`, a wybrany język `aria-current="true"`. Reguła `.site-header a[aria-current]` pogrubia oba elementy.

Podepnij Bootstrap 5.3.9 oraz lokalny arkusz w `<head>`. Arkusz `site.css` ładuje się drugi. To w nim są kolory, odstępy i układy charakterystyczne dla projektu.

### app/templates/base.html

<!-- plik: app/templates/base.html sha256=2a94f9443b2706b9b0e1df7fcf3d4bd56e342dffced9f0524fae824fd57e70b7 -->
```html
<!doctype html>
<html lang="{{ lang }}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{% block title %}{{ text[page] }} · Gaming CMS{% endblock %}</title>
    <link rel="stylesheet"
          href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/css/bootstrap.min.css"
          integrity="sha384-yEPZ7jP9S0QKiUQ0m3jjsO4ProIW7wvR9gXkI7JOGa2XVsw53Yke2bsdkBbjmmiX"
          crossorigin="anonymous">
    <link rel="stylesheet" href="{{ url_for('static', path='site.css') }}">
</head>
<body>
    {% set nav = site_copy[lang] %}
    <header class="site-header">
        <div class="container page-width header-content">
            <a class="site-brand" href="{{ url_for('home').include_query_params(lang=lang) }}">Gaming CMS</a>
            <nav class="site-nav" aria-label="{{ nav.navigation }}">
                {% set links = [('home', 'home'), ('catalog', 'catalog')] %}
                {% if is_local(request) %}
                    {% set links = links + [('admin_games', 'manage')] %}
                {% endif %}
                {% for target, label in links %}
                    <a href="{{ url_for(target).include_query_params(lang=lang) }}"
                       {% if page == target %}aria-current="page"{% endif %}>{{ nav[label] }}</a>
                {% endfor %}
            </nav>
            <nav class="site-nav" aria-label="{{ nav.language }}">
                {% for code, label in (('pl', 'Polski'), ('en', 'English')) %}
                    <a href="{{ request.url.include_query_params(lang=code) }}"
                       lang="{{ code }}" hreflang="{{ code }}" aria-label="{{ label }}"
                       {% if lang == code %}aria-current="true"{% endif %}>{{ code | upper }}</a>
                {% endfor %}
            </nav>
        </div>
    </header>
    <main class="container page-width">
        {% block section_nav %}{% endblock %}
        {% block content %}{% endblock %}
    </main>
</body>
</html>
```

### 5.2 Blok powitalny na stronie głównej

W `home.html` rozszerz `base.html` i w bloku `content` dodaj `<section class="welcome">`. Wewnątrz umieść tytuł, akapit i przycisk prowadzący do katalogu w wybranym języku. W CSS `.welcome` ma granatowe tło `#242447`, biały tekst, zaokrąglenie `.9rem` i odstępy rosnące z szerokością ekranu dzięki `clamp()`. Jasny przycisk styluje klasa `.browse-link`.

### app/templates/home.html

<!-- plik: app/templates/home.html sha256=18b7c3eccdb8b03c4e3c3af12754f3608a352dbc9311c7f9358c4b540c6564fd -->
```html
{% extends "base.html" %}

{% block content %}
    <section class="welcome">
        <h1>{{ text.catalog }}</h1>
        <p>{{ text.intro }}</p>
        <a class="btn browse-link" href="{{ url_for('catalog').include_query_params(lang=lang) }}">
            {{ text.browse }}
        </a>
    </section>
{% endblock %}
```

### 5.3 Jeden wiersz na grę w katalogu

1. W `catalog.html` dodaj nagłówek, formularz wyszukiwania `GET` i pasek kategorii. Linki wybierają `category`, zachowując `lang` i aktualne `q`. Przycisk **Wszystkie** prowadzi do adresu zawierającego tylko `lang`. Pod filtrami wstaw warunek `{% if entries %}`, kontener `.catalog-list` i pętlę z jednym `<article class="game-row">` na grę.
2. W wierszu zbuduj lewą grupę `.game-details` z nazwą, opisem i etykietami kategorii. Każda etykieta to odnośnik `<a>` z nazwą kategorii w bieżącym języku. Kliknięcie daje ten sam wynik co wybór kategorii z paska nad listą.
3. Po prawej umieść `.game-actions` z ceną i przyciskiem **Edytuj**. Jeśli gra ma promocję, owiń cenę regularną w `<del>`, a promocyjną w `<strong>`. Lokalny przycisk prowadzi do edycji konkretnego `game_id` i zachowuje `lang`. W wersji angielskiej przycisk ma napis **Edit**.
4. W CSS nadaj `.catalog-list` `display: flex`, `flex-direction: column` i `max-width: 58rem`. Dzięki temu gry układają się pionowo z przerwą `.85rem`. Sam `.game-row` ma biały kolor, obramowanie `#dfe0eb` i `flex-wrap: wrap`. Jeśli zabraknie miejsca z prawej, cena i przycisk przejdą pod opis.

### app/templates/catalog.html

<!-- plik: app/templates/catalog.html sha256=6f92bd9b040f0559dcbd4d57b363bcec42f58f09279c6125d554bec5d52d751a -->
```html
{% extends "base.html" %}

{% block content %}
    <h1>{{ text.catalog }}</h1>
    {% set catalog_url = url_for('catalog').include_query_params(lang=lang) %}
    {% set filter_url = catalog_url.include_query_params(q=query) if query else catalog_url %}
    <div class="catalog-filters">
        <form class="catalog-search" action="{{ url_for('catalog') }}" method="get" role="search">
            <input type="hidden" name="lang" value="{{ lang }}">
            {% if selected_category %}
                <input type="hidden" name="category" value="{{ selected_category }}">
            {% endif %}
            <div class="catalog-search-field">
                <label for="game-search">{{ text.search_games }}</label>
                <input id="game-search" name="q" type="search" value="{{ query }}"
                       placeholder="{{ text.search_hint }}">
            </div>
            <button class="manage-button" type="submit">{{ text.search }}</button>
        </form>
        <nav class="category-filters" aria-label="{{ text.categories }}">
            <a href="{{ catalog_url }}"
               {% if not selected_category and not query %}aria-current="true"{% endif %}>{{ text.all }}</a>
            {% for category in categories %}
                <a href="{{ filter_url.include_query_params(category=category.category_id) }}"
                   {% if selected_category == category.category_id %}aria-current="true"{% endif %}>{{ category.name }}</a>
            {% endfor %}
        </nav>
    </div>
    {% if entries %}
        <div class="catalog-list">
            {% for entry in entries %}
                <article class="game-row">
                    <div class="game-details">
                        <h2>{{ entry.name }}</h2>
                        {% if entry.description %}
                            <p>{{ entry.description }}</p>
                        {% endif %}
                        <div class="categories">
                            {% for category in entry.game.categories %}
                                {% for translation in category.translations %}
                                    <a href="{{ filter_url.include_query_params(category=category.category_id) }}">{{ translation.name }}</a>
                                {% endfor %}
                            {% endfor %}
                        </div>
                    </div>
                    <div class="game-actions">
                        <p class="game-price">
                            {% if entry.game.promotional_price is not none %}
                                <del>{{ entry.game.price }} PLN</del>
                                <strong>{{ entry.game.promotional_price }} PLN</strong>
                            {% else %}
                                <strong>{{ entry.game.price }} PLN</strong>
                            {% endif %}
                        </p>
                        {% if is_local(request) %}
                            <a class="manage-button"
                               href="{{ url_for('admin_game_edit', game_id=entry.game_id).include_query_params(lang=lang) }}"
                               aria-label="{{ text.edit_game }} {{ entry.name }}">{{ text.edit_game }}</a>
                        {% endif %}
                    </div>
                </article>
            {% endfor %}
        </div>
    {% else %}
        <p>{{ text.no_results if query or selected_category else text.empty }}</p>
    {% endif %}
{% endblock %}
```

### 5.4 Lista zarządzania i bloki formularza

1. W `admin/base.html` rozszerz wspólny szablon i ustaw tytuł widoku. Menu i przełącznik PL/EN pochodzą z tego samego `base.html` co publiczny katalog. Pod nagłówkiem blok `section_nav` pokazuje zakładki **Gry** i **Kategorie**. Przekaż do szablonów słownik `admin_text` wybrany według `lang`, żeby przetłumaczyć także nagłówki, przyciski i pola formularza.
2. W `admin/games.html` zbuduj wiersz nagłówka z przyciskiem **Dodaj grę** oraz tabelę z kolumnami **Gra**, **Cena**, **Widoczność** i **Akcje**. Kontener `.manage-table` pozwala przewijać tabelę w poziomie na małej szerokości.
3. W `admin/editor.html` dodaj jeden formularz `POST` używany zarówno do dodawania, jak i edycji. Każda grupa pól jest osobnym `<fieldset>`. Bloki w kolejności źródłowej to **Wersja polska**, **Wersja angielska**, **Ceny**, **Kategorie** i **Widoczność w katalogu**. Poniżej siatki jest wiersz z przyciskami **Zapisz grę** i **Anuluj**.
4. W CSS ustaw `.form-grid` jako grid z `repeat(auto-fit, minmax(min(100%, 21rem), 1fr))`. Na typowym ekranie desktopowym mieszczą się dwa bloki obok siebie, a na wąskim ekranie bloki układają się jeden pod drugim. `.manage-form fieldset` nadaje białe tło, obramowanie, odstęp i zaokrąglenie. `.check-field` układa kratkę i etykietę kategorii w jednej linii.
5. W `admin/delete.html` dodaj nazwę gry, przycisk **Usuń grę** i odnośnik **Anuluj**. `.manage-danger` koloruje przycisk potwierdzenia na czerwono.

### app/templates/admin/base.html

<!-- plik: app/templates/admin/base.html sha256=55c5be88471c76b29a5c66c0238da2e396da0cf411db7b587e05eaaf8ae9e7d3 -->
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

<!-- plik: app/templates/admin/games.html sha256=d3a88608aa63930cd2391da26096c936923be1724e8823001342e13aa6be5dc5 -->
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

<!-- plik: app/templates/admin/editor.html sha256=be72a86a9ed19fa898561920d8adfbe3557cb8983bba60c1dd20e096a912a825 -->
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
                           maxlength="50" value="{{ values['name_' ~ code] }}">
                    <label for="description_{{ code }}">{{ admin_text.description }} ({{ code | upper }})</label>
                    <textarea id="description_{{ code }}" name="description_{{ code }}"
                              rows="3">{{ values['description_' ~ code] }}</textarea>
                </fieldset>
            {% endfor %}
            <fieldset>
                <legend>{{ admin_text.prices }}</legend>
                <label for="price">{{ admin_text.regular_price }} (PLN)</label>
                <input id="price" name="price" type="text" inputmode="decimal"
                       required value="{{ values.price }}">
                <label for="promotional_price">{{ admin_text.promotional_price }} (PLN)</label>
                <input id="promotional_price" name="promotional_price" type="text"
                       inputmode="decimal" value="{{ values.promotional_price }}"
                       aria-describedby="promotion-hint">
                <p class="form-hint" id="promotion-hint">
                    {{ admin_text.promotion_hint }}
                </p>
            </fieldset>
            <fieldset>
                <legend>{{ admin_text.categories }}</legend>
                {% for id, label in categories %}
                    <label class="check-field">
                        <input type="checkbox" name="category_ids" value="{{ id }}"
                               {% if id in values.category_ids %}checked{% endif %}>
                        {{ label }}
                    </label>
                {% else %}
                    <p class="form-hint">{{ admin_text.no_categories }}</p>
                {% endfor %}
            </fieldset>
            <fieldset>
                <legend>{{ admin_text.catalog_visibility }}</legend>
                <label class="check-field">
                    <input type="checkbox" name="is_visible" value="true"
                           {% if values.is_visible %}checked{% endif %}>
                    {{ admin_text.show_in_catalog }}
                </label>
                <label for="display_order">{{ admin_text.display_order }}</label>
                <input id="display_order" name="display_order" type="number" step="1"
                       value="{{ values.display_order }}">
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

<!-- plik: app/templates/admin/delete.html sha256=43498f31a6914ce3261f0d847b45bd989c8668d073d8fc39c8f129bff0f2fa7f -->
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

### 5.5 Lista i formularz kategorii

1. W `admin/categories.html` użyj stylu tabeli `.manage-table`. Pokaż nazwę wyłącznie w bieżącym języku, liczbę przypisanych gier oraz odnośniki do edycji i usunięcia.
2. W `admin/category_editor.html` umieść dwa bloki `fieldset` w kontenerze `.form-grid`. Każdy zawiera jedno pole nazwy dla własnego języka. Przyciski zapisu i anulowania używają tych samych stylów co formularz gry.
3. W `admin/category_delete.html` pokaż potwierdzenie z nazwą kategorii. Jeśli kategoria ma gry lub podkategorie, pokaż komunikat zamiast przycisku usuwania.

### app/templates/admin/categories.html

<!-- plik: app/templates/admin/categories.html sha256=370c287026439b8bc950138a8fe1e2d7bc994c2544ff4012df6879be47fde788 -->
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
                    {% for id, name, game_count in categories %}
                        {% set label = name or (admin_text.category ~ ' #' ~ id) %}
                        <tr>
                            <th scope="row">{{ label }}</th>
                            <td>{{ game_count }}</td>
                            <td class="manage-row-actions">
                                <a href="{{ url_for('admin_category_edit', category_id=id).include_query_params(lang=lang) }}"
                                   aria-label="{{ admin_text.edit }} {{ label }}">{{ admin_text.edit }}</a>
                                <a href="{{ url_for('admin_category_confirm_delete', category_id=id).include_query_params(lang=lang) }}"
                                   aria-label="{{ admin_text.delete }} {{ label }}">{{ admin_text.delete }}</a>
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

<!-- plik: app/templates/admin/category_editor.html sha256=89cf35a274487b15b3c006ae1a90f8d85c20a63ab61e50b2949e6688562077a9 -->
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

<!-- plik: app/templates/admin/category_delete.html sha256=d20d850c85458af28e9e4f1746dfe60c7124c15680b818c0d47126bef63cd217 -->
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

### 5.6 Cały arkusz wyglądu

Zapisz poniższy blok w `app/static/site.css`. Początek ustawia tło `#f5f6fb`, tekst `#202137`, czcionkę systemową i szerokość wspólną dla stron. Dalej są reguły dla powitania, katalogu, tabeli i formularza. Żeby szybko pokazać prowadzącemu, jak zmienia się wygląd, edytuj `gap` w `.catalog-list`, odśwież katalog i przywróć wartość `.85rem`.

### app/static/site.css

<!-- plik: app/static/site.css sha256=af6823444ef6db2e9206a550102118b3af66727fd4a2465802fe786e5f021f4a -->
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

<!-- plik: app/admin_text.py sha256=7d18a0dab2f405a5b52163a4a1af5e35275b2756b94aaf8f48a2ba287fcc74e4 -->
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

<!-- plik: app/admin.py sha256=5d0fb41a99ae3d49f9a15e4802df273ca3fa16e3946026f38d5af74fbd27c5a7 -->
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

LANGUAGES = {"pl": "Polski", "en": "English"}
TEXT_FIELDS = (
    "name_pl", "description_pl", "name_en", "description_en",
    "price", "promotional_price", "display_order",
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
    origin = request.headers.get("origin")
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    if request.method == "POST" and origin is not None and origin != own_origin:
        raise HTTPException(403, ADMIN_TEXT[selected_language(request)]["wrong_origin"])


async def read_form(request: Request) -> FormData:
    async with request.form(max_files=0) as data:
        return data


router = APIRouter(
    prefix="/admin/games",
    dependencies=[Depends(require_local)],
    default_response_class=HTMLResponse,
)
DatabaseSession = Annotated[Session, Depends(get_session)]
AdminForm = Annotated[FormData, Depends(read_form)]


def display_name(entry: Game | Category, lang: str, fallback: str) -> str:
    names = {translation.language_code: translation.name for translation in entry.translations}
    other_language = "pl" if lang == "en" else "en"
    return names.get(lang) or names.get(other_language) or fallback


def find_game(request: Request, session: Session, game_id: int) -> Game:
    game = session.get(Game, game_id)
    if game is None:
        raise HTTPException(404, ADMIN_TEXT[selected_language(request)]["not_found"])
    return game


def render(
    request: Request,
    template: str,
    title: str,
    *,
    status_code: int = 200,
    section: str = "games",
    **context,
):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    return request.app.state.templates.TemplateResponse(
        request=request,
        name=f"admin/{template}.html",
        context={
            "lang": lang,
            "page": "admin_games",
            "admin_section": section,
            "admin_text": text,
            "title": text[title],
            **context,
        },
        status_code=status_code,
    )


def back_to_list(request: Request, status: str, route: str = "admin_games") -> RedirectResponse:
    url = request.url_for(route).include_query_params(
        lang=selected_language(request), status=status
    )
    return RedirectResponse(url, status_code=303)


def ensure_languages(session: Session) -> None:
    session.execute(
        insert(Language)
        .values([{"language_code": code, "name": name} for code, name in LANGUAGES.items()])
        .on_conflict_do_nothing(index_elements=[Language.language_code])
    )


def render_editor(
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
        values = dict.fromkeys(TEXT_FIELDS, "")
        values["display_order"] = 0
        values["is_visible"] = True
        values["category_ids"] = set()
        if game is not None:
            values.update(
                price=game.price,
                promotional_price=game.promotional_price if game.promotional_price is not None else "",
                display_order=game.display_order,
                is_visible=game.is_visible,
                category_ids={str(category.category_id) for category in game.categories},
            )
            for translation in game.translations:
                code = translation.language_code
                values[f"name_{code}"] = translation.name
                values[f"description_{code}"] = translation.description
    else:
        values = {key: form.get(key, "") for key in TEXT_FIELDS}
        values["is_visible"] = "is_visible" in form
        values["category_ids"] = set(form.getlist("category_ids"))

    action = (
        request.url_for("admin_game_create")
        if game is None
        else request.url_for("admin_game_update", game_id=game.game_id)
    )
    return render(
        request, "editor", status_code=422 if error else 200,
        title="add_game" if game is None else "edit_game",
        action=action.include_query_params(lang=lang),
        values=values, error=error,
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
        order = int(value)
    except ValueError:
        raise ValueError(text["invalid_order"]) from None
    if not -(2**63) <= order < 2**63:
        raise ValueError(text["order_out_of_range"])
    return order


def save_game(request: Request, session: Session, form: FormData, game: Game | None = None):
    text = ADMIN_TEXT[selected_language(request)]
    fields = {key: str(form.get(key, "")).strip() for key in TEXT_FIELDS}
    category_ids = set(form.getlist("category_ids"))
    categories = session.scalars(select(Category).where(Category.category_id.in_(category_ids))).all()
    try:
        price = parse_price(
            fields["price"], text["invalid_price"].format(label=text["regular_price"])
        )
        promotion = fields["promotional_price"]
        promotional_price = (
            parse_price(promotion, text["invalid_price"].format(label=text["promotional_price"]))
            if promotion
            else None
        )
        if promotional_price is not None and promotional_price >= price:
            raise ValueError(text["promotion_lower"])
        order = parse_display_order(fields["display_order"] or "0", text)
        if category_ids != {str(category.category_id) for category in categories}:
            raise ValueError(text["invalid_categories"])
        for code in LANGUAGES:
            name, description = fields[f"name_{code}"], fields[f"description_{code}"]
            if len(name) > 50:
                raise ValueError(text["name_length"].format(code=code.upper()))
            if description and not name:
                raise ValueError(text["description_needs_name"].format(code=code.upper()))
        if not any(fields[f"name_{code}"] for code in LANGUAGES):
            raise ValueError(text["name_required"])
    except ValueError as error:
        return render_editor(request, session, game, form, str(error))

    is_new = game is None
    ensure_languages(session)
    if game is None:
        game = Game()
        session.add(game)
    game.price = price
    game.promotional_price = promotional_price
    game.display_order = order
    game.is_visible = "is_visible" in form
    game.categories = categories

    translations = {translation.language_code: translation for translation in game.translations}
    for code in LANGUAGES:
        name, description = fields[f"name_{code}"], fields[f"description_{code}"]
        existing = translations.get(code)
        if name:
            if existing is None:
                game.translations.append(
                    GameTranslation(language_code=code, name=name, description=description)
                )
            else:
                existing.name = name
                existing.description = description
        elif existing is not None:
            game.translations.remove(existing)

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
    return render(
        request, "games", title="manage_games",
        message=text[status] if status in SAVED_STATUSES else None,
        games=[(game, display_name(game, lang, f"{text['game']} #{game.game_id}")) for game in games],
    )


@router.get("/new", name="admin_game_new")
def new_game(request: Request, session: DatabaseSession):
    return render_editor(request, session)


@router.post("/new", name="admin_game_create")
def create_game(request: Request, session: DatabaseSession, form: AdminForm):
    return save_game(request, session, form)


@router.get("/{game_id}/edit", name="admin_game_edit")
def edit_game(request: Request, session: DatabaseSession, game_id: int):
    return render_editor(request, session, find_game(request, session, game_id))


@router.post("/{game_id}/edit", name="admin_game_update")
def update_game(request: Request, session: DatabaseSession, game_id: int, form: AdminForm):
    return save_game(request, session, form, find_game(request, session, game_id))


@router.get("/{game_id}/delete", name="admin_game_confirm_delete")
def confirm_delete(request: Request, session: DatabaseSession, game_id: int):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    game = find_game(request, session, game_id)
    return render(
        request, "delete", title="delete_game", game=game,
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

<!-- plik: app/admin_categories.py sha256=c13bc1f5e2240498deb80ce8693f614bf0f4c118f0a3466b4304697e149004d5 -->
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
    render,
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
    return render(
        request,
        "category_editor",
        title="add_category" if category is None else "edit_category",
        section="categories",
        status_code=422 if error else 200,
        action=action.include_query_params(lang=selected_language(request)),
        names=names,
        error=error,
    )


def save_category(
    request: Request, session: Session, form: FormData, category: Category | None = None
):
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
    translations = {item.language_code: item for item in category.translations}
    for code, name in names.items():
        if code in translations:
            translations[code].name = name
        else:
            category.translations.append(CategoryTranslation(language_code=code, name=name))
    session.commit()
    return back_to_list(request, "created" if is_new else "updated", route="admin_categories")


def deletion_block(session: Session, category_id: int) -> str | None:
    assigned_game = select(game_categories.c.game_id).where(
        game_categories.c.category_id == category_id
    ).exists()
    subcategory = select(Category.category_id).where(Category.parent_id == category_id).exists()
    has_games, has_children = session.execute(select(assigned_game, subcategory)).one()
    if has_games:
        return "category_has_games"
    if has_children:
        return "category_has_children"
    return None


def category_delete_page(
    request: Request, category: Category, reason: str | None = None, status_code: int = 200
):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    return render(
        request,
        "category_delete",
        title="delete_category",
        section="categories",
        status_code=status_code,
        category_id=category.category_id,
        category_name=display_name(category, lang, f"{text['category']} #{category.category_id}"),
        error=text[reason] if reason else None,
    )


@router.get("", name="admin_categories")
def list_categories(request: Request, session: DatabaseSession, status: str = ""):
    lang = selected_language(request)
    text = ADMIN_TEXT[lang]
    game_count = (
        select(func.count())
        .where(game_categories.c.category_id == Category.category_id)
        .scalar_subquery()
    )
    rows = session.execute(
        select(Category.category_id, CategoryTranslation.name, game_count)
        .outerjoin(Category.translations.and_(CategoryTranslation.language_code == lang))
        .order_by(Category.display_order, Category.category_id)
    ).all()
    return render(
        request,
        "categories",
        title="categories",
        section="categories",
        message=text[f"category_{status}"] if status in SAVED_STATUSES else None,
        categories=rows,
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
    return category_delete_page(request, category, deletion_block(session, category_id))


@router.post("/{category_id}/delete", name="admin_category_delete")
def delete_category(request: Request, session: DatabaseSession, category_id: int):
    category = find_category(request, session, category_id)
    reason = deletion_block(session, category_id)
    if reason:
        return category_delete_page(request, category, reason, status_code=409)
    session.delete(category)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        reason = deletion_block(session, category_id) or "category_delete_conflict"
        return category_delete_page(request, category, reason, status_code=409)
    return back_to_list(request, "deleted", route="admin_categories")
```

## 7. Testy i README

Utwórz `tests/test_catalog.py`. Testy sprawdzają SSR, filtrowanie kategorii, wyszukiwanie między językami, promocje, edycję gier i kategorii, przypisania N:M oraz blokadę usunięcia używanej kategorii. Korzystają z tymczasowych plików SQLite.

### tests/test_catalog.py

<!-- plik: tests/test_catalog.py sha256=b773f3368e6cac0cf271835faa6c0fd493a1b49a38336b4dec517081d3896915 -->
```python
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import create_sqlite_engine
from app.main import create_app
from app.models import Category, CategoryTranslation, Game, GameTranslation, game_categories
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

    assert "Zarządzaj grami" in admin_client.get("/catalog").text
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
    assert "<strong>29.90 PLN</strong>" in pl_catalog
    assert "<strong>29.90 PLN</strong>" in en_catalog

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
    assert "<strong>0.00 PLN</strong>" in admin_client.get("/catalog?lang=pl").text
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
        assert 'aria-current="page">Manage games</a>' in response.text
        assert f'href="http://127.0.0.1:8000{path}?lang=pl"' in response.text

    response = admin_client.post(
        f"{edit_path}?lang=en", data={**game_fields, "promotional_price": "50"}
    )
    assert response.status_code == 422
    assert "The promotional price must be lower than the regular price." in response.text
    assert 'value="Sygnał północy"' in response.text
    assert admin_client.get("/admin/games/999/edit?lang=en").json()["detail"] == "Game not found."


def test_catalog_rows_link_to_local_game_editor(client, admin_client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        game_id = session.scalar(
            select(GameTranslation.game_id).where(GameTranslation.name == "The Witcher 3")
        )

    local_catalog = admin_client.get("/catalog?lang=en").text
    assert '<div class="catalog-list">' in local_catalog
    assert local_catalog.count('<article class="game-row">') == 3
    assert f'/admin/games/{game_id}/edit?lang=en' in local_catalog
    assert 'aria-label="Edit The Witcher 3"' in local_catalog
    assert admin_client.get(f"/admin/games/{game_id}/edit?lang=en").status_code == 200
    assert "/admin/games" not in client.get("/catalog?lang=en").text


def test_catalog_filters_category_and_all_resets_it(client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        category_id = session.scalar(
            select(CategoryTranslation.category_id).where(CategoryTranslation.name == "Adventure")
        )

    catalog = client.get("/catalog").text
    assert f'href="http://testserver/catalog?lang=pl&amp;category={category_id}">Przygodowe</a>' in catalog
    filtered = client.get("/catalog", params={"category": category_id})
    assert filtered.status_code == 200
    assert filtered.text.count('<article class="game-row">') == 1
    assert "<h2>Wiedźmin 3</h2>" in filtered.text
    assert f'href="http://testserver/catalog?category={category_id}&amp;lang=en"' in filtered.text
    assert 'href="http://testserver/catalog?lang=pl"' in filtered.text
    assert client.get("/catalog?lang=pl").text.count('<article class="game-row">') == 3


@pytest.mark.parametrize(
    ("lang", "query", "title"),
    [("pl", "THE Witcher", "Wiedźmin 3"), ("en", " WIEDŹMIN ", "The Witcher 3")],
)
def test_catalog_searches_both_language_names(client, db_engine, lang, query, title):
    assert seed_demo(db_engine)
    response = client.get("/catalog", params={"lang": lang, "q": query})

    assert response.status_code == 200
    assert response.text.count('<article class="game-row">') == 1
    assert f"<h2>{title}</h2>" in response.text


def test_catalog_combines_search_and_category_and_treats_search_as_literal(client, db_engine):
    assert seed_demo(db_engine)
    with Session(db_engine) as session:
        category_id = session.scalar(
            select(CategoryTranslation.category_id).where(CategoryTranslation.name == "Adventure")
        )

    matching = client.get("/catalog", params={"lang": "en", "q": "Wiedźmin", "category": category_id})
    assert "<h2>The Witcher 3</h2>" in matching.text
    assert f'name="category" value="{category_id}"' in matching.text
    assert "q=Wied%C5%BAmin&amp;category=" in matching.text

    for query in ("Cyberpunk", "%"):
        params = {"lang": "en", "q": query}
        if query == "Cyberpunk":
            params["category"] = category_id
        response = client.get("/catalog", params=params)
        assert "No games match your filters." in response.text
        assert '<article class="game-row">' not in response.text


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

<!-- plik: README.md sha256=fa7a2993760d60dd6355966f1a634dd21ab1e9ef2473c8389cc74ec02b109a87 -->
````markdown
# Gaming CMS

Pierwszy etap projektu semestralnego. Część publiczna zawiera stronę główną i katalog gier renderowany po stronie serwera przez FastAPI i Jinja2.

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
- [Zarządzanie grami](http://127.0.0.1:8000/admin/games)
- [Zarządzanie kategoriami](http://127.0.0.1:8000/admin/categories)

Domyślna lokalizacja bazy to `catalog.sqlite3` w katalogu projektu. Dodawanie, edycja i usuwanie zapisują w nim zmiany, które zobaczysz również po ponownym uruchomieniu serwera. Plik jest ignorowany przez Git. Możesz wskazać inny plik zmienną środowiskową `CMS_DB_PATH`. Ustaw ją przed importem i startem serwera.

Tabele powstają przy starcie aplikacji lub przy imporcie. Polecenie `python -m app.seed` wstawia trzy gry, kategorie i tłumaczenia do pustego katalogu. Kolejne uruchomienie pomija import, jeśli baza zawiera już gry lub kategorie. Bez importu katalog pokazuje komunikat o braku gier.

## Co działa

- Katalog czyta widoczne gry z SQLite przez SQLAlchemy, według kolejności zapisanej w bazie. Wyświetla nazwy, krótkie opisy, ceny i kategorie.
- Kliknięcie kategorii filtruje katalog. Wyszukiwarka dopasowuje fragment nazwy zapisanej po polsku lub po angielsku, niezależnie od języka widoku.
- Przełącznik PL/EN zachowuje bieżącą podstronę. Domyślnym językiem jest polski. W danej wersji wyświetlane są gry oraz etykiety kategorii z tłumaczeniem w wybranym języku.
- Wiedźmin 3 należy do kategorii „Gry fabularne” i „Przygodowe”. Kategoria „Gry fabularne” zawiera także Cyberpunk 2077.
- Lokalny ekran zarządzania grami umożliwia dodawanie, edycję i usuwanie gier oraz ustawianie cen promocyjnych.
- W panelu można dodawać i edytować kategorie z nazwami PL/EN, przypisywać je do gier oraz usuwać nieużywane kategorie.
- Widoki mają tymczasowy układ z lokalnym arkuszem CSS i Bootstrapem 5 ładowanym z CDN. Katalog i przełącznik języka działają także bez dostępu do CDN. Integracja plików LUGX Gaming nastąpi w kolejnym etapie.

## Struktura projektu

| Plik | Co w nim zmienisz |
| --- | --- |
| [app/main.py](app/main.py) | Adresy stron (`/` i `/catalog`), filtrowanie, wyszukiwanie oraz teksty interfejsu w słowniku `COPY` dla PL i EN. |
| [app/admin.py](app/admin.py) | Listę gier do zarządzania, formularze zapisu, walidację cen i usuwanie gier. |
| [app/admin_categories.py](app/admin_categories.py) | Listę kategorii, zapis ich nazw PL/EN i sprawdzanie powiązań przed usunięciem. |
| [app/admin_text.py](app/admin_text.py) | Tłumaczenia panelu zarządzania, formularzy, komunikatów i błędów walidacji. |
| [app/database.py](app/database.py) | Lokalizację pliku SQLite, konfigurację połączenia i sesje używane w żądaniach. |
| [app/models.py](app/models.py) | Tabele, kolumny i relacje, np. `Game.categories` i `Game.translations`. |
| [app/seed.py](app/seed.py) | Przykładowe gry, kategorie i tłumaczenia ładowane przy pierwszym imporcie do pustej bazy. |
| [app/templates/base.html](app/templates/base.html) | Wspólny układ stron, nazwę witryny, menu, przełącznik języka i odnośnik do arkusza CSS. |
| [app/templates/home.html](app/templates/home.html) | Treść i sekcje strony głównej. |
| [app/templates/catalog.html](app/templates/catalog.html) | Pionową listę i elementy poszczególnych wierszy gier. |
| [app/templates/admin/](app/templates/admin/) | Widoki zarządzania grami i kategoriami, w tym formularze i potwierdzenia usunięcia. |
| [app/static/site.css](app/static/site.css) | Kolory, odstępy, wygląd wierszy i układ na mniejszych ekranach. |
| [tests/test_catalog.py](tests/test_catalog.py) | Testy katalogu, zapisu danych i wersji językowych. |

Po wejściu na `/catalog?lang=pl` funkcja `catalog()` z `main.py` pobiera z SQLite widoczne gry z polskim tłumaczeniem. Przekazuje listę jako `entries` do `catalog.html`. Pętla `{% for entry in entries %}` tworzy po jednym wierszu dla każdej gry, a `base.html` dodaje wspólny nagłówek i nawigację.

## Filtrowanie i wyszukiwanie w katalogu

1. Kliknij kategorię nad listą albo etykietę przy grze, żeby zobaczyć tylko gry z tej kategorii.
2. W polu wyszukiwania wpisz fragment polskiej albo angielskiej nazwy. Przykładowo wyszukanie `The Witcher` w widoku PL pokaże **Wiedźmina 3**. Wyszukiwanie ignoruje wielkość liter.
3. Możesz używać obu filtrów naraz. Przełącznik PL/EN zachowuje kategorię i frazę, a tytuły i etykiety pokazuje w wybranym języku. Przycisk **Wszystkie** usuwa oba filtry.

## Zarządzanie grami w przeglądarce

W lokalnej nawigacji wybierz **Zarządzaj grami**. Ekran jest dostępny z komputera, na którym działa serwer. Korzysta z tego samego nagłówka co część publiczna. Przełącznik PL/EN zachowuje bieżący widok oraz zmienia język tabeli, formularzy, komunikatów i etykiet.

1. Kliknij **Dodaj grę**. Wpisz nazwę w co najmniej jednym języku, podaj cenę regularną, wybierz kategorie i zapisz. Nazwa danego języka włącza grę w odpowiedniej wersji katalogu, jeśli zaznaczono widoczność.
2. Wybierz **Edytuj** z listy zarządzania lub bezpośrednio z wiersza gry w lokalnym katalogu. Wpisz cenę promocyjną niższą od regularnej, np. `29,90`, i zapisz. Aby zakończyć promocję, wyczyść pole ceny promocyjnej i zapisz ponownie.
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

- **Nagłówek i menu na każdej stronie.** Edytuj element `<header>` w `base.html`. Sekcję wspólną, np. stopkę, umieść w tym pliku pod `</main>`.
- **Elementy strony głównej.** W `home.html` dodawaj, przenoś i usuwaj elementy wewnątrz `{% block content %}`. Aby zmienić tekst powitalny, edytuj klucz `"intro"` w obu wersjach słownika `COPY` w `main.py`.
- **Zawartość wiersza gry.** W `catalog.html` edytuj element `<article class="game-row">`. Aby ukryć opis, usuń blok `{% if entry.description %}` razem z jego zawartością i `{% endif %}`. Cena i odnośnik do edycji znajdują się w `.game-actions`.
- **Kolory i układ.** W `site.css` zmień np. `background` w `.welcome`, aby zmienić tło sekcji powitalnej, lub `gap` w `.catalog-list`, aby zwiększyć odstęp między wierszami.
- **Obrazki i inne pliki statyczne.** Dodaj plik pod `app/static/` i podłącz go w szablonie przez `url_for('static', path='images/logo.png')`, jeśli leży w `app/static/images/logo.png`.

W szablonach zapis `{{ ... }}` wstawia wartość danych, a `{% ... %}` steruje renderowaniem, np. rozpoczyna pętlę lub warunek. Jeśli dodajesz nową etykietę interfejsu, dopisz jej klucz w `COPY["pl"]` i `COPY["en"]`, a w HTML użyj np. `{{ text.about }}`. Po zapisaniu zmian odśwież stronę. Jeśli przeglądarka pokazuje poprzedni CSS, użyj **Ctrl+F5**.

## Model danych

Checkpoint obejmuje `games`, `categories`, `languages`, `game_translations`, `category_translations` i `game_categories`. Tabele tłumaczeń mają złożone klucze główne z identyfikatora obiektu i kodu języka. Tabela łącząca ma złożony klucz z identyfikatorów gry i kategorii.

Nazwa `game_categories` pochodzi z rozdziału 4.2 raportu. Diagram relacyjny używa wariantu `games_categories`. Powiązania audytowe `created_by` i `updated_by` zostaną dodane wraz z tabelą administratorów. Hierarchia kategorii ma kolumnę `parent_id`. Jej obsługa w widokach i panelu należy do późniejszych etapów.

## Testy

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Testy używają osobnych plików SQLite w katalogu tymczasowym. Sprawdzają przełączanie języka, filtrowanie kategorii, wyszukiwanie po nazwach PL i EN, zapis i usuwanie gier oraz kategorii, przypisania N:M i obsługę promocji.

[Kroki odtworzenia projektu](ODTWORZENIE_PROJEKTU.md) opisują kolejność prac i scenariusz demonstracji.
````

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

1. Otwórz [stronę główną](http://127.0.0.1:8001/). Sprawdź granatowy blok powitalny i pasek nawigacji.
2. Otwórz [katalog](http://127.0.0.1:8001/catalog?lang=pl). Powinny być trzy białe wiersze, jeden pod drugim. Wiedźmin 3 ma dwie etykiety kategorii, przekreśloną cenę regularną, cenę promocyjną i przycisk **Edytuj**.
3. Kliknij **Przygodowe** i sprawdź, że lista pokazuje Wiedźmina 3. Kliknij **Wszystkie**, aby ją zresetować. Nadal w PL wyszukaj `The Witcher`, a potem przełącz na EN. Ten sam wynik powinien zmienić tytuł z **Wiedźmin 3** na **The Witcher 3**.
4. W [Zarządzaj grami](http://127.0.0.1:8001/admin/games) przejdź do **Kategorii** i dodaj kategorię testową w PL i EN. Przejdź do **Gier**, dodaj grę testową z tą kategorią i jedną istniejącą kategorią, a potem ustaw promocję.
5. Zatrzymaj Uvicorna przez **Ctrl+C**, uruchom ponownie i sprawdź grę, etykiety kategorii i promocję w katalogu. Sprawdź blokadę usunięcia używanej kategorii. Usuń grę testową, a potem kategorię testową.

Skrypt odtwarza kod i domyślne dane testowe. Aby przenieść własne gry, zatrzymaj serwery i skopiuj swój `catalog.sqlite3` do nowego katalogu. Jeśli obie kopie mają działać równolegle, użyj osobnych plików bazy.

## 9. Co powiedzieć prowadzącemu

> Mamy działający lokalny CMS z katalogiem gier po polsku i po angielsku. Katalog można filtrować według kategorii i przeszukiwać po nazwach z obu języków. Z panelu dodajemy, edytujemy i usuwamy gry oraz kategorie. Gra może należeć do kilku kategorii i mieć cenę promocyjną. Zmiany zapisują się w SQLite i widać je po ponownym uruchomieniu. Obecny wygląd to tymczasowy widok przygotowany z pomocą AI w HTML, CSS i Bootstrapie. Szablony LUGX Gaming i Tabler podepniemy w kolejnych etapach.

Do krótkiej demonstracji dodaj kategorię PL/EN, przypisz ją do gry i ustaw promocję. W katalogu kliknij kategorię, a następnie wyszukaj angielską nazwę w trybie PL. Przełącz na EN, aby pokazać ten sam wynik w drugim języku.
