"""CLI entry point for TOW Combat Calculator."""

from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .combat_flow import interactive_combat
from .formatters import format_unit_profile, format_spell_list
from ..data.loader import get_loader, get_unit
from ..magic.spell_effects import list_spells_by_lore, SPELLS
from ..magic.items import list_items, get_item, apply_item_effects, ItemCategory

app = typer.Typer(
    name="tow-calc",
    help="Combat calculator for Warhammer: The Old World",
    no_args_is_help=True,
)
console = Console()


@app.command()
def combat(
    attacker: Optional[str] = typer.Option(None, "-a", "--attacker", help="Attacker unit ID"),
    defender: Optional[str] = typer.Option(None, "-d", "--defender", help="Defender unit ID"),
    attacker_count: int = typer.Option(10, "--attacker-count", help="Number of attacker models"),
    defender_count: int = typer.Option(10, "--defender-count", help="Number of defender models"),
    charging: bool = typer.Option(False, "-c", "--charging", help="Attacker is charging"),
    attacker_items: Optional[str] = typer.Option(None, "--attacker-items", "-ai",
        help="Comma-separated magic item IDs for attacker"),
    defender_items: Optional[str] = typer.Option(None, "--defender-items", "-di",
        help="Comma-separated magic item IDs for defender"),
):
    """Calculate combat outcome between two units.

    If no units specified, runs interactive mode.

    Example with magic items:
        tow-calc combat -a high_elves.swordmasters -d empire.greatswords \\
            --attacker-items war_banner,banner_of_eternal_flame \\
            --defender-items dawnstone
    """
    if attacker and defender:
        # Quick calculation mode
        from ..models.profile import CombatUnit
        from ..models.combat_state import CombatContext
        from ..combat.simulator import simulate_combat_round, format_combat_result

        attacker_profile = get_unit(attacker)
        defender_profile = get_unit(defender)

        if not attacker_profile:
            console.print(f"[red]Unknown attacker: {attacker}[/red]")
            raise typer.Exit(1)
        if not defender_profile:
            console.print(f"[red]Unknown defender: {defender}[/red]")
            raise typer.Exit(1)

        attacker_unit = CombatUnit(
            profile=attacker_profile,
            model_count=attacker_count,
            is_charging=charging,
            charge_distance=3 if charging else 0,
            has_standard=True if attacker_items and any(
                "banner" in i or "standard" in i for i in attacker_items.split(",")
            ) else False,
        )
        defender_unit = CombatUnit(
            profile=defender_profile,
            model_count=defender_count,
            has_standard=True if defender_items and any(
                "banner" in i or "standard" in i for i in defender_items.split(",")
            ) else False,
        )

        # Apply magic items
        if attacker_items:
            for item_id in attacker_items.split(","):
                item_id = item_id.strip()
                item = get_item(item_id)
                if item:
                    apply_item_effects(attacker_unit, item_id)
                    console.print(f"[cyan]Applied {item.name} to attacker[/cyan]")
                else:
                    console.print(f"[yellow]Unknown item: {item_id}[/yellow]")

        if defender_items:
            for item_id in defender_items.split(","):
                item_id = item_id.strip()
                item = get_item(item_id)
                if item:
                    apply_item_effects(defender_unit, item_id)
                    console.print(f"[cyan]Applied {item.name} to defender[/cyan]")
                else:
                    console.print(f"[yellow]Unknown item: {item_id}[/yellow]")

        context = CombatContext(attacker=attacker_unit, defender=defender_unit)
        result = simulate_combat_round(context)

        console.print()
        console.print(format_combat_result(result, context))
    else:
        # Interactive mode
        interactive_combat(console)


@app.command("list-units")
def list_units(
    faction: Optional[str] = typer.Option(None, "-f", "--faction", help="Filter by faction"),
    search: Optional[str] = typer.Option(None, "-s", "--search", help="Search by name"),
):
    """List available units."""
    loader = get_loader()

    if search:
        units = loader.search_units(search)
    elif faction:
        units = loader.list_units(faction)
    else:
        # Show factions first
        factions = loader.list_factions()
        if not factions:
            console.print("[yellow]No unit data found. Add JSON files to data/armies/[/yellow]")
            return

        console.print("\n[bold]Available factions:[/bold]")
        for f in factions:
            console.print(f"  {f}")
        console.print("\nUse --faction to list units for a specific faction")
        return

    if not units:
        console.print("[yellow]No units found[/yellow]")
        return

    table = Table(title=f"Units{f' - {faction}' if faction else ''}")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Type")
    table.add_column("WS")
    table.add_column("S")
    table.add_column("T")
    table.add_column("I")
    table.add_column("A")

    for unit in units:
        p = unit.profile
        table.add_row(
            unit.id,
            unit.name,
            unit.troop_type.value,
            str(p.WS),
            str(p.S),
            str(p.T),
            str(p.I),
            str(p.A),
        )

    console.print(table)


@app.command()
def unit(unit_id: str = typer.Argument(..., help="Unit ID to display")):
    """Display detailed unit profile."""
    profile = get_unit(unit_id)

    if not profile:
        console.print(f"[red]Unknown unit: {unit_id}[/red]")
        raise typer.Exit(1)

    console.print(format_unit_profile(profile))


@app.command()
def spells(
    lore: Optional[str] = typer.Option(None, "-l", "--lore", help="Filter by lore"),
):
    """List available spells."""
    if lore:
        spell_list = list_spells_by_lore(lore)
    else:
        spell_list = list(SPELLS.values())

    if not spell_list:
        if lore:
            console.print(f"[yellow]No spells found for lore: {lore}[/yellow]")
        else:
            console.print("[yellow]No spells found[/yellow]")
        return

    console.print(format_spell_list(spell_list))


@app.command()
def calc(
    attacker_ws: int = typer.Argument(..., help="Attacker WS"),
    defender_ws: int = typer.Argument(..., help="Defender WS"),
    attacker_s: int = typer.Argument(..., help="Attacker Strength"),
    defender_t: int = typer.Argument(..., help="Defender Toughness"),
    attacks: int = typer.Option(1, "-a", "--attacks", help="Number of attacks"),
    save: Optional[int] = typer.Option(None, "-s", "--save", help="Defender's armour save"),
):
    """Quick probability calculation without unit profiles."""
    from ..core.tables import to_hit_melee, to_wound, modified_armour_save
    from ..core.dice import d6_probability, expected_wounds

    to_hit = to_hit_melee(attacker_ws, defender_ws)
    wound_roll = to_wound(attacker_s, defender_t)

    hit_prob = d6_probability(to_hit)
    wound_prob = d6_probability(wound_roll) if wound_roll <= 6 else 0.0

    if save:
        mod_save = modified_armour_save(save, attacker_s)
        save_prob = d6_probability(mod_save) if mod_save <= 6 else 0.0
    else:
        save_prob = 0.0

    expected = expected_wounds(attacks, hit_prob, wound_prob, save_prob)

    table = Table(title="Combat Calculation")
    table.add_column("Step", style="cyan")
    table.add_column("Roll", style="green")
    table.add_column("Probability")

    table.add_row("To Hit", f"{to_hit}+", f"{hit_prob*100:.1f}%")
    table.add_row("To Wound", f"{wound_roll}+" if wound_roll <= 6 else "-", f"{wound_prob*100:.1f}%")

    if save:
        table.add_row("Save", f"{mod_save}+" if mod_save <= 6 else "-", f"{save_prob*100:.1f}%")

    console.print(table)
    console.print(f"\n[bold]Expected wounds from {attacks} attack(s): {expected:.2f}[/bold]")


@app.command("list-items")
def list_magic_items(
    category: Optional[str] = typer.Option(None, "-c", "--category",
        help="Filter by category (weapons, armour, talismans, banners)"),
    search: Optional[str] = typer.Option(None, "-s", "--search", help="Search by name"),
):
    """List available magic items.

    Categories: weapons, armour, talismans, banners
    """
    from ..magic.items import search_items

    category_map = {
        "weapons": ItemCategory.MAGIC_WEAPON,
        "armour": ItemCategory.MAGIC_ARMOUR,
        "talismans": ItemCategory.TALISMAN,
        "banners": ItemCategory.MAGIC_STANDARD,
        "standards": ItemCategory.MAGIC_STANDARD,
        "enchanted": ItemCategory.ENCHANTED_ITEM,
        "arcane": ItemCategory.ARCANE_ITEM,
    }

    if search:
        items = search_items(search)
    elif category:
        cat = category_map.get(category.lower())
        if not cat:
            console.print(f"[red]Unknown category: {category}[/red]")
            console.print("Valid categories: weapons, armour, talismans, banners")
            raise typer.Exit(1)
        items = list_items(cat)
    else:
        items = list_items()

    if not items:
        console.print("[yellow]No items found[/yellow]")
        return

    table = Table(title=f"Magic Items{f' - {category}' if category else ''}")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Category")
    table.add_column("Pts", justify="right")
    table.add_column("Description")

    # Sort by category then name
    items.sort(key=lambda x: (x.category.value, x.name))

    for item in items:
        cat_display = {
            ItemCategory.MAGIC_WEAPON: "Weapon",
            ItemCategory.MAGIC_ARMOUR: "Armour",
            ItemCategory.TALISMAN: "Talisman",
            ItemCategory.MAGIC_STANDARD: "Banner",
            ItemCategory.ENCHANTED_ITEM: "Enchanted",
            ItemCategory.ARCANE_ITEM: "Arcane",
        }.get(item.category, item.category.value)

        table.add_row(
            item.id,
            item.name,
            cat_display,
            str(item.points),
            item.description[:40] + "..." if len(item.description) > 40 else item.description,
        )

    console.print(table)


@app.command()
def version():
    """Show version information."""
    from .. import __version__
    console.print(f"tow-calc version {__version__}")


if __name__ == "__main__":
    app()
