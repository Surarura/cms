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
