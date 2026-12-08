from rest_framework.routers import DefaultRouter

from .driver_views import DriverViewSet
from .views import BusViewSet, LineViewSet

router = DefaultRouter(trailing_slash=False)
router.register("lines", LineViewSet, basename="line")
router.register("buses", BusViewSet, basename="bus")
router.register("drivers", DriverViewSet, basename="driver")

urlpatterns = router.urls