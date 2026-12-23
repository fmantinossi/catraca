from sqlalchemy import RowMapping

from domain.user.user_entity import User


class UserMapper:
    @staticmethod
    def to_domain(row: RowMapping) -> User:
        return User.restore(
            user_id=row["id"],
            name=row["name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            created_at=row["created_at"],
        )

    @staticmethod
    def to_row(user: User) -> dict[str, object]:
        return {
            "id": user.id.value,
            "name": user.name,
            "email": user.email.value,
            "password_hash": user.password.value,
            "role": user.role.value,
            "created_at": user.created_at,
        }
