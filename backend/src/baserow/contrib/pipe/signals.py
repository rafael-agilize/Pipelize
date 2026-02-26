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

# Card lifecycle signals
# sender: CardHandler, card, user
card_created = Signal()

# sender: CardHandler, card, user, updated_fields
card_updated = Signal()

# sender: CardService, card, user, from_phase, to_phase
card_phase_changed = Signal()

# sender: CardHandler, card, user
card_deleted = Signal()

# sender: CardTrashableItemType, card
card_restored = Signal()

# sender: CardCommentHandler, comment, card, user
comment_created = Signal()

# Phase rule lifecycle signals
# sender: PhaseRuleHandler, rule, user
phase_rule_created = Signal()

# sender: PhaseRuleHandler, rule, user
phase_rule_updated = Signal()

# sender: PhaseRuleHandler, rule_id, user
phase_rule_deleted = Signal()
