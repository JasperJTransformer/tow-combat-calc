"""Combat state and result models."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from .profile import CombatUnit


class AttackDirection(str, Enum):
    """Direction of attack for combat resolution bonuses."""
    FRONT = "front"
    FLANK = "flank"
    REAR = "rear"


class InitiativeStep(BaseModel):
    """A single initiative step in combat."""
    initiative: int
    attacker: str  # Unit identifier
    is_strikes_first: bool = False
    is_strikes_last: bool = False
    is_always_strikes_first: bool = False
    is_always_strikes_last: bool = False


class AttackResult(BaseModel):
    """Result of a single attack sequence."""
    attacks: int
    hits: float  # Expected
    wounds: float  # Expected
    unsaved_wounds: float  # Expected
    hit_probability: float
    wound_probability: float
    save_probability: float


class CombatRoundResult(BaseModel):
    """Result of a complete combat round."""
    attacker_wounds_dealt: float
    defender_wounds_dealt: float
    attacker_cr: float
    defender_cr: float
    cr_difference: float  # Positive = attacker winning
    attacker_break_probability: float
    defender_break_probability: float
    initiative_order: list[InitiativeStep] = Field(default_factory=list)
    attack_details: dict[str, AttackResult] = Field(default_factory=dict)


class CombatContext(BaseModel):
    """Full context for a combat engagement."""
    attacker: CombatUnit
    defender: CombatUnit
    round_number: int = 1
    attacker_direction: AttackDirection = AttackDirection.FRONT
    defender_direction: AttackDirection = AttackDirection.FRONT
    attacker_on_high_ground: bool = False
    defender_on_high_ground: bool = False

    # Track combat state
    attacker_casualties: int = 0
    defender_casualties: int = 0

    def attacker_models_fighting(self) -> int:
        """Number of attacker models that can fight."""
        # Front rank + supporting attacks from second rank
        front_rank = min(self.attacker.model_count, self.attacker.rank_width)
        second_rank = min(
            max(0, self.attacker.model_count - front_rank),
            self.attacker.rank_width
        )
        return front_rank + second_rank

    def defender_models_fighting(self) -> int:
        """Number of defender models that can fight."""
        front_rank = min(self.defender.model_count, self.defender.rank_width)
        second_rank = min(
            max(0, self.defender.model_count - front_rank),
            self.defender.rank_width
        )
        return front_rank + second_rank


class CombatResolution(BaseModel):
    """Combat resolution calculation breakdown."""
    wounds: int = 0
    rank_bonus: int = 0
    standard: int = 0
    battle_standard: int = 0
    flank: int = 0
    rear: int = 0
    high_ground: int = 0
    charge: int = 0
    overkill: int = 0
    outnumber: int = 0
    magic_items: int = 0  # Bonus from magic items like War Banner

    @property
    def total(self) -> int:
        """Total combat resolution."""
        return (self.wounds + self.rank_bonus + self.standard +
                self.battle_standard + self.flank + self.rear +
                self.high_ground + self.charge + self.overkill +
                self.outnumber + self.magic_items)


__all__ = [
    "AttackDirection",
    "InitiativeStep",
    "AttackResult",
    "CombatRoundResult",
    "CombatContext",
    "CombatResolution",
]
