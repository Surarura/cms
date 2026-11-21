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
