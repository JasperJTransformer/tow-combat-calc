"""Attack sequence calculation: Hit -> Wound -> Save pipeline."""

from typing import Optional

from ..core.tables import (
    to_hit_melee, to_wound, modified_armour_save,
    HIT_PROBABILITY, WOUND_PROBABILITY, SAVE_PROBABILITY
)
from ..core.dice import d6_probability, d6_probability_with_reroll

# Import for save calculations with rerolls
SAVE_REROLL_PROBABILITY = {
    1: 1.0,   # Auto-pass (but doesn't exist in game)
    2: 1.0 - (1/6) * (1/6),  # 5/6 + 1/6 * 5/6 = 35/36
    3: 1.0 - (2/6) * (2/6),  # 4/6 + 2/6 * 4/6 = 32/36
    4: 1.0 - (3/6) * (3/6),  # 3/6 + 3/6 * 3/6 = 27/36 = 0.75
    5: 1.0 - (4/6) * (4/6),  # 2/6 + 4/6 * 2/6 = 20/36
    6: 1.0 - (5/6) * (5/6),  # 1/6 + 5/6 * 1/6 = 11/36
    7: 0.0,  # No save
}
from ..models.profile import CombatUnit
from ..models.combat_state import AttackResult


# Special rules that affect hit rolls
REROLL_HITS_RULES = {
    "hatred",  # Reroll misses in first round
}

# Special rules that affect wound rolls
POISON_RULES = {"poisoned_attacks"}  # Auto-wound on 6 to hit
KILLING_BLOW_RULES = {"killing_blow", "heroic_killing_blow"}

# Special rules that affect saves
ARMOUR_BANE_RULES = {"armour_bane"}  # Check for (X) value


def calculate_attacks(unit: CombatUnit, models_fighting: int,
                      is_supporting: bool = False) -> int:
    """Calculate number of attacks.

    Args:
        unit: The attacking unit
        models_fighting: Number of models that can attack
        is_supporting: True if these are supporting attacks (1 attack each)

    Returns:
        Total number of attacks
    """
    if is_supporting:
        return models_fighting  # 1 attack each

    base_attacks = unit.profile.profile.A + unit.attacks_modifier

    # Check for extra attack rules
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)

    if "frenzy" in rules:
        base_attacks += 1

    return models_fighting * max(1, base_attacks)


def calculate_hit_probability(attacker: CombatUnit, defender: CombatUnit,
                               round_number: int = 1) -> float:
    """Calculate probability of hitting.

    Args:
        attacker: Attacking unit
        defender: Defending unit
        round_number: Combat round (for Hatred rerolls)

    Returns:
        Hit probability (0.0 to 1.0)
    """
    attacker_ws = attacker.profile.profile.WS
    defender_ws = defender.profile.effective_ws

    to_hit = to_hit_melee(attacker_ws, defender_ws)
    base_prob = HIT_PROBABILITY.get(to_hit, 0.0)

    # Check for rerolls
    rules = set(r.lower().replace(" ", "_") for r in
                attacker.profile.special_rules + attacker.profile.faction_rules)

    if "hatred" in rules and round_number == 1:
        # Reroll all failed hits in first round
        return d6_probability_with_reroll(to_hit, reroll_all_failures=True)

    return base_prob


def calculate_wound_probability(attacker: CombatUnit, defender: CombatUnit) -> float:
    """Calculate probability of wounding.

    Args:
        attacker: Attacking unit
        defender: Defending unit

    Returns:
        Wound probability (0.0 to 1.0)
    """
    strength = attacker.effective_strength
    toughness = defender.effective_toughness

    to_wound_roll = to_wound(strength, toughness)
    base_prob = WOUND_PROBABILITY.get(to_wound_roll, 0.0)

    # Check for enemy reroll wounds (e.g., Trickster's Helm)
    # If defender has this, attacker must reroll successful wounds
    if hasattr(defender, 'enemy_reroll_wounds') and defender.enemy_reroll_wounds:
        # P(wound after reroll) = P(wound) * P(wound) = base_prob^2
        return base_prob * base_prob

    return base_prob


def calculate_save_probability(attacker: CombatUnit, defender: CombatUnit) -> float:
    """Calculate probability of making an armour save.

    Args:
        attacker: Attacking unit (for strength modifier)
        defender: Defending unit

    Returns:
        Save probability (0.0 to 1.0)
    """
    # Check for no armour saves allowed (e.g., Obsidian Blade)
    if hasattr(attacker, 'no_armour_saves') and attacker.no_armour_saves:
        return 0.0

    base_save = defender.effective_armour_save
    if base_save is None:
        return 0.0

    # Calculate armour bane from magic items first
    armour_bane = getattr(attacker, 'armour_bane', 0)

    # Then check special rules for additional armour bane
    for rule in attacker.profile.special_rules:
        rule_lower = rule.lower()
        if "armour_bane" in rule_lower or "armour bane" in rule_lower:
            # Extract value if present (e.g., "Armour Bane (2)")
            import re
            match = re.search(r'\((\d+)\)', rule)
            if match:
                armour_bane += int(match.group(1))
            else:
                armour_bane += 1

    modified_save = modified_armour_save(
        base_save, attacker.effective_strength, armour_bane
    )

    # Check for reroll armour saves (e.g., Dawnstone)
    if hasattr(defender, 'reroll_armour_saves') and defender.reroll_armour_saves:
        return SAVE_REROLL_PROBABILITY.get(modified_save, 0.0)

    return SAVE_PROBABILITY.get(modified_save, 0.0)


def calculate_ward_probability(defender: CombatUnit) -> float:
    """Calculate probability of making a ward save.

    Args:
        defender: Defending unit

    Returns:
        Ward save probability (0.0 to 1.0)
    """
    ward = defender.effective_ward_save
    if ward is None:
        return 0.0

    return SAVE_PROBABILITY.get(ward, 0.0)


def calculate_attack_result(attacker: CombatUnit, defender: CombatUnit,
                            models_fighting: int, supporting_models: int = 0,
                            round_number: int = 1) -> AttackResult:
    """Calculate expected wounds from an attack.

    Args:
        attacker: Attacking unit
        defender: Defending unit
        models_fighting: Models in front rank
        supporting_models: Models making supporting attacks
        round_number: Combat round number

    Returns:
        AttackResult with expected values and probabilities
    """
    # Calculate total attacks
    front_attacks = calculate_attacks(attacker, models_fighting)
    support_attacks = calculate_attacks(attacker, supporting_models, is_supporting=True)
    total_attacks = front_attacks + support_attacks

    # Calculate probabilities
    hit_prob = calculate_hit_probability(attacker, defender, round_number)
    wound_prob = calculate_wound_probability(attacker, defender)
    save_prob = calculate_save_probability(attacker, defender)
    ward_prob = calculate_ward_probability(defender)

    # Expected values
    expected_hits = total_attacks * hit_prob
    expected_wounds = expected_hits * wound_prob

    # Failed saves (armour, then ward)
    unsaved_after_armour = expected_wounds * (1 - save_prob)
    unsaved_after_ward = unsaved_after_armour * (1 - ward_prob)

    return AttackResult(
        attacks=total_attacks,
        hits=expected_hits,
        wounds=expected_wounds,
        unsaved_wounds=unsaved_after_ward,
        hit_probability=hit_prob,
        wound_probability=wound_prob,
        save_probability=save_prob + (1 - save_prob) * ward_prob,  # Combined
    )


def calculate_special_wounds(attacker: CombatUnit, expected_hits: float,
                              defender: CombatUnit) -> dict:
    """Calculate wounds from special rules like Killing Blow, Poison.

    Args:
        attacker: Attacking unit
        expected_hits: Expected number of hits
        defender: Defending unit

    Returns:
        Dict with special wound sources and counts
    """
    special = {}
    rules = set(r.lower().replace(" ", "_") for r in
                attacker.profile.special_rules + attacker.profile.faction_rules)

    # Poisoned Attacks: 6s to hit auto-wound
    if "poisoned_attacks" in rules:
        # 1/6 of hits are auto-wounds
        special["poison"] = expected_hits / 6

    # Killing Blow: 6s to wound cause instant death (vs infantry/cavalry)
    if "killing_blow" in rules:
        # Check if target is valid (single wound infantry/cavalry)
        if defender.profile.profile.W == 1:
            # This is complex - for now note it as a possibility
            special["killing_blow_chance"] = 1/6

    return special


__all__ = [
    "calculate_attacks",
    "calculate_hit_probability",
    "calculate_wound_probability",
    "calculate_save_probability",
    "calculate_ward_probability",
    "calculate_attack_result",
    "calculate_special_wounds",
]
