from django.urls import path

from baserow.contrib.pipe.api.phases.views import (
    PhaseListView,
    PhasesOrderView,
    PhaseView,
)

app_name = "baserow.contrib.pipe.api"

urlpatterns = [
    path(
        "pipe/<int:pipe_id>/phases/",
        PhaseListView.as_view(),
        name="list",
    ),
    path(
        "pipe/phases/<int:phase_id>/",
        PhaseView.as_view(),
        name="item",
    ),
    path(
        "pipe/<int:pipe_id>/phases/order/",
        PhasesOrderView.as_view(),
        name="order",
    ),
]
