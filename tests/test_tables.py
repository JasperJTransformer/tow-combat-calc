"""Tests for combat tables."""

import pytest
from tow_calc.core.tables import (
    to_hit_melee, to_hit_ranged, to_wound,
    armour_save_modifier, modified_armour_save
)


class TestToHitMelee:
    """Test WS comparison to-hit table.

    From /rules/reference/quick-reference.md:
    - Higher or Equal: 3+
    - Lower (but not less than half): 4+
    - Less than half (defender > 2x attacker): 5+

    CRITICAL: Exactly double = 4+, NOT 5+
    """

    def test_equal_ws(self):
        """Equal WS = 4+"""
        assert to_hit_melee(4, 4) == 4
        assert to_hit_melee(7, 7) == 4

    def test_higher_ws(self):
        """Higher attacker WS = 3+"""
        assert to_hit_melee(5, 4) == 3
        assert to_hit_melee(7, 3) == 3
        assert to_hit_melee(7, 6) == 3  # Higher, not equal

    def test_lower_ws(self):
        """Lower but not less than half = 4+"""
        assert to_hit_melee(4, 5) == 4
        assert to_hit_melee(3, 5) == 4

    def test_exactly_double_ws(self):
        """CRITICAL: Exactly double = 4+ (NOT 5+)

        This is a common mistake. WS6 is exactly double WS3,
        so WS3 vs WS6 should hit on 4+.
        """
        assert to_hit_melee(3, 6) == 4  # 6 = 2 * 3
        assert to_hit_melee(2, 4) == 4  # 4 = 2 * 2
        assert to_hit_melee(4, 8) == 4  # 8 = 2 * 4

    def test_more_than_double_ws(self):
        """More than double = 5+"""
        assert to_hit_melee(3, 7) == 5  # 7 > 2 * 3
        assert to_hit_melee(2, 5) == 5  # 5 > 2 * 2
        assert to_hit_melee(2, 6) == 5  # 6 > 2 * 2

    def test_dragons_vs_dragons(self):
        """Example: Star Dragon (WS7) vs Dreadlord (WS7)

        From /rules/tactics/00-key-rules-interactions.md:
        When attacking ridden monsters, use rider's WS.
        WS7 vs WS7 = 4+ to hit (equal WS)
        WS7 vs WS6 = 3+ to hit (higher WS)
        """
        # Star Dragon attacking Dreadlord on Black Dragon
        # Uses Dreadlord's WS7, not Dragon's WS6
        assert to_hit_melee(7, 7) == 4  # WS7 vs WS7 = equal = 4+
        assert to_hit_melee(7, 6) == 3  # WS7 vs WS6 = higher = 3+


class TestToWound:
    """Test S vs T to-wound table."""

    def test_equal_st(self):
        """Equal S and T = 4+"""
        assert to_wound(4, 4) == 4

    def test_s_greater(self):
        """S > T"""
        assert to_wound(5, 4) == 3  # S = T+1
        assert to_wound(6, 4) == 2  # S >= T+2
        assert to_wound(7, 4) == 2

    def test_s_less(self):
        """S < T"""
        assert to_wound(3, 4) == 5  # S = T-1
        assert to_wound(2, 4) == 6  # S = T-2
        assert to_wound(1, 4) == 6  # S = T-3 (still 6)

    def test_impossible(self):
        """S much less than T = impossible (7+)"""
        assert to_wound(1, 10) == 7


class TestArmourSave:
    """Test armour save modifiers."""

    def test_low_strength(self):
        """S3 or less = no modifier"""
        assert armour_save_modifier(1) == 0
        assert armour_save_modifier(2) == 0
        assert armour_save_modifier(3) == 0

    def test_medium_strength(self):
        """S4-6 modifiers"""
        assert armour_save_modifier(4) == -1
        assert armour_save_modifier(5) == -2
        assert armour_save_modifier(6) == -3

    def test_high_strength(self):
        """S7+ modifiers"""
        assert armour_save_modifier(7) == -4
        assert armour_save_modifier(8) == -5
        assert armour_save_modifier(9) == -6
        assert armour_save_modifier(10) == -7

    def test_modified_save(self):
        """Test modified armour save calculation."""
        # 4+ save vs S3 = 4+ (no modifier)
        assert modified_armour_save(4, 3) == 4

        # 4+ save vs S4 = 5+ (-1 modifier)
        assert modified_armour_save(4, 4) == 5

        # 4+ save vs S6 = 7+ (no save)
        assert modified_armour_save(4, 6) == 7

        # 2+ save vs S7 = 6+
        assert modified_armour_save(2, 7) == 6

    def test_armour_bane(self):
        """Test Armour Bane additional modifier."""
        # 4+ save vs S3 with Armour Bane (2) = 6+
        assert modified_armour_save(4, 3, armour_bane=2) == 6

        # 2+ save vs S4 with Armour Bane (1) = 4+
        assert modified_armour_save(2, 4, armour_bane=1) == 4


class TestRangedToHit:
    """Test BS to-hit table."""

    def test_standard_bs(self):
        """Standard BS values."""
        assert to_hit_ranged(1) == 6
        assert to_hit_ranged(2) == 5
        assert to_hit_ranged(3) == 4
        assert to_hit_ranged(4) == 3
        assert to_hit_ranged(5) == 2

    def test_modifiers(self):
        """To-hit modifiers."""
        # BS4 (-1 for long range) = 4+
        assert to_hit_ranged(4, modifiers=-1) == 4

        # BS3 (-2 for long range + cover) = 6+
        assert to_hit_ranged(3, modifiers=-2) == 6

        # BS4 (+1 for large target) = 2+
        assert to_hit_ranged(4, modifiers=1) == 2
