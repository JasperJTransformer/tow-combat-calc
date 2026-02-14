"""Unit profile data models."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TroopType(str, Enum):
    """Troop types with their default unit strengths."""
    INFANTRY = "infantry"
    HEAVY_INFANTRY = "heavy_infantry"
    CAVALRY = "cavalry"
    MONSTROUS_INFANTRY = "monstrous_infantry"
    MONSTROUS_CAVALRY = "monstrous_cavalry"
    MONSTER = "monster"
    WAR_MACHINE = "war_machine"
    CHARIOT = "chariot"
    SWARM = "swarm"
    UNIQUE = "unique"


TROOP_TYPE_UNIT_STRENGTH = {
    TroopType.INFANTRY: 1,
    TroopType.HEAVY_INFANTRY: 1,
    TroopType.CAVALRY: 2,
    TroopType.MONSTROUS_INFANTRY: 3,
    TroopType.MONSTROUS_CAVALRY: 4,
    TroopType.MONSTER: 3,  # Varies, use profile override
    TroopType.WAR_MACHINE: 3,
    TroopType.CHARIOT: 4,
    TroopType.SWARM: 3,
    TroopType.UNIQUE: 1,
}


class Profile(BaseModel):
    """Unit characteristic profile."""
    M: int = Field(ge=0, le=20, description="Movement")
    WS: int = Field(ge=0, le=10, description="Weapon Skill")
    BS: int = Field(ge=0, le=10, description="Ballistic Skill")
    S: int = Field(ge=0, le=10, description="Strength")
    T: int = Field(ge=0, le=10, description="Toughness")
    W: int = Field(ge=1, le=20, description="Wounds")
    I: int = Field(ge=0, le=10, description="Initiative")
    A: int = Field(ge=0, le=10, description="Attacks")
    Ld: int = Field(ge=0, le=10, description="Leadership")


class MountProfile(BaseModel):
    """Mount profile (separate from rider)."""
    name: str
    profile: Profile
    special_rules: list[str] = Field(default_factory=list)
    attacks_count: int = Field(ge=0, description="Mount's attacks")
    unit_strength_bonus: int = Field(ge=0, description="Additional US from mount")


class UnitProfile(BaseModel):
    """Complete unit profile including equipment and rules."""
    id: str = Field(description="Unique identifier (e.g., 'high_elves.swordmasters')")
    name: str
    faction: str
    profile: Profile
    troop_type: TroopType
    armour_save: Optional[int] = Field(default=None, ge=1, le=6,
                                        description="Base armour save (None = no save)")
    ward_save: Optional[int] = Field(default=None, ge=2, le=6,
                                      description="Ward save (None = no ward)")
    equipment: list[str] = Field(default_factory=list)
    special_rules: list[str] = Field(default_factory=list)
    faction_rules: list[str] = Field(default_factory=list)
    mount: Optional[MountProfile] = None
    unit_strength_override: Optional[int] = None

    @property
    def unit_strength(self) -> int:
        """Calculate unit strength per model."""
        if self.unit_strength_override is not None:
            return self.unit_strength_override

        base = TROOP_TYPE_UNIT_STRENGTH.get(self.troop_type, 1)
        if self.mount:
            base += self.mount.unit_strength_bonus
        return base

    @property
    def effective_ws(self) -> int:
        """Effective WS (rider's WS for ridden monsters)."""
        return self.profile.WS

    @property
    def total_attacks(self) -> int:
        """Total attacks including mount."""
        attacks = self.profile.A
        if self.mount:
            attacks += self.mount.attacks_count
        return attacks

    def has_rule(self, rule: str) -> bool:
        """Check if unit has a special rule."""
        rule_lower = rule.lower()
        all_rules = [r.lower() for r in self.special_rules + self.faction_rules]
        return rule_lower in all_rules


class CombatUnit(BaseModel):
    """A unit configured for combat."""
    profile: UnitProfile
    model_count: int = Field(ge=1)
    rank_width: int = Field(ge=1, default=5)
    is_charging: bool = False
    charge_distance: int = 0
    has_standard: bool = False
    has_battle_standard: bool = False
    is_disrupted: bool = False
    active_spells: list[str] = Field(default_factory=list)
    is_first_charge: bool = False  # For Cold One Knights First Charge etc.

    # Combat modifiers from spells/items
    strength_modifier: int = 0
    toughness_modifier: int = 0
    attacks_modifier: int = 0
    initiative_modifier: int = 0
    armour_save_modifier: int = 0
    ward_save_override: Optional[int] = None

    # Magic item effects
    cr_bonus: int = 0  # Combat resolution bonus (e.g., War Banner)
    armour_bane: int = 0  # Armour Bane value
    no_armour_saves: bool = False  # No armour saves allowed (Obsidian Blade)
    reroll_armour_saves: bool = False  # Reroll failed armour saves (Dawnstone)
    enemy_reroll_wounds: bool = False  # Enemy rerolls successful wounds (Trickster's Helm)
    enemy_ws_penalty: int = 0  # Penalty to enemy WS (Glittering Scales)
    reduce_enemy_attacks: int = 0  # Reduce enemy attacks (Warrior's Bane)

    @property
    def total_unit_strength(self) -> int:
        """Total unit strength of the unit."""
        return self.model_count * self.profile.unit_strength

    @property
    def effective_strength(self) -> int:
        """Strength after modifiers."""
        return max(1, self.profile.profile.S + self.strength_modifier)

    @property
    def effective_toughness(self) -> int:
        """Toughness after modifiers."""
        return max(1, self.profile.profile.T + self.toughness_modifier)

    @property
    def effective_initiative(self) -> int:
        """Initiative after modifiers."""
        base = self.profile.profile.I + self.initiative_modifier

        # Charge bonus (up to +3 for front charge)
        if self.is_charging:
            base += min(3, self.charge_distance)

        return max(1, base)

    @property
    def effective_armour_save(self) -> Optional[int]:
        """Armour save after modifiers (before enemy strength)."""
        if self.profile.armour_save is None:
            return None
        modified = self.profile.armour_save + self.armour_save_modifier
        if modified > 6:
            return None
        return max(2, modified)

    @property
    def effective_ward_save(self) -> Optional[int]:
        """Ward save after overrides."""
        if self.ward_save_override is not None:
            return self.ward_save_override
        return self.profile.ward_save

    def rank_bonus(self) -> int:
        """Calculate rank bonus for combat resolution."""
        if self.is_disrupted:
            return 0
        complete_ranks = self.model_count // self.rank_width
        return min(3, max(0, complete_ranks - 1))


__all__ = [
    "TroopType",
    "TROOP_TYPE_UNIT_STRENGTH",
    "Profile",
    "MountProfile",
    "UnitProfile",
    "CombatUnit",
]
