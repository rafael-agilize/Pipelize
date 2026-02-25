from django.db import transaction
from django.dispatch import receiver

from baserow.contrib.pipe.api.cards.serializers import CardCommentSerializer, CardSerializer
from baserow.contrib.pipe.api.phases.serializers import PhaseSerializer
from baserow.contrib.pipe.signals import (
    card_created,
    card_deleted,
    card_phase_changed,
    card_restored,
    card_updated,
    comment_created,
    phase_created,
    phase_deleted,
    phase_updated,
    phases_reordered,
)
from baserow.ws.registries import page_registry


@receiver(phase_created)
def on_phase_created(sender, phase, user, **kwargs):
    """Broadcast phase_created event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "phase_created",
            "pipe_id": phase.pipe_id,
            "phase": PhaseSerializer(phase).data,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=phase.pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(phase_updated)
def on_phase_updated(sender, phase, user, **kwargs):
    """Broadcast phase_updated event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "phase_updated",
            "pipe_id": phase.pipe_id,
            "phase": PhaseSerializer(phase).data,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=phase.pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(phase_deleted)
def on_phase_deleted(sender, phase_id, pipe, user, **kwargs):
    """Broadcast phase_deleted event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "phase_deleted",
            "pipe_id": pipe.pk,
            "phase_id": phase_id,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=pipe.pk,
        )

    transaction.on_commit(send_ws_message)


@receiver(phases_reordered)
def on_phases_reordered(sender, pipe, user, order, **kwargs):
    """Broadcast phases_reordered event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "phases_reordered",
            "pipe_id": pipe.pk,
            "order": order,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=pipe.pk,
        )

    transaction.on_commit(send_ws_message)


@receiver(card_created)
def on_card_created(sender, card, user, **kwargs):
    """Broadcast card_created event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "card_created",
            "pipe_id": card.pipe_id,
            "card": CardSerializer(card).data,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=card.pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(card_updated)
def on_card_updated(sender, card, user, updated_fields, **kwargs):
    """Broadcast card_updated event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "card_updated",
            "pipe_id": card.pipe_id,
            "card": CardSerializer(card).data,
            "updated_fields": updated_fields,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=card.pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(card_phase_changed)
def on_card_phase_changed(sender, card, user, from_phase, to_phase, **kwargs):
    """Broadcast card_phase_changed event to all pipe subscribers.

    Broadcasts to the pipe group (which covers both source and destination phases
    since all phase events for a pipe use the same group key).
    """

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "card_phase_changed",
            "pipe_id": card.pipe_id,
            "card": CardSerializer(card).data,
            "from_phase_id": from_phase.pk,
            "to_phase_id": to_phase.pk,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=card.pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(card_deleted)
def on_card_deleted(sender, card, user, **kwargs):
    """Broadcast card_deleted event to all pipe subscribers."""

    pipe_id = card.pipe_id
    card_id = card.pk

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "card_deleted",
            "pipe_id": pipe_id,
            "card_id": card_id,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(card_restored)
def on_card_restored(sender, card, **kwargs):
    """Broadcast card_restored event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "card_restored",
            "pipe_id": card.pipe_id,
            "card": CardSerializer(card).data,
        }
        pipe_page_type.broadcast(
            payload,
            pipe_id=card.pipe_id,
        )

    transaction.on_commit(send_ws_message)


@receiver(comment_created)
def on_comment_created(sender, comment, card, user, **kwargs):
    """Broadcast comment_created event to all pipe subscribers."""

    def send_ws_message():
        pipe_page_type = page_registry.get("pipe")
        payload = {
            "type": "comment_created",
            "pipe_id": card.pipe_id,
            "card_id": card.pk,
            "comment": CardCommentSerializer(comment).data,
        }
        pipe_page_type.broadcast(
            payload,
            ignore_web_socket_id=getattr(user, "web_socket_id", None),
            pipe_id=card.pipe_id,
        )

    transaction.on_commit(send_ws_message)
