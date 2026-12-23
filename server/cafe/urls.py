from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CategoryViewSet,
    HealthView,
    LoginView,
    MeView,
    MenuItemViewSet,
    OrderViewSet,
    RefreshView,
    RegisterView,
    ShiftViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="users")
router.register(r"categories", CategoryViewSet, basename="categories")
router.register(r"items", MenuItemViewSet, basename="items")
router.register(r"shifts", ShiftViewSet, basename="shifts")
router.register(r"orders", OrderViewSet, basename="orders")

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("", include(router.urls)),
]
