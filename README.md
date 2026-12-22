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

Tabele powstają przy starcie aplikacji lub przy imporcie. Polecenie `python -m app.seed` wstawia do pustego katalogu trzy gry z kategoriami i tłumaczeniami, domyślną konfigurację, konto demonstracyjne oraz podstronę „O nas”. Jeśli baza ma już aktualny schemat, polecenie uzupełnia brakujące dane startowe. Starsze bazy z inną strukturą wymagają migracji.

### Uruchomienie bazy pokazowej

Plik `catalog.nowy.sqlite3` to lokalna baza pokazowa z dziewięcioma grami po migracji do schematu z tabelą administratorów i audytem. Po instalacji zależności wskaż ten plik przy starcie serwera. Panel zapisuje zmiany do wybranego pliku.

```powershell
$env:CMS_DB_PATH = Join-Path (Get-Location).Path 'catalog.nowy.sqlite3'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001
```

Otwórz [stronę główną bazy pokazowej](http://127.0.0.1:8001/).

Na świeżej kopii repozytorium utwórz bazę z aktualnym schematem przez `app.seed` po ustawieniu `CMS_DB_PATH` na nowy plik. W repozytorium wcześniejsza baza `catalog.pokaz.sqlite3` wymaga migracji do tego schematu.

[Przewodnik do drugiego pokazu](POKAZ_DRUGI_INKREMENT.md) zawiera kolejność prezentacji, mapę kodu, sposób pokazania tabel w SQLite Web oraz porównanie wymagań z raportem.

## Co działa

- Katalog czyta widoczne gry z SQLite przez SQLAlchemy, według kolejności zapisanej w bazie. Wyświetla nazwy, krótkie opisy, ceny i kategorie.
- Kliknięcie kategorii filtruje katalog według niej i jej podkategorii. Wyszukiwarka dopasowuje fragment nazwy zapisanej po polsku lub po angielsku, niezależnie od języka widoku. Katalog pokazuje do ośmiu gier na stronę.
- Rozwijany przełącznik języków zachowuje bieżącą podstronę. Domyślnym językiem jest polski. W danej wersji wyświetlane są gry oraz etykiety kategorii z tłumaczeniem w wybranym języku.
- Wiedźmin 3 należy do kategorii „Gry fabularne” i „Przygodowe”. Kategoria „Gry fabularne” zawiera także Cyberpunk 2077.
- Panel wymaga logowania. Można zarządzać grami, promocjami, wyróżnieniami, grafikami oraz hierarchią kategorii.
- Zakładka **Języki** dodaje wersje językowe i kopiuje istniejące tłumaczenia gier, kategorii i podstron. Interfejs dodatkowych języków korzysta z angielskich etykiet.
- Strona główna pokazuje wyróżnione gry i kategorie. Szczegóły gry pokazują cenę, opis, kategorie i gry o wspólnych kategoriach.
- „O nas” jest podstroną zapisaną w bazie. Kontakt i stopka korzystają z tych samych ustawień kontaktowych z SQLite.
- Widoki publiczne mają oprawę LUGX z lokalnymi plikami szablonu, Bootstrapem 5 i arkuszem `lugx-cms.css`. Gry z pustym polem grafiki wyświetlają graficzne zastępniki.

## Struktura projektu

| Plik | Co w nim zmienisz |
| --- | --- |
| [app/main.py](app/main.py) | Uruchomienie FastAPI, połączenie routerów, konfigurację Jinja2 i adres `/static`. |
| [app/public.py](app/public.py) | Trasy publiczne, filtrowanie, wyszukiwanie i stronicowanie katalogu. |
| [app/site.py](app/site.py) | Domyślne etykiety, wybór języka, pobieranie konfiguracji i budowanie menu podstron. |
| [app/admin.py](app/admin.py) | Listę gier do zarządzania, formularze zapisu, walidację cen i usuwanie gier. |
| [app/admin_categories.py](app/admin_categories.py) | Listę kategorii, zapis ich nazw PL/EN i sprawdzanie powiązań przed usunięciem. |
| [app/admin_languages.py](app/admin_languages.py) | Dodawanie języków i kopiowanie tłumaczeń treści. |
| [app/auth.py](app/auth.py) | Logowanie, wylogowanie, sesje oraz zmianę i reset hasła. |
| [app/media.py](app/media.py) | Przesyłanie grafik i filtrowanie HTML opisów. |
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
| [app/static/lugx-cms.css](app/static/lugx-cms.css) | Dodatkowe style CMS dla układu LUGX, kart, nawigacji i panelu. |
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

Modele obejmują 11 tabel z grami, kategoriami, językami, podstronami, konfiguracją i administratorami. Tabele tłumaczeń mają złożone klucze główne z identyfikatora obiektu i kodu języka. Tabela łącząca ma złożony klucz z identyfikatorów gry i kategorii.

Nazwa `game_categories` pochodzi z rozdziału 4.2 raportu. Diagram używa wariantu `games_categories`. Kolumna `parent_id` pozwala edytować hierarchię i filtrować katalog po kategorii i jej potomkach. Pola `created_by` i `updated_by` wskazują administratora.

Podstrony wykorzystują `pages`, `page_templates` i `page_translations`. `configurations` przechowuje wspólne ustawienia jako pary klucz i wartość. Aktualny panel obejmuje gry, kategorie i dodawanie języków. Edytory podstron, konfiguracji i tłumaczeń interfejsu są kolejnym etapem.

## Testy

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Testy używają osobnych plików SQLite w katalogu tymczasowym. Sprawdzają m.in. oba języki, wyszukiwanie, stronicowanie, filtrowanie z podkategoriami, szczegóły gry, treści kontaktowe z bazy oraz zapis gier i kategorii.

[Przewodnik do pierwszego pokazu](PRZEWODNIK_DO_POKAZU.md) wyjaśnia architekturę, wyszukiwanie i zapis w panelu. Zawiera też scenariusz demonstracji i pytania prowadzącego. Pełny kod i instrukcję instalacji od zera znajdziesz w [krokach odtworzenia projektu](ODTWORZENIE_PROJEKTU.md).
