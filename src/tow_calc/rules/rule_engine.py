"""Rule interaction resolver.

Handles complex rule interactions like:
- Strikes First + Strikes Last cancellation
- Regeneration + Flaming negation
- Fear immunity checks
"""

from typing import Optional
from ..models.profile import CombatUnit
from .special_rules import get_rule, has_rule, RuleEffect


class RuleEngine:
    """Resolves rule interactions and calculates effective stats."""

    def __init__(self, attacker: CombatUnit, defender: CombatUnit, round_number: int = 1):
        self.attacker = attacker
        self.defender = defender
        self.round_number = round_number

    def get_attacker_rules(self) -> set[str]:
        """Get normalized set of attacker's rules."""
        rules = self.attacker.profile.special_rules + self.attacker.profile.faction_rules
        return set(r.lower().replace(" ", "_") for r in rules)

    def get_defender_rules(self) -> set[str]:
        """Get normalized set of defender's rules."""
        rules = self.defender.profile.special_rules + self.defender.profile.faction_rules
        return set(r.lower().replace(" ", "_") for r in rules)

    def resolve_strikes_order(self, unit: CombatUnit) -> tuple[bool, bool]:
        """Resolve Strikes First/Last for a unit.

        Returns:
            Tuple of (effective_strikes_first, effective_strikes_last)
        """
        rules = set(r.lower().replace(" ", "_") for r in
                    unit.profile.special_rules + unit.profile.faction_rules)
        equipment = set(e.lower().replace(" ", "_") for e in unit.profile.equipment)

        has_sf = False
        has_sl = False
        has_asf = False
        has_asl = False

        # Check for Strikes First sources
        if "strikes_first" in rules or "elven_reflexes" in rules:
            if "elven_reflexes" in rules and self.round_number == 1:
                has_sf = True
            elif "strikes_first" in rules:
                has_sf = True

        if "always_strikes_first" in rules:
            has_asf = True

        # Check for Strikes Last sources
        if "great_weapon" in equipment or "strikes_last" in rules:
            has_sl = True

        if "always_strikes_last" in rules:
            has_asl = True

        # Resolve cancellation
        if has_asf:
            return (True, False)
        if has_asl:
            return (False, True)
        if has_sf and has_sl:
            return (False, False)  # Cancel out

        return (has_sf, has_sl)

    def resolve_regeneration(self) -> bool:
        """Check if defender's Regeneration is active."""
        defender_rules = self.get_defender_rules()
        attacker_rules = self.get_attacker_rules()

        if "regeneration" not in defender_rules:
            return False

        # Regeneration negated by Flaming Attacks
        if "flaming_attacks" in attacker_rules:
            return False

        return True

    def resolve_ethereal(self) -> bool:
        """Check if defender's Ethereal protection is active."""
        defender_rules = self.get_defender_rules()
        attacker_rules = self.get_attacker_rules()

        if "ethereal" not in defender_rules:
            return False

        # Ethereal only blocks non-magical attacks
        if "magical_attacks" in attacker_rules:
            return False

        return True  # Ethereal is protecting

    def resolve_fear_test(self) -> bool:
        """Check if attacker needs to take a Fear test.

        Returns:
            True if Fear test needed (not immune)
        """
        attacker_rules = self.get_attacker_rules()
        defender_rules = self.get_defender_rules()

        # Check if defender causes Fear
        if "fear" not in defender_rules and "terror" not in defender_rules:
            return False

        # Check attacker immunities
        if "immune_to_psychology" in attacker_rules:
            return False
        if "fear" in attacker_rules:  # Fear-causers are immune to Fear
            return False

        return True

    def resolve_hatred_reroll(self) -> bool:
        """Check if attacker gets Hatred rerolls."""
        attacker_rules = self.get_attacker_rules()

        if "hatred" not in attacker_rules:
            return False

        # Only works in round 1
        return self.round_number == 1

    def calculate_effective_armour_bane(self) -> int:
        """Calculate total Armour Bane modifier from attacker."""
        total = 0
        attacker_rules = self.get_attacker_rules()

        if "armour_bane" in attacker_rules:
            total += 1
        if "cleaving_blow" in attacker_rules:
            total += 2

        # Check equipment for Armour Bane (X)
        for rule in self.attacker.profile.special_rules:
            if "armour bane" in rule.lower():
                import re
                match = re.search(r'\((\d+)\)', rule)
                if match:
                    total = max(total, int(match.group(1)))

        return total

    def get_combat_modifiers(self) -> dict:
        """Get all combat modifiers for the engagement.

        Returns:
            Dict with modifier breakdowns for both sides
        """
        return {
            "attacker": {
                "strikes_first": self.resolve_strikes_order(self.attacker)[0],
                "strikes_last": self.resolve_strikes_order(self.attacker)[1],
                "hatred_reroll": self.resolve_hatred_reroll(),
                "armour_bane": self.calculate_effective_armour_bane(),
            },
            "defender": {
                "strikes_first": self.resolve_strikes_order(self.defender)[0],
                "strikes_last": self.resolve_strikes_order(self.defender)[1],
                "regeneration_active": self.resolve_regeneration(),
                "ethereal_protecting": self.resolve_ethereal(),
                "fear_test_needed": self.resolve_fear_test(),
            }
        }


__all__ = [
    "RuleEngine",
]
