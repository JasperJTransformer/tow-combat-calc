"""Tests for dice probability calculations."""

import pytest
from tow_calc.core.dice import (
    d6_probability, d6_probability_with_reroll,
    probability_2d6_at_most, probability_2d6_at_least,
    break_test_probability
)


class TestD6Probability:
    """Test single D6 probability calculations."""

    def test_standard_probabilities(self):
        """Standard D6 probabilities."""
        assert d6_probability(1) == 1.0  # 1+ = auto
        assert d6_probability(2) == pytest.approx(5/6)
        assert d6_probability(3) == pytest.approx(4/6)
        assert d6_probability(4) == pytest.approx(3/6)
        assert d6_probability(5) == pytest.approx(2/6)
        assert d6_probability(6) == pytest.approx(1/6)
        assert d6_probability(7) == 0.0  # impossible

    def test_reroll_failures(self):
        """Rerolling all failures (e.g., Hatred)."""
        # For 4+: 0.5 + 0.5 * 0.5 = 0.75
        assert d6_probability_with_reroll(4, reroll_all_failures=True) == pytest.approx(0.75)

        # For 3+: 4/6 + 2/6 * 4/6 = 4/6 + 8/36 = 24/36 + 8/36 = 32/36
        expected = (4/6) + (2/6) * (4/6)
        assert d6_probability_with_reroll(3, reroll_all_failures=True) == pytest.approx(expected)

    def test_reroll_ones(self):
        """Rerolling 1s only."""
        # For 4+: 3/6 + 1/6 * 3/6 = 3/6 + 3/36 = 21/36
        expected = (3/6) + (1/6) * (3/6)
        assert d6_probability_with_reroll(4, reroll_ones=True) == pytest.approx(expected)


class TestTwoD6Probability:
    """Test 2D6 probability calculations."""

    def test_2d6_at_least(self):
        """Probability of rolling X or more on 2D6."""
        # 2+ = 100%
        assert probability_2d6_at_least(2) == 1.0

        # 7+ = 21/36 = 58.3%
        assert probability_2d6_at_least(7) == pytest.approx(21/36)

        # 12+ = 1/36 = 2.8%
        assert probability_2d6_at_least(12) == pytest.approx(1/36)

        # 13+ = impossible
        assert probability_2d6_at_least(13) == 0.0

    def test_2d6_at_most(self):
        """Probability of rolling X or less on 2D6."""
        # 2 or less = 1/36
        assert probability_2d6_at_most(2) == pytest.approx(1/36)

        # 7 or less = 21/36
        assert probability_2d6_at_most(7) == pytest.approx(21/36)

        # 12 or less = 100%
        assert probability_2d6_at_most(12) == 1.0


class TestBreakTest:
    """Test break test probability calculations."""

    def test_basic_break_test(self):
        """Basic break test calculation."""
        # Ld8 losing by 3 = need 5 or less to pass
        # 5 or less = 10/36 = 27.8%
        break_prob = break_test_probability(8, 3)
        pass_prob = probability_2d6_at_most(5)
        assert break_prob == pytest.approx(1 - pass_prob)

    def test_stubborn_ignored(self):
        """Stubborn ignores CR modifier (tested separately in integration)."""
        # This function doesn't know about Stubborn,
        # that's handled at a higher level
        pass

    def test_snake_eyes(self):
        """Double 1s always pass.

        Even with modified Ld of 1 or less, snake eyes should pass.
        """
        # Ld7 losing by 10 = modified Ld -3, can only pass on snake eyes
        break_prob = break_test_probability(7, 10)
        # Should be 35/36 (all but snake eyes)
        assert break_prob == pytest.approx(35/36)

    def test_auto_pass(self):
        """High modified Ld = nearly always pass."""
        # Ld10 losing by 0 = need 10 or less
        # Only fail on 11 or 12 = 3/36 = 8.3%
        break_prob = break_test_probability(10, 0)
        expected_fail = (2/36) + (1/36)  # 11 (2 ways) + 12 (1 way)
        assert break_prob == pytest.approx(expected_fail)
