from rest_framework.routers import DefaultRouter
from .dashboard_views import overview
from django.urls import path
from .driver_views import DriverViewSet
from .views import BusViewSet, LineViewSet
from .location_views import go_offline, update_location

router = DefaultRouter(trailing_slash=False)
router.register("lines", LineViewSet, basename="line")
router.register("buses", BusViewSet, basename="bus")
router.register("drivers", DriverViewSet, basename="driver")

urlpatterns = router.urls + [ 
    path("dashboard/overview", overview),
    path("driver/location", update_location),
    path("driver/offline", go_offline),
]