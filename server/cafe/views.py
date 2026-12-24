from decimal import Decimal, InvalidOperation
from io import BytesIO

from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, connections, transaction
from django.db.models import ProtectedError, Sum
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token

from .audit import log_action
from .permissions import IsAdmin, IsManagerOrAdmin, IsStaff
from .serializers import (
    AdminUserSerializer,
    AuditLogSerializer,
    CategorySerializer,
    CloseShiftSerializer,
    IngredientSerializer,
    MenuItemSerializer,
    OpenShiftSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    RegisterSerializer,
    ShiftSerializer,
    StockAdjustSerializer,
    StockMovementSerializer,
    UserSerializer,
)
from .models import (
    AuditLog,
    Category,
    Ingredient,
    MenuItem,
    Order,
    OrderItem,
    Shift,
    StockMovement,
    User,
)
from .reports import (
    build_workbook,
    by_category_data,
    daily_data,
    get_date_range,
    get_orders,
    summary_data,
    top_items_data,
)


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


LOGIN_MAX_FAILURES = 5
LOGIN_LOCK_SECONDS = 300


def record_login_failure(key):
    if not cache.add(key, 1, LOGIN_LOCK_SECONDS):
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, LOGIN_LOCK_SECONDS)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        raw_username = data.get("username")
        raw_password = data.get("password")
        username = raw_username.strip() if isinstance(raw_username, str) else ""
        password = raw_password if isinstance(raw_password, str) else ""
        user = User.objects.filter(username__iexact=username).first()
        if user is not None:
            failure_key = f"login_failed:user:{user.pk}"
        elif username:
            failure_key = f"login_failed:name:{username.casefold()}"
        else:
            failure_key = None
        if failure_key and cache.get(failure_key, 0) >= LOGIN_MAX_FAILURES:
            return Response(
                {"detail": "Đăng nhập sai quá nhiều lần. Thử lại sau ít phút."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if user is None or not user.check_password(password):
            if failure_key:
                record_login_failure(failure_key)
            return Response(
                {"detail": "Sai tên đăng nhập hoặc mật khẩu."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "Tài khoản chưa được duyệt hoặc đã bị khoá."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if failure_key:
            cache.delete(failure_key)
        token, _ = Token.objects.get_or_create(user=user)
        log_action(
            user,
            "LOGIN",
            "User",
            str(user.id),
            f"Đăng nhập {user.username}",
        )
        return Response({"token": token.key, "user": UserSerializer(user).data})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class RefreshView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        with transaction.atomic():
            User.objects.select_for_update().get(pk=request.user.pk)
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
        log_action(
            user,
            "REGISTER",
            "User",
            str(user.id),
            f"Tự đăng ký {user.username}",
        )
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]
    queryset = User.objects.all().order_by("id")
    serializer_class = AdminUserSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            # Lock active admins so concurrent updates cannot remove the last one.
            list(
                User.objects.select_for_update()
                .filter(role=User.Role.ADMIN, is_active=True)
                .values_list("pk", flat=True)
            )
            user = User.objects.select_for_update().get(pk=self.get_object().pk)
            was_active = user.is_active
            old_role = user.role
            response = super().update(request, *args, **kwargs)
            if response.status_code == status.HTTP_200_OK:
                user.refresh_from_db()
                if not was_active and user.is_active:
                    log_action(
                        request.user,
                        "USER_APPROVE",
                        "User",
                        str(user.id),
                        f"Duyệt tài khoản {user.username}",
                    )
                if was_active and not user.is_active:
                    log_action(
                        request.user,
                        "USER_LOCK",
                        "User",
                        str(user.id),
                        f"Khoá tài khoản {user.username}",
                    )
                if old_role != user.role:
                    log_action(
                        request.user,
                        "USER_ROLE",
                        "User",
                        str(user.id),
                        f"{user.username}: {old_role} -> {user.role}",
                    )
            return response

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.role == User.Role.ADMIN or user.shifts.exists():
            return Response(
                {"detail": "Không xoá được tài khoản ADMIN hoặc tài khoản đã có ca."},
                status=status.HTTP_409_CONFLICT,
            )
        log_action(
            request.user,
            "USER_DELETE",
            "User",
            str(user.id),
            f"Xoá tài khoản {user.username}",
        )
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk=None):
        user = self.get_object()
        data = request.data if isinstance(request.data, dict) else {}
        password = data.get("password")
        if not isinstance(password, str):
            password = ""
        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            return Response(
                {"password": list(exc.messages)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(password)
        user.save(update_fields=["password"])
        Token.objects.filter(user=user).delete()
        log_action(
            request.user,
            "PASSWORD_RESET",
            "User",
            str(user.id),
            f"Đặt lại mật khẩu {user.username}",
        )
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
    queryset = Category.objects.all().order_by("id")
    serializer_class = CategorySerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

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
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsManagerOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = MenuItem.objects.select_related("category")
        if self.request.user.role == User.Role.STAFF:
            queryset = queryset.filter(is_active=True)
        ordering = "id"
        if self.action == "list":
            params = self.request.query_params
            q = (params.get("q") or "").strip()
            if q:
                queryset = queryset.filter(name__icontains=q)
            category = params.get("category")
            if category:
                try:
                    category_id = int(category)
                except ValueError:
                    raise DRFValidationError({"category": "category phải là số nguyên."})
                queryset = queryset.filter(category_id=category_id)
            for bound, lookup in (
                ("price_min", "price__gte"),
                ("price_max", "price__lte"),
            ):
                raw = params.get(bound)
                if raw:
                    value = parse_decimal(raw)
                    if value is None:
                        raise DRFValidationError(
                            {bound: f"{bound} phải là một số hữu hạn."}
                        )
                    queryset = queryset.filter(**{lookup: value})
            is_active = params.get("is_active")
            if is_active:
                flag = is_active.strip().lower()
                if flag in {"true", "1"}:
                    queryset = queryset.filter(is_active=True)
                elif flag in {"false", "0"}:
                    queryset = queryset.filter(is_active=False)
                else:
                    raise DRFValidationError(
                        {"is_active": "is_active phải là true hoặc false."}
                    )
            ordering = params.get("ordering") or "id"
            if ordering not in {"id", "name", "-name", "price", "-price"}:
                raise DRFValidationError(
                    {"ordering": "ordering chỉ nhận id, name, -name, price, -price."}
                )
        return queryset.order_by(ordering, "id")

    def destroy(self, request, *args, **kwargs):
        item = self.get_object()
        item.is_active = False
        item.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class ShiftViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ShiftSerializer
    queryset = Shift.objects.select_related("user").order_by("-opened_at", "-id")
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [IsManagerOrAdmin()]
        if self.action == "open":
            return [IsStaff()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        shift_status = params.get("status")
        if shift_status:
            if shift_status not in {Shift.Status.OPEN, Shift.Status.CLOSED}:
                raise DRFValidationError(
                    {"status": "status chỉ nhận OPEN hoặc CLOSED."}
                )
            queryset = queryset.filter(status=shift_status)
        user_id = params.get("user")
        if user_id:
            try:
                user_pk = int(user_id)
            except ValueError:
                raise DRFValidationError({"user": "user phải là số nguyên."})
            queryset = queryset.filter(user_id=user_pk)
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
            try:
                shift = Shift.objects.create(
                    user=user,
                    opening_cash=serializer.validated_data["opening_cash"],
                )
            except IntegrityError:
                return Response(
                    {"detail": "Bạn đang có ca mở. Hãy đóng ca trước."},
                    status=status.HTTP_409_CONFLICT,
                )
            log_action(
                request.user,
                "SHIFT_OPEN",
                "Shift",
                str(shift.id),
                f"Mở ca #{shift.id}, tiền đầu ca {shift.opening_cash}",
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
            log_action(
                request.user,
                "SHIFT_CLOSE",
                "Shift",
                str(shift.id),
                f"Đóng ca #{shift.id}, chênh lệch {shift.cash_difference}",
            )
        return Response(ShiftSerializer(shift).data)


def order_matches_request(order, data):
    existing_lines = sorted(
        (item.menu_item_id, item.quantity, item.note)
        for item in order.items.all()
    )
    wanted_lines = sorted(
        (line["menu_item"].id, line["quantity"], line["note"])
        for line in data["items"]
    )
    return (
        existing_lines == wanted_lines
        and order.payment_method == data["payment_method"]
        and order.total_amount == data["total_amount"]
        and order.received_amount == data["received_amount"]
        and order.change_amount == data["change_amount"]
        and order.payment_reference == data["payment_reference"]
    )


class OrderViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [IsStaff()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Order.objects.select_related("shift__user").prefetch_related(
            "items"
        )
        if self.request.user.role == User.Role.STAFF:
            queryset = queryset.filter(shift__user=self.request.user)
        return queryset.order_by("id")

    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer
        return OrderSerializer

    def create(self, request, *args, **kwargs):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        request_id = data["request_id"]
        for attempt in range(10):
            try:
                with transaction.atomic():
                    if request_id is not None:
                        existing = (
                            Order.objects.select_related("shift")
                            .prefetch_related("items")
                            .filter(request_id=request_id)
                            .first()
                        )
                        if existing is not None:
                            if existing.shift.user_id != request.user.id:
                                return Response(
                                    {"detail": "Mã yêu cầu đã được dùng."},
                                    status=status.HTTP_409_CONFLICT,
                                )
                            if not order_matches_request(existing, data):
                                return Response(
                                    {
                                        "detail": "Mã yêu cầu đã được dùng cho một đơn khác."
                                    },
                                    status=status.HTTP_409_CONFLICT,
                                )
                            return Response(
                                OrderSerializer(
                                    self.get_queryset().get(pk=existing.pk)
                                ).data
                            )
                    shift = (
                        Shift.objects.select_for_update()
                        .filter(user=request.user, status=Shift.Status.OPEN)
                        .first()
                    )
                    if shift is None:
                        return Response(
                            {
                                "detail": "Bạn chưa mở ca. Hãy mở ca trước khi thanh toán."
                            },
                            status=status.HTTP_409_CONFLICT,
                        )
                    now = timezone.now()
                    prefix = f"INV-{timezone.localtime(now):%Y%m%d}-"
                    latest = (
                        Order.objects.filter(invoice_number__startswith=prefix)
                        .order_by("-invoice_number")
                        .values_list("invoice_number", flat=True)
                        .first()
                    )
                    sequence = int(latest[len(prefix):]) + 1 if latest else 1
                    order = Order.objects.create(
                        shift=shift,
                        invoice_number=f"{prefix}{sequence:06d}",
                        payment_method=data["payment_method"],
                        received_amount=data["received_amount"],
                        change_amount=data["change_amount"],
                        payment_reference=data["payment_reference"],
                        total_amount=data["total_amount"],
                        request_id=request_id,
                    )
                    for line in data["items"]:
                        menu_item = line["menu_item"]
                        OrderItem.objects.create(
                            order=order,
                            menu_item=menu_item,
                            item_name=menu_item.name,
                            unit_price=menu_item.price,
                            quantity=line["quantity"],
                            note=line["note"],
                        )
                    log_action(
                        request.user,
                        "ORDER_CREATE",
                        "Order",
                        str(order.id),
                        f"{order.invoice_number}, tổng {order.total_amount}",
                    )
            except IntegrityError:
                if attempt == 9:
                    raise
                continue
            order = self.get_queryset().get(pk=order.pk)
            return Response(
                OrderSerializer(order).data,
                status=status.HTTP_201_CREATED,
            )


class IngredientViewSet(viewsets.ModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        return [IsManagerOrAdmin()]

    def get_queryset(self):
        return Ingredient.objects.all().order_by("id")

    def destroy(self, request, *args, **kwargs):
        ingredient = self.get_object()
        ingredient.is_active = False
        ingredient.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="adjust")
    def adjust(self, request, pk=None):
        serializer = StockAdjustSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_stock = serializer.validated_data["new_stock"]
        reason = serializer.validated_data["reason"]
        with transaction.atomic():
            ingredient = get_object_or_404(
                Ingredient.objects.select_for_update(),
                pk=pk,
            )
            delta = new_stock - ingredient.current_stock
            ingredient.current_stock = new_stock
            ingredient.save(update_fields=["current_stock"])
            StockMovement.objects.create(
                ingredient=ingredient,
                delta=delta,
                reason=reason,
                created_by=request.user,
            )
        return Response(IngredientSerializer(ingredient).data)

    @action(detail=True, methods=["get"], url_path="movements")
    def movements(self, request, pk=None):
        ingredient = get_object_or_404(Ingredient, pk=pk)
        movements = (
            StockMovement.objects.filter(ingredient=ingredient)
            .select_related("created_by")
            .order_by("id")
        )
        return Response(StockMovementSerializer(movements, many=True).data)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsManagerOrAdmin]
    queryset = AuditLog.objects.select_related("actor").order_by("id")
    serializer_class = AuditLogSerializer


class ReportViewSet(viewsets.ViewSet):
    permission_classes = [IsManagerOrAdmin]

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        start_date, end_date, start_utc, end_utc = get_date_range(request.query_params)
        orders = get_orders(start_utc, end_utc)
        return Response(summary_data(start_date, end_date, orders))

    @action(detail=False, methods=["get"], url_path="revenue-by-day")
    def revenue_by_day(self, request):
        start_date, end_date, start_utc, end_utc = get_date_range(request.query_params)
        orders = get_orders(start_utc, end_utc)
        return Response(daily_data(orders))

    @action(detail=False, methods=["get"], url_path="top-items")
    def top_items(self, request):
        start_date, end_date, start_utc, end_utc = get_date_range(request.query_params)
        raw_limit = request.query_params.get("limit")
        if raw_limit is None:
            limit = 10
        else:
            try:
                limit = int(raw_limit)
            except (TypeError, ValueError):
                limit = 0
            if limit < 1 or limit > 100:
                return Response(
                    {"limit": "limit phải là số nguyên từ 1 đến 100."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        orders = get_orders(start_utc, end_utc)
        return Response(top_items_data(orders)[:limit])

    @action(detail=False, methods=["get"], url_path="by-category")
    def by_category(self, request):
        start_date, end_date, start_utc, end_utc = get_date_range(request.query_params)
        orders = get_orders(start_utc, end_utc)
        return Response(by_category_data(orders))

    @action(detail=False, methods=["get"], url_path="export")
    def export(self, request):
        start_date, end_date, start_utc, end_utc = get_date_range(request.query_params)
        orders = get_orders(start_utc, end_utc)
        workbook = build_workbook(start_date, end_date, orders)
        buffer = BytesIO()
        workbook.save(buffer)
        date_from = start_date.isoformat() if start_date is not None else "all"
        date_to = end_date.isoformat() if end_date is not None else "all"
        response = HttpResponse(
            content=buffer.getvalue(),
            content_type=(
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ),
        )
        response["Content-Disposition"] = (
            f'attachment; filename="cafetlu-report-{date_from}-{date_to}.xlsx"'
        )
        return response
