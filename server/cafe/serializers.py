from decimal import Decimal

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.authtoken.models import Token
from rest_framework.validators import UniqueValidator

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


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "full_name",
            "email",
            "phone",
            "role",
            "is_active",
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "password", "full_name", "email", "phone"]

    def validate(self, attrs):
        candidate = User(username=attrs.get("username", ""))
        try:
            validate_password(attrs.get("password", ""), user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(
            is_active=False,
            role=User.Role.STAFF,
            **validated_data,
        )


class AdminUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "password",
            "full_name",
            "email",
            "phone",
            "role",
            "is_active",
        ]

    def validate_password(self, value):
        username = None
        if isinstance(self.initial_data, dict):
            username = self.initial_data.get("username")
        if isinstance(username, str) and username.strip():
            candidate = User(username=username.strip())
        else:
            candidate = self.instance or User()
        try:
            validate_password(value, user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def validate(self, attrs):
        instance = getattr(self, "instance", None)
        if instance and instance.pk:
            next_role = attrs.get("role", instance.role)
            next_active = attrs.get("is_active", instance.is_active)
            if (
                instance.role == User.Role.ADMIN
                and instance.is_active
                and (next_role != User.Role.ADMIN or not next_active)
            ):
                if not User.objects.filter(
                    role=User.Role.ADMIN,
                    is_active=True,
                ).exclude(pk=instance.pk).exists():
                    raise serializers.ValidationError(
                        "Không thể khoá hoặc hạ vai trò ADMIN cuối cùng."
                    )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError({"password": "Cần mật khẩu."})
        user = User.objects.create_user(password=password, **validated_data)
        Token.objects.get_or_create(user=user)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        next_active = validated_data.get("is_active", instance.is_active)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
        instance.save()
        if password or not next_active:
            Token.objects.filter(user=instance).delete()
        return instance


class CategorySerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        max_length=80,
        validators=[
            UniqueValidator(
                queryset=Category.objects.all(),
                message="Loại này đã tồn tại.",
            )
        ],
    )

    class Meta:
        model = Category
        fields = ["id", "name", "description"]


class MenuItemSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source="category.name")
    name = serializers.CharField(max_length=120)

    class Meta:
        model = MenuItem
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "price",
            "unit",
            "description",
            "is_active",
        ]

    def validate_name(self, value):
        existing = MenuItem.objects.filter(name=value).exclude(pk=self.instance.pk if self.instance else None)
        if existing.exists():
            if existing.filter(is_active=True).exists():
                raise serializers.ValidationError("Món này đã tồn tại.")
            raise serializers.ValidationError(
                "Món này đã ngừng bán. Hãy chọn món đó và bấm Bán lại."
            )
        return value

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Giá phải lớn hơn 0.")
        return value


class ShiftSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source="user.username")

    class Meta:
        model = Shift
        fields = [
            "id",
            "user",
            "username",
            "status",
            "opened_at",
            "closed_at",
            "opening_cash",
            "closing_cash",
            "expected_cash",
            "cash_difference",
            "note",
        ]
        read_only_fields = fields


class OpenShiftSerializer(serializers.Serializer):
    opening_cash = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=False,
        default=0,
    )


class CloseShiftSerializer(serializers.Serializer):
    closing_cash = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=True,
    )
    note = serializers.CharField(required=False, allow_blank=True)


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "menu_item",
            "item_name",
            "unit_price",
            "quantity",
            "note",
            "line_total",
        ]
        read_only_fields = fields

    def get_line_total(self, obj):
        return "%.2f" % obj.line_total


class OrderSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source="shift.user.username")
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "invoice_number",
            "shift",
            "username",
            "payment_method",
            "received_amount",
            "change_amount",
            "payment_reference",
            "total_amount",
            "paid_at",
            "items",
        ]
        read_only_fields = fields


class OrderItemInputSerializer(serializers.Serializer):
    menu_item = serializers.PrimaryKeyRelatedField(
        queryset=MenuItem.objects.all(),
        error_messages={
            "does_not_exist": "Không tìm thấy món có mã {pk_value}.",
        },
    )
    quantity = serializers.IntegerField(min_value=1, max_value=999)
    note = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        default="",
    )


class OrderCreateSerializer(serializers.Serializer):
    items = OrderItemInputSerializer(
        many=True,
        allow_empty=False,
        error_messages={"empty": "Đơn phải có ít nhất một món."},
    )
    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices,
        error_messages={"invalid_choice": "Phương thức thanh toán không hợp lệ."},
    )
    received_amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
        required=False,
        allow_null=True,
    )
    payment_reference = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        default="",
    )
    request_id = serializers.CharField(
        max_length=64,
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    def validate_items(self, value):
        for line in value:
            menu_item = line["menu_item"]
            if not menu_item.is_active:
                raise serializers.ValidationError(
                    f"Món {menu_item.name} đã ngừng bán."
                )
        return value

    def validate(self, attrs):
        items = attrs["items"]
        total = sum(
            (line["menu_item"].price * line["quantity"] for line in items),
            Decimal("0"),
        )
        if total > Decimal("99999999.99"):
            raise serializers.ValidationError(
                {"items": "Tổng tiền vượt quá giới hạn."}
            )
        if attrs["payment_method"] == Order.PaymentMethod.CASH:
            received_amount = total
            change_amount = Decimal("0")
        else:
            received_amount = None
            change_amount = Decimal("0")
        request_id = attrs.get("request_id")
        if request_id is not None:
            request_id = request_id.strip() or None
        attrs["received_amount"] = received_amount
        attrs["change_amount"] = change_amount
        attrs["total_amount"] = total
        attrs["request_id"] = request_id
        return attrs


class IngredientSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=100)
    min_stock = serializers.DecimalField(
        max_digits=12,
        decimal_places=3,
        min_value=0,
    )
    low_stock = serializers.SerializerMethodField()

    class Meta:
        model = Ingredient
        fields = [
            "id",
            "name",
            "unit",
            "current_stock",
            "min_stock",
            "is_active",
            "low_stock",
        ]
        read_only_fields = ["current_stock"]

    def validate_name(self, value):
        existing = Ingredient.objects.filter(name=value).exclude(pk=self.instance.pk if self.instance else None)
        if existing.exists():
            if existing.filter(is_active=True).exists():
                raise serializers.ValidationError("Nguyên liệu này đã tồn tại.")
            raise serializers.ValidationError(
                "Nguyên liệu này đã ngừng dùng. Hãy chọn nguyên liệu đó và bấm Dùng lại."
            )
        return value

    def get_low_stock(self, obj):
        return obj.current_stock < obj.min_stock


class StockMovementSerializer(serializers.ModelSerializer):
    created_by_username = serializers.SerializerMethodField()

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "ingredient",
            "delta",
            "reason",
            "created_by",
            "created_by_username",
            "created_at",
        ]
        read_only_fields = fields

    def get_created_by_username(self, obj):
        return obj.created_by.username if obj.created_by else None


class StockAdjustSerializer(serializers.Serializer):
    new_stock = serializers.DecimalField(
        max_digits=12,
        decimal_places=3,
        min_value=0,
        error_messages={"min_value": "Tồn mới phải là số không âm."},
    )
    reason = serializers.CharField(
        max_length=255,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        error_messages={
            "required": "Cần lý do điều chỉnh.",
            "blank": "Cần lý do điều chỉnh.",
        },
    )


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_username",
            "action",
            "object_type",
            "object_id",
            "description",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_username(self, obj):
        return obj.actor.username if obj.actor else None
