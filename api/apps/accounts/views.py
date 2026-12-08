from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import serializers as s
from .models import User
from .services import issue_tokens, revoke_all_tokens, send_password_reset_email, send_verification_email

TAG = ["auth"]


class AuthThrottleMixin:
    throttle_scope = "auth"


@extend_schema(tags=TAG, responses={201: s.AuthResponseSerializer})
class RegisterView(AuthThrottleMixin, generics.CreateAPIView):
    """Rejestracja nowego konta. Od razu zwraca tokeny i wysyła mail weryfikacyjny."""

    serializer_class = s.RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_verification_email(user)
        data = {**issue_tokens(user), "user": s.UserSerializer(user, context={"request": request}).data}
        return Response(data, status=status.HTTP_201_CREATED)


@extend_schema(tags=TAG, responses={200: s.AuthResponseSerializer})
class LoginView(AuthThrottleMixin, TokenObtainPairView):
    """Logowanie: e-mail + hasło → access + refresh token."""

    serializer_class = s.LoginSerializer


@extend_schema(tags=TAG)
class RefreshView(TokenRefreshView):
    """Nowy access token na podstawie refresh tokena (refresh jest rotowany)."""


@extend_schema(tags=TAG, request=s.LogoutSerializer, responses={204: None})
class LogoutView(APIView):
    """Wylogowanie z bieżącego urządzenia – unieważnia podany refresh token."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = s.LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            if token["user_id"] != str(request.user.pk) and token["user_id"] != request.user.pk:
                return Response({"detail": "Token nie należy do tego użytkownika."}, status=400)
            token.blacklist()
        except TokenError:
            return Response({"detail": "Nieprawidłowy lub wygasły token."}, status=400)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=TAG, request=None, responses={204: None})
class LogoutAllView(APIView):
    """Wylogowanie ze wszystkich urządzeń."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        revoke_all_tokens(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=TAG, request=s.ChangePasswordSerializer, responses={200: s.TokensSerializer})
class ChangePasswordView(APIView):
    """Zmiana hasła. Wylogowuje inne urządzenia i zwraca nową parę tokenów."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = s.ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        revoke_all_tokens(user)
        return Response(issue_tokens(user))


@extend_schema(tags=TAG, request=s.PasswordResetRequestSerializer, responses={204: None})
class PasswordResetRequestView(AuthThrottleMixin, APIView):
    """Wysyła mail z linkiem do resetu hasła. Zawsze zwraca 204 (nie zdradza, czy konto istnieje)."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = s.PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=serializer.validated_data["email"], is_active=True).first()
        if user:
            send_password_reset_email(user)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=TAG, request=s.PasswordResetConfirmSerializer, responses={204: None})
class PasswordResetConfirmView(AuthThrottleMixin, APIView):
    """Ustawia nowe hasło na podstawie uid + token z maila i wylogowuje wszystkie urządzenia."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = s.PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        revoke_all_tokens(user)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=TAG, request=s.EmailVerifySerializer, responses={204: None})
class EmailVerifyView(APIView):
    """Potwierdza adres e-mail (uid + token z maila)."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = s.EmailVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=TAG, request=None, responses={204: None})
class EmailVerifyResendView(AuthThrottleMixin, APIView):
    """Ponownie wysyła mail weryfikacyjny."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if not request.user.is_email_verified:
            send_verification_email(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=["users"])
class MeView(generics.RetrieveUpdateAPIView):
    """Profil zalogowanego użytkownika (GET / PATCH). DELETE usuwa konto – wymaga hasła."""

    serializer_class = s.UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_object(self):
        return self.request.user

    @extend_schema(request=s.DeleteAccountSerializer, responses={204: OpenApiResponse(description="Konto usunięte")})
    def delete(self, request):
        serializer = s.DeleteAccountSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=["users"])
class PublicProfileView(generics.RetrieveAPIView):
    """Publiczny profil użytkownika po nicku."""

    serializer_class = s.PublicUserSerializer
    permission_classes = [permissions.AllowAny]

    def get_object(self):
        return get_object_or_404(User, username__iexact=self.kwargs["username"], is_active=True)
