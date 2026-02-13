"""Tests for initiative order and Strikes First/Last."""

import pytest
from tow_calc.models.profile import (
    UnitProfile, Profile, TroopType, CombatUnit
)
from tow_calc.models.combat_state import CombatContext
from tow_calc.combat.initiative import (
    has_strikes_first, has_strikes_last,
    determine_initiative_order, calculate_effective_initiative
)


def make_unit(name: str, initiative: int = 4, rules: list = None,
               equipment: list = None, faction_rules: list = None) -> UnitProfile:
    """Helper to create test units."""
    return UnitProfile(
        id=f"test.{name.lower()}",
        name=name,
        faction="test",
        profile=Profile(M=4, WS=4, BS=3, S=3, T=3, W=1, I=initiative, A=1, Ld=7),
        troop_type=TroopType.INFANTRY,
        special_rules=rules or [],
        faction_rules=faction_rules or [],
        equipment=equipment or [],
    )


class TestStrikesFirstLast:
    """Test Strikes First/Last detection.

    From /rules/tactics/00-key-rules-interactions.md:
    - Strikes First + Strikes Last = cancel out
    - High Elf with Great Weapon = normal Initiative
    """

    def test_no_special_rules(self):
        """Unit with no SF/SL rules."""
        unit = CombatUnit(profile=make_unit("Basic", initiative=4), model_count=10)
        assert not has_strikes_first(unit)
        assert not has_strikes_last(unit)

    def test_strikes_first(self):
        """Unit with Strikes First."""
        unit = CombatUnit(
            profile=make_unit("Elite", rules=["Strikes First"]),
            model_count=10
        )
        assert has_strikes_first(unit)
        assert not has_strikes_last(unit)

    def test_elven_reflexes(self):
        """Elven Reflexes grants Strikes First in round 1 only."""
        unit = CombatUnit(
            profile=make_unit("High Elf", faction_rules=["Elven Reflexes"]),
            model_count=10
        )
        assert has_strikes_first(unit, round_number=1)
        assert not has_strikes_first(unit, round_number=2)

    def test_great_weapon(self):
        """Great Weapon grants Strikes Last."""
        unit = CombatUnit(
            profile=make_unit("GW User", equipment=["great_weapon"]),
            model_count=10
        )
        assert not has_strikes_first(unit)
        assert has_strikes_last(unit)

    def test_high_elf_great_weapon_cancellation(self):
        """High Elf with Great Weapon: SF + SL cancel out.

        This is the key interaction from MEMORY.md:
        High Elf Prince with Great Weapon fights at normal Initiative.
        """
        unit = CombatUnit(
            profile=make_unit(
                "HE Prince GW",
                initiative=8,
                faction_rules=["Elven Reflexes"],
                equipment=["great_weapon"]
            ),
            model_count=1
        )
        # Both apply...
        assert has_strikes_first(unit, round_number=1)
        assert has_strikes_last(unit)

        # ...but they cancel in initiative order
        context = CombatContext(
            attacker=unit,
            defender=CombatUnit(profile=make_unit("Enemy", initiative=5), model_count=10),
            round_number=1
        )
        order = determine_initiative_order(context)

        # Neither should have effective SF or SL after cancellation
        attacker_step = [s for s in order if s.attacker == "attacker"][0]
        assert not attacker_step.is_strikes_first
        assert not attacker_step.is_strikes_last


class TestInitiativeOrder:
    """Test initiative order determination."""

    def test_higher_initiative_first(self):
        """Higher I attacks first (no SF/SL)."""
        attacker = CombatUnit(
            profile=make_unit("Fast", initiative=6),
            model_count=10
        )
        defender = CombatUnit(
            profile=make_unit("Slow", initiative=3),
            model_count=10
        )

        context = CombatContext(attacker=attacker, defender=defender)
        order = determine_initiative_order(context)

        assert order[0].attacker == "attacker"
        assert order[0].initiative == 6

    def test_strikes_first_before_high_initiative(self):
        """Strikes First attacks before higher Initiative."""
        attacker = CombatUnit(
            profile=make_unit("SF Unit", initiative=3, rules=["Strikes First"]),
            model_count=10
        )
        defender = CombatUnit(
            profile=make_unit("High I", initiative=7),
            model_count=10
        )

        context = CombatContext(attacker=attacker, defender=defender)
        order = determine_initiative_order(context)

        assert order[0].attacker == "attacker"
        assert order[0].is_strikes_first

    def test_strikes_last_after_low_initiative(self):
        """Strikes Last attacks after lower Initiative."""
        attacker = CombatUnit(
            profile=make_unit("SL Unit", initiative=8, equipment=["great_weapon"]),
            model_count=10
        )
        defender = CombatUnit(
            profile=make_unit("Low I", initiative=2),
            model_count=10
        )

        context = CombatContext(attacker=attacker, defender=defender)
        order = determine_initiative_order(context)

        # Defender (I2) should go before attacker (I8 but SL)
        assert order[0].attacker == "defender"
        assert order[1].is_strikes_last


class TestEffectiveInitiative:
    """Test initiative calculation with modifiers."""

    def test_base_initiative(self):
        """Basic initiative value."""
        unit = CombatUnit(
            profile=make_unit("Basic", initiative=5),
            model_count=10
        )
        assert calculate_effective_initiative(unit) == 5

    def test_elven_reflexes_bonus(self):
        """Elven Reflexes gives +1 I in round 1."""
        unit = CombatUnit(
            profile=make_unit("HE", initiative=5, faction_rules=["Elven Reflexes"]),
            model_count=10
        )
        assert calculate_effective_initiative(unit, round_number=1) == 6
        assert calculate_effective_initiative(unit, round_number=2) == 5

    def test_charge_bonus(self):
        """Charging gives up to +3 Initiative."""
        unit = CombatUnit(
            profile=make_unit("Charger", initiative=4),
            model_count=10,
            is_charging=True,
            charge_distance=6
        )
        # Max +3 for front charge
        assert calculate_effective_initiative(unit) == 7

    def test_initiative_modifier(self):
        """Spell/item initiative modifiers."""
        unit = CombatUnit(
            profile=make_unit("Buffed", initiative=4),
            model_count=10,
            initiative_modifier=2
        )
        assert calculate_effective_initiative(unit) == 6
