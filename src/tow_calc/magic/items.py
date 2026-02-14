"""Magic items loader and effect application."""

import json
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
from enum import Enum

from ..models.profile import CombatUnit


class ItemCategory(str, Enum):
    """Categories of magic items."""
    MAGIC_WEAPON = "magic_weapons"
    MAGIC_ARMOUR = "magic_armour"
    TALISMAN = "talismans"
    ENCHANTED_ITEM = "enchanted_items"
    ARCANE_ITEM = "arcane_items"
    MAGIC_STANDARD = "magic_standards"


@dataclass
class MagicItem:
    """A magic item definition."""
    id: str
    name: str
    category: ItemCategory
    points: int
    effects: list[dict]
    description: str


# Global items cache
_items_cache: dict[str, MagicItem] = {}
_loaded: bool = False


def _find_data_dir() -> Path:
    """Find the data directory."""
    import os
    env_dir = os.environ.get("TOW_DATA_DIR")
    if env_dir and Path(env_dir).exists():
        return Path(env_dir)

    pkg_data = Path(__file__).parent.parent.parent.parent / "data"
    if pkg_data.exists():
        return pkg_data

    cwd_data = Path.cwd() / "data"
    if cwd_data.exists():
        return cwd_data

    project_data = Path.cwd() / "tow-combat-calc" / "data"
    if project_data.exists():
        return project_data

    return pkg_data


def _load_items() -> None:
    """Load all magic items from JSON files."""
    global _items_cache, _loaded

    if _loaded:
        return

    data_dir = _find_data_dir()
    items_dir = data_dir / "magic_items"

    if not items_dir.exists():
        _loaded = True
        return

    category_map = {
        "magic_weapons": ItemCategory.MAGIC_WEAPON,
        "magic_armour": ItemCategory.MAGIC_ARMOUR,
        "talismans": ItemCategory.TALISMAN,
        "enchanted_items": ItemCategory.ENCHANTED_ITEM,
        "arcane_items": ItemCategory.ARCANE_ITEM,
        "magic_standards": ItemCategory.MAGIC_STANDARD,
    }

    for json_file in items_dir.glob("*.json"):
        with open(json_file) as f:
            data = json.load(f)

        category_str = data.get("category", "")
        category = category_map.get(category_str, ItemCategory.ENCHANTED_ITEM)

        for item_data in data.get("items", []):
            item = MagicItem(
                id=item_data["id"],
                name=item_data["name"],
                category=category,
                points=item_data.get("points", 0),
                effects=item_data.get("effects", []),
                description=item_data.get("description", ""),
            )
            _items_cache[item.id] = item

    _loaded = True


def get_item(item_id: str) -> Optional[MagicItem]:
    """Get a magic item by ID."""
    _load_items()
    return _items_cache.get(item_id)


def list_items(category: Optional[ItemCategory] = None) -> list[MagicItem]:
    """List all magic items, optionally filtered by category."""
    _load_items()

    if category:
        return [i for i in _items_cache.values() if i.category == category]
    return list(_items_cache.values())


def search_items(query: str) -> list[MagicItem]:
    """Search items by name."""
    _load_items()
    query_lower = query.lower()
    return [i for i in _items_cache.values() if query_lower in i.name.lower()]


def apply_item_effects(unit: CombatUnit, item_id: str, round_number: int = 1) -> None:
    """Apply a magic item's effects to a unit.

    Args:
        unit: The combat unit to modify
        item_id: ID of the magic item
        round_number: Current combat round (for first-round effects)
    """
    item = get_item(item_id)
    if not item:
        return

    for effect in item.effects:
        effect_type = effect.get("type")
        value = effect.get("value")

        # Stat modifiers
        if effect_type == "strength":
            unit.strength_modifier += value
        elif effect_type == "toughness":
            unit.toughness_modifier += value
        elif effect_type == "attacks":
            unit.attacks_modifier += value
        elif effect_type == "initiative":
            if effect.get("set"):
                # Set to specific value
                unit.initiative_modifier = value - unit.profile.profile.I
            else:
                unit.initiative_modifier += value
        elif effect_type == "weapon_skill":
            # WS modifier stored separately
            if not hasattr(unit, 'ws_modifier'):
                unit.ws_modifier = 0
            unit.ws_modifier += value
        elif effect_type == "leadership":
            if not hasattr(unit, 'ld_modifier'):
                unit.ld_modifier = 0
            unit.ld_modifier += value
        elif effect_type == "movement":
            if not hasattr(unit, 'movement_modifier'):
                unit.movement_modifier = 0
            unit.movement_modifier += value

        # Armour/Ward saves
        elif effect_type == "armour_save":
            # Set base armour save
            if unit.profile.armour_save is None or value < unit.profile.armour_save:
                unit.armour_save_modifier = value - (unit.profile.armour_save or 7)
        elif effect_type == "armour_save_bonus":
            unit.armour_save_modifier -= value  # Negative improves save
        elif effect_type == "ward_save":
            if not effect.get("one_use"):
                if unit.ward_save_override is None or value < unit.ward_save_override:
                    unit.ward_save_override = value

        # Combat resolution
        elif effect_type == "combat_resolution":
            unit.cr_bonus += value

        # Armour bane
        elif effect_type == "armour_bane":
            unit.armour_bane += value

        # Special rules
        elif effect_type == "special_rule_grant":
            if value not in unit.profile.special_rules:
                unit.profile.special_rules.append(value)

        # First round effects
        elif effect_type == "strength_first_round" and round_number == 1:
            unit.strength_modifier += value
        elif effect_type == "stubborn_first_round" and round_number == 1:
            if "stubborn" not in unit.profile.special_rules:
                unit.profile.special_rules.append("stubborn")

        # No armour saves
        elif effect_type == "no_armour_saves":
            unit.no_armour_saves = True

        # Enemy modifiers (stored for later use)
        elif effect_type == "enemy_ws_penalty":
            unit.enemy_ws_penalty += value
        elif effect_type == "reduce_enemy_attacks":
            unit.reduce_enemy_attacks += value

        # Rerolls
        elif effect_type == "reroll_armour_saves":
            unit.reroll_armour_saves = True
        elif effect_type == "reroll_enemy_wounds":
            unit.enemy_reroll_wounds = True


def get_unit_item_bonuses(unit: CombatUnit) -> dict:
    """Get summary of all item bonuses on a unit."""
    bonuses = {
        "strength": getattr(unit, 'strength_modifier', 0),
        "toughness": getattr(unit, 'toughness_modifier', 0),
        "attacks": getattr(unit, 'attacks_modifier', 0),
        "initiative": getattr(unit, 'initiative_modifier', 0),
        "ws": getattr(unit, 'ws_modifier', 0),
        "armour_save": getattr(unit, 'armour_save_modifier', 0),
        "ward_save": unit.ward_save_override,
        "cr_bonus": getattr(unit, 'cr_bonus', 0),
        "armour_bane": getattr(unit, 'armour_bane', 0),
    }
    return {k: v for k, v in bonuses.items() if v}


__all__ = [
    "ItemCategory",
    "MagicItem",
    "get_item",
    "list_items",
    "search_items",
    "apply_item_effects",
    "get_unit_item_bonuses",
]
