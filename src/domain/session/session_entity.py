from datetime import datetime, timedelta
from typing import Self

from domain.session.session_token_vo import SessionToken
from domain.user.user_id_vo import UserId

SESSION_LIFETIME = timedelta(days=7)


class Session:
    def __init__(self, token_hash: str, user_id: UserId, expires_at: datetime) -> None:
        self._token_hash = token_hash
        self._user_id = user_id
        self._expires_at = expires_at

    @classmethod
    def create(cls, *, token: SessionToken, user_id: UserId, now: datetime) -> Self:
        return cls(token.hash, user_id, now + SESSION_LIFETIME)

    @classmethod
    def restore(cls, *, token_hash: str, user_id: str, expires_at: datetime) -> Self:
        return cls(token_hash, UserId.create(user_id), expires_at)

    def is_expired(self, now: datetime) -> bool:
        return now >= self._expires_at

    @property
    def token_hash(self) -> str:
        return self._token_hash

    @property
    def user_id(self) -> UserId:
        return self._user_id

    @property
    def expires_at(self) -> datetime:
        return self._expires_at
