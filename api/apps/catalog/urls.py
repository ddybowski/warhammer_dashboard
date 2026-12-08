from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("game-systems", views.GameSystemViewSet)
router.register("factions", views.FactionViewSet)
router.register("manufacturers", views.ManufacturerViewSet)
router.register("miniatures", views.MiniatureViewSet)
router.register("miniature-requests", views.MiniatureRequestViewSet, basename="miniature-request")
router.register("paints", views.PaintViewSet)
router.register("techniques", views.TechniqueViewSet)
router.register("tools", views.ToolViewSet, basename="tool")

urlpatterns = router.urls
