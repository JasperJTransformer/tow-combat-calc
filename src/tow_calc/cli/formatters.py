"""Rich formatting for CLI output."""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from ..models.profile import UnitProfile
from ..models.combat_state import CombatRoundResult, CombatContext
from ..magic.spell_effects import SpellEffect


def format_unit_profile(unit: UnitProfile) -> Panel:
    """Format a unit profile as a Rich panel."""
    # Create profile table
    profile_table = Table(show_header=True, header_style="bold")
    profile_table.add_column("M")
    profile_table.add_column("WS")
    profile_table.add_column("BS")
    profile_table.add_column("S")
    profile_table.add_column("T")
    profile_table.add_column("W")
    profile_table.add_column("I")
    profile_table.add_column("A")
    profile_table.add_column("Ld")

    p = unit.profile
    profile_table.add_row(
        str(p.M), str(p.WS), str(p.BS), str(p.S), str(p.T),
        str(p.W), str(p.I), str(p.A), str(p.Ld)
    )

    # Build content
    lines = []
    lines.append(f"[bold cyan]{unit.name}[/bold cyan]")
    lines.append(f"[dim]{unit.id}[/dim]")
    lines.append(f"Faction: {unit.faction.replace('_', ' ').title()}")
    lines.append(f"Type: {unit.troop_type.value.replace('_', ' ').title()}")
    lines.append("")

    # Add profile table as string
    console = Console(force_terminal=True, width=60)
    with console.capture() as capture:
        console.print(profile_table)
    lines.append(capture.get())

    if unit.armour_save:
        lines.append(f"Armour Save: {unit.armour_save}+")
    if unit.ward_save:
        lines.append(f"Ward Save: {unit.ward_save}+")

    if unit.equipment:
        lines.append(f"\n[bold]Equipment:[/bold] {', '.join(unit.equipment)}")

    if unit.special_rules:
        lines.append(f"\n[bold]Special Rules:[/bold] {', '.join(unit.special_rules)}")

    if unit.faction_rules:
        lines.append(f"\n[bold]Faction Rules:[/bold] {', '.join(unit.faction_rules)}")

    if unit.mount:
        lines.append(f"\n[bold]Mount:[/bold] {unit.mount.name}")
        lines.append(f"  Attacks: {unit.mount.attacks_count}")
        lines.append(f"  Unit Strength Bonus: +{unit.mount.unit_strength_bonus}")
        if unit.mount.special_rules:
            lines.append(f"  Rules: {', '.join(unit.mount.special_rules)}")

    return Panel("\n".join(lines), title="Unit Profile", border_style="blue")


def format_combat_result_rich(result: CombatRoundResult, context: CombatContext) -> Panel:
    """Format combat result as a Rich panel."""
    lines = []

    # Initiative order
    from ..combat.initiative import describe_initiative_order
    lines.append("[bold]Initiative Order:[/bold]")
    lines.append(f"  {describe_initiative_order(result.initiative_order)}")
    lines.append("")

    # Attacker attacks
    att = result.attack_details["attacker"]
    lines.append(f"[bold cyan]{context.attacker.profile.name}[/bold cyan]")
    lines.append(f"  {att.attacks} attacks @ {att.hit_probability*100:.0f}% hit, {att.wound_probability*100:.0f}% wound")
    lines.append(f"  -> [green]{att.unsaved_wounds:.1f}[/green] expected wounds")
    lines.append("")

    # Defender attacks
    deff = result.attack_details["defender"]
    lines.append(f"[bold red]{context.defender.profile.name}[/bold red]")
    lines.append(f"  {deff.attacks} attacks @ {deff.hit_probability*100:.0f}% hit, {deff.wound_probability*100:.0f}% wound")
    lines.append(f"  -> [green]{deff.unsaved_wounds:.1f}[/green] expected wounds")
    lines.append("")

    # Combat resolution
    lines.append("[bold]Combat Resolution:[/bold]")
    lines.append(f"  {context.attacker.profile.name}: {result.attacker_cr:.0f}")
    lines.append(f"  {context.defender.profile.name}: {result.defender_cr:.0f}")

    if result.cr_difference > 0:
        lines.append(f"\n  [bold green]{context.attacker.profile.name} wins by {abs(result.cr_difference):.0f}[/bold green]")
        lines.append(f"  {context.defender.profile.name} break chance: [yellow]{result.defender_break_probability*100:.1f}%[/yellow]")
    elif result.cr_difference < 0:
        lines.append(f"\n  [bold red]{context.defender.profile.name} wins by {abs(result.cr_difference):.0f}[/bold red]")
        lines.append(f"  {context.attacker.profile.name} break chance: [yellow]{result.attacker_break_probability*100:.1f}%[/yellow]")
    else:
        lines.append("\n  [bold]Draw![/bold]")

    return Panel("\n".join(lines), title="Combat Result", border_style="green")


def format_spell_list(spells: list[SpellEffect]) -> Table:
    """Format a list of spells as a Rich table."""
    table = Table(title="Spells")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Lore")
    table.add_column("Range")
    table.add_column("Target")
    table.add_column("Effects")

    for spell in spells:
        effects_str = ", ".join(
            _format_effect(e) for e in spell.effects
        )
        table.add_row(
            spell.id,
            spell.name,
            spell.lore,
            spell.range,
            spell.target_type.value,
            effects_str,
        )

    return table


def _format_effect(effect: dict) -> str:
    """Format a single spell effect."""
    effect_type = effect.get("type")

    if effect_type == "stat_modifier":
        sign = "+" if effect["value"] > 0 else ""
        return f"{sign}{effect['value']} {effect['stat']}"
    elif effect_type == "ward_save":
        return f"{effect['value']}+ Ward"
    elif effect_type == "special_rule_grant":
        return effect["value"].replace("_", " ").title()
    else:
        return str(effect)


def format_probability_bar(probability: float, width: int = 20) -> str:
    """Create a visual probability bar."""
    filled = int(probability * width)
    empty = width - filled
    bar = "█" * filled + "░" * empty
    return f"[{bar}] {probability*100:.1f}%"


__all__ = [
    "format_unit_profile",
    "format_combat_result_rich",
    "format_spell_list",
    "format_probability_bar",
]
