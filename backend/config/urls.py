from django.contrib import admin
from django.urls import path, re_path

from .api import api
from .frontend import frontend_app


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api.urls),
    re_path(r"^(?P<frontend_path>.*)$", frontend_app),
]
