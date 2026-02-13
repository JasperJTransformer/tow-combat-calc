"""JSON database loading for unit profiles."""

import json
import os
from pathlib import Path
from typing import Optional

from ..models.profile import UnitProfile, Profile, TroopType, MountProfile


def _find_data_dir() -> Path:
    """Find the data directory, checking multiple locations."""
    # Check environment variable first
    env_dir = os.environ.get("TOW_DATA_DIR")
    if env_dir and Path(env_dir).exists():
        return Path(env_dir)

    # Try relative to this file (for development)
    pkg_data = Path(__file__).parent.parent.parent.parent / "data"
    if pkg_data.exists():
        return pkg_data

    # Try current working directory
    cwd_data = Path.cwd() / "data"
    if cwd_data.exists():
        return cwd_data

    # Try the tow-combat-calc directory in the project
    project_data = Path.cwd() / "tow-combat-calc" / "data"
    if project_data.exists():
        return project_data

    # Default to development path
    return pkg_data


DEFAULT_DATA_DIR = _find_data_dir()


class DataLoader:
    """Loads unit and spell data from JSON files."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
        self._units_cache: dict[str, UnitProfile] = {}
        self._loaded_factions: set[str] = set()

    def _load_faction(self, faction: str, category: str = "core") -> None:
        """Load all units from a faction file."""
        if faction in self._loaded_factions:
            return

        # Try different category directories
        for cat in [category, "core", "legacy", "renegade"]:
            faction_file = self.data_dir / "armies" / cat / f"{faction}.json"
            if faction_file.exists():
                with open(faction_file) as f:
                    data = json.load(f)

                for unit_data in data.get("units", []):
                    unit = self._parse_unit(unit_data, faction)
                    self._units_cache[unit.id] = unit

                self._loaded_factions.add(faction)
                return

    def _parse_unit(self, data: dict, faction: str) -> UnitProfile:
        """Parse unit data from JSON."""
        profile_data = data.get("profile", {})
        profile = Profile(
            M=profile_data.get("M", 4),
            WS=profile_data.get("WS", 3),
            BS=profile_data.get("BS", 3),
            S=profile_data.get("S", 3),
            T=profile_data.get("T", 3),
            W=profile_data.get("W", 1),
            I=profile_data.get("I", 3),
            A=profile_data.get("A", 1),
            Ld=profile_data.get("Ld", 7),
        )

        mount = None
        if "mount" in data:
            mount_data = data["mount"]
            mount_profile = Profile(
                M=mount_data.get("profile", {}).get("M", 6),
                WS=mount_data.get("profile", {}).get("WS", 3),
                BS=mount_data.get("profile", {}).get("BS", 0),
                S=mount_data.get("profile", {}).get("S", 4),
                T=mount_data.get("profile", {}).get("T", 4),
                W=mount_data.get("profile", {}).get("W", 3),
                I=mount_data.get("profile", {}).get("I", 3),
                A=mount_data.get("profile", {}).get("A", 3),
                Ld=mount_data.get("profile", {}).get("Ld", 5),
            )
            mount = MountProfile(
                name=mount_data.get("name", "Mount"),
                profile=mount_profile,
                special_rules=mount_data.get("special_rules", []),
                attacks_count=mount_data.get("attacks", 3),
                unit_strength_bonus=mount_data.get("unit_strength_bonus", 3),
            )

        return UnitProfile(
            id=data.get("id", f"{faction}.{data['name'].lower().replace(' ', '_')}"),
            name=data.get("name", "Unknown"),
            faction=faction,
            profile=profile,
            troop_type=TroopType(data.get("troop_type", "infantry")),
            armour_save=data.get("armour_save"),
            ward_save=data.get("ward_save"),
            equipment=data.get("equipment", []),
            special_rules=data.get("special_rules", []),
            faction_rules=data.get("faction_rules", []),
            mount=mount,
            unit_strength_override=data.get("unit_strength"),
        )

    def get_unit(self, unit_id: str) -> Optional[UnitProfile]:
        """Get a unit by ID (e.g., 'high_elves.swordmasters')."""
        if unit_id in self._units_cache:
            return self._units_cache[unit_id]

        # Try to load the faction
        parts = unit_id.split(".", 1)
        if len(parts) == 2:
            faction = parts[0]
            self._load_faction(faction)

        return self._units_cache.get(unit_id)

    def list_units(self, faction: Optional[str] = None) -> list[UnitProfile]:
        """List all loaded units, optionally filtered by faction."""
        if faction:
            self._load_faction(faction)
            return [u for u in self._units_cache.values() if u.faction == faction]

        return list(self._units_cache.values())

    def list_factions(self) -> list[str]:
        """List all available factions."""
        factions = set()
        armies_dir = self.data_dir / "armies"

        if armies_dir.exists():
            for category in ["core", "legacy", "renegade"]:
                cat_dir = armies_dir / category
                if cat_dir.exists():
                    for f in cat_dir.glob("*.json"):
                        factions.add(f.stem)

        return sorted(factions)

    def search_units(self, query: str) -> list[UnitProfile]:
        """Search units by name."""
        query_lower = query.lower()
        results = []

        # Load all factions first
        for faction in self.list_factions():
            self._load_faction(faction)

        for unit in self._units_cache.values():
            if query_lower in unit.name.lower() or query_lower in unit.id.lower():
                results.append(unit)

        return results


# Global loader instance
_loader: Optional[DataLoader] = None


def get_loader() -> DataLoader:
    """Get the global data loader instance."""
    global _loader
    if _loader is None:
        _loader = DataLoader()
    return _loader


def get_unit(unit_id: str) -> Optional[UnitProfile]:
    """Convenience function to get a unit."""
    return get_loader().get_unit(unit_id)


__all__ = [
    "DataLoader",
    "get_loader",
    "get_unit",
]
