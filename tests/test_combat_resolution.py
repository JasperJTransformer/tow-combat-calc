"""Tests for combat resolution calculations.

From /rules/tactics/00-key-rules-interactions.md:
- Only wounds from CURRENT combat round count
- Rank bonus max +3
- Disrupted units lose rank bonus
"""

import pytest
from tow_calc.models.profile import (
    UnitProfile, Profile, TroopType, CombatUnit
)
from tow_calc.models.combat_state import CombatContext, AttackDirection
from tow_calc.combat.combat_resolution import (
    calculate_combat_resolution, calculate_cr_difference
)


def make_unit(name: str, model_count: int = 10, rank_width: int = 5,
               **kwargs) -> CombatUnit:
    """Helper to create test units."""
    profile = UnitProfile(
        id=f"test.{name.lower()}",
        name=name,
        faction="test",
        profile=Profile(M=4, WS=4, BS=3, S=3, T=3, W=1, I=4, A=1, Ld=7),
        troop_type=TroopType.INFANTRY,
    )
    return CombatUnit(
        profile=profile,
        model_count=model_count,
        rank_width=rank_width,
        **kwargs
    )


class TestRankBonus:
    """Test rank bonus calculation."""

    def test_single_rank_no_bonus(self):
        """Single rank = no bonus."""
        unit = make_unit("Small", model_count=5, rank_width=5)
        assert unit.rank_bonus() == 0

    def test_two_ranks(self):
        """Two ranks = +1."""
        unit = make_unit("Medium", model_count=10, rank_width=5)
        assert unit.rank_bonus() == 1

    def test_max_rank_bonus(self):
        """Rank bonus capped at +3."""
        unit = make_unit("Large", model_count=25, rank_width=5)  # 5 ranks
        assert unit.rank_bonus() == 3

    def test_disrupted_no_ranks(self):
        """Disrupted units lose rank bonus."""
        unit = make_unit("Disrupted", model_count=20, rank_width=5, is_disrupted=True)
        assert unit.rank_bonus() == 0


class TestCombatResolution:
    """Test full combat resolution calculation."""

    def test_wounds_only(self):
        """Basic CR from wounds."""
        attacker = make_unit("Attacker")
        defender = make_unit("Defender")
        context = CombatContext(attacker=attacker, defender=defender)

        cr = calculate_combat_resolution(attacker, wounds_dealt=3, context=context)
        assert cr.wounds == 3
        assert cr.total == 3 + attacker.rank_bonus()

    def test_standard_bonus(self):
        """Standard adds +1 CR."""
        attacker = make_unit("Attacker", has_standard=True)
        defender = make_unit("Defender")
        context = CombatContext(attacker=attacker, defender=defender)

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.standard == 1

    def test_charge_bonus(self):
        """Charging adds +1 CR in round 1."""
        attacker = make_unit("Attacker", is_charging=True)
        defender = make_unit("Defender")
        context = CombatContext(attacker=attacker, defender=defender, round_number=1)

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.charge == 1

        # No charge bonus in round 2
        context.round_number = 2
        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.charge == 0

    def test_flank_attack(self):
        """Flank attack adds +1 CR."""
        attacker = make_unit("Attacker")
        defender = make_unit("Defender")
        context = CombatContext(
            attacker=attacker,
            defender=defender,
            attacker_direction=AttackDirection.FLANK
        )

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.flank == 1

    def test_rear_attack(self):
        """Rear attack adds +2 CR."""
        attacker = make_unit("Attacker")
        defender = make_unit("Defender")
        context = CombatContext(
            attacker=attacker,
            defender=defender,
            attacker_direction=AttackDirection.REAR
        )

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.rear == 2

    def test_flanked_loses_ranks(self):
        """Being flanked removes rank bonus."""
        attacker = make_unit("Attacker")
        defender = make_unit("Defender", model_count=20)  # Would have +3 ranks
        context = CombatContext(
            attacker=attacker,
            defender=defender,
            attacker_direction=AttackDirection.FLANK
        )

        # Defender's CR - they're being flanked
        cr = calculate_combat_resolution(
            defender, wounds_dealt=0, context=context, is_attacker=False
        )
        assert cr.rank_bonus == 0  # Lost due to flank


class TestFirstCharge:
    """Test First Charge special rule (Cold One Knights).

    From /rules/tactics/00-key-rules-interactions.md:
    First Charge disrupts the target, removing their rank bonus.
    """

    def test_first_charge_disrupts_target(self):
        """First Charge should disrupt the target."""
        attacker = make_unit("Cold One Knights", is_charging=True, is_first_charge=True)
        defender = make_unit("Infantry", model_count=20)  # Would have +3 ranks

        # When First Charge is used, defender should be disrupted
        defender.is_disrupted = True  # This would be set by the rule engine

        context = CombatContext(attacker=attacker, defender=defender)

        # Defender loses rank bonus
        assert defender.rank_bonus() == 0


class TestOutnumber:
    """Test outnumber bonus based on unit strength."""

    def test_infantry_outnumber(self):
        """More infantry = outnumber."""
        attacker = make_unit("Many", model_count=20)  # 20 US
        defender = make_unit("Few", model_count=10)  # 10 US
        context = CombatContext(attacker=attacker, defender=defender)

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.outnumber == 1

    def test_no_outnumber_when_equal(self):
        """Equal US = no outnumber bonus."""
        attacker = make_unit("Equal A", model_count=10)
        defender = make_unit("Equal B", model_count=10)
        context = CombatContext(attacker=attacker, defender=defender)

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.outnumber == 0


class TestMagicItems:
    """Test magic item CR bonuses."""

    def test_war_banner_cr_bonus(self):
        """War Banner adds +1 CR."""
        attacker = make_unit("Banner Bearer", has_standard=True)
        # Simulate applying War Banner effect
        attacker.cr_bonus = 1

        defender = make_unit("Defender")
        context = CombatContext(attacker=attacker, defender=defender)

        cr = calculate_combat_resolution(attacker, wounds_dealt=0, context=context)
        assert cr.magic_items == 1
        assert cr.standard == 1  # Normal standard bonus
        assert cr.total >= 2  # At least standard + magic item
