"""The `/api/v1` instance and its conventions (contracts/api.md)."""

import logging
from functools import wraps

from django.http import Http404, JsonResponse
from django.utils.cache import add_never_cache_headers
from ninja import NinjaAPI
from ninja.errors import AuthenticationError, HttpError, ValidationError
from ninja.security import SessionAuth
from ninja.utils import check_csrf

from config.errors import DomainError

logger = logging.getLogger("apps.api")

NOT_AUTHENTICATED = "Sua sessão terminou ou ainda não foi iniciada. Entre de novo."
NOT_FOUND = "Não encontramos o que você pediu."
CSRF_FAILED = "Não foi possível confirmar a origem do pedido. Recarregue a página e tente de novo."


class CatalogSessionAuth(SessionAuth):
    """Django session + CSRF. An ended session is reported before a CSRF problem (FR-009)."""

    def _get_key(self, request):
        return request.COOKIES.get(self.param_name)

    def authenticate(self, request, key):
        user = super().authenticate(request, key)
        if user and check_csrf(request):
            raise DomainError(403, "csrf_failed", CSRF_FAILED)
        return user


def error_response(status, code, message):
    return JsonResponse({"code": code, "message": message}, status=status)


def api_not_found(request, *args, **kwargs):
    return error_response(404, "not_found", NOT_FOUND)


def _session_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return error_response(401, "not_authenticated", NOT_AUTHENTICATED)
        return view(request, *args, **kwargs)

    return wrapper


class CatalogAPI(NinjaAPI):
    def create_response(self, *args, **kwargs):
        response = super().create_response(*args, **kwargs)
        add_never_cache_headers(response)
        return response


def create_api(**kwargs):
    api = CatalogAPI(
        title="Catálogo de Ideias de Inovação",
        version="1",
        auth=CatalogSessionAuth(),
        docs_url=None,
        docs_decorator=_session_required,
        **kwargs,
    )

    @api.exception_handler(AuthenticationError)
    def not_authenticated(request, exc):
        return error_response(401, "not_authenticated", NOT_AUTHENTICATED)

    @api.exception_handler(DomainError)
    def domain_error(request, exc):
        return error_response(exc.status, exc.code, exc.message)

    @api.exception_handler(Http404)
    def not_found(request, exc):
        return api_not_found(request)

    @api.exception_handler(ValidationError)
    def invalid(request, exc):
        # Field names only: the rejected values may be personal data.
        fields = sorted({str(error["loc"][-1]) for error in exc.errors if error.get("loc")})
        return error_response(422, "validation_error", f"Confira os dados: {', '.join(fields)}.")

    @api.exception_handler(HttpError)
    def http_error(request, exc):
        return error_response(exc.status_code, "invalid_request", "O pedido não pôde ser lido.")

    @api.exception_handler(Exception)
    def unexpected(request, exc):
        logger.error("unhandled error on %s", request.path, exc_info=exc)
        return error_response(
            500, "internal_error", "Algo deu errado do nosso lado. Tente de novo em instantes."
        )

    return api


api = create_api()
api.add_router("", "apps.accounts.api.router")
api.add_router("", "apps.ideas.api.router")
api.add_router("", "apps.attachments.api.router")
api.add_router("", "apps.ai_evaluation.api.router")
api.add_router("", "apps.community.api.router")
api.add_router("", "apps.curation.api.router")
api.add_router("", "apps.dashboard.api.router")
