from decimal import Decimal

from django.conf import settings
from django.db import models

from baserow.core.mixins import (
    CreatedAndUpdatedOnMixin,
    HierarchicalModelMixin,
    OrderableMixin,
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


class Card(CreatedAndUpdatedOnMixin, HierarchicalModelMixin, models.Model):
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
    trashed = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ("order", "id")
        indexes = [
            models.Index(fields=["pipe", "current_phase", "order"]),
            models.Index(fields=["pipe", "card_number"]),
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
