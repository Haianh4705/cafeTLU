from decimal import Decimal, InvalidOperation

from django.db import connections, transaction
from django.db.models import ProtectedError, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token

from .permissions import IsAdmin, IsManagerOrAdmin
from .serializers import (
    AdminUserSerializer,
    CategorySerializer,
    CloseShiftSerializer,
    MenuItemSerializer,
    OpenShiftSerializer,
    RegisterSerializer,
    ShiftSerializer,
    UserSerializer,
)
from .models import Category, MenuItem, Order, Shift, User


class HealthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connections["default"].cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            return Response(
                {"status": "error", "database": "error"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"status": "ok", "database": "ok"})


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""
        user = User.objects.filter(username=username).first()
        if user is None or not user.check_password(password):
            return Response(
                {"detail": "Sai tên đăng nhập hoặc mật khẩu."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "Tài khoản chưa được duyệt hoặc đã bị khoá."},
                status=status.HTTP_403_FORBIDDEN,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key, "user": UserSerializer(user).data})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class RefreshView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
        return Response({"token": token.key})


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]
    queryset = User.objects.all().order_by("username")
    serializer_class = AdminUserSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.role == User.Role.ADMIN or user.shifts.exists():
            return Response(
                {"detail": "Không xoá được tài khoản ADMIN hoặc tài khoản đã có ca."},
                status=status.HTTP_409_CONFLICT,
            )
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk=None):
        user = self.get_object()
        password = request.data.get("password") or ""
        if len(password) < 8:
            return Response(
                {"password": "Mật khẩu phải có ít nhất 8 ký tự."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(password)
        user.save(update_fields=["password"])
        Token.objects.filter(user=user).delete()
        return Response({"detail": "Đã đặt lại mật khẩu."})


def parse_decimal(value):
    if not value:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsManagerOrAdmin()]
        return [IsAuthenticated()]

    def destroy(self, request, *args, **kwargs):
        category = self.get_object()
        try:
            category.delete()
        except ProtectedError:
            return Response(
                {"detail": "Không xoá được loại còn món."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MenuItemViewSet(viewsets.ModelViewSet):
    serializer_class = MenuItemSerializer

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsManagerOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = MenuItem.objects.select_related("category")
        if self.request.user.role == User.Role.STAFF:
            queryset = queryset.filter(is_active=True)
        params = self.request.query_params
        q = (params.get("q") or "").strip()
        if q:
            queryset = queryset.filter(name__icontains=q)
        category = params.get("category")
        if category:
            try:
                queryset = queryset.filter(category_id=int(category))
            except ValueError:
                pass
        price_min = parse_decimal(params.get("price_min"))
        if price_min is not None:
            queryset = queryset.filter(price__gte=price_min)
        price_max = parse_decimal(params.get("price_max"))
        if price_max is not None:
            queryset = queryset.filter(price__lte=price_max)
        is_active = params.get("is_active")
        if is_active in {"true", "1"}:
            queryset = queryset.filter(is_active=True)
        elif is_active in {"false", "0"}:
            queryset = queryset.filter(is_active=False)
        ordering = params.get("ordering") or "name"
        if ordering not in {"name", "-name", "price", "-price"}:
            ordering = "name"
        return queryset.order_by(ordering, "id")

    def destroy(self, request, *args, **kwargs):
        item = self.get_object()
        item.is_active = False
        item.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class ShiftViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ShiftSerializer
    queryset = Shift.objects.select_related("user")
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [IsManagerOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        shift_status = params.get("status")
        if shift_status in {Shift.Status.OPEN, Shift.Status.CLOSED}:
            queryset = queryset.filter(status=shift_status)
        user_id = params.get("user")
        if user_id:
            try:
                queryset = queryset.filter(user_id=int(user_id))
            except ValueError:
                pass
        return queryset

    @action(detail=False, methods=["get"], url_path="current")
    def current(self, request):
        shift = Shift.objects.filter(
            user=request.user,
            status=Shift.Status.OPEN,
        ).first()
        if shift is None:
            return Response({"shift": None})
        return Response({"shift": ShiftSerializer(shift).data})

    @action(detail=False, methods=["post"], url_path="open")
    def open(self, request):
        serializer = OpenShiftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if Shift.objects.filter(
                user=user,
                status=Shift.Status.OPEN,
            ).exists():
                return Response(
                    {"detail": "Bạn đang có ca mở. Hãy đóng ca trước."},
                    status=status.HTTP_409_CONFLICT,
                )
            shift = Shift.objects.create(
                user=user,
                opening_cash=serializer.validated_data["opening_cash"],
            )
        return Response(
            ShiftSerializer(shift).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="close")
    def close(self, request, pk=None):
        with transaction.atomic():
            shift = get_object_or_404(
                Shift.objects.select_for_update().select_related("user"),
                pk=pk,
            )
            if shift.user_id != request.user.pk and request.user.role != User.Role.ADMIN:
                return Response(
                    {"detail": "Bạn không phải chủ ca."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if shift.status != Shift.Status.OPEN:
                return Response(
                    {"detail": "Ca này đã đóng."},
                    status=status.HTTP_409_CONFLICT,
                )
            serializer = CloseShiftSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            cash_total = shift.orders.filter(
                payment_method=Order.PaymentMethod.CASH,
            ).aggregate(total=Sum("total_amount"))["total"]
            expected_cash = shift.opening_cash + (cash_total or Decimal("0"))
            closing_cash = serializer.validated_data["closing_cash"]
            shift.status = Shift.Status.CLOSED
            shift.closed_at = timezone.now()
            shift.closing_cash = closing_cash
            shift.expected_cash = expected_cash
            shift.cash_difference = closing_cash - expected_cash
            shift.note = serializer.validated_data.get("note", "")
            shift.save()
        return Response(ShiftSerializer(shift).data)
