from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuditLogViewSet,
    CategoryViewSet,
    HealthView,
    IngredientViewSet,
    LoginView,
    MeView,
    MenuItemViewSet,
    OrderViewSet,
    RefreshView,
    RegisterView,
    ReportViewSet,
    ShiftViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="users")
router.register(r"categories", CategoryViewSet, basename="categories")
router.register(r"items", MenuItemViewSet, basename="items")
router.register(r"shifts", ShiftViewSet, basename="shifts")
router.register(r"orders", OrderViewSet, basename="orders")
router.register(r"ingredients", IngredientViewSet, basename="ingredients")
router.register(r"audit-logs", AuditLogViewSet, basename="audit-logs")
router.register(r"reports", ReportViewSet, basename="reports")

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("", include(router.urls)),
]
