"""Spell effect application for combat.

Handles temporary modifiers from active spells like:
- Earthen Ramparts (5+ ward, Stubborn)
- Shield of Saphery (4+ ward)
- Fury of Khaine (+1 Attack, Frenzy)
- Storm Call (-1 M, -1 I)
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum

from ..models.profile import CombatUnit


class SpellTarget(str, Enum):
    """Valid spell targets."""
    SELF = "self"  # Caster's unit only
    FRIENDLY = "friendly"
    ENEMY = "enemy"
    ANY = "any"


@dataclass
class SpellEffect:
    """Definition of a spell's combat effects."""
    id: str
    name: str
    lore: str
    target_type: SpellTarget
    range: str  # "Self", "12\"", "18\"", etc.
    effects: list[dict]
    restrictions: list[str] = None

    def __post_init__(self):
        if self.restrictions is None:
            self.restrictions = []


# Common spell effects database
SPELLS = {
    # Elementalism
    "elementalism.earthen_ramparts": SpellEffect(
        id="elementalism.earthen_ramparts",
        name="Earthen Ramparts",
        lore="Elementalism",
        target_type=SpellTarget.FRIENDLY,
        range="12\"",
        effects=[
            {"type": "ward_save", "value": 5},
            {"type": "special_rule_grant", "value": "stubborn"},
        ],
        restrictions=["reduce_mount_attacks_to_one"],
    ),
    "elementalism.storm_call": SpellEffect(
        id="elementalism.storm_call",
        name="Storm Call",
        lore="Elementalism",
        target_type=SpellTarget.ENEMY,
        range="24\"",
        effects=[
            {"type": "stat_modifier", "stat": "M", "value": -1},
            {"type": "stat_modifier", "stat": "I", "value": -1},
        ],
    ),
    "elementalism.wind_blast": SpellEffect(
        id="elementalism.wind_blast",
        name="Wind Blast",
        lore="Elementalism",
        target_type=SpellTarget.ENEMY,
        range="24\"",
        effects=[
            {"type": "push_back", "value": "2D6"},
        ],
    ),

    # High Magic
    "high_magic.shield_of_saphery": SpellEffect(
        id="high_magic.shield_of_saphery",
        name="Shield of Saphery",
        lore="High Magic",
        target_type=SpellTarget.SELF,
        range="Self",
        effects=[
            {"type": "ward_save", "value": 4},
        ],
    ),
    "high_magic.apotheosis": SpellEffect(
        id="high_magic.apotheosis",
        name="Apotheosis",
        lore="High Magic",
        target_type=SpellTarget.FRIENDLY,
        range="18\"",
        effects=[
            {"type": "heal", "value": "D3"},
        ],
    ),
    "high_magic.walk_between_worlds": SpellEffect(
        id="high_magic.walk_between_worlds",
        name="Walk Between Worlds",
        lore="High Magic",
        target_type=SpellTarget.SELF,
        range="Self",  # IMPORTANT: Self range only!
        effects=[
            {"type": "special_rule_grant", "value": "ethereal"},
        ],
    ),

    # Dark Magic
    "dark_magic.fury_of_khaine": SpellEffect(
        id="dark_magic.fury_of_khaine",
        name="Fury of Khaine",
        lore="Dark Magic",
        target_type=SpellTarget.FRIENDLY,
        range="12\"",
        effects=[
            {"type": "stat_modifier", "stat": "A", "value": 1},
            {"type": "special_rule_grant", "value": "frenzy"},
        ],
    ),
    "dark_magic.soul_stealer": SpellEffect(
        id="dark_magic.soul_stealer",
        name="Soul Stealer",
        lore="Dark Magic",
        target_type=SpellTarget.ENEMY,
        range="18\"",
        effects=[
            {"type": "damage", "hits": "2D6", "strength": 3},
        ],
    ),

    # Necromancy
    "necromancy.vanhels_danse_macabre": SpellEffect(
        id="necromancy.vanhels_danse_macabre",
        name="Vanhel's Danse Macabre",
        lore="Necromancy",
        target_type=SpellTarget.FRIENDLY,
        range="12\"",
        effects=[
            {"type": "special_rule_grant", "value": "always_strikes_first"},
            {"type": "extra_attack", "value": 1},
        ],
    ),

    # Battle Magic
    "battle_magic.flaming_sword": SpellEffect(
        id="battle_magic.flaming_sword",
        name="Flaming Sword of Rhuin",
        lore="Battle Magic",
        target_type=SpellTarget.FRIENDLY,
        range="24\"",
        effects=[
            {"type": "stat_modifier", "stat": "S", "value": 1},
            {"type": "special_rule_grant", "value": "flaming_attacks"},
        ],
    ),
    "battle_magic.speed_of_light": SpellEffect(
        id="battle_magic.speed_of_light",
        name="Speed of Light",
        lore="Battle Magic",
        target_type=SpellTarget.FRIENDLY,
        range="24\"",
        effects=[
            {"type": "stat_modifier", "stat": "WS", "value": 1},
            {"type": "stat_modifier", "stat": "I", "value": 1},
            {"type": "special_rule_grant", "value": "strikes_first"},
        ],
    ),
}


def apply_spell_effect(unit: CombatUnit, spell_id: str) -> CombatUnit:
    """Apply a spell's effects to a unit.

    Args:
        unit: The unit to modify
        spell_id: ID of the spell to apply

    Returns:
        Modified unit (note: modifies in place and returns same object)
    """
    spell = SPELLS.get(spell_id)
    if not spell:
        return unit

    for effect in spell.effects:
        effect_type = effect.get("type")

        if effect_type == "stat_modifier":
            stat = effect.get("stat")
            value = effect.get("value", 0)

            if stat == "S":
                unit.strength_modifier += value
            elif stat == "T":
                unit.toughness_modifier += value
            elif stat == "A":
                unit.attacks_modifier += value
            elif stat == "I":
                unit.initiative_modifier += value

        elif effect_type == "ward_save":
            value = effect.get("value")
            # Only apply if better than existing
            if unit.ward_save_override is None or value < unit.ward_save_override:
                unit.ward_save_override = value

        elif effect_type == "special_rule_grant":
            rule = effect.get("value")
            if rule not in unit.profile.special_rules:
                unit.profile.special_rules.append(rule)

    # Apply restrictions
    for restriction in spell.restrictions:
        if restriction == "reduce_mount_attacks_to_one":
            if unit.profile.mount:
                # This would need more complex handling
                pass

    unit.active_spells.append(spell_id)
    return unit


def get_spell(spell_id: str) -> Optional[SpellEffect]:
    """Look up a spell by ID."""
    return SPELLS.get(spell_id)


def list_spells_by_lore(lore: str) -> list[SpellEffect]:
    """Get all spells for a given lore."""
    return [s for s in SPELLS.values() if s.lore.lower() == lore.lower()]


def describe_spell_effects(spell: SpellEffect) -> str:
    """Generate human-readable description of spell effects."""
    lines = [f"{spell.name} ({spell.lore})"]
    lines.append(f"  Range: {spell.range}")
    lines.append(f"  Target: {spell.target_type.value}")
    lines.append("  Effects:")

    for effect in spell.effects:
        effect_type = effect.get("type")
        if effect_type == "stat_modifier":
            sign = "+" if effect["value"] > 0 else ""
            lines.append(f"    - {sign}{effect['value']} {effect['stat']}")
        elif effect_type == "ward_save":
            lines.append(f"    - {effect['value']}+ Ward Save")
        elif effect_type == "special_rule_grant":
            lines.append(f"    - Grants {effect['value'].replace('_', ' ').title()}")

    if spell.restrictions:
        lines.append("  Restrictions:")
        for r in spell.restrictions:
            lines.append(f"    - {r.replace('_', ' ').title()}")

    return "\n".join(lines)


__all__ = [
    "SpellTarget",
    "SpellEffect",
    "SPELLS",
    "apply_spell_effect",
    "get_spell",
    "list_spells_by_lore",
    "describe_spell_effects",
]
