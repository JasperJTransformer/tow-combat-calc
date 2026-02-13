"""Dice probability calculations for The Old World."""

from functools import lru_cache

import numpy as np


def d6_probability(target: int) -> float:
    """Probability of rolling target or higher on a D6.

    Args:
        target: The minimum roll needed (e.g., 4 means 4+)

    Returns:
        Probability as a float between 0 and 1
    """
    if target <= 1:
        return 1.0
    if target > 6:
        return 0.0
    return (7 - target) / 6.0


def d6_probability_with_reroll(target: int, reroll_ones: bool = False,
                                reroll_all_failures: bool = False) -> float:
    """Probability of success with reroll options.

    Args:
        target: The minimum roll needed
        reroll_ones: If True, reroll natural 1s
        reroll_all_failures: If True, reroll all failed rolls

    Returns:
        Probability as a float between 0 and 1
    """
    base_prob = d6_probability(target)

    if reroll_all_failures:
        # P(success) + P(fail) * P(success)
        fail_prob = 1.0 - base_prob
        return base_prob + fail_prob * base_prob
    elif reroll_ones:
        # Rerolling 1s: remove the 1/6 chance of rolling 1, add 1/6 * base_prob
        return base_prob + (1/6) * base_prob

    return base_prob


@lru_cache(maxsize=256)
def two_d6_distribution() -> dict[int, float]:
    """Returns probability distribution for 2D6.

    Returns:
        Dict mapping each possible sum (2-12) to its probability
    """
    dist = {}
    for i in range(1, 7):
        for j in range(1, 7):
            total = i + j
            dist[total] = dist.get(total, 0) + 1/36
    return dist


def probability_2d6_at_least(target: int) -> float:
    """Probability of rolling target or higher on 2D6.

    Args:
        target: The minimum roll needed

    Returns:
        Probability as a float between 0 and 1
    """
    if target <= 2:
        return 1.0
    if target > 12:
        return 0.0

    dist = two_d6_distribution()
    return sum(prob for roll, prob in dist.items() if roll >= target)


def probability_2d6_at_most(target: int) -> float:
    """Probability of rolling target or lower on 2D6.

    Args:
        target: The maximum roll

    Returns:
        Probability as a float between 0 and 1
    """
    if target < 2:
        return 0.0
    if target >= 12:
        return 1.0

    dist = two_d6_distribution()
    return sum(prob for roll, prob in dist.items() if roll <= target)


def break_test_probability(leadership: int, combat_result_diff: int) -> float:
    """Probability of failing a break test.

    Args:
        leadership: Unit's Leadership value
        combat_result_diff: Combat result difference (negative means losing)

    Returns:
        Probability of failing the break test (0 to 1)
    """
    modified_ld = leadership - abs(combat_result_diff)

    # Snake eyes always hold
    if modified_ld <= 2:
        return 1.0 - (1/36)  # Only pass on double 1s

    # Need to roll modified_ld or less to pass
    pass_prob = probability_2d6_at_most(modified_ld)

    return 1.0 - pass_prob


def expected_wounds(attacks: int, hit_prob: float, wound_prob: float,
                    save_prob: float = 0.0) -> float:
    """Calculate expected wounds from an attack sequence.

    Args:
        attacks: Number of attacks
        hit_prob: Probability of hitting
        wound_prob: Probability of wounding (given a hit)
        save_prob: Probability of making an armour save

    Returns:
        Expected number of unsaved wounds
    """
    return attacks * hit_prob * wound_prob * (1 - save_prob)


def simulate_combat_round(attacks: int, hit_prob: float, wound_prob: float,
                          save_prob: float = 0.0, trials: int = 10000) -> dict:
    """Monte Carlo simulation of a combat round.

    Args:
        attacks: Number of attacks
        hit_prob: Probability of hitting
        wound_prob: Probability of wounding
        save_prob: Probability of making a save
        trials: Number of simulation runs

    Returns:
        Dict with statistics (mean, std, min, max, distribution)
    """
    rng = np.random.default_rng()

    # Generate random rolls for all trials at once
    hits = rng.binomial(attacks, hit_prob, trials)
    wounds = np.array([rng.binomial(h, wound_prob) for h in hits])
    unsaved = np.array([rng.binomial(w, 1 - save_prob) for w in wounds])

    # Calculate distribution
    unique, counts = np.unique(unsaved, return_counts=True)
    distribution = {int(k): int(v) / trials for k, v in zip(unique, counts)}

    return {
        "mean": float(np.mean(unsaved)),
        "std": float(np.std(unsaved)),
        "min": int(np.min(unsaved)),
        "max": int(np.max(unsaved)),
        "median": float(np.median(unsaved)),
        "distribution": distribution,
    }


__all__ = [
    "d6_probability",
    "d6_probability_with_reroll",
    "two_d6_distribution",
    "probability_2d6_at_least",
    "probability_2d6_at_most",
    "break_test_probability",
    "expected_wounds",
    "simulate_combat_round",
]
