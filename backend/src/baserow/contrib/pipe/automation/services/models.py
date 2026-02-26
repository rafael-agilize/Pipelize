from django.db import models

from baserow.core.services.models import Service


class PipeCardEntersPhaseTriggerService(Service):
    """Service configuration for 'card enters phase' trigger."""

    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="+"
    )
    phase = models.ForeignKey(
        "pipe.Phase",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    # phase=NULL means wildcard ("any phase")


class PipeCardLeavesPhaseTriggerService(Service):
    """Service configuration for 'card leaves phase' trigger."""

    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="+"
    )
    phase = models.ForeignKey(
        "pipe.Phase",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    # phase=NULL means wildcard ("any phase")


class SLALateTriggerService(Service):
    """Service configuration for 'card late' SLA trigger."""

    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="+"
    )


class SLAExpiredTriggerService(Service):
    """Service configuration for 'card expired' SLA trigger."""

    pipe = models.ForeignKey(
        "pipe.Pipe", on_delete=models.CASCADE, related_name="+"
    )
