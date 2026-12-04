from ninja import NinjaAPI, Schema

from django.http import JsonResponse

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


class HealthResponse(Schema):
    status: str
    service: str


@api.get("/health", response=HealthResponse, tags=["system"])
def health(request) -> HealthResponse:
    return HealthResponse(status="ok", service="loagma-hiring-desk")
