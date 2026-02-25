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
