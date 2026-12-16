"""Uprawnienia do funkcji (przyszły plan Pro) – jedno miejsce sprawdzania."""

from enum import StrEnum


class Feature(StrEnum):
    SHOPPING_LIST = "shopping_list"
    ONLY_OWNED_FILTER = "only_owned_filter"
    UNLIMITED_PROJECTS = "unlimited_projects"


def has_feature(user, feature: Feature) -> bool:
    """Czy użytkownik ma dostęp do funkcji.

    Jedno miejsce na przyszłe sprawdzanie planu Pro. Na razie każdy zalogowany użytkownik ma wszystko.
    """
    return bool(user is not None and user.is_authenticated)
