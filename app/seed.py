from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import AppUser, Role
from app.security import hash_password


INITIAL_ROLES = (
    ("Сотрудник", "Создаёт инициативы и участвует в обсуждениях."),
    ("Модератор", "Рассматривает инициативы и меняет их статусы."),
)

MODERATOR_EMAIL = "moderator@example.test"


def _prompt_moderator_password() -> str:
    while True:
        password = getpass("Задай пароль тестового модератора (минимум 8 символов): ")
        if len(password) < 8:
            print("Пароль должен содержать не менее 8 символов.")
            continue

        confirmation = getpass("Повтори пароль: ")
        if password != confirmation:
            print("Пароли не совпали. Попробуй ещё раз.")
            continue

        return password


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
            session.flush()

        if moderator.password_hash is None:
            moderator.password_hash = hash_password(_prompt_moderator_password())

        session.commit()
        print(
            "Тестовый модератор готов: "
            f"user_id={moderator.user_id}, email={moderator.email}"
        )


if __name__ == "__main__":
    seed_roles()