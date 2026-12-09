from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import AppUser, Role


INITIAL_ROLES = (
    ("Сотрудник", "Создаёт инициативы и участвует в обсуждениях."),
    ("Модератор", "Рассматривает инициативы и меняет их статусы."),
)

MODERATOR_EMAIL = "moderator@example.test"


def seed_roles() -> None:
    with Session(engine) as session:
        for name, description in INITIAL_ROLES:
            role = session.scalar(select(Role).where(Role.name == name))
            if role is None:
                session.add(Role(name=name, description=description))

        session.flush()

        moderator_role = session.scalar(
            select(Role).where(Role.name == "Модератор")
        )
        moderator = session.scalar(
            select(AppUser).where(AppUser.email == MODERATOR_EMAIL)
        )

        if moderator is None:
            moderator = AppUser(
                full_name="Тестовый модератор",
                email=MODERATOR_EMAIL,
                role_id=moderator_role.role_id,
            )
            session.add(moderator)

        session.commit()
        session.refresh(moderator)
        print(f"Тестовый модератор: user_id={moderator.user_id}")


if __name__ == "__main__":
    seed_roles()