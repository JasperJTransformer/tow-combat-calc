"""Tests for magic items loading and effect application."""

import pytest
from tow_calc.magic.items import (
    get_item, list_items, search_items, apply_item_effects,
    ItemCategory, MagicItem
)
from tow_calc.models.profile import (
    UnitProfile, Profile, TroopType, CombatUnit
)


def make_unit(name: str = "Test Unit", **kwargs) -> CombatUnit:
    """Helper to create test units."""
    profile = UnitProfile(
        id="test.unit",
        name=name,
        faction="test",
        profile=Profile(M=4, WS=4, BS=3, S=3, T=3, W=1, I=4, A=1, Ld=7),
        troop_type=TroopType.INFANTRY,
        armour_save=5,
    )
    return CombatUnit(profile=profile, model_count=10, **kwargs)


class TestItemLoading:
    """Test magic item loading from JSON."""

    def test_get_war_banner(self):
        """War Banner should load correctly."""
        item = get_item("war_banner")
        assert item is not None
        assert item.name == "War Banner"
        assert item.category == ItemCategory.MAGIC_STANDARD
        assert item.points == 25

    def test_get_ogre_blade(self):
        """Ogre Blade should load correctly."""
        item = get_item("ogre_blade")
        assert item is not None
        assert item.name == "Ogre Blade"
        assert item.category == ItemCategory.MAGIC_WEAPON
        assert item.points == 50

    def test_get_talisman_of_preservation(self):
        """Talisman of Preservation should load correctly."""
        item = get_item("talisman_of_preservation")
        assert item is not None
        assert item.name == "Talisman of Preservation"
        assert item.category == ItemCategory.TALISMAN

    def test_list_weapons(self):
        """Should list all magic weapons."""
        weapons = list_items(ItemCategory.MAGIC_WEAPON)
        assert len(weapons) > 0
        assert all(w.category == ItemCategory.MAGIC_WEAPON for w in weapons)

    def test_search_sword(self):
        """Should find items containing 'sword'."""
        results = search_items("sword")
        assert len(results) > 0
        assert all("sword" in r.name.lower() for r in results)


class TestItemEffects:
    """Test applying magic item effects to units."""

    def test_ogre_blade_strength(self):
        """Ogre Blade should add +2 Strength."""
        unit = make_unit()
        base_strength = unit.effective_strength

        apply_item_effects(unit, "ogre_blade")

        assert unit.strength_modifier == 2
        assert unit.effective_strength == base_strength + 2

    def test_sword_of_bloodshed_attacks(self):
        """Sword of Bloodshed should add +3 Attacks."""
        unit = make_unit()

        apply_item_effects(unit, "sword_of_bloodshed")

        assert unit.attacks_modifier == 3

    def test_talisman_of_preservation_ward(self):
        """Talisman of Preservation should give 4+ ward save."""
        unit = make_unit()
        assert unit.ward_save_override is None

        apply_item_effects(unit, "talisman_of_preservation")

        assert unit.ward_save_override == 4

    def test_war_banner_cr_bonus(self):
        """War Banner should add +1 to combat resolution."""
        unit = make_unit()

        apply_item_effects(unit, "war_banner")

        assert hasattr(unit, 'cr_bonus')
        assert unit.cr_bonus == 1

    def test_biting_blade_armour_bane(self):
        """Biting Blade should add Armour Bane (1)."""
        unit = make_unit()

        apply_item_effects(unit, "biting_blade")

        assert hasattr(unit, 'armour_bane')
        assert unit.armour_bane == 1

    def test_blade_of_slicing_armour_bane(self):
        """Blade of Slicing should add Armour Bane (2)."""
        unit = make_unit()

        apply_item_effects(unit, "blade_of_slicing")

        assert hasattr(unit, 'armour_bane')
        assert unit.armour_bane == 2

    def test_obsidian_blade_no_armour_saves(self):
        """Obsidian Blade should allow no armour saves."""
        unit = make_unit()

        apply_item_effects(unit, "obsidian_blade")

        assert hasattr(unit, 'no_armour_saves')
        assert unit.no_armour_saves is True

    def test_dawnstone_reroll_saves(self):
        """Dawnstone should allow reroll of failed armour saves."""
        unit = make_unit()

        apply_item_effects(unit, "dawnstone")

        assert hasattr(unit, 'reroll_armour_saves')
        assert unit.reroll_armour_saves is True

    def test_tricksters_helm_reroll_wounds(self):
        """Trickster's Helm should force enemy to reroll successful wounds."""
        unit = make_unit()

        apply_item_effects(unit, "tricksters_helm")

        assert hasattr(unit, 'enemy_reroll_wounds')
        assert unit.enemy_reroll_wounds is True

    def test_gold_sigil_sword_initiative(self):
        """Gold Sigil Sword should set Initiative to 10."""
        unit = make_unit()
        # Base initiative is 4

        apply_item_effects(unit, "gold_sigil_sword")

        # Initiative modifier should set it to 10
        # Since base is 4, modifier should be 6
        assert unit.initiative_modifier == 6

    def test_banner_of_might_first_round_strength(self):
        """Banner of Might should add +1 Strength in first round."""
        unit = make_unit()
        base_strength = unit.effective_strength

        # Round 1
        apply_item_effects(unit, "banner_of_might", round_number=1)
        assert unit.strength_modifier == 1

        # Reset and try round 2
        unit.strength_modifier = 0
        apply_item_effects(unit, "banner_of_might", round_number=2)
        assert unit.strength_modifier == 0

    def test_multiple_items(self):
        """Multiple items should stack effects."""
        unit = make_unit()

        apply_item_effects(unit, "ogre_blade")  # +2 S
        apply_item_effects(unit, "sword_of_battle")  # +1 A

        assert unit.strength_modifier == 2
        assert unit.attacks_modifier == 1
