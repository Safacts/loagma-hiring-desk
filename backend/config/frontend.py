from __future__ import annotations

from pathlib import PurePosixPath

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache


@never_cache
def frontend_app(request, frontend_path: str = "") -> HttpResponse:
    """Serve the compiled SPA shell without intercepting APIs or assets."""
    path = PurePosixPath(frontend_path)
    path_text = path.as_posix()
    if path_text == "api" or path_text.startswith("api/"):
        return JsonResponse(
            {"error": {"code": "not_found", "message": "The requested API route was not found."}},
            status=404,
        )
    if path_text == "favicon.svg":
        favicon_path = settings.BASE_DIR / "frontend" / "dist" / "favicon.svg"
        if not favicon_path.is_file():
            raise Http404
        return HttpResponse(favicon_path.read_bytes(), content_type="image/svg+xml")
    if path_text in {"guide", "guide/"}:
        guide_path = settings.BASE_DIR / "docs" / "visual-guide.html"
        if not guide_path.is_file():
            raise Http404("Visual guide not found.")
        return HttpResponse(guide_path.read_text(encoding="utf-8"), content_type="text/html")
    if (
        path_text in {"admin", "static", "media"}
        or path_text.startswith(("admin/", "static/", "media/"))
        or path.suffix
    ):
        raise Http404

    index_path = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if not index_path.is_file():
        raise Http404("The frontend build has not been created yet.")
    return HttpResponse(index_path.read_text(encoding="utf-8"), content_type="text/html")
