from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("paints", views.ShelfPaintViewSet, basename="shelf-paint")
router.register("tools", views.ShelfToolViewSet, basename="shelf-tool")
router.register("miniatures", views.ShelfMiniatureViewSet, basename="shelf-miniature")

urlpatterns = [
    path("shopping-list/", views.ShoppingListView.as_view(), name="shelf-shopping-list"),
    path("summary/", views.ShelfSummaryView.as_view(), name="shelf-summary"),
    *router.urls,
]
