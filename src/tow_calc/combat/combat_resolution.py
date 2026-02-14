"""Combat resolution calculation.

Based on rules from /rules/phases/06-combat-phase.md and
/rules/tactics/00-key-rules-interactions.md

Key points:
- Only wounds from CURRENT combat round count
- Rank bonus max +3
- Disrupted units lose rank bonus
- Flank/rear attacks: +1/+2 AND enemy loses rank bonus
"""

from ..models.profile import CombatUnit
from ..models.combat_state import (
    CombatContext, CombatResolution, AttackDirection
)


def calculate_combat_resolution(
    unit: CombatUnit,
    wounds_dealt: int,
    context: CombatContext,
    is_attacker: bool = True
) -> CombatResolution:
    """Calculate combat resolution score for a unit.

    Args:
        unit: The unit to calculate CR for
        wounds_dealt: Wounds this unit dealt this round
        context: Combat context
        is_attacker: True if this is the attacker

    Returns:
        CombatResolution breakdown
    """
    cr = CombatResolution()

    # Wounds (only current round!)
    cr.wounds = wounds_dealt

    # Rank bonus (max +3, lost if disrupted or flanked/reared)
    direction = context.attacker_direction if is_attacker else context.defender_direction
    enemy_direction = context.defender_direction if is_attacker else context.attacker_direction

    # Check if we're being flanked/reared (lose rank bonus)
    is_flanked_or_reared = enemy_direction in (AttackDirection.FLANK, AttackDirection.REAR)

    if not unit.is_disrupted and not is_flanked_or_reared:
        cr.rank_bonus = unit.rank_bonus()

    # Standards
    if unit.has_standard:
        cr.standard = 1
    if unit.has_battle_standard:
        cr.battle_standard = 1

    # Flank/Rear bonuses (for attacking from that direction)
    if direction == AttackDirection.FLANK:
        cr.flank = 1
    elif direction == AttackDirection.REAR:
        cr.rear = 2

    # High ground
    if is_attacker and context.attacker_on_high_ground:
        cr.high_ground = 1
    elif not is_attacker and context.defender_on_high_ground:
        cr.high_ground = 1

    # Charge bonus (only for charger in first round)
    if unit.is_charging and context.round_number == 1:
        cr.charge = 1

    # Outnumber - need to compare total unit strength
    attacker_us = context.attacker.total_unit_strength
    defender_us = context.defender.total_unit_strength

    if is_attacker and attacker_us > defender_us:
        cr.outnumber = 1
    elif not is_attacker and defender_us > attacker_us:
        cr.outnumber = 1

    # Magic item bonuses (e.g., War Banner +1 CR)
    if hasattr(unit, 'cr_bonus') and unit.cr_bonus:
        cr.magic_items = unit.cr_bonus

    return cr


def calculate_cr_difference(
    attacker_wounds: int,
    defender_wounds: int,
    context: CombatContext
) -> tuple[CombatResolution, CombatResolution, int]:
    """Calculate combat resolution for both sides and the difference.

    Args:
        attacker_wounds: Wounds dealt by attacker
        defender_wounds: Wounds dealt by defender
        context: Combat context

    Returns:
        Tuple of (attacker_cr, defender_cr, difference)
        Positive difference = attacker winning
    """
    attacker_cr = calculate_combat_resolution(
        context.attacker, attacker_wounds, context, is_attacker=True
    )
    defender_cr = calculate_combat_resolution(
        context.defender, defender_wounds, context, is_attacker=False
    )

    difference = attacker_cr.total - defender_cr.total

    return attacker_cr, defender_cr, difference


def describe_combat_resolution(cr: CombatResolution, unit_name: str) -> str:
    """Generate human-readable CR breakdown."""
    parts = []

    if cr.wounds > 0:
        parts.append(f"{cr.wounds} wound{'s' if cr.wounds != 1 else ''}")
    if cr.rank_bonus > 0:
        parts.append(f"+{cr.rank_bonus} ranks")
    if cr.standard > 0:
        parts.append("+1 standard")
    if cr.battle_standard > 0:
        parts.append("+1 BSB")
    if cr.flank > 0:
        parts.append("+1 flank")
    if cr.rear > 0:
        parts.append("+2 rear")
    if cr.high_ground > 0:
        parts.append("+1 high ground")
    if cr.charge > 0:
        parts.append("+1 charge")
    if cr.outnumber > 0:
        parts.append("+1 outnumber")
    if cr.magic_items > 0:
        parts.append(f"+{cr.magic_items} magic items")

    if not parts:
        return f"{unit_name}: 0 CR"

    return f"{unit_name}: {' + '.join(parts)} = {cr.total} CR"


__all__ = [
    "calculate_combat_resolution",
    "calculate_cr_difference",
    "describe_combat_resolution",
]
