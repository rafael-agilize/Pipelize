from django.dispatch import Signal

# Phase lifecycle signals
# sender: PhaseHandler, phase, user
phase_created = Signal()

# sender: PhaseHandler, phase, user
phase_updated = Signal()

# sender: PhaseHandler, phase_id, pipe, user
phase_deleted = Signal()

# sender: PhaseHandler, pipe, user, order
phases_reordered = Signal()
