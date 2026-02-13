"""Full combat simulation combining all modules."""

from typing import Optional

from ..models.profile import CombatUnit
from ..models.combat_state import (
    CombatContext, CombatRoundResult, AttackResult, AttackDirection
)
from .initiative import determine_initiative_order, describe_initiative_order
from .attack_sequence import calculate_attack_result
from .combat_resolution import calculate_cr_difference, describe_combat_resolution
from .break_test import calculate_break_probability


def simulate_combat_round(context: CombatContext) -> CombatRoundResult:
    """Simulate a complete combat round.

    Args:
        context: Combat context with both units

    Returns:
        CombatRoundResult with all calculations
    """
    # Determine initiative order
    initiative_order = determine_initiative_order(context)

    # Calculate models fighting
    attacker_front = min(context.attacker.model_count, context.attacker.rank_width)
    attacker_support = min(
        max(0, context.attacker.model_count - attacker_front),
        context.attacker.rank_width
    )

    defender_front = min(context.defender.model_count, context.defender.rank_width)
    defender_support = min(
        max(0, context.defender.model_count - defender_front),
        context.defender.rank_width
    )

    # Calculate attack results
    attacker_result = calculate_attack_result(
        context.attacker, context.defender,
        attacker_front, attacker_support,
        context.round_number
    )

    defender_result = calculate_attack_result(
        context.defender, context.attacker,
        defender_front, defender_support,
        context.round_number
    )

    # Calculate combat resolution
    attacker_wounds = int(round(attacker_result.unsaved_wounds))
    defender_wounds = int(round(defender_result.unsaved_wounds))

    attacker_cr, defender_cr, cr_diff = calculate_cr_difference(
        attacker_wounds, defender_wounds, context
    )

    # Calculate break probabilities
    if cr_diff > 0:
        # Attacker winning, defender tests
        defender_break = calculate_break_probability(
            context.defender, cr_diff,
            context.attacker.total_unit_strength
        )
        attacker_break = {"break": 0.0, "fall_back": 0.0, "hold": 1.0}
    elif cr_diff < 0:
        # Defender winning, attacker tests
        attacker_break = calculate_break_probability(
            context.attacker, abs(cr_diff),
            context.defender.total_unit_strength
        )
        defender_break = {"break": 0.0, "fall_back": 0.0, "hold": 1.0}
    else:
        # Draw
        attacker_break = {"break": 0.0, "fall_back": 0.0, "hold": 1.0}
        defender_break = {"break": 0.0, "fall_back": 0.0, "hold": 1.0}

    return CombatRoundResult(
        attacker_wounds_dealt=attacker_result.unsaved_wounds,
        defender_wounds_dealt=defender_result.unsaved_wounds,
        attacker_cr=float(attacker_cr.total),
        defender_cr=float(defender_cr.total),
        cr_difference=float(cr_diff),
        attacker_break_probability=attacker_break["break"] + attacker_break["fall_back"],
        defender_break_probability=defender_break["break"] + defender_break["fall_back"],
        initiative_order=initiative_order,
        attack_details={
            "attacker": attacker_result,
            "defender": defender_result,
        }
    )


def format_combat_result(result: CombatRoundResult, context: CombatContext) -> str:
    """Format combat result as readable text."""
    lines = []

    # Initiative order
    lines.append("=== Initiative Order ===")
    lines.append(describe_initiative_order(result.initiative_order))
    lines.append("")

    # Attacker's attacks
    att = result.attack_details["attacker"]
    lines.append(f"=== {context.attacker.profile.name} Attacks ===")
    lines.append(f"  {att.attacks} attacks")
    lines.append(f"  {att.hit_probability*100:.0f}% to hit -> {att.hits:.1f} hits")
    lines.append(f"  {att.wound_probability*100:.0f}% to wound -> {att.wounds:.1f} wounds")
    lines.append(f"  After saves -> {att.unsaved_wounds:.1f} unsaved wounds")
    lines.append("")

    # Defender's attacks
    deff = result.attack_details["defender"]
    lines.append(f"=== {context.defender.profile.name} Attacks ===")
    lines.append(f"  {deff.attacks} attacks")
    lines.append(f"  {deff.hit_probability*100:.0f}% to hit -> {deff.hits:.1f} hits")
    lines.append(f"  {deff.wound_probability*100:.0f}% to wound -> {deff.wounds:.1f} wounds")
    lines.append(f"  After saves -> {deff.unsaved_wounds:.1f} unsaved wounds")
    lines.append("")

    # Combat resolution
    lines.append("=== Combat Resolution ===")
    lines.append(f"  {context.attacker.profile.name}: {result.attacker_cr:.0f} CR")
    lines.append(f"  {context.defender.profile.name}: {result.defender_cr:.0f} CR")

    if result.cr_difference > 0:
        lines.append(f"  {context.attacker.profile.name} wins by {abs(result.cr_difference):.0f}")
        lines.append(f"  {context.defender.profile.name} break probability: {result.defender_break_probability*100:.1f}%")
    elif result.cr_difference < 0:
        lines.append(f"  {context.defender.profile.name} wins by {abs(result.cr_difference):.0f}")
        lines.append(f"  {context.attacker.profile.name} break probability: {result.attacker_break_probability*100:.1f}%")
    else:
        lines.append("  Combat is a draw!")

    return "\n".join(lines)


__all__ = [
    "simulate_combat_round",
    "format_combat_result",
]
