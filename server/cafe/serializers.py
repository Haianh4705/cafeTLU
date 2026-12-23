from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.authtoken.models import Token
from rest_framework.validators import UniqueValidator

from .models import Category, MenuItem, Shift, User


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
        username = ""
        if isinstance(self.initial_data, dict):
            username = self.initial_data.get("username", "")
        candidate = self.instance or User(username=username if isinstance(username, str) else "")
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
    name = serializers.CharField(
        max_length=120,
        validators=[
            UniqueValidator(
                queryset=MenuItem.objects.all(),
                message="Món này đã tồn tại.",
            )
        ],
    )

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
