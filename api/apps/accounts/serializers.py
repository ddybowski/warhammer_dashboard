from django.contrib.auth import password_validation
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import User
from .tokens import email_verification_token, password_reset_token, user_from_uid


class UserSerializer(serializers.ModelSerializer):
    """Pełne dane zalogowanego użytkownika."""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "display_name",
            "bio",
            "avatar",
            "is_email_verified",
            "date_joined",
        ]
        read_only_fields = ["id", "email", "is_email_verified", "date_joined"]

    def validate_username(self, value):
        qs = User.objects.filter(username__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Ta nazwa użytkownika jest już zajęta.")
        return value


class PublicUserSerializer(serializers.ModelSerializer):
    """Publiczny profil widoczny dla innych."""

    class Meta:
        model = User
        fields = ["username", "display_name", "bio", "avatar", "date_joined"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["email", "username", "password", "display_name"]
        extra_kwargs = {"display_name": {"required": False}}

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Konto z tym adresem e-mail już istnieje.")
        return value

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Ta nazwa użytkownika jest już zajęta.")
        return value

    def validate(self, attrs):
        user = User(email=attrs["email"], username=attrs["username"])
        password_validation.validate_password(attrs["password"], user)
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(TokenObtainPairSerializer):
    """Logowanie e-mailem i hasłem. Zwraca parę tokenów oraz dane użytkownika."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        return token

    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].lower()
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user, context=self.context).data
        return data


class TokensSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class AuthResponseSerializer(TokensSerializer):
    user = UserSerializer()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_old_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Nieprawidłowe obecne hasło.")
        return value

    def validate_new_password(self, value):
        password_validation.validate_password(value, self.context["request"].user)
        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class UidTokenSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    token_generator = None
    invalid_message = "Link jest nieprawidłowy lub wygasł."

    def validate(self, attrs):
        user = user_from_uid(attrs["uid"])
        if user is None or not self.token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": self.invalid_message})
        attrs["user"] = user
        return attrs


class PasswordResetConfirmSerializer(UidTokenSerializer):
    new_password = serializers.CharField(write_only=True)
    token_generator = password_reset_token

    def validate(self, attrs):
        attrs = super().validate(attrs)
        password_validation.validate_password(attrs["new_password"], attrs["user"])
        return attrs


class EmailVerifySerializer(UidTokenSerializer):
    token_generator = email_verification_token


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Nieprawidłowe hasło.")
        return value
