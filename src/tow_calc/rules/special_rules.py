"""Special rules registry.

Based on /rules/special-rules/01-special-rules-index.md
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Callable


class RuleCategory(str, Enum):
    """Categories of special rules."""
    MOVEMENT = "movement"
    COMBAT = "combat"
    DEFENSIVE = "defensive"
    PSYCHOLOGICAL = "psychological"
    SPECIAL = "special"


class RuleEffect(str, Enum):
    """Types of effects a rule can have."""
    MODIFIER = "modifier"  # Adds/subtracts from a stat
    REROLL = "reroll"  # Allows rerolling dice
    AUTO_EFFECT = "auto_effect"  # Automatic effect (e.g., poison auto-wounds)
    IMMUNITY = "immunity"  # Immune to something
    GRANT = "grant"  # Grants another rule
    RESTRICTION = "restriction"  # Must do something


@dataclass
class SpecialRule:
    """Definition of a special rule."""
    name: str
    category: RuleCategory
    description: str
    effects: list[dict]  # List of effect definitions
    conditions: list[str] = None  # When does it apply?

    def __post_init__(self):
        if self.conditions is None:
            self.conditions = []


# Universal Special Rules Registry
SPECIAL_RULES = {
    # Movement Rules
    "fly": SpecialRule(
        name="Fly",
        category=RuleCategory.MOVEMENT,
        description="Can move over terrain and units, ignore difficult terrain",
        effects=[{"type": RuleEffect.GRANT, "value": "ignore_terrain"}],
    ),
    "swiftstride": SpecialRule(
        name="Swiftstride",
        category=RuleCategory.MOVEMENT,
        description="Roll 3D6 for charges, discard lowest",
        effects=[{"type": RuleEffect.MODIFIER, "stat": "charge_dice", "value": "3d6_drop_low"}],
    ),
    "strider": SpecialRule(
        name="Strider",
        category=RuleCategory.MOVEMENT,
        description="Ignores difficult terrain penalties",
        effects=[{"type": RuleEffect.IMMUNITY, "value": "difficult_terrain"}],
    ),

    # Combat Rules
    "killing_blow": SpecialRule(
        name="Killing Blow",
        category=RuleCategory.COMBAT,
        description="Natural 6 to wound causes instant death vs Infantry/Cavalry",
        effects=[{"type": RuleEffect.AUTO_EFFECT, "trigger": "wound_roll_6", "effect": "instant_death"}],
        conditions=["target_infantry_or_cavalry"],
    ),
    "heroic_killing_blow": SpecialRule(
        name="Heroic Killing Blow",
        category=RuleCategory.COMBAT,
        description="Killing Blow that works on multi-wound models",
        effects=[{"type": RuleEffect.AUTO_EFFECT, "trigger": "wound_roll_6", "effect": "instant_death"}],
    ),
    "multiple_wounds": SpecialRule(
        name="Multiple Wounds",
        category=RuleCategory.COMBAT,
        description="Each unsaved wound causes multiple wounds",
        effects=[{"type": RuleEffect.MODIFIER, "stat": "wounds_caused", "value": "multiplier"}],
    ),
    "armour_bane": SpecialRule(
        name="Armour Bane",
        category=RuleCategory.COMBAT,
        description="Additional armour save modifier",
        effects=[{"type": RuleEffect.MODIFIER, "stat": "armour_modifier", "value": -1}],
    ),
    "flaming_attacks": SpecialRule(
        name="Flaming Attacks",
        category=RuleCategory.COMBAT,
        description="Attacks count as fire, negates Regeneration",
        effects=[{"type": RuleEffect.GRANT, "value": "flaming"}],
    ),
    "magical_attacks": SpecialRule(
        name="Magical Attacks",
        category=RuleCategory.COMBAT,
        description="Attacks are magical, can hurt Ethereal",
        effects=[{"type": RuleEffect.GRANT, "value": "magical"}],
    ),
    "poisoned_attacks": SpecialRule(
        name="Poisoned Attacks",
        category=RuleCategory.COMBAT,
        description="Natural 6 to hit auto-wounds",
        effects=[{"type": RuleEffect.AUTO_EFFECT, "trigger": "hit_roll_6", "effect": "auto_wound"}],
    ),
    "cleaving_blow": SpecialRule(
        name="Cleaving Blow",
        category=RuleCategory.COMBAT,
        description="Armour Bane (2)",
        effects=[{"type": RuleEffect.MODIFIER, "stat": "armour_modifier", "value": -2}],
    ),

    # Initiative Rules
    "strikes_first": SpecialRule(
        name="Strikes First",
        category=RuleCategory.COMBAT,
        description="Always strikes at the start of the Initiative order",
        effects=[{"type": RuleEffect.GRANT, "value": "strikes_first"}],
    ),
    "strikes_last": SpecialRule(
        name="Strikes Last",
        category=RuleCategory.COMBAT,
        description="Always strikes at the end of the Initiative order",
        effects=[{"type": RuleEffect.GRANT, "value": "strikes_last"}],
    ),
    "always_strikes_first": SpecialRule(
        name="Always Strikes First",
        category=RuleCategory.COMBAT,
        description="Strikes First that cannot be cancelled",
        effects=[{"type": RuleEffect.GRANT, "value": "always_strikes_first"}],
    ),
    "always_strikes_last": SpecialRule(
        name="Always Strikes Last",
        category=RuleCategory.COMBAT,
        description="Strikes Last that cannot be cancelled",
        effects=[{"type": RuleEffect.GRANT, "value": "always_strikes_last"}],
    ),

    # Defensive Rules
    "regeneration": SpecialRule(
        name="Regeneration",
        category=RuleCategory.DEFENSIVE,
        description="Ward save, negated by Flaming Attacks",
        effects=[{"type": RuleEffect.GRANT, "value": "ward_save"}],
        conditions=["not_flaming"],
    ),
    "ward_save": SpecialRule(
        name="Ward Save",
        category=RuleCategory.DEFENSIVE,
        description="Invulnerable save taken after armour save",
        effects=[{"type": RuleEffect.GRANT, "value": "ward_save"}],
    ),
    "ethereal": SpecialRule(
        name="Ethereal",
        category=RuleCategory.DEFENSIVE,
        description="Only affected by magical attacks",
        effects=[{"type": RuleEffect.IMMUNITY, "value": "non_magical_attacks"}],
    ),
    "deflect_shots": SpecialRule(
        name="Deflect Shots",
        category=RuleCategory.DEFENSIVE,
        description="6+ ward save against shooting attacks",
        effects=[{"type": RuleEffect.GRANT, "value": "ward_save_6_vs_shooting"}],
    ),

    # Psychological Rules
    "immune_to_psychology": SpecialRule(
        name="Immune to Psychology",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Ignores Fear, Terror, Panic",
        effects=[
            {"type": RuleEffect.IMMUNITY, "value": "fear"},
            {"type": RuleEffect.IMMUNITY, "value": "terror"},
            {"type": RuleEffect.IMMUNITY, "value": "panic"},
        ],
    ),
    "unbreakable": SpecialRule(
        name="Unbreakable",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Never flees from combat",
        effects=[{"type": RuleEffect.IMMUNITY, "value": "break_test"}],
    ),
    "fear": SpecialRule(
        name="Fear",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Causes Fear in enemies",
        effects=[{"type": RuleEffect.GRANT, "value": "causes_fear"}],
    ),
    "terror": SpecialRule(
        name="Terror",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Causes Terror (and Fear) in enemies",
        effects=[
            {"type": RuleEffect.GRANT, "value": "causes_terror"},
            {"type": RuleEffect.GRANT, "value": "causes_fear"},
        ],
    ),
    "frenzy": SpecialRule(
        name="Frenzy",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Must charge if able, +1 Attack",
        effects=[
            {"type": RuleEffect.MODIFIER, "stat": "attacks", "value": 1},
            {"type": RuleEffect.RESTRICTION, "value": "must_charge"},
        ],
    ),
    "hatred": SpecialRule(
        name="Hatred",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Re-roll missed hits in first round of combat",
        effects=[{"type": RuleEffect.REROLL, "stat": "hit_rolls", "condition": "round_1"}],
    ),
    "stubborn": SpecialRule(
        name="Stubborn",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Ignore combat result modifier for Break tests",
        effects=[{"type": RuleEffect.IMMUNITY, "value": "cr_modifier"}],
    ),
    "stupidity": SpecialRule(
        name="Stupidity",
        category=RuleCategory.PSYCHOLOGICAL,
        description="May move randomly at start of turn",
        effects=[{"type": RuleEffect.RESTRICTION, "value": "stupidity_test"}],
    ),

    # Faction Rules
    "elven_reflexes": SpecialRule(
        name="Elven Reflexes",
        category=RuleCategory.COMBAT,
        description="+1 Initiative in first round of combat, grants Strikes First",
        effects=[
            {"type": RuleEffect.MODIFIER, "stat": "initiative", "value": 1, "condition": "round_1"},
            {"type": RuleEffect.GRANT, "value": "strikes_first"},
        ],
    ),
    "valour_of_ages": SpecialRule(
        name="Valour of Ages",
        category=RuleCategory.PSYCHOLOGICAL,
        description="High Elf army-wide rule",
        effects=[],
    ),
    "murderous_prowess": SpecialRule(
        name="Murderous Prowess",
        category=RuleCategory.COMBAT,
        description="Dark Elf army-wide rule - reroll 1s to wound",
        effects=[{"type": RuleEffect.REROLL, "stat": "wound_rolls", "value": "1s"}],
    ),
    "cold_blooded": SpecialRule(
        name="Cold Blooded",
        category=RuleCategory.PSYCHOLOGICAL,
        description="Roll 3D6 for Leadership tests, discard highest",
        effects=[{"type": RuleEffect.MODIFIER, "stat": "ld_dice", "value": "3d6_drop_high"}],
    ),
    "first_charge": SpecialRule(
        name="First Charge",
        category=RuleCategory.COMBAT,
        description="First charge disrupts the target",
        effects=[{"type": RuleEffect.GRANT, "value": "disrupt_on_charge"}],
        conditions=["first_charge_of_game"],
    ),
}


def get_rule(name: str) -> Optional[SpecialRule]:
    """Look up a special rule by name."""
    key = name.lower().replace(" ", "_")
    return SPECIAL_RULES.get(key)


def has_rule(rules_list: list[str], rule_name: str) -> bool:
    """Check if a rules list contains a specific rule."""
    key = rule_name.lower().replace(" ", "_")
    normalized = [r.lower().replace(" ", "_") for r in rules_list]
    return key in normalized


__all__ = [
    "RuleCategory",
    "RuleEffect",
    "SpecialRule",
    "SPECIAL_RULES",
    "get_rule",
    "has_rule",
]
