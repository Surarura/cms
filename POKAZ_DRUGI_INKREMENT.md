# Gaming CMS – drugi inkrement, powtórka przed pokazem

## 1. Co mamy zrobione i co dzisiaj doszło

### Pierwszy inkrement

Mieliśmy już stronę główną, katalog, szczegóły gier, Kontakt i „O nas”. Katalog był dwujęzyczny i miał wyszukiwanie po polskich oraz angielskich nazwach, filtry kategorii, stronicowanie i powiązane gry. Panel pozwalał dodawać, edytować i usuwać gry oraz kategorie, ustawiać promocję, widoczność i kolejność.

### Drugi inkrement

Kolega zintegrował właściwy szablon LUGX, dodał edycję hierarchii kategorii, wyróżnienia na stronie głównej, formatowanie tekstu w opisach i obsługę grafik. Dodał też konta administratorów, logowanie, zmianę i reset hasła, wylogowanie, limit prób logowania oraz zapis informacji o autorze zmian.

Dzisiaj:

- Pobraliśmy zmiany kolegi. W modelu mamy już 11 tabel z raportu, w tym `administrators`.
- Zaktualizowaliśmy bazę pokazową. Plik `catalog.nowy.sqlite3` zawiera dziewięć gier, nowe kolumny audytu i konto demonstracyjne. Zachowaliśmy dane oraz ich identyfikatory.
- Naprawiliśmy przesyłanie grafik. Można je dodawać zarówno do gier, jak i kategorii.
- Dodaliśmy zakładkę **Języki**, w której można utworzyć kolejny język. System kopiuje do niego dotychczasowe tłumaczenia gier, kategorii i podstron, w pierwszej kolejności z angielskiego.
- Rozszerzyliśmy przełączanie języka strony i panelu na dowolny język dodany do bazy. W nagłówku jest jeden dropdown.

Aktualnie baza lokalna ma dziewięć gier, osiem kategorii oraz PL, EN i FR. Interfejs systemu ma na razie etykiety polskie i angielskie. W pozostałych językach etykiety są angielskie, natomiast można tłumaczyć dane gier i kategorii.

### Krótka wypowiedź na początku

> W kolejnym inkremencie rozwinęliśmy CMS o uwierzytelnianie, edycję hierarchii, formatowanie opisów, przesyłanie grafik i zarządzanie językami. Dostosowaliśmy też bazę pokazową do nowej struktury z raportu. Pokażemy, jak dodanie języka i edycja gry w panelu zmieniają zawartość katalogu.

## 2. Technologie i pliki – co musisz rozumieć

| Technologia | Rola w naszym projekcie |
| --- | --- |
| Python | Logika aplikacji, walidacja i zapis danych. |
| FastAPI | Przyjmuje żądania HTTP i wybiera funkcję w zależności od adresu i metody GET/POST. |
| Uvicorn | Uruchamia serwer aplikacji FastAPI. |
| SQLite | Relacyjna baza danych zapisana w jednym pliku. |
| SQLAlchemy | ORM, czyli warstwa mapująca klasy Pythona na tabele oraz budująca zapytania. |
| Jinja2 | Składa HTML na serwerze, wstawiając do szablonu wyniki z bazy. |
| HTML/CSS/Bootstrap/LUGX | Zawartość, wygląd i układ strony. |
| JavaScript | Interakcje w przeglądarce, np. wybór języka i formatowanie opisów. |
| Pillow | Rozpoznawanie i weryfikacja przesyłanych obrazów. |
| Argon2id | Haszowanie i weryfikacja haseł. |

Kiedy wchodzisz na stronę, Uvicorn odbiera żądanie, FastAPI wybiera funkcję, SQLAlchemy pobiera dane z SQLite, Jinja2 składa HTML, a przeglądarka wyświetla go z CSS. Zapis formularza przebiega podobnie, tylko metoda POST przekazuje dane do walidacji i zapisu w bazie.

### Mapa kodu

| Plik | Za co odpowiada |
| --- | --- |
| [app/main.py](app/main.py) | `create_app()` – tworzy aplikację i podłącza wszystkie routery, szablony Jinja2, sesje oraz katalog statyczny. |
| [app/database.py](app/database.py) | `create_sqlite_engine()` otwiera plik SQLite. `get_session()` zapewnia sesję SQLAlchemy dla żądania. |
| [app/models.py](app/models.py) | Opis 11 tabel, pól, kluczy obcych i relacji. `AuditMixin` nadaje modelom wspólne pola autora i czasu. |
| [app/public.py](app/public.py) | Strona główna, `catalog()` – wyszukiwanie, filtry, strony wyników; `game_detail()` – szczegóły i powiązane gry; Kontakt i podstrony. |
| [app/admin.py](app/admin.py) | Wyświetlanie i zapisywanie formularza gry, walidacja, edycja i usuwanie. |
| [app/admin_categories.py](app/admin_categories.py) | Obsługa kategorii, wybór rodzica, sprawdzanie pętli i blokada usunięcia używanej kategorii. |
| [app/admin_languages.py](app/admin_languages.py) | Dodawanie języków i kopiowanie tłumaczeń. |
| [app/auth.py](app/auth.py) | Logowanie, sprawdzanie sesji, wylogowanie, zmiana/reset hasła i limit prób. |
| [app/media.py](app/media.py) | Przesyłanie i usuwanie obrazów, filtrowanie HTML opisów. |
| [app/site.py](app/site.py) | Wybór języka i wspólne dane widoków, np. etykiety, menu oraz konfiguracja. |
| [app/admin_text.py](app/admin_text.py) | Domyślne polskie i angielskie teksty oraz komunikaty panelu. |
| [app/templates/](app/templates/) | `base.html` – wspólny nagłówek i stopka; szablony katalogu i szczegółów; `admin/` – formularze panelu. |
| [app/static/](app/static/) | Gotowe zasoby LUGX, arkusz `lugx-cms.css` i przesłane pliki w `uploads/`. |
| [app/seed.py](app/seed.py) | Tworzenie demonstracyjnego administratora i danych dla świeżej bazy. |

## 3. Najważniejsze mechanizmy krok po kroku

### Baza, identyfikatory i języki

W `games` gra ma jeden rekord, np. ID 1. Cena, widoczność i obraz są wspólne. W `game_translations` są osobne rekordy dla każdego języka:

| game_id | language_code | name |
| --- | --- | --- |
| 1 | pl | Wiedźmin 3 |
| 1 | en | The Witcher 3 |
| 1 | fr | Le Witcher 3 |

Para `game_id` i `language_code` jest kluczem głównym. Z tego wynika, że każda gra może mieć najwyżej jedno tłumaczenie w jednym języku.

Gdy wchodzisz na `/catalog?lang=pl&q=The+Witcher`:

1. `catalog()` z `public.py` odczytuje język PL oraz frazę `search_query`. `q` jest aliasem argumentu wyszukiwania w URL.
2. `visible_game_translations(language)` daje widoczne gry z tłumaczeniem PL.
3. Warunek `Game.translations.any(title_matches)` sprawdza, czy którykolwiek tytuł danej gry pasuje do frazy. Angielskie tłumaczenie ID 1 pasuje, więc polski wiersz zostaje w wynikach.
4. HTML pokazuje nazwę wybranego tłumaczenia.

**Odpowiedź na pokaz:** szukamy po tytułach ze wszystkich języków, a wyświetlamy tłumaczenie zgodne z aktualnym językiem.

Powiązane gry na stronie szczegółów to inne widoczne gry z co najmniej jedną wspólną, bezpośrednio przypisaną kategorią. Maksymalnie pięć.

### Kategorie i podkategorie

`game_categories` jest tabelą łączącą. Para `game_id` i `category_id` oznacza jedno przypisanie. Gra może mieć wiele kategorii, a kategoria wiele gier. SQLAlchemy obsługuje to przez `Game.categories`.

Osobną relacją jest `Category.parent_id`, czyli identyfikator nadrzędnej kategorii. Japońskie RPG może mieć rodzica Gry fabularne. Funkcja `collect_category_tree_ids()` z `public.py` zbiera wybraną kategorię i identyfikatory potomków, więc po kliknięciu Gry fabularne widzimy również Personę 5. `descendant_category_ids()` z `admin_categories.py` pomaga sprawdzić, czy wybór nowego rodzica nie stworzy pętli.

Usuwanie kategorii jest blokowane, gdy ma przypisane gry albo podkategorie. Odpowiada za to `category_deletion_reason()`.

### Dodanie języka – nasze dzisiejsze rozszerzenie

Otwórz `app/admin_languages.py` i zobacz trzy elementy:

- `@router.get("", name="admin_languages")` oraz `list_languages()` wyświetlają listę języków.
- `@router.post("", name="admin_language_create")` oraz `add_language()` odbierają dane formularza.
- `copy_translations()` kopiuje treści dla istniejących gier, kategorii i podstron.

W szablonie `app/templates/admin/languages.html` pola mają nazwy `language_code` i `language_name`. Dzięki temu backend odczytuje je tak:

~~~python
code = str(form.get("language_code", "")).strip().lower()
name = str(form.get("language_name", "")).strip()
~~~

`strip()` usuwa spacje, a `lower()` sprowadza kod do małych liter. Następnie regex sprawdza dwie litery, długość nazwy jest ograniczona do 60 znaków, a `session.get(Language, code)` wykrywa duplikat istniejącego kodu.

Nowy język tworzymy przez `session.add(Language(...))`. `session.flush()` wysyła nowy wpis do bazy w ramach bieżącej transakcji, dzięki czemu tłumaczenia mogą wskazać istniejący kod języka. `copy_translations()` pobiera angielską wersję każdej treści przez `pick_translation(..., "en")` i dopisuje osobny rekord, np. `GameTranslation(language_code=code, ...)`. `session.commit()` kończy transakcję wspólną dla języka i jego tłumaczeń.

**Dlaczego nowy język od razu pojawia się w formularzach?** Te już pobierają języki z bazy funkcją `load_languages()` i tworzą pola za pomocą pętli Jinja2. Nie trzeba dodawać kolejnych pól HTML ręcznie.

**Dlaczego dropdown FR działa?** `resolve_request_language()` ustala język na podstawie parametru `lang` i listy z bazy. `selected_language()` w panelu oraz `auth_lang()` w logowaniu korzystają z tego mechanizmu. W `base.html` pętla tworzy opcje `<select>`, a obsługa zdarzenia `change` otwiera bieżący adres z nowym parametrem. Zdarzenie `pageshow` przywraca opcję zaznaczoną przez serwer również wtedy, gdy przeglądarka cofa lub przywraca stronę z historii. Etykiety panelu pobieramy przez `ADMIN_TEXT.get(lang, ADMIN_TEXT["en"])`. Jeśli nie ma słownika FR, używamy EN. Funkcja `get_config()` odczytuje także angielskie teksty banera, kontaktu i stopki, kiedy dodatkowy język nie ma własnej wartości tych ustawień.

### Zapis gry

GET `/admin/games/{game_id}/edit` uruchamia `edit_game()`. Funkcja pobiera grę po ID i przekazuje ją do szablonu edycji. Zapisz uruchamia POST i `update_game()`, a ta wywołuje `save_game()`.

W `save_game()`:

1. Czytamy pola z formularza i sprawdzamy ceny, długości nazw, przypisania kategorii, kolejność i opis.
2. Ustawiamy właściwości obiektu `Game`, np. `game.price`, `game.promotional_price` i `game.categories`.
3. Edytujemy lub tworzymy kolejne obiekty `GameTranslation` dla języków.
4. Zapisujemy identyfikator autora zmian, wykonujemy `session.commit()`, a potem przekierowujemy na listę.

Promocja musi być tańsza od ceny regularnej. Wartość pusta oznacza brak promocji, więc w bazie kolumna `promotional_price` może mieć NULL. Po ponownym wejściu do katalogu strona czyta aktualny zapis z SQLite.

### Grafiki i naprawa błędu

Formularz gry ma `enctype="multipart/form-data"` oraz pole `image_file`. To pozwala przesłać plik razem z tekstowymi polami.

Wcześniej `read_form()` w `admin.py` wykonywało `return form` wewnątrz `async with`. Po opuszczeniu kontekstu formularz wraz z plikiem został zamknięty. Zamieniliśmy return na yield:

~~~python
async def read_form(request: Request) -> AsyncIterator[FormData]:
    async with request.form(max_files=1, max_part_size=6 * 1024 * 1024) as form:
        yield form
~~~

Teraz plik pozostaje dostępny dla funkcji zapisującej grę. W `media.py` funkcja `save_uploaded_image()` sprawdza rozmiar, używa Pillow do weryfikacji formatu, nadaje plikowi unikalną nazwę i zapisuje go w `app/static/uploads/`. Zwraca względną ścieżkę, np. `uploads/abc.png`. Funkcja zapisu ustawia `game.image_path` albo `category.image_path`. Przy wyświetlaniu `resolve_image_url()` z `site.py` buduje adres spod `/static/`.

**Gdzie grafika?** Na tym komputerze w katalogu statycznym serwera. SQLite zawiera powiązaną ścieżkę. Diagram właśnie tak przewiduje pole `image_path`. Po przeniesieniu bazy na laptopa trzeba zabrać również katalog uploads.

### Formatowanie HTML

W `admin/editor.html` edytor ma `contenteditable="true"`. JavaScript aktualizuje ukryte pole formularza `description_{code}`. Przyciski B, I i lista zapisują formatowanie jako HTML. W `save_game()` opis przechodzi przez `sanitize_description_html()` z `media.py`. Stała `ALLOWED_HTML_TAGS` określa dopuszczalne znaczniki, np. b, strong, i, em, p, ul i li. Parser pomija niedozwolone znaczniki i ich atrybuty.

Po zapisie szablon szczegółów gry wyświetla przechowywaną treść HTML przez `| safe`. Zabezpieczenie działa na etapie zapisu. Dalsza weryfikacja obejmuje wcześniej zaimportowane opisy i nietypowe przypadki HTML.

### Logowanie i audyt

Kolega dodał `Administrator` w `models.py`. Ma ID, e-mail, hash hasła, status aktywności i `session_version`.

W `auth.py` funkcja `login_submit()` odczytuje e-mail i hasło. Wyszukuje administratora w bazie, a `verify_password()` porównuje hasło z haszem Argon2id. Przy poprawnym logowaniu do podpisanej sesji trafiają:

~~~python
request.session["admin_id"] = admin.administrator_id
request.session["session_version"] = admin.session_version
~~~

Routery panelu mają `dependencies=[Depends(require_admin)]`. `require_admin()` sprawdza sesję i zgodność wersji z bazą. Jeśli nie ma aktywnego konta lub wersje są inne, kieruje do logowania. Wylogowanie, zmiana i reset hasła zwiększają wersję sesji w bazie. Stare ciasteczko przestaje przechodzić kontrolę.

Mechanizm limitu prób ma stałe `MAX_FAILED_ATTEMPTS = 3` i `LOCKOUT_WINDOW = timedelta(minutes=30)`. Nieudane próby są przechowywane w pamięci procesu według adresu klienta i e-maila. Reset w tej wersji jest demonstracyjny, z przejściem do zmiany hasła bez e-maila, zgodnie z wymaganiem lokalnego pokazu.

Audyt polega na tym, że `created_by` oraz `updated_by` wskazują ID administratora. Odpowiednie kolumny pochodzą z `AuditMixin`.

## 4. Co może kazać zmienić prowadzący

| Przykładowe polecenie | Gdzie zajrzeć |
| --- | --- |
| „Pokaż cztery gry na stronie” | `app/public.py` – stała `GAMES_PER_PAGE = 8`. Zmień na 4, a liczba stron i limit wyników wyliczą się automatycznie. |
| „Nazwa języka ma być opcjonalna” | `templates/admin/languages.html` – usunięcie `required` z `language_name`. W `admin_languages.py` ustaw domyślną nazwę z kodu, żeby formularz nadal dawał poprawną wartość. |
| „Zwiększ limit długości nazwy gry” | `templates/admin/editor.html` – `maxlength`. W `admin.py` – warunek długości `len(name)`. W `models.py` – `String(60)`. Komunikat błędu jest w `admin_text.py`. Aktualnie formularz ma limit 50, a backend i model 60. |
| „Zmień maksymalny rozmiar obrazka” | `app/media.py` – `MAX_IMAGE_BYTES`; np. 2 * 1024 * 1024. Zaktualizuj również etykietę i komunikat błędu w `admin_text.py`. |
| „Zmień liczbę prób logowania” | `app/auth.py` – `MAX_FAILED_ATTEMPTS`; okres to `LOCKOUT_WINDOW`. |
| „Zmień domyślny język na angielski” | `app/site.py` – `resolve_language()` i ustawienie `default_code`. |
| „Dodaj/usuń dopuszczalny element HTML” | `app/media.py` – `ALLOWED_HTML_TAGS`. Jeśli potrzeba nowego przycisku edytora, `app/templates/admin/editor.html` zawiera toolbar i obsługę poleceń JS. |
| „Ukryj grę lub zmień jej kolejność” | Można to zrobić w panelu. Pola `is_visible` i `display_order` są w modelu `Game`, zapis w `save_game()`, odczyt i sortowanie w `public.py`. |

Najważniejsze, żeby umieć rozróżnić trzy miejsca walidacji: HTML, Python i ograniczenia bazy. Atrybut `required` i `maxlength` działają w przeglądarce. Backend sprawdza otrzymane dane niezależnie od przeglądarki. Typ, klucze i ograniczenia bazy wynikają z modelu.

Przykład opcjonalnej nazwy języka – po usunięciu `required` z pola nazwy można zmienić linię odczytu w `add_language()` na:

~~~python
name = str(form.get("language_name", "")).strip() or code.upper()
~~~

Pusta nazwa dostanie np. DE, a właściwy kod języka nadal musi być poprawny, bo jest kluczem głównym.

## 5. Pokaz bazy w SQLite Web – dokładnie co otworzyć

### Uruchomienie

Przenieś kod projektu, `catalog.nowy.sqlite3` oraz `app/static/uploads/` na laptop. Baza z dziewięcioma grami jest lokalna, ignorowana przez Git, więc samo pobranie repozytorium da wcześniejszą bazę. Środowisko `.venv` utwórz na laptopie dla jego interpretera Pythona i zainstaluj `requirements.txt`.

CMS:

~~~powershell
$env:CMS_DB_PATH = Join-Path (Get-Location).Path 'catalog.nowy.sqlite3'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001
~~~

W drugim PowerShellu:

~~~powershell
.\.venv\Scripts\python.exe -m pip install sqlite-web
.\.venv\Scripts\sqlite_web.exe --read-only catalog.nowy.sqlite3
~~~

Otwórz [CMS](http://127.0.0.1:8001/) i [SQLite Web](http://127.0.0.1:8080/). Instalację sqlite-web wykonujesz raz. Oba serwery zatrzymujesz przez Ctrl+C w ich terminalach.

### Co pokazać i jak to porównać z diagramem

1. **Strona główna SQLite Web.** Pokaż listę 11 tabel. Rozdział 4.3 i rysunek 12 na Overleafie pokazują model relacyjny.
2. **games → Structure.** Pokaż `game_id` jako klucz główny, cenę i promocję, `image_path`, widoczność, wyróżnienie, kolejność oraz pola audytu. Są to pola niezależne od języka. W **Content** pokaż rekord Wiedźmina.
3. **game_translations → Structure.** Pokaż złożony klucz główny z `game_id` i `language_code` oraz dwa klucze obce do games i languages. W **Content** pokaż, że gra ID 1 ma osobne wiersze PL, EN i FR.
4. **languages → Structure i Content.** Pokaż `language_code` jako klucz główny oraz trzy istniejące języki. Po dodaniu DE z panelu odśwież tabelę. Pojawi się rekord DE oraz nowe rekordy w game_translations i category_translations.
5. **game_categories → Structure i Content.** Pokaż dwa klucze obce i złożony klucz. Wiedźmin ma przypisania do dwóch kategorii, a RPG może należeć do wielu gier.
6. **categories → Structure i Content.** Pokaż `parent_id` – klucz obcy do tej samej tabeli. Japońskie RPG ma identyfikator rodzica Gry fabularne.
7. **administrators → Structure.** Pokaż ID administratora, e-mail, `password_hash`, `session_version` oraz `is_active`. Następnie w games pokaż, że `created_by` i `updated_by` wskazują administratora. Przy wylogowaniu wersja sesji wzrasta.
8. **pages, page_templates, page_translations, configurations.** Pokaż pozostałe tabele podstron, szablonów i konfiguracji. Można przejść do „O nas” i Kontaktu, które pobierają dane z bazy.

Raport opisuje 11 tabel. Kod używa nazwy `game_categories` zgodnie z tekstem rozdziału 4.2, a diagram pokazuje wariant `games_categories`. Dodatkowe pole `pages.menu_order` pozwala realizować kolejność w menu. Migracja ujednoliciła nazwę `page_translations` i dodała audyt.

### Trzy zapytania, gdyby prowadzący chciał widzieć dane w SQL

W SQLite Web przejdź do **Query**.

~~~sql
SELECT game_id, language_code, name
FROM game_translations
WHERE game_id = 1;
~~~

Po dodaniu DE widać kolejne tłumaczenie gry, a game_id pozostaje 1.

~~~sql
SELECT g.game_id, t.name, c.category_id, ct.name AS category
FROM games g
JOIN game_translations t ON t.game_id = g.game_id AND t.language_code = 'pl'
JOIN game_categories gc ON gc.game_id = g.game_id
JOIN categories c ON c.category_id = gc.category_id
JOIN category_translations ct ON ct.category_id = c.category_id AND ct.language_code = 'pl'
WHERE g.game_id = 1;
~~~

To pokazuje dwie kategorie Wiedźmina po połączeniu tabel po identyfikatorach.

~~~sql
SELECT game_id, price, image_path, created_by, updated_by
FROM games
WHERE game_id = 1;
~~~

Po przesłaniu grafiki lub zmianie ceny odśwież wynik i pokaż, że zmienił się rekord SQLite.

## 6. Kolejność właściwego pokazu

- Zaloguj się do panelu i pokaż, że adres zarządzania wymaga aktywnej sesji.
- Przejdź do witryny. Pokaż filtrowanie Gry fabularne i Personę 5 przypisaną do Japońskiego RPG.
- Wejdź w edycję gry. Pokaż formatowanie opisu, zapisz i wyświetl szczegóły.
- Dodaj przykładową grafikę. Wróć do szczegółów, a następnie pokaż `image_path` w SQLite Web i katalog uploads.
- Dodaj język DE z nazwą Deutsch. W SQLite Web odśwież languages i game_translations.
- W formularzu Wiedźmina wybierz DE i zmień nazwę na Der Hexer 3. Przełącz nagłówek na DE, wyszukaj The Witcher i pokaż niemiecki tytuł.
- Na koniec w SQLite Web porównaj tabele i klucze z diagramem z Overleafa.

## 7. Co zostało względem Overleafa

Porównanie z aktualnym raportem PDF z 21 listopada. Model ma 11 tabel zgodnie z rozdziałem 4.

| Wymagania | Stan |
| --- | --- |
| FK-1–FK-6 | Działają publiczne widoki, nawigacja, wyszukiwanie, filtry, kontakt i wybór języka. |
| NFK-01–NFK-05 | Szablon jest responsywny, menu wspólne, wybór języka zachowuje kontekst. Pozostaje test wydajności dla 200 gier i popularnych przeglądarek. |
| FAG-01–FAG-04, FAA-02, FAA-03 | Działają logowanie, odmowa dostępu, wylogowanie, zmiana hasła i demonstracyjny reset. |
| FAA-01 | Brakuje dashboardu z licznikami i linkami do funkcji. |
| FAA-04–FAA-07 | Zarządzanie grami, kategoriami, grafikami, promocjami, widocznością, wyróżnieniami i kolejnością działa. |
| FAA-08 | Modele i wyświetlanie podstron są gotowe. Brakuje pełnego zarządzania podstronami, szablonami, hierarchią i publikacją z poziomu panelu. |
| FAA-09 | Sekcja powitalna odczytuje konfigurację, potrzebny jest jeszcze edytor banera. |
| FAA-10 | Dodawanie języków oraz edycja tłumaczeń gier i kategorii działają. Brakuje pełnego zarządzania językami i edytora podstron. |
| FAA-11 | Konfiguracja jest odczytywana z bazy. Zostało zrobienie panelu do centralnej edycji danych kontaktowych, parametrów witryny oraz tłumaczeń całego interfejsu. |
| FAA-012 | Zapisywane są autorzy i daty zmian. Brakuje ich prezentacji w panelu. |
| FAA-013 i NFA-04–NFA-07 | Podstawowa walidacja, komunikaty i trwałość zapisu działają. Potrzeba jeszcze pełnej weryfikacji HTML i innych przypadków błędnych danych. |
| NFA-01–NFA-03 i NFA-08 | Logowanie, hasze Argon2id, wersja sesji i lokalny limit prób działają. Do dopracowania pozostaje konfiguracja tajnego klucza sesji, ograniczenie resetu do trybu demonstracyjnego i trwałość limitu prób. |
| Architektura panelu | Integracja wizualna Tablera pozostaje do realizacji. |

Stary zestaw testów trzeba dostosować do nowych kont, audytu i widoków. Na najbliższy etap warto zostawić tłumaczenia interfejsu na dodatkowe języki oraz zarządzanie podstronami i konfiguracją. Obecny inkrement pokrywa najważniejsze uwagi prowadzącego dotyczące kategorii, grafik, opisów HTML i dodawania języków.
