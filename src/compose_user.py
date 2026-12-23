from compose_shared import Shared
from infra.http.middleware.session_middleware import SessionMiddleware
from infra.http.route import HttpRoute
from infra.http.user.authenticate_user_handler import AuthenticateUserHandler
from infra.http.user.end_session_handler import EndSessionHandler
from infra.http.user.register_user_handler import RegisterUserHandler
from infra.http.user.show_login_form_handler import ShowLoginFormHandler
from infra.http.user.show_register_form_handler import ShowRegisterFormHandler
from infra.http.user.user_routes import user_routes
from infra.repository.session.session_sqlalchemy_repository import SessionSqlAlchemyRepository
from infra.repository.user.user_sqlalchemy_repository import UserSqlAlchemyRepository
from usecase.user.authenticate_user_usecase import AuthenticateUserUseCase
from usecase.user.end_session_usecase import EndSessionUseCase
from usecase.user.get_session_user_usecase import GetSessionUserUseCase
from usecase.user.register_user_usecase import RegisterUserUseCase


def compose_session(shared: Shared) -> SessionMiddleware:
    users = UserSqlAlchemyRepository(shared.engine)
    sessions = SessionSqlAlchemyRepository(shared.engine)
    return SessionMiddleware(GetSessionUserUseCase(users, sessions, shared.clock))


def compose_user(shared: Shared) -> list[HttpRoute]:
    users = UserSqlAlchemyRepository(shared.engine)
    sessions = SessionSqlAlchemyRepository(shared.engine)
    register_user = RegisterUserUseCase(shared.unit_of_work, users, sessions, shared.clock)
    authenticate_user = AuthenticateUserUseCase(users, sessions, shared.clock)
    return user_routes(
        show_register_form=ShowRegisterFormHandler(shared.views),
        register_user=RegisterUserHandler(register_user),
        show_login_form=ShowLoginFormHandler(shared.views),
        authenticate_user=AuthenticateUserHandler(authenticate_user),
        end_session=EndSessionHandler(EndSessionUseCase(sessions)),
    )
