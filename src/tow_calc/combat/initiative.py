"""Initiative order calculation with Strikes First/Last handling.

Based on rules from /rules/tactics/00-key-rules-interactions.md:
- Strikes First and Strikes Last cancel each other out
- Always Strikes First/Last cannot be cancelled
- Elven Reflexes gives +1 Initiative in round 1
- Charge bonus up to +3 (front), +4 (flank), unlimited (rear)
"""

from typing import Optional

from ..models.combat_state import InitiativeStep, CombatContext, AttackDirection


# Rules that grant Strikes First
STRIKES_FIRST_RULES = {
    "strikes_first",
    "elven_reflexes",  # High Elves (also +1 I round 1)
    "murderous_prowess",  # Dark Elves
}

# Rules that grant Strikes Last
STRIKES_LAST_RULES = {
    "strikes_last",
    "great_weapon",  # Equipment, not a rule per se
}

# Rules that grant Always Strikes First (cannot be cancelled)
ALWAYS_STRIKES_FIRST_RULES = {
    "always_strikes_first",
}

# Rules that grant Always Strikes Last (cannot be cancelled)
ALWAYS_STRIKES_LAST_RULES = {
    "always_strikes_last",
}


def has_strikes_first(unit, round_number: int = 1) -> bool:
    """Check if unit has Strikes First from any source."""
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)

    # Elven Reflexes only gives SF in first round
    if "elven_reflexes" in rules and round_number > 1:
        rules.discard("elven_reflexes")

    return bool(rules & STRIKES_FIRST_RULES)


def has_strikes_last(unit) -> bool:
    """Check if unit has Strikes Last from any source."""
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)
    equipment = set(e.lower().replace(" ", "_") for e in unit.profile.equipment)

    if "great_weapon" in equipment:
        return True

    return bool(rules & STRIKES_LAST_RULES)


def has_always_strikes_first(unit) -> bool:
    """Check if unit has Always Strikes First (cannot be cancelled)."""
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)
    return bool(rules & ALWAYS_STRIKES_FIRST_RULES)


def has_always_strikes_last(unit) -> bool:
    """Check if unit has Always Strikes Last (cannot be cancelled)."""
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)
    return bool(rules & ALWAYS_STRIKES_LAST_RULES)


def calculate_effective_initiative(unit, round_number: int = 1) -> int:
    """Calculate effective initiative including modifiers.

    Args:
        unit: CombatUnit
        round_number: Combat round number

    Returns:
        Effective initiative value
    """
    base = unit.profile.profile.I + unit.initiative_modifier

    # Elven Reflexes: +1 I in round 1
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)
    if "elven_reflexes" in rules and round_number == 1:
        base += 1

    # Charge bonus
    if unit.is_charging:
        base += min(3, unit.charge_distance)

    return max(1, base)


def determine_initiative_order(context: CombatContext) -> list[InitiativeStep]:
    """Determine the order of attacks based on initiative and special rules.

    The key interaction from /rules/tactics/00-key-rules-interactions.md:
    - Strikes First + Strikes Last = cancel out, use normal Initiative
    - Always Strikes First/Last cannot be cancelled

    Returns:
        List of InitiativeSteps in attack order
    """
    steps = []

    attacker = context.attacker
    defender = context.defender
    round_num = context.round_number

    # Calculate initiative values
    attacker_i = calculate_effective_initiative(attacker, round_num)
    defender_i = calculate_effective_initiative(defender, round_num)

    # Determine Strikes First/Last status
    attacker_sf = has_strikes_first(attacker, round_num)
    attacker_sl = has_strikes_last(attacker)
    attacker_asf = has_always_strikes_first(attacker)
    attacker_asl = has_always_strikes_last(attacker)

    defender_sf = has_strikes_first(defender, round_num)
    defender_sl = has_strikes_last(defender)
    defender_asf = has_always_strikes_first(defender)
    defender_asl = has_always_strikes_last(defender)

    # Resolve SF/SL cancellation
    # Always variants cannot be cancelled
    attacker_effective_sf = attacker_asf or (attacker_sf and not attacker_sl)
    attacker_effective_sl = attacker_asl or (attacker_sl and not attacker_sf)
    defender_effective_sf = defender_asf or (defender_sf and not defender_sl)
    defender_effective_sl = defender_asl or (defender_sl and not defender_sf)

    # Special case: If both SF and SL (not Always), they cancel
    if attacker_sf and attacker_sl and not attacker_asf and not attacker_asl:
        attacker_effective_sf = False
        attacker_effective_sl = False

    if defender_sf and defender_sl and not defender_asf and not defender_asl:
        defender_effective_sf = False
        defender_effective_sl = False

    # Create initiative steps
    attacker_step = InitiativeStep(
        initiative=attacker_i,
        attacker="attacker",
        is_strikes_first=attacker_effective_sf,
        is_strikes_last=attacker_effective_sl,
        is_always_strikes_first=attacker_asf,
        is_always_strikes_last=attacker_asl,
    )

    defender_step = InitiativeStep(
        initiative=defender_i,
        attacker="defender",
        is_strikes_first=defender_effective_sf,
        is_strikes_last=defender_effective_sl,
        is_always_strikes_first=defender_asf,
        is_always_strikes_last=defender_asl,
    )

    # Sort by priority:
    # 1. Always Strikes First
    # 2. Strikes First
    # 3. Normal Initiative (higher first)
    # 4. Strikes Last
    # 5. Always Strikes Last

    def priority_key(step: InitiativeStep) -> tuple:
        # Lower tuple = goes first
        if step.is_always_strikes_first:
            return (0, -step.initiative)
        elif step.is_strikes_first:
            return (1, -step.initiative)
        elif step.is_strikes_last:
            return (3, -step.initiative)
        elif step.is_always_strikes_last:
            return (4, -step.initiative)
        else:
            return (2, -step.initiative)

    steps = sorted([attacker_step, defender_step], key=priority_key)

    return steps


def describe_initiative_order(steps: list[InitiativeStep]) -> str:
    """Generate human-readable description of initiative order."""
    descriptions = []
    for step in steps:
        modifiers = []
        if step.is_always_strikes_first:
            modifiers.append("Always Strikes First")
        elif step.is_strikes_first:
            modifiers.append("Strikes First")
        if step.is_always_strikes_last:
            modifiers.append("Always Strikes Last")
        elif step.is_strikes_last:
            modifiers.append("Strikes Last")

        mod_str = f" ({', '.join(modifiers)})" if modifiers else ""
        descriptions.append(f"{step.attacker.title()} at I{step.initiative}{mod_str}")

    return " -> ".join(descriptions)


__all__ = [
    "has_strikes_first",
    "has_strikes_last",
    "has_always_strikes_first",
    "has_always_strikes_last",
    "calculate_effective_initiative",
    "determine_initiative_order",
    "describe_initiative_order",
]
