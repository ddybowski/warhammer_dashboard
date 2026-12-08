# Konta i logowanie (JWT)

Logowanie odbywa się **adresem e-mail + hasłem**. `username` to publiczny nick w społeczności
(unikalny, bez rozróżniania wielkości liter). Zapytania do chronionych endpointów wysyłają nagłówek:

```
Authorization: Bearer <access>
```

## Tokeny
| Token   | Ważność (domyślnie) | Do czego                                                         |
|---------|---------------------|------------------------------------------------------------------|
| access  | 15 min (`JWT_ACCESS_MINUTES`) | nagłówek `Authorization` przy każdym zapytaniu          |
| refresh | 30 dni (`JWT_REFRESH_DAYS`)   | pobranie nowego access; **rotowany** – po użyciu stary przestaje działać |

Aplikacja mobilna powinna trzymać oba tokeny w bezpiecznym magazynie (Keychain / Keystore).
Gdy API zwróci `401`, wywołaj `token/refresh/`, zapisz **nową parę** i powtórz zapytanie.
Jeśli refresh też zwróci `401` – wyloguj użytkownika.

## Endpointy
| Metoda | Ścieżka                              | Auth | Body                                         | Odpowiedź |
|--------|--------------------------------------|------|----------------------------------------------|-----------|
| POST   | `/api/auth/register/`                | –    | `email, username, password, display_name?`   | 201 `{access, refresh, user}` + mail weryfikacyjny |
| POST   | `/api/auth/token/`                   | –    | `email, password`                            | 200 `{access, refresh, user}` |
| POST   | `/api/auth/token/refresh/`           | –    | `refresh`                                    | 200 `{access, refresh}` |
| POST   | `/api/auth/logout/`                  | ✔    | `refresh`                                    | 204 |
| POST   | `/api/auth/logout/all/`              | ✔    | –                                            | 204 (wszystkie urządzenia) |
| POST   | `/api/auth/password/change/`         | ✔    | `old_password, new_password`                 | 200 `{access, refresh}` (inne urządzenia wylogowane) |
| POST   | `/api/auth/password/reset/`          | –    | `email`                                      | 204 zawsze (nie zdradza, czy konto istnieje) |
| POST   | `/api/auth/password/reset/confirm/`  | –    | `uid, token, new_password`                   | 204 (wszystkie urządzenia wylogowane) |
| POST   | `/api/auth/email/verify/`            | –    | `uid, token`                                 | 204 |
| POST   | `/api/auth/email/verify/resend/`     | ✔    | –                                            | 204 |
| GET    | `/api/users/me/`                     | ✔    | –                                            | 200 profil |
| PATCH  | `/api/users/me/`                     | ✔    | `username?, display_name?, bio?, avatar?`    | 200 profil |
| DELETE | `/api/users/me/`                     | ✔    | `password`                                   | 204 konto usunięte |
| GET    | `/api/users/{username}/`             | –    | –                                            | 200 publiczny profil (bez e-maila) |

Awatar wysyłamy jako `multipart/form-data` (pole `avatar`) w `PATCH /api/users/me/`.

## Linki w mailach (deep linki)
Maile z resetem hasła i weryfikacją zawierają linki:

```
warhammerhub://reset-password?uid=...&token=...
warhammerhub://verify-email?uid=...&token=...
```

Aplikacja przechwytuje link, odczytuje `uid` i `token` i wysyła je do odpowiedniego endpointu.
Szablony linków zmienisz w `.env` (`PASSWORD_RESET_URL`, `EMAIL_VERIFY_URL`), np. na stronę WWW.
Link resetu jest jednorazowy i ważny 24 h. W środowisku deweloperskim wszystkie maile widać w Mailpicie: http://localhost:8025

## Bezpieczeństwo
- hasła sprawdzane walidatorami Django (min. 8 znaków, nie same cyfry, nie popularne, niepodobne do e-maila/nicku);
- limit 20 zapytań/min na IP dla rejestracji, logowania i resetu hasła (`AUTH_THROTTLE_RATE`);
- zmiana i reset hasła unieważniają wszystkie refresh tokeny;
- e-mail i status weryfikacji są tylko do odczytu w `PATCH /me`.
