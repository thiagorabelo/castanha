"""URLconf with throwaway routes to exercise the API conventions (contracts/api.md)."""

from django.http import Http404
from django.urls import include, path
from ninja import Schema
from ninja.pagination import paginate

from apps.accounts.models import User
from config.api import create_api
from config.errors import DomainError

api = create_api(urls_namespace="test-api")


class EchoIn(Schema):
    text: str


@api.post("/echo")
def echo(request, data: EchoIn):
    return {"text": data.text}


@api.get("/numbers", response=list[int])
@paginate
def numbers(request):
    return list(range(150))


@api.get("/missing")
def missing(request):
    raise Http404("Maria da Silva")


@api.get("/conflict")
def conflict(request):
    raise DomainError(409, "voting_closed", "A votação está encerrada.")


@api.get("/boom")
def boom(request, text: str = "Título secreto"):
    raise RuntimeError(f"{request.user.email} {text}")


@api.get("/sql-boom")
def sql_boom(request):
    User.objects.create(oidc_sub="x", username="x", full_name="x", email=request.user.email)


urlpatterns = [path("api/v1/", api.urls), path("", include("config.urls"))]
