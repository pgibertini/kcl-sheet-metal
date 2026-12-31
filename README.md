# Sheet metal for KCL

Fold sheet metal parts in [Zoo Design Studio](https://zoo.dev/design-studio). Describe the walls and the bends once, and get
the finished part, its flat blank, the table of its bends and every state in between.

![An enclosure in four steps, from its flat blank to the finished part](images/folding.png)

```kcl
@settings(defaultLengthUnit = mm, kclVersion = 3.0)
// The flat profiles use the older sketch functions, for speed.
@diagnostics(allow = [deprecated])

import "sheetmetal.kcl" as sheetMetal

steel = sheetMetal::material(thickness = 1mm, bendRadius = 1mm)

tray = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, length = 20mm)
  |> sheetMetal::flange(name = "back", side = sheetMetal::Side::Top, length = 20mm)
  |> sheetMetal::hem(name = "rim", on = "front", side = sheetMetal::Side::Top, length = 6mm, opening = 1mm)
  |> sheetMetal::cutout(shape = sheetMetal::circular(diameter = 12mm), at = [40mm, 25mm])

// 0 = flat blank, 1 = finished part
sheetMetal::form(tray, fold = 1)
```

Turn `fold` into a slider and watch the part close.

## Install

The library is one file without any dependency. Copy [`sheetmetal.kcl`](sheetmetal.kcl) next to your `main.kcl`:

```kcl
import "sheetmetal.kcl" as sheetMetal
```

To follow its updates with git, add the repository as a submodule. KCL only opens the `main.kcl` of a subfolder, so import
that one:

```sh
git submodule add https://github.com/pgibertini/kcl-sheet-metal.git
```

```kcl
import "kcl-sheet-metal/main.kcl" as sheetMetal
```

It needs KCL 3.0.

## How it works

A part is a tree of flat panels joined by bends. Nothing is drawn until `form` or `flatPattern`, so the same description
gives every view of the part.

- **Panels have names.** `on` picks the panel that carries a new wall or a cutout. The first one is called `"base"`.
- **Sides are seen from the inside face.** `Side::Bottom` of a wall is its own bend, `Side::Top` its free edge.
- **Bends keep the length of the neutral fiber**, at every value of `fold`. The flat blank is the one to cut.
- **Dimensions come in any unit.** Results are in millimeters.
- **Mistakes are refused with a reason**: a flange too short to bend, a hole that reaches a bend, a relief or another
  hole, walls that need the same metal in the flat blank.

## Functions

| Describe a part | |
|---|---|
| `material` | Sheet stock: thickness, bend radius, K-factor, reliefs |
| `blank` | Rectangular panel to start from |
| `flange` | Wall bent from one side, by its flat or its outside length, with gaps and miters |
| `hem` | Edge folded back on itself |
| `contourFlange` | Profile of several walls, one after the other |
| `jog` | Step sideways with two opposite bends |
| `roll` | Large arc, such as a hinge knuckle |
| `tab` | Flat tab for the slot of another part |
| `cutout`, `cutouts` | The same shape at one or several places |
| `pyramid` | Cone with flat sides, folded from one fan |

| Shapes and places of cutouts | |
|---|---|
| `circular`, `rectangular`, `slotted`, `polygonal` | Shapes |
| `tabSlot` | Opening for a `tab` |
| `grid` | Places in rows and columns |

| Get a result | |
|---|---|
| `form` | Solid at any `fold`, all bends together or one after another with `inSequence` |
| `flatPattern` | Flat blank as a sketch, with its reliefs and cutouts |
| `flatProfile` | Flat blank as numbers, for a nesting or an export of your own |
| `bendTable` | Name, angle, radius, allowance and line of every bend |
| `blankSize`, `blankBounds` | Size and position of the flat blank |
| `placement` | Frame of one panel, to attach other parts to it |

| Calculate a bend | |
|---|---|
| `bendAllowance`, `bendDeduction`, `outsideSetback` | The usual shop values |
| `dinKFactor` | K-factor of steel from DIN 6935 |

Every function is documented in the file, with an example that the tests run.

## Examples

Copy an example and `sheetmetal.kcl` into a project, or open this folder in Design Studio.

| File | Shows |
|---|---|
| [`example-tray.kcl`](example-tray.kcl) | Four walls, a hem and a tab |
| [`example-enclosure.kcl`](example-enclosure.kcl) | Outside dimensions, closed corners, vents and screw holes |
| [`example-bracket.kcl`](example-bracket.kcl) | A wall on a wall, and bends in both directions |
| [`example-features.kcl`](example-features.kcl) | Miters, a profile, a jog, a roll and every shape of cutout |
| [`example-sequence.kcl`](example-sequence.kcl) | One bend after another, as on a press brake |
| [`example-pyramid.kcl`](example-pyramid.kcl) | A peak with five uneven sides |

## Send it to a laser cutter

This writes the flat blank as a DXF file in millimeters, without a Zoo account, with
[uv](https://docs.astral.sh/uv/):

```sh
uv run tools/export_dxf.py example-tray.kcl tray -o tray.dxf
```

Closed cutting lines are on the layer `CUT`, bend lines on `BEND_UP` and `BEND_DOWN`. The second argument is the variable that
holds the part, before `form`.

Ask your shop for its K-factor before you cut: the default of 0.44 is a common average, not a measurement.

## Shop rules

| Rule | Limit |
|---|---|
| Length of a flange or a hem | 4 x thickness |
| From a cutout to a bend | 2.5 x thickness |
| Between a cutout and an edge, a relief or another cutout | More than 0 |
| Smallest side of a cutout | 1 x thickness |
| Relief at the end of a bend | 1 x thickness wide, bend radius + 0.5 x thickness deep |

They follow the general guidelines of [Protolabs](https://www.protolabs.com/services/sheet-metal-fabrication/design-guidelines/)
and [Xometry](https://xometry.pro/en/articles/sheet-metal-bending-design-tips/). Your shop may ask for more.

## Large models

Flat profiles are drawn with `startProfile`, faster than a `sketch` block for a plate with many holes. Zoo marks
that function as deprecated: `@diagnostics(allow = [deprecated])`, in the file you open, hides the warnings.

`form` checks the flat blank of a part each time it folds it, which costs about as much as the folding. When a model already
draws `flatPattern` elsewhere, skip the repeated check with `material(..., isChecked = false)`.

## Limits

- No lofted or conical bends, no embossing, no cutout across a bend.
- Walls that collide once folded are not detected. Walls that overlap in the flat blank are.
- A pyramid takes no flange and no cutout, and its ridges close together.

## Tests

The offline tests compare flat areas with values computed by hand, and run every example of the documentation:

```sh
uvx --python 3.13 --with zoo-kcl --with ezdxf pytest
```

The engine tests build the same parts in Zoo at several folds. Each must be one solid. They need a Zoo account:

```sh
uvx zoo-mcp auth login
uv run tests/check_engine.py
```

## License

[MIT](LICENSE)
