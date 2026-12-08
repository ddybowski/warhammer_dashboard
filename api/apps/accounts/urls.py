from django.urls import path

from . import views

auth_urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("token/", views.LoginView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", views.RefreshView.as_view(), name="token_refresh"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("logout/all/", views.LogoutAllView.as_view(), name="logout_all"),
    path("password/change/", views.ChangePasswordView.as_view(), name="password_change"),
    path("password/reset/", views.PasswordResetRequestView.as_view(), name="password_reset"),
    path("password/reset/confirm/", views.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("email/verify/", views.EmailVerifyView.as_view(), name="email_verify"),
    path("email/verify/resend/", views.EmailVerifyResendView.as_view(), name="email_verify_resend"),
]

users_urlpatterns = [
    path("me/", views.MeView.as_view(), name="me"),
    path("<str:username>/", views.PublicProfileView.as_view(), name="public_profile"),
]
