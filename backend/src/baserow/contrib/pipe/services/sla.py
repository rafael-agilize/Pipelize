"""
SLA deadline lifecycle management for Pipe cards.

Manages:
- initialize_deadlines: called on card creation
- reset_phase_deadline: called on phase transition
- freeze_sla: called when card enters terminal phase
- run_sla_sweep: called by Celery periodic task to bulk-update statuses

All times are UTC (Django USE_TZ=True). BusinessHoursCalculator handles
DST-safe arithmetic internally.

Priority rule (CONTEXT.md):
  expired > late > on_time
  expired is set when pipe deadline is breached;
  late is set when phase deadline is breached but pipe deadline is still valid.
"""
from datetime import timedelta

from django.utils import timezone

from baserow.contrib.pipe.services.business_hours import BusinessHoursCalculator


class SLAHandler:
    """
    Manages SLA deadline lifecycle on Card instances.

    All methods are classmethods — no instance state.
    """

    @staticmethod
    def _get_calculator(pipe):
        """Get BusinessHoursCalculator for a pipe, or None if no WorkCalendar."""
        try:
            calendar = pipe.work_calendar
        except Exception:
            # Django raises RelatedObjectDoesNotExist (an AttributeError subclass)
            # when the related object does not exist on the reverse OneToOne.
            return None
        return BusinessHoursCalculator(calendar)

    @staticmethod
    def _get_policy(pipe):
        """Get SLAPolicy for a pipe, or None."""
        try:
            return pipe.sla_policy
        except Exception:
            return None

    @classmethod
    def initialize_deadlines(cls, card):
        """
        Set initial SLA deadlines on a newly created card.

        Called by CardService.create_card() after the card is persisted.
        No-op if the pipe has no SLAPolicy or no WorkCalendar.
        """
        now = timezone.now()
        policy = cls._get_policy(card.pipe)
        if not policy:
            return

        calc = cls._get_calculator(card.pipe)
        if not calc:
            return

        card.sla_phase_entered_at = now
        card.sla_status = "on_time"

        if policy.phase_limit_hours:
            card.sla_phase_deadline = calc.add_business_hours(now, policy.phase_limit_hours)
        else:
            card.sla_phase_deadline = None

        if policy.pipe_limit_hours:
            card.sla_pipe_deadline = calc.add_business_hours(now, policy.pipe_limit_hours)
        else:
            card.sla_pipe_deadline = None

        card.save(
            update_fields=[
                "sla_phase_deadline",
                "sla_pipe_deadline",
                "sla_phase_entered_at",
                "sla_status",
            ]
        )

    @classmethod
    def reset_phase_deadline(cls, card):
        """
        Reset the phase SLA timer when a card transitions to a new phase.

        Per CONTEXT.md: phase timer resets on both forward and backward moves
        (re-entry = fresh start). Pipe deadline is NOT modified.

        If the card was "late" due to phase deadline, resets status to "on_time"
        so the card gets a fair chance in the new phase.
        """
        now = timezone.now()
        policy = cls._get_policy(card.pipe)

        card.sla_phase_entered_at = now

        if policy and policy.phase_limit_hours:
            calc = cls._get_calculator(card.pipe)
            if calc:
                card.sla_phase_deadline = calc.add_business_hours(
                    now, policy.phase_limit_hours
                )
            else:
                card.sla_phase_deadline = None
        else:
            card.sla_phase_deadline = None

        # Reset phase-late or approaching status — the card has a fresh window in the
        # new phase. Keep "expired" if pipe deadline already breached.
        if card.sla_status in ("late", "approaching"):
            card.sla_status = "on_time"

        card.save(
            update_fields=[
                "sla_phase_deadline",
                "sla_phase_entered_at",
                "sla_status",
            ]
        )

    @classmethod
    def freeze_sla(cls, card):
        """
        Freeze SLA tracking when a card enters a terminal (done) phase.

        Sets both deadlines to None so the bulk sweep ignores this card.
        Does NOT change sla_status — the final status is preserved as an audit record.
        """
        card.sla_phase_deadline = None
        card.sla_pipe_deadline = None
        card.save(update_fields=["sla_phase_deadline", "sla_pipe_deadline"])

    @classmethod
    def run_sla_sweep(cls):
        """
        Bulk update SLA statuses across all non-terminal cards.

        Called by a Celery periodic task (wired in 03-03).
        Identifies newly-breached cards and dispatches automations before updating.

        Priority: expired MUST be applied before late (CONTEXT.md rule).
        Cards in terminal (done) phases are excluded from all updates.
        """
        from baserow.contrib.pipe.models import Card, SLAPolicy

        now = timezone.now()

        # 0. Identify "approaching" cards (75% of phase time elapsed, deadline not breached)
        policies = SLAPolicy.objects.filter(
            phase_limit_hours__isnull=False
        ).select_related("pipe")

        for policy in policies:
            if not policy.phase_limit_hours:
                continue
            threshold_seconds = int(policy.phase_limit_hours * 0.75 * 3600)
            Card.objects.filter(
                pipe=policy.pipe,
                sla_status="on_time",
                sla_phase_deadline__gt=now,
                sla_phase_entered_at__isnull=False,
                current_phase__is_done_phase=False,
                sla_phase_entered_at__lte=now - timedelta(seconds=threshold_seconds),
            ).update(sla_status="approaching")

        # 1. Identify and dispatch EXPIRED automations
        #    Cards about to become expired: pipe deadline breached, not already expired.
        newly_expired = list(
            Card.objects.filter(
                sla_pipe_deadline__lt=now,
                sla_pipe_deadline__isnull=False,
                sla_status__in=["on_time", "approaching", "late"],
                current_phase__is_done_phase=False,
            ).select_related("pipe", "current_phase")
        )

        for card in newly_expired:
            try:
                from baserow.contrib.pipe.automation.tasks import (
                    dispatch_pipe_sla_automations,
                )

                time_exceeded = now - card.sla_pipe_deadline
                dispatch_pipe_sla_automations(
                    card=card,
                    pipe=card.pipe,
                    sla_status="expired",
                    deadline=card.sla_pipe_deadline,
                    breach_time=now,
                    time_exceeded=time_exceeded,
                )
            except Exception:
                # Automation dispatch failure must not block SLA status update.
                import logging

                logging.getLogger(__name__).exception(
                    f"Failed to dispatch expired automation for card {card.id}"
                )

        # Bulk update expired statuses
        Card.objects.filter(
            sla_pipe_deadline__lt=now,
            sla_pipe_deadline__isnull=False,
            sla_status__in=["on_time", "approaching", "late"],
            current_phase__is_done_phase=False,
        ).update(sla_status="expired")

        # 2. Identify and dispatch LATE automations
        #    Cards about to become late: phase deadline breached, still on_time or approaching.
        newly_late = list(
            Card.objects.filter(
                sla_phase_deadline__lt=now,
                sla_phase_deadline__isnull=False,
                sla_status__in=["on_time", "approaching"],
                current_phase__is_done_phase=False,
            ).select_related("pipe", "current_phase")
        )

        for card in newly_late:
            try:
                from baserow.contrib.pipe.automation.tasks import (
                    dispatch_pipe_sla_automations,
                )

                time_exceeded = now - card.sla_phase_deadline
                dispatch_pipe_sla_automations(
                    card=card,
                    pipe=card.pipe,
                    sla_status="late",
                    deadline=card.sla_phase_deadline,
                    breach_time=now,
                    time_exceeded=time_exceeded,
                )
            except Exception:
                import logging

                logging.getLogger(__name__).exception(
                    f"Failed to dispatch late automation for card {card.id}"
                )

        # Bulk update late statuses
        Card.objects.filter(
            sla_phase_deadline__lt=now,
            sla_phase_deadline__isnull=False,
            sla_status__in=["on_time", "approaching"],
            current_phase__is_done_phase=False,
        ).update(sla_status="late")
