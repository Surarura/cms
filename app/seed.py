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
