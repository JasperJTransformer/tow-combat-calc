"""Interactive combat wizard flow."""

from rich.console import Console
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.table import Table

from ..models.profile import CombatUnit, UnitProfile, Profile, TroopType
from ..models.combat_state import CombatContext, AttackDirection
from ..combat.simulator import simulate_combat_round
from ..data.loader import get_loader, get_unit
from ..magic.spell_effects import SPELLS, apply_spell_effect
from .formatters import format_combat_result_rich, format_unit_profile


def interactive_combat(console: Console):
    """Run interactive combat wizard."""
    console.print("\n[bold]TOW Combat Calculator - Interactive Mode[/bold]\n")

    # Get attacker
    console.print("[cyan]Step 1: Configure Attacker[/cyan]")
    attacker_unit = configure_unit(console, "Attacker")
    if not attacker_unit:
        return

    console.print()

    # Get defender
    console.print("[cyan]Step 2: Configure Defender[/cyan]")
    defender_unit = configure_unit(console, "Defender")
    if not defender_unit:
        return

    console.print()

    # Combat options
    console.print("[cyan]Step 3: Combat Options[/cyan]")

    charging = Confirm.ask("Is the attacker charging?", default=False)
    if charging:
        attacker_unit.is_charging = True
        attacker_unit.charge_distance = IntPrompt.ask("Charge distance (inches)", default=6)
        attacker_unit.charge_distance = min(3, attacker_unit.charge_distance)

    # Standard/BSB
    attacker_unit.has_standard = Confirm.ask(f"{attacker_unit.profile.name} has standard?", default=True)
    defender_unit.has_standard = Confirm.ask(f"{defender_unit.profile.name} has standard?", default=True)

    # Active spells
    console.print("\n[cyan]Step 4: Active Spells (optional)[/cyan]")
    if Confirm.ask("Apply any spell effects?", default=False):
        apply_spells_interactive(console, attacker_unit, defender_unit)

    # Create context
    context = CombatContext(
        attacker=attacker_unit,
        defender=defender_unit,
        round_number=1,
    )

    # Run simulation
    console.print("\n[bold]Calculating...[/bold]\n")
    result = simulate_combat_round(context)

    # Display result
    console.print(format_combat_result_rich(result, context))

    # Offer to continue
    if Confirm.ask("\nRun another round?", default=False):
        context.round_number = 2
        attacker_unit.is_charging = False
        result = simulate_combat_round(context)
        console.print("\n[bold]Round 2:[/bold]")
        console.print(format_combat_result_rich(result, context))


def configure_unit(console: Console, role: str) -> CombatUnit:
    """Configure a unit for combat."""
    loader = get_loader()

    console.print(f"\nEnter unit ID or 'custom' for manual entry:")
    console.print("[dim]Examples: high_elves.swordmasters, dark_elves.cold_one_knights[/dim]")

    unit_input = Prompt.ask(f"{role} unit")

    if unit_input.lower() == "custom":
        return create_custom_unit(console, role)

    profile = get_unit(unit_input)
    if not profile:
        # Try to search
        results = loader.search_units(unit_input)
        if results:
            console.print(f"Did you mean one of these?")
            for i, u in enumerate(results[:5], 1):
                console.print(f"  {i}. {u.id} - {u.name}")

            choice = IntPrompt.ask("Select number (0 to enter custom)", default=1)
            if 0 < choice <= len(results[:5]):
                profile = results[choice - 1]
            else:
                return create_custom_unit(console, role)
        else:
            console.print(f"[yellow]Unit not found. Creating custom unit.[/yellow]")
            return create_custom_unit(console, role)

    # Show profile
    console.print(format_unit_profile(profile))

    # Configure count
    model_count = IntPrompt.ask("Number of models", default=10)
    rank_width = IntPrompt.ask("Models per rank", default=5)

    return CombatUnit(
        profile=profile,
        model_count=model_count,
        rank_width=rank_width,
    )


def create_custom_unit(console: Console, role: str) -> CombatUnit:
    """Create a custom unit with manual stats."""
    console.print(f"\n[bold]Custom {role} Profile[/bold]")

    name = Prompt.ask("Unit name", default=f"Custom {role}")

    # Get stats
    ws = IntPrompt.ask("Weapon Skill (WS)", default=4)
    s = IntPrompt.ask("Strength (S)", default=3)
    t = IntPrompt.ask("Toughness (T)", default=3)
    i = IntPrompt.ask("Initiative (I)", default=4)
    a = IntPrompt.ask("Attacks (A)", default=1)
    ld = IntPrompt.ask("Leadership (Ld)", default=7)

    armour_save = IntPrompt.ask("Armour Save (0 for none)", default=0)
    armour_save = armour_save if armour_save > 0 else None

    model_count = IntPrompt.ask("Number of models", default=10)
    rank_width = IntPrompt.ask("Models per rank", default=5)

    profile = Profile(M=4, WS=ws, BS=3, S=s, T=t, W=1, I=i, A=a, Ld=ld)
    unit_profile = UnitProfile(
        id=f"custom.{name.lower().replace(' ', '_')}",
        name=name,
        faction="custom",
        profile=profile,
        troop_type=TroopType.INFANTRY,
        armour_save=armour_save,
    )

    # Special rules
    if Confirm.ask("Add special rules?", default=False):
        rules_input = Prompt.ask("Enter rules (comma-separated)")
        unit_profile.special_rules = [r.strip() for r in rules_input.split(",")]

    return CombatUnit(
        profile=unit_profile,
        model_count=model_count,
        rank_width=rank_width,
    )


def apply_spells_interactive(console: Console, attacker: CombatUnit, defender: CombatUnit):
    """Apply spell effects interactively."""
    console.print("\nAvailable spells:")

    # Group by lore
    lores = {}
    for spell in SPELLS.values():
        if spell.lore not in lores:
            lores[spell.lore] = []
        lores[spell.lore].append(spell)

    for lore, spells in lores.items():
        console.print(f"\n[bold]{lore}:[/bold]")
        for spell in spells:
            effects = ", ".join(
                f"+{e.get('value', '')} {e.get('stat', e.get('value', ''))}"
                for e in spell.effects
            )
            console.print(f"  {spell.id}: {spell.name} ({spell.target_type.value}) - {effects}")

    while True:
        spell_id = Prompt.ask("\nEnter spell ID (or 'done')")
        if spell_id.lower() == "done":
            break

        spell = SPELLS.get(spell_id)
        if not spell:
            console.print(f"[red]Unknown spell: {spell_id}[/red]")
            continue

        target = Prompt.ask(f"Apply to (a)ttacker or (d)efender?", choices=["a", "d"])
        unit = attacker if target == "a" else defender

        apply_spell_effect(unit, spell_id)
        console.print(f"[green]Applied {spell.name} to {unit.profile.name}[/green]")


__all__ = [
    "interactive_combat",
    "configure_unit",
    "create_custom_unit",
    "apply_spells_interactive",
]
