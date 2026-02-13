"""Combat reference tables for The Old World.

Based on rules from:
- /rules/reference/quick-reference.md
- /rules/tactics/00-key-rules-interactions.md
"""

from .dice import d6_probability


def to_hit_melee(attacker_ws: int, defender_ws: int) -> int:
    """Calculate the roll needed to hit in melee combat.

    The Old World To-Hit Table:
    - Attacker WS HIGHER than defender: 3+
    - Attacker WS EQUAL or lower (but more than half): 4+
    - Attacker WS less than half defender (defender > 2x): 5+

    CRITICAL: Defender WS must be MORE THAN DOUBLE attacker WS for 5+ penalty.
    Exactly double = 4+ to hit.

    Args:
        attacker_ws: Attacker's Weapon Skill
        defender_ws: Defender's Weapon Skill (use rider's WS for mounted characters)

    Returns:
        Roll required to hit (3, 4, or 5)

    Examples:
        >>> to_hit_melee(5, 4)  # Higher WS
        3
        >>> to_hit_melee(4, 4)  # Equal WS
        4
        >>> to_hit_melee(3, 5)  # Lower but not less than half
        4
        >>> to_hit_melee(3, 6)  # Exactly double - NOT 5+!
        4
        >>> to_hit_melee(3, 7)  # More than double
        5
        >>> to_hit_melee(2, 6)  # More than double
        5
    """
    if attacker_ws <= 0:
        return 6  # Invalid, but handle gracefully

    if attacker_ws > defender_ws:
        return 3
    elif defender_ws > 2 * attacker_ws:
        # MORE than double required for 5+
        return 5
    else:
        # Equal or lower (but not less than half)
        return 4


def to_hit_ranged(bs: int, modifiers: int = 0) -> int:
    """Calculate the roll needed to hit with ranged attacks.

    Args:
        bs: Ballistic Skill
        modifiers: Sum of modifiers (negative values increase difficulty)

    Returns:
        Roll required to hit (capped at 2-6)
    """
    base = 7 - bs  # BS1=6+, BS2=5+, BS3=4+, BS4=3+, BS5=2+
    modified = base - modifiers  # Negative mod = harder
    return max(2, min(6, modified))


def to_wound(strength: int, toughness: int) -> int:
    """Calculate the roll needed to wound.

    Based on the to-wound chart from /rules/reference/quick-reference.md

    Args:
        strength: Attacker's Strength
        toughness: Target's Toughness

    Returns:
        Roll required to wound (2-6, or 7 if impossible)
    """
    diff = strength - toughness

    if diff >= 2:
        return 2
    elif diff == 1:
        return 3
    elif diff == 0:
        return 4
    elif diff == -1:
        return 5
    elif diff == -2:
        return 6
    elif diff == -3:
        return 6  # S vs T with -3 diff still wounds on 6
    else:
        # More than 3 toughness higher - impossible in basic rules
        # but some armies allow 6+ to wound regardless
        return 7  # Impossible without special rules


def armour_save_modifier(strength: int) -> int:
    """Calculate armour save modifier based on Strength.

    From /rules/reference/quick-reference.md:
    - S3 or less: 0
    - S4: -1
    - S5: -2
    - S6: -3
    - S7: -4
    - S8: -5
    - S9: -6
    - S10+: -7

    Args:
        strength: Attacker's Strength

    Returns:
        Armour save modifier (0 or negative)
    """
    if strength <= 3:
        return 0
    elif strength <= 10:
        return -(strength - 3)
    else:
        return -7


def modified_armour_save(base_save: int, strength: int,
                          armour_bane: int = 0) -> int:
    """Calculate modified armour save after strength and armour bane.

    Args:
        base_save: Base armour save (e.g., 4 for 4+)
        strength: Attacker's Strength
        armour_bane: Additional save modifier from Armour Bane

    Returns:
        Modified save required (7+ means no save possible)
    """
    modifier = armour_save_modifier(strength) - armour_bane
    modified = base_save - modifier  # Subtracting negative = adding
    return max(2, modified)  # Minimum 2+, but can go above 6 (no save)


def rank_bonus(models: int, models_per_rank: int, disrupted: bool = False) -> int:
    """Calculate rank bonus for combat resolution.

    Args:
        models: Total models in unit
        models_per_rank: Models per complete rank
        disrupted: If True, unit is Disrupted and gets no rank bonus

    Returns:
        Rank bonus (0 to 3)
    """
    if disrupted or models_per_rank <= 0:
        return 0

    complete_ranks = models // models_per_rank
    # Rank bonus is ranks beyond the first, capped at 3
    return min(3, max(0, complete_ranks - 1))


# Pre-calculated probability tables for quick lookup
HIT_PROBABILITY = {
    3: d6_probability(3),
    4: d6_probability(4),
    5: d6_probability(5),
    6: d6_probability(6),
}

WOUND_PROBABILITY = {
    2: d6_probability(2),
    3: d6_probability(3),
    4: d6_probability(4),
    5: d6_probability(5),
    6: d6_probability(6),
    7: 0.0,  # Impossible
}

SAVE_PROBABILITY = {
    2: d6_probability(2),
    3: d6_probability(3),
    4: d6_probability(4),
    5: d6_probability(5),
    6: d6_probability(6),
    7: 0.0,  # No save
}


__all__ = [
    "to_hit_melee",
    "to_hit_ranged",
    "to_wound",
    "armour_save_modifier",
    "modified_armour_save",
    "rank_bonus",
    "HIT_PROBABILITY",
    "WOUND_PROBABILITY",
    "SAVE_PROBABILITY",
]
