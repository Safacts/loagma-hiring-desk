from ninja import NinjaAPI, Schema


api = NinjaAPI(
    title="Loagma Hiring Desk API",
    version="0.1.0",
    description=(
        "Local demonstration API for the Loagma hiring administration take-home. "
        "Authentication and production integration are intentionally excluded."
    ),
)


class HealthResponse(Schema):
    status: str
    service: str


@api.get("/health", response=HealthResponse, tags=["system"])
def health(request) -> HealthResponse:
    return HealthResponse(status="ok", service="loagma-hiring-desk")
