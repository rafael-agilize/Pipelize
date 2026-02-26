import secrets
from datetime import time as dtime
from decimal import Decimal
from functools import cached_property

from django.contrib.contenttypes.models import ContentType
from django.conf import settings
from django.db import models

from baserow.core.mixins import (
    CreatedAndUpdatedOnMixin,
    HierarchicalModelMixin,
    OrderableMixin,
    PolymorphicContentTypeMixin,
    TrashableModelMixin,
    WithRegistry,
)
from baserow.core.models import Application


class Pipe(Application):
    description = models.TextField(blank=True, db_default="")
    next_card_number = models.PositiveIntegerField(default=1)

    def get_parent(self):
        # Parent is the Application here even if it's at the "same" level
        # but it's a more generic type
        return self.application_ptr


class Phase(
    CreatedAndUpdatedOnMixin, OrderableMixin, HierarchicalModelMixin, models.Model
):
    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="phases"
    )
    name = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=1)
    is_done_phase = models.BooleanField(default=False)
    field_visibility = models.JSONField(default=dict)  # {str(field_id): bool}

    class Meta:
        ordering = ("order",)

    def get_parent(self):
        return self.pipe


SLA_STATUS_CHOICES = [
    ("on_time", "On Time"),
    ("approaching", "Approaching"),
    ("late", "Late"),
    ("expired", "Expired"),
]


class Card(
    CreatedAndUpdatedOnMixin, HierarchicalModelMixin, TrashableModelMixin, models.Model
):
    """
    A card is a workflow item that flows through phases in a pipe.
    Card numbers are sequential per pipe and never reused.
    """

    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="cards"
    )
    current_phase = models.ForeignKey(
        "pipe.Phase",
        on_delete=models.PROTECT,  # DB-level safety net: prevents phase deletion with cards
        related_name="cards",
    )
    card_number = models.PositiveIntegerField()
    data = models.JSONField(default=dict)  # {str(field_id): value}
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    order = models.DecimalField(
        max_digits=40, decimal_places=20, default=Decimal("1.0")
    )
    # SLA tracking fields (managed by SLAHandler)
    sla_status = models.CharField(
        max_length=11,
        choices=SLA_STATUS_CHOICES,
        default="on_time",
        db_index=True,
    )
    sla_phase_deadline = models.DateTimeField(
        null=True,
        blank=True,
        help_text="UTC deadline for current phase SLA",
    )
    sla_pipe_deadline = models.DateTimeField(
        null=True,
        blank=True,
        help_text="UTC deadline for end-to-end pipe SLA",
    )
    sla_phase_entered_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="UTC timestamp when card entered current phase",
    )

    class Meta:
        ordering = ("order", "id")
        indexes = [
            models.Index(fields=["pipe", "current_phase", "order"]),
            models.Index(fields=["pipe", "card_number"]),
            models.Index(fields=["current_phase", "trashed"], name="pipe_card_kanban_idx"),
        ]
        unique_together = [("pipe", "card_number")]

    def get_parent(self):
        return self.pipe


class CardPhaseHistory(models.Model):
    """
    Append-only audit trail for card lifecycle events.
    Direct deletion and updates are blocked at the model level.
    """

    card = models.ForeignKey(
        "pipe.Card", on_delete=models.CASCADE, related_name="history"
    )
    user_id = models.PositiveIntegerField(null=True)
    user_name = models.CharField(max_length=150, blank=True, default="")
    event_type = models.CharField(max_length=64)
    # Event types: "card_created", "phase_changed", "field_edited",
    #              "deleted", "restored", "comment_added"
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict)

    class Meta:
        ordering = ("-timestamp", "-id")
        indexes = [models.Index(fields=["card", "-timestamp", "-id"])]

    def delete(self, *args, **kwargs):
        """Block direct deletion. CASCADE from parent Card is allowed."""
        if not kwargs.pop("_cascade", False):
            raise NotImplementedError(
                "CardPhaseHistory is append-only. Direct deletion is not allowed."
            )
        super().delete(*args, **kwargs)

    def save(self, *args, **kwargs):
        """Block updates — only inserts are allowed."""
        if self.pk:
            raise NotImplementedError(
                "CardPhaseHistory is append-only. Updates are not allowed."
            )
        super().save(*args, **kwargs)


class SLAPolicy(models.Model):
    """SLA time limits for a pipe. Both limits are optional."""

    pipe = models.OneToOneField(
        "pipe.Pipe",
        on_delete=models.CASCADE,
        related_name="sla_policy",
    )
    phase_limit_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Per-phase time limit in business hours. NULL = no phase limit.",
    )
    pipe_limit_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="End-to-end pipe time limit in business hours. NULL = no pipe limit.",
    )

    class Meta:
        app_label = "pipe"

    def __str__(self):
        return (
            f"SLAPolicy(pipe={self.pipe_id}, "
            f"phase={self.phase_limit_hours}h, pipe={self.pipe_limit_hours}h)"
        )


def default_working_days():
    return [0, 1, 2, 3, 4]


class WorkCalendar(models.Model):
    """Per-pipe work calendar configuration for SLA business hours."""

    pipe = models.OneToOneField(
        "pipe.Pipe",
        on_delete=models.CASCADE,
        related_name="work_calendar",
    )
    timezone = models.CharField(
        max_length=64,
        default="America/Sao_Paulo",
    )
    work_start = models.TimeField(default=dtime(9, 0))
    work_end = models.TimeField(default=dtime(18, 0))
    working_days = models.JSONField(
        default=default_working_days,
        help_text="List of ISO weekday ints (0=Mon ... 6=Sun)",
    )
    state_subdiv = models.CharField(
        max_length=2,
        blank=True,
        default="SP",
    )
    custom_holidays = models.JSONField(
        default=list,
        blank=True,
    )

    class Meta:
        app_label = "pipe"

    def __str__(self):
        return f"WorkCalendar(pipe={self.pipe_id}, tz={self.timezone})"


class PhaseRule(
    CreatedAndUpdatedOnMixin, PolymorphicContentTypeMixin, models.Model, WithRegistry
):
    """
    Base polymorphic model for phase transition rules.
    Mirrors the FieldRule pattern — concrete subtypes extend this model.
    """

    phase = models.ForeignKey(
        "pipe.Phase",
        on_delete=models.CASCADE,
        related_name="rules",
        help_text="The phase this rule governs (exit rules).",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Allows to enable/disable a phase rule without deleting it.",
    )
    content_type = models.ForeignKey(
        ContentType,
        verbose_name="content type",
        related_name="phase_rule",
        on_delete=models.CASCADE,
    )

    @cached_property
    def type(self):
        return self.get_type().type

    @staticmethod
    def get_type_registry():
        from baserow.contrib.pipe.registries import phase_rule_type_registry

        return phase_rule_type_registry

    class Meta:
        db_table = "pipe_phase_rule"
        ordering = ["id"]


class RequiredFieldRule(PhaseRule):
    """
    A phase rule that requires a specific field to be non-empty before the card
    can exit the phase.
    """

    DIRECTION_FORWARD = "forward"
    DIRECTION_ANY = "any"
    DIRECTION_CHOICES = [
        (DIRECTION_FORWARD, "Forward only"),
        (DIRECTION_ANY, "Any direction"),
    ]

    field_id = models.PositiveIntegerField(
        help_text="The pipe field ID that must be non-empty before exit."
    )
    direction = models.CharField(
        max_length=16,
        choices=DIRECTION_CHOICES,
        default=DIRECTION_FORWARD,
        help_text="Whether this rule applies only to forward moves or any direction.",
    )

    class Meta:
        db_table = "pipe_required_field_rule"


class CardComment(
    CreatedAndUpdatedOnMixin, HierarchicalModelMixin, TrashableModelMixin, models.Model
):
    """
    A comment on a card, with optional one-level threading support.
    Top-level comments have parent=None; replies point to a top-level comment.
    Message is a JSONField for rich text compatibility with RowComment format.
    """

    card = models.ForeignKey(
        "pipe.Card", on_delete=models.CASCADE, related_name="comments"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    message = models.JSONField(default=dict)  # Rich text, same format as RowComment
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="replies",
    )

    class Meta:
        ordering = ("created_on",)
        indexes = [models.Index(fields=["card", "created_on"])]

    def get_parent(self):
        return self.card


PIPE_FIELD_TYPE_CHOICES = [
    ("text", "Text"),
    ("number", "Number"),
    ("currency", "Currency"),
    ("date", "Date"),
    ("select", "Select"),
    ("assignee", "Assignee"),
    ("cpf", "CPF"),
    ("cnpj", "CNPJ"),
    ("email", "Email"),
    ("url", "URL"),
    ("phone", "Phone"),
]


class PipeField(
    CreatedAndUpdatedOnMixin, OrderableMixin, HierarchicalModelMixin, models.Model
):
    """
    Schema definition for a field on cards in a pipe.
    Each PipeField defines a named, typed column that all cards in the pipe share.
    Card.data stores values keyed by str(field.id).
    """

    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="fields"
    )
    name = models.CharField(max_length=255)
    field_type = models.CharField(max_length=50, choices=PIPE_FIELD_TYPE_CHOICES)
    order = models.PositiveIntegerField(default=1)
    required = models.BooleanField(default=False)
    options = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("order",)

    def get_parent(self):
        return self.pipe


class StartForm(models.Model):
    """
    A configurable intake form attached to a pipe.
    Auto-created (disabled) when a pipe is created.
    Admins select which fields appear and their order via field_options.
    """

    pipe = models.OneToOneField(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="start_form"
    )
    title = models.CharField(max_length=255, blank=True, db_default="")
    description = models.TextField(blank=True, db_default="")
    # Ordered list of enabled field configs:
    # [{"field_id": 1, "help_text": "..."}, {"field_id": 3, "help_text": ""}]
    # Array order IS the form field order (supports drag-to-reorder without a
    # separate order column).
    field_options = models.JSONField(default=list)
    public = models.BooleanField(default=False, db_index=True)
    token = models.SlugField(
        default=secrets.token_urlsafe,
        unique=True,
        db_index=True,
    )

    class Meta:
        app_label = "pipe"
