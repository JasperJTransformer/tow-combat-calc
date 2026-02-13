# TOW Combat Calculator

A command-line combat calculator for Warhammer: The Old World.

## Features

- Calculate combat outcomes between any two units
- Support for all Core, Legacy, and Renegade armies
- Spell effect modifiers
- Probability calculations for wounds, combat resolution, and break tests
- Interactive combat wizard

## Installation

```bash
pip install .
```

## Usage

### Interactive Combat
```bash
tow-calc combat
```

### Quick Calculation
```bash
tow-calc combat -a high_elves.swordmasters -d dark_elves.cold_one_knights
```

### List Units
```bash
tow-calc list-units --faction high_elves
```

### Manual Calculation
```bash
tow-calc calc 4 4 3 3 --attacks 10 --save 4
```

## Adding Unit Data

Add JSON files to `data/armies/core/`, `data/armies/legacy/`, or `data/armies/renegade/`.

See existing files for the expected format.
