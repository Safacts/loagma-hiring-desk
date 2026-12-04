from ninja import NinjaAPI, Schema

from django.http import JsonResponse
from django.http import Http404

from recruitment.api import router as recruitment_router
from recruitment.services import DomainError


api = NinjaAPI(
    title="Loagma Hiring Desk API",
    version="0.1.0",
    description=(
        "Local demonstration API for the Loagma hiring administration take-home. "
        "Authentication and production integration are intentionally excluded."
    ),
)
api.add_router("", recruitment_router)


@api.exception_handler(DomainError)
def handle_domain_error(request, exc: DomainError):
    return JsonResponse(
        {"error": {"code": exc.error_code, "message": exc.message}},
        status=exc.status_code,
    )


@api.exception_handler(Http404)
def handle_not_found(request, exc: Http404):
    return JsonResponse(
        {"error": {"code": "not_found", "message": "The requested resource was not found."}},
        status=404,
    )


class HealthResponse(Schema):
    status: str
    service: str


@api.get("/health", response=HealthResponse, tags=["system"])
def health(request) -> HealthResponse:
    return HealthResponse(status="ok", service="loagma-hiring-desk")
