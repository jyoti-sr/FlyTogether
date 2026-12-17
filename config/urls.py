from django.contrib import admin
from django.urls import include, path
from journeys import views as journey_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/register/", journey_views.register, name="register"),
    path("accounts/logout/", journey_views.logout_user, name="logout"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("journeys.urls")),
    path("", include(("journeys.urls", "connections"), namespace="connections")),
]
