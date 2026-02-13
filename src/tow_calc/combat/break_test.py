"""Break test and pursuit calculations.

Based on rules from /rules/tactics/00-key-rules-interactions.md:
- More than double unit strength: Falls Back converts to Break
- Snake eyes (double 1s) always hold
- Stubborn ignores CR modifier
"""

from ..core.dice import probability_2d6_at_most, two_d6_distribution
from ..models.profile import CombatUnit
from ..models.combat_state import CombatContext


def calculate_break_probability(
    unit: CombatUnit,
    cr_difference: int,
    enemy_unit_strength: int
) -> dict:
    """Calculate break test probabilities.

    Args:
        unit: The unit taking the break test
        cr_difference: How much they lost by (positive = losing)
        enemy_unit_strength: Enemy's total unit strength

    Returns:
        Dict with 'break', 'fall_back', 'hold' probabilities
    """
    if cr_difference <= 0:
        # Won or drew - no break test
        return {"break": 0.0, "fall_back": 0.0, "hold": 1.0}

    leadership = unit.profile.profile.Ld

    # Check Stubborn - ignore CR modifier
    rules = set(r.lower().replace(" ", "_") for r in
                unit.profile.special_rules + unit.profile.faction_rules)

    if "stubborn" in rules:
        modified_ld = leadership
    else:
        modified_ld = leadership - cr_difference

    # Check Unbreakable
    if "unbreakable" in rules:
        return {"break": 0.0, "fall_back": 0.0, "hold": 1.0}

    # Check if enemy has >2x unit strength (Falls Back -> Break)
    unit_strength = unit.total_unit_strength
    enemy_doubles = enemy_unit_strength > (2 * unit_strength)

    dist = two_d6_distribution()

    # Double 1s always hold (give ground)
    snake_eyes_prob = 1/36

    if modified_ld <= 2:
        # Can only pass on snake eyes
        if enemy_doubles:
            # Even snake eyes might not save you... actually snake eyes always hold
            return {
                "break": 1.0 - snake_eyes_prob,
                "fall_back": 0.0,
                "hold": snake_eyes_prob
            }
        else:
            return {
                "break": 1.0 - snake_eyes_prob,
                "fall_back": 0.0,
                "hold": snake_eyes_prob
            }

    if modified_ld >= 12:
        # Always pass (unless natural > Ld, but modified >= 12 means pass)
        return {"break": 0.0, "fall_back": 0.0, "hold": 1.0}

    # Calculate probabilities
    hold_prob = 0.0
    fall_back_prob = 0.0
    break_prob = 0.0

    for roll, prob in dist.items():
        natural_pass = roll <= leadership
        modified_pass = roll <= modified_ld

        # Snake eyes always hold
        if roll == 2:
            hold_prob += prob
        elif modified_pass:
            hold_prob += prob
        elif natural_pass and not modified_pass:
            # Would Fall Back in Good Order
            if enemy_doubles:
                # Converts to Break
                break_prob += prob
            else:
                fall_back_prob += prob
        else:
            # Clear fail
            break_prob += prob

    return {
        "break": break_prob,
        "fall_back": fall_back_prob,
        "hold": hold_prob
    }


def describe_break_test(
    unit_name: str,
    leadership: int,
    cr_difference: int,
    result: dict
) -> str:
    """Generate human-readable break test description."""
    if cr_difference <= 0:
        return f"{unit_name} won/drew - no break test needed"

    modified_ld = leadership - cr_difference

    lines = [
        f"{unit_name} Break Test:",
        f"  Leadership {leadership} - {cr_difference} CR = {modified_ld}",
        f"  Need to roll {modified_ld} or less on 2D6",
        f"  Break: {result['break']*100:.1f}%",
    ]

    if result['fall_back'] > 0:
        lines.append(f"  Fall Back: {result['fall_back']*100:.1f}%")

    lines.append(f"  Hold: {result['hold']*100:.1f}%")

    return "\n".join(lines)


def pursuit_probability(pursuer_movement: int, flee_movement: int) -> float:
    """Calculate probability of catching a fleeing unit.

    Both units roll 2D6 + Movement.

    Args:
        pursuer_movement: Pursuer's Movement value
        flee_movement: Fleeing unit's Movement value

    Returns:
        Probability of catching the fleeing unit
    """
    # Pursuer: 2D6 + M
    # Fleeing: 2D6 + M
    # Catch if pursuer total >= fleeing total

    # This is equivalent to: (2D6 pursuer - 2D6 flee) >= (flee_M - pursuer_M)
    # The difference of two 2D6 rolls has a known distribution

    movement_diff = flee_movement - pursuer_movement  # Positive = harder to catch

    # Generate distribution of (pursuer 2D6) - (flee 2D6)
    dist = two_d6_distribution()
    catch_prob = 0.0

    for p_roll, p_prob in dist.items():
        for f_roll, f_prob in dist.items():
            pursuer_total = p_roll + pursuer_movement
            flee_total = f_roll + flee_movement

            if pursuer_total >= flee_total:
                catch_prob += p_prob * f_prob

    return catch_prob


__all__ = [
    "calculate_break_probability",
    "describe_break_test",
    "pursuit_probability",
]
