from django.urls import include, path

from baserow.contrib.pipe.api.cards.views import (
    CardCommentListView,
    CardHistoryView,
    CardListView,
    CardMoveView,
    CardView,
)
from baserow.contrib.pipe.api.fields.views import PipeFieldListView, PipeFieldView
from baserow.contrib.pipe.api.phase_rules.views import PhaseRuleListView, PhaseRuleView
from baserow.contrib.pipe.api.phases.views import (
    PhaseListView,
    PhasesOrderView,
    PhaseView,
)
from baserow.contrib.pipe.api.start_form.views import (
    PublicStartFormMetaView,
    PublicSubmitStartFormView,
    StartFormConfigView,
    SubmitStartFormView,
)

app_name = "baserow.contrib.pipe.api"

urlpatterns = [
    # SLA settings endpoints
    path("", include("baserow.contrib.pipe.api.sla.urls")),

    # Kanban board endpoint
    path("", include("baserow.contrib.pipe.api.kanban.urls")),

    # Field endpoints
    path(
        "pipe/<int:pipe_id>/fields/",
        PipeFieldListView.as_view(),
        name="field_list",
    ),
    path(
        "pipe/fields/<int:field_id>/",
        PipeFieldView.as_view(),
        name="field_item",
    ),

    # Phase endpoints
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

    # Phase rule endpoints
    path(
        "pipe/phases/<int:phase_id>/rules/",
        PhaseRuleListView.as_view(),
        name="phase_rule_list",
    ),
    path(
        "pipe/phases/<int:phase_id>/rules/<int:rule_id>/",
        PhaseRuleView.as_view(),
        name="phase_rule_detail",
    ),
    # Card endpoints
    path(
        "pipe/<int:pipe_id>/phases/<int:phase_id>/cards/",
        CardListView.as_view(),
        name="card_list",
    ),
    path(
        "pipe/cards/<int:card_id>/",
        CardView.as_view(),
        name="card_item",
    ),
    path(
        "pipe/cards/<int:card_id>/move/",
        CardMoveView.as_view(),
        name="card_move",
    ),
    path(
        "pipe/cards/<int:card_id>/history/",
        CardHistoryView.as_view(),
        name="card_history",
    ),
    path(
        "pipe/cards/<int:card_id>/comments/",
        CardCommentListView.as_view(),
        name="card_comments",
    ),
    # Start Form admin endpoints (authenticated)
    path(
        "pipe/<int:pipe_id>/start-form/",
        StartFormConfigView.as_view(),
        name="start_form_config",
    ),
    path(
        "pipe/<int:pipe_id>/start-form/submit/",
        SubmitStartFormView.as_view(),
        name="start_form_submit",
    ),
    # Public Start Form endpoints (no auth, token-based)
    path(
        "pipe/start-form/<slug:token>/",
        PublicStartFormMetaView.as_view(),
        name="public_start_form_meta",
    ),
    path(
        "pipe/start-form/<slug:token>/submit/",
        PublicSubmitStartFormView.as_view(),
        name="public_start_form_submit",
    ),
]
