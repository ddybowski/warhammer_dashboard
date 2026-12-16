from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("projects", views.ProjectViewSet, basename="project")
router.register("stages", views.StageViewSet, basename="stage")
router.register("steps", views.StepViewSet, basename="step")
router.register("project-figures", views.ProjectFigureViewSet, basename="project-figure")
router.register("project-photos", views.ProjectPhotoViewSet, basename="project-photo")
router.register("step-photos", views.StepPhotoViewSet, basename="step-photo")

urlpatterns = router.urls
