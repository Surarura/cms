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
