"""URL configuration for SLA settings API."""
from django.urls import path

from .views import SLAPolicyView, WorkCalendarView

urlpatterns = [
    path(
        "pipes/<int:pipe_id>/work-calendar/",
        WorkCalendarView.as_view(),
        name="work_calendar",
    ),
    path(
        "pipes/<int:pipe_id>/sla-policy/",
        SLAPolicyView.as_view(),
        name="sla_policy",
    ),
]
