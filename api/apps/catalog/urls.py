from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("game-systems", views.GameSystemViewSet)
router.register("factions", views.FactionViewSet)
router.register("manufacturers", views.ManufacturerViewSet)
router.register("miniature-kinds", views.MiniatureKindViewSet)
router.register("miniatures", views.MiniatureViewSet, basename="miniature")
router.register("miniature-requests", views.MiniatureRequestViewSet, basename="miniature-request")
router.register("paints", views.PaintViewSet, basename="paint")
router.register("techniques", views.TechniqueViewSet)
router.register("tools", views.ToolViewSet, basename="tool")

urlpatterns = router.urls
