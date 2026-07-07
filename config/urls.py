"""Top-level URL configuration for the blog API project."""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    # Authentication (registration + JWT token endpoints)
    path("api/auth/", include("accounts.urls")),
    # Blog resources (posts, categories, tags, comments)
    path("api/", include("blog.urls")),
    # OpenAPI schema and interactive documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]
