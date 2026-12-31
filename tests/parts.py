"""Parts used by the tests, with their flat areas computed by hand."""

import pathlib
import re
from math import acos, cos, pi, radians, sin, sqrt, tan

LIBRARY = pathlib.Path(__file__).parent.parent / "sheetmetal.kcl"

HEADER = """@settings(defaultLengthUnit = mm, kclVersion = 3.0)
@diagnostics(allow = [deprecated])
import "sheetmetal.kcl" as sheetMetal
steel = sheetMetal::material(thickness = {thickness}mm, bendRadius = {radius}mm)
"""

TRAY = """part = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, length = 20mm)
  |> sheetMetal::flange(name = "right", side = sheetMetal::Side::Right, length = 20mm)
  |> sheetMetal::flange(name = "back", side = sheetMetal::Side::Top, length = 20mm)
  |> sheetMetal::flange(name = "left", side = sheetMetal::Side::Left, length = 20mm)
  |> sheetMetal::hem(name = "rim", on = "front", side = sheetMetal::Side::Top, length = 8mm, opening = 1mm)
  |> sheetMetal::flange(name = "tab", on = "back", side = sheetMetal::Side::Top, length = 10mm, angle = -90deg, startGap = 25mm, endGap = 25mm)
  |> sheetMetal::cutout(on = "right", at = [25mm, 10mm], shape = sheetMetal::circular(diameter = 6mm))
  |> sheetMetal::cutout(at = [40mm, 25mm], shape = sheetMetal::circular(diameter = 12mm))
"""

# A wall with its own side flange, two flanges sharing one edge, and an acute bend.
BRACKET = """part = sheetMetal::blank(steel, width = 90mm, height = 60mm)
  |> sheetMetal::flange(name = "wall", side = sheetMetal::Side::Top, length = 40mm)
  |> sheetMetal::flange(name = "ear", on = "wall", side = sheetMetal::Side::Right, length = 15mm)
  |> sheetMetal::flange(name = "footA", side = sheetMetal::Side::Bottom, length = 15mm, angle = 60deg, endGap = 55mm)
  |> sheetMetal::flange(name = "footB", side = sheetMetal::Side::Bottom, length = 15mm, angle = -120deg, startGap = 55mm)
"""

# Every other kind of feature: mitered wall, profile, jog, roll, tab, and cutouts of each shape.
FEATURES = """part = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, length = 20mm, startMiter = 20deg, endMiter = 10deg)
  |> sheetMetal::contourFlange(name = "wall", side = sheetMetal::Side::Top, lengths = [20mm, 15mm], angles = [90deg, 45deg])
  |> sheetMetal::jog(name = "step", side = sheetMetal::Side::Right, offset = 12mm, length = 15mm)
  |> sheetMetal::roll(name = "curl", side = sheetMetal::Side::Left, radius = 10mm, angle = 250deg)
  |> sheetMetal::tab(name = "key", on = "step", side = sheetMetal::Side::Top, offset = 20mm, width = 10mm, length = 4mm)
  |> sheetMetal::cutout(shape = sheetMetal::rectangular(width = 20mm, height = 12mm, cornerRadius = 2mm), at = [30mm, 25mm], angle = 30deg)
  |> sheetMetal::cutouts(shape = sheetMetal::slotted(length = 10mm, width = 4mm), at = [[25mm, 10mm], [55mm, 10mm]], on = "wall1")
  |> sheetMetal::cutout(shape = sheetMetal::polygonal([[-4mm, -3mm], [4mm, -3mm], [0mm, 4mm]]), at = [60mm, 25mm])
"""

# Two walls extended past their edges until one covers the end of the other.
CORNER = """part = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, length = 20mm, startGap = -0.8mm)
  |> sheetMetal::flange(name = "right", side = sheetMetal::Side::Right, length = 20mm, endGap = -2mm)
"""

TAPERED = """part = sheetMetal::blank(steel, width = 30mm, height = 50mm, endMiter = 10deg)
  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, length = 20mm)
"""

# A window that leans with both miters of its wall.
WINDOW = """part = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::flange(name = "wall", side = sheetMetal::Side::Top, length = 40mm, startMiter = 30deg, endMiter = 30deg)
  |> sheetMetal::cutout(shape = sheetMetal::polygonal([[-31mm, -12mm], [31mm, -12mm], [17mm, 12mm], [-17mm, 12mm]]), at = [40mm, 20mm], on = "wall")
"""

# A wall that gets wider towards its top.
FLARED = """part = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::flange(name = "wall", side = sheetMetal::Side::Top, length = 40mm, startMiter = -20deg, endMiter = -20deg)
"""

# A pyramid with five uneven sides, none of them level.
PYRAMID = """part = sheetMetal::pyramid(steel, summit = [-15mm, 10mm, 70mm], foot = [[60mm, -10mm], [30mm, 50mm], [-40mm, 55mm], [-70mm, -5mm], [-10mm, -50mm]])
"""

# One of each function that takes a length.
EVERY_LENGTH = """part = sheetMetal::blank(steel, width = 90mm, height = 60mm)
  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, outsideLength = 20mm, bendRadius = 1.5mm, startGap = 5mm, endGap = -1mm)
  |> sheetMetal::hem(name = "rim", on = "front", side = sheetMetal::Side::Top, length = 6mm, opening = 1mm, startGap = 4mm)
  |> sheetMetal::contourFlange(name = "wall", side = sheetMetal::Side::Top, lengths = [30mm, 15mm], angles = [90deg, 45deg])
  |> sheetMetal::jog(name = "step", side = sheetMetal::Side::Right, offset = 12mm, length = 15mm)
  |> sheetMetal::roll(name = "curl", side = sheetMetal::Side::Left, radius = 10mm, angle = 250deg, length = 5mm)
  |> sheetMetal::tab(name = "key", on = "step", side = sheetMetal::Side::Top, offset = 20mm, width = 10mm, length = 4mm)
  |> sheetMetal::cutout(shape = sheetMetal::rectangular(width = 20mm, height = 12mm, cornerRadius = 2mm), at = [30mm, 25mm])
  |> sheetMetal::cutout(shape = sheetMetal::slotted(length = 10mm, width = 4mm), at = [25mm, 10mm], on = "wall1")
  |> sheetMetal::cutout(shape = sheetMetal::polygonal([[-4mm, -3mm], [4mm, -3mm], [0mm, 4mm]]), at = [60mm, 25mm])
  |> sheetMetal::cutout(shape = sheetMetal::tabSlot(steel, width = 10mm, clearance = 0.2mm), at = [60mm, 45mm])
  |> sheetMetal::cutouts(shape = sheetMetal::circular(diameter = 3mm), at = sheetMetal::grid(center = [70mm, 18mm], columns = 2, rows = 1, spacing = [8mm, 5mm]), on = "wall1")
"""

# A tab carried by a roll that has no flat part.
CURLED = """part = sheetMetal::blank(steel, width = 80mm, height = 50mm)
  |> sheetMetal::roll(name = "curl", side = sheetMetal::Side::Top, radius = 5mm, angle = 180deg)
  |> sheetMetal::tab(name = "key", on = "curl", side = sheetMetal::Side::Top, offset = 20mm, width = 10mm, length = 4mm)
"""

BLANK_ONLY = "part = sheetMetal::blank(steel, width = 80mm, height = 50mm)\n"

FOLDS = (0, 0.05, 0.3, 0.5, 0.77, 1)
SHEETS = ((1, 1), (1.5, 2), (0.8, 1.2), (2, 2))


def tray_flat_area(thickness, radius):
    """Area of the tray blank computed by hand, independently of the library."""
    allowance = pi / 2 * (radius + 0.44 * thickness)
    hem_allowance = pi * (0.5 + 0.44 * thickness)
    depth = radius + thickness / 2
    base = 80 * 50 - 4 * depth**2 - pi * 6**2
    walls = 2 * 80 * 20 + 2 * 50 * 20 - pi * 3**2 - 2 * thickness * depth
    bends = 2 * allowance * (80 - 2 * depth) + 2 * allowance * (50 - 2 * depth)
    return base + walls + bends + 80 * (hem_allowance + 8) + 30 * (allowance + 10)


def features_flat_area(thickness, radius):
    """Area of the FEATURES blank computed by hand, independently of the library."""
    quarter = pi / 2 * (radius + 0.44 * thickness)
    depth = radius + thickness / 2
    cutouts = (20 * 12 - (4 - pi) * 2**2) + 2 * (6 * 4 + pi * 2**2) + 8 * 7 / 2
    front = 80 * 20 - 20**2 / 2 * (tan(radians(20)) + tan(radians(10))) + quarter * (80 - 2 * depth)
    back = 80 * 20 + quarter * (80 - 2 * depth) + 80 * 15 + quarter / 2 * 80
    step = 50 * (12 - 2 * radius - thickness) + quarter * (50 - 2 * depth) + 50 * 15 + quarter * 50 + 10 * 4
    curl = radians(250) * (10 + 0.44 * thickness) * (50 - 2 * depth)
    return 80 * 50 - 4 * depth**2 - cutouts + front + back + step + curl


def pyramid_flat_area(thickness, radius):
    """Area of the PYRAMID blank from its faces in space, independently of the library."""
    summit = (-15, 10, 70)
    foot = [(60, -10, 0), (30, 50, 0), (-40, 55, 0), (-70, -5, 0), (-10, -50, 0)]
    total = len(foot)

    def dot(a, b):
        return sum(x * y for x, y in zip(a, b, strict=True))

    def angle(a, b):
        return acos(dot(a, b) / sqrt(dot(a, a) * dot(b, b)))

    edges = [tuple(x - y for x, y in zip(corner, summit, strict=True)) for corner in foot]
    normals = []
    for i in range(total):
        (a, b, c), (d, e, f) = edges[i], edges[(i + 1) % total]
        normals.append((b * f - c * e, c * d - a * f, a * e - b * d))
    turns = [angle(normals[i - 1], normals[i]) for i in range(total)]
    openings = [angle(edges[i], edges[(i + 1) % total]) for i in range(total)]
    setbacks = [(radius + thickness) * tan(turn / 2) for turn in turns]
    setbacks[0] = thickness * tan(turns[0] / 2) + 0.05
    start = 2 * thickness + max((setbacks[i] + setbacks[(i + 1) % total]) / sin(openings[i]) for i in range(total))
    area, ends = 0, [[] for _ in range(total)]
    for i in range(total):
        after = (i + 1) % total
        long, short = sqrt(dot(edges[i], edges[i])), sqrt(dot(edges[after], edges[after]))
        tip = short * cos(openings[i]), short * sin(openings[i])
        near = setbacks[i] / tip[1]
        far = 1 - setbacks[after] / (long * sin(openings[i]))
        corners = [(start, setbacks[i])]
        corners += [(long + share * (tip[0] - long), share * tip[1]) for share in (near, far)]
        x, y = cos(openings[i]), sin(openings[i])
        corners.append((start * x + setbacks[after] * y, start * y - setbacks[after] * x))
        area += sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(corners, corners[1:] + corners[:1], strict=True)) / 2
        ends[i].append(corners[1][0])
        ends[after].append(corners[2][0] * x + corners[2][1] * y)
    for i in range(1, total):
        area += (min(ends[i]) - start) * turns[i] * (radius + 0.44 * thickness)
    return area


ONE_FLANGE = 'part = sheetMetal::blank(steel, width = 80mm, height = 50mm)\n  |> sheetMetal::flange(name = "a", side = sheetMetal::Side::Top, length = 20mm)\n'

CALCULATIONS = {
    "outside length": 'sheetMetal::blankSize(sheetMetal::flange(part, name = "b", side = sheetMetal::Side::Bottom, outsideLength = 22mm))[1], isEqualTo = 94.5239mm',
    "DIN factor": "sheetMetal::dinKFactor(thickness = 1mm, bendRadius = 10mm), isEqualTo = 0.5",
    "last place of a grid": "sheetMetal::grid(center = [0mm, 0mm], columns = 3, rows = 2, spacing = [10mm, 4mm])[5][0], isEqualTo = 10mm",
    "first row of a grid": "sheetMetal::grid(center = [0mm, 0mm], columns = 3, rows = 2, spacing = [10mm, 4mm])[2][1], isEqualTo = -2mm",
    "wall that has not moved yet": 'sheetMetal::placement(sheetMetal::hem(part, name = "b", side = sheetMetal::Side::Bottom, length = 9mm, opening = 1mm), name = "b", fold = 0.5, inSequence = true).z[2], isEqualTo = 1',
    "wall that is finished": 'sheetMetal::placement(sheetMetal::hem(part, name = "b", side = sheetMetal::Side::Bottom, length = 9mm, opening = 1mm), name = "a", fold = 0.5, inSequence = true).z[2], isEqualTo = 0',
    "blank size": "sheetMetal::blankSize(part)[1], isEqualTo = 72.2619mm",
    "bend deduction": "sheetMetal::bendDeduction(steel, angle = 90deg, bendRadius = 1mm), isEqualTo = 1.7381mm",
    "setback": "sheetMetal::outsideSetback(steel, angle = 60deg, bendRadius = 1mm), isEqualTo = 1.1547mm",
    "bend count": "count(sheetMetal::bendTable(part)), isEqualTo = 1",
    "bend line height": "sheetMetal::bendTable(part)[0].start[1], isEqualTo = 51.13097mm",
    "bend line length": "abs(sheetMetal::bendTable(part)[0].start[0] - sheetMetal::bendTable(part)[0].end[0]), isEqualTo = 80mm",
}

REFUSED = {
    "tab past the edge": (
        ONE_FLANGE
        + '  |> sheetMetal::tab(name = "t", side = sheetMetal::Side::Right, offset = 45mm, width = 10mm, length = 4mm)\n',
        "past the end",
    ),
    "tab over a flange": (
        ONE_FLANGE
        + '  |> sheetMetal::tab(name = "t", side = sheetMetal::Side::Top, offset = 5mm, width = 10mm, length = 4mm)\n',
        "too close",
    ),
    "flange on a mitered flange": (
        FEATURES + '  |> sheetMetal::flange(name = "t", on = "front", side = sheetMetal::Side::Top, length = 9mm)\n',
        "mitered panel cannot carry",
    ),
    "flat jog": (
        BLANK_ONLY.strip()
        + '\n  |> sheetMetal::jog(name = "j", side = sheetMetal::Side::Top, offset = 1mm, length = 9mm)\n',
        "offset is too small",
    ),
    "thin cutout": (
        BLANK_ONLY.strip()
        + "\n  |> sheetMetal::cutout(shape = sheetMetal::slotted(length = 9mm, width = 0.5mm), at = [40mm, 25mm])\n",
        "too small to punch",
    ),
    "tight roll": (
        BLANK_ONLY.strip()
        + '\n  |> sheetMetal::roll(name = "r", side = sheetMetal::Side::Top, radius = 2mm, angle = 90deg)\n',
        "Roll radius is too small",
    ),
    "hole near a bend": (
        TRAY + '  |> sheetMetal::cutout(on = "left", at = [25mm, 3mm], shape = sheetMetal::circular(diameter = 4mm))\n',
        "too close to a bend",
    ),
    "hole before its bend": (
        BLANK_ONLY.strip()
        + "\n  |> sheetMetal::cutout(at = [40mm, 4mm], shape = sheetMetal::circular(diameter = 4mm))"
        + '\n  |> sheetMetal::flange(name = "front", side = sheetMetal::Side::Bottom, length = 20mm)\n',
        "too close to a bend",
    ),
    "short flange": (
        BLANK_ONLY.strip() + '\n  |> sheetMetal::flange(name = "a", side = sheetMetal::Side::Top, length = 3mm)\n',
        "too short",
    ),
    "unknown panel": (
        BLANK_ONLY.strip()
        + '\n  |> sheetMetal::cutout(on = "nope", at = [9mm, 9mm], shape = sheetMetal::circular(diameter = 4mm))\n',
        "No panel has this name",
    ),
    "same name": (
        TRAY + '  |> sheetMetal::flange(name = "tab", on = "left", side = sheetMetal::Side::Top, length = 10mm)\n',
        "already has this name",
    ),
    "tight gap": (
        BLANK_ONLY.strip()
        + '\n  |> sheetMetal::flange(name = "a", side = sheetMetal::Side::Top, length = 9mm, startGap = 1mm)\n',
        "leave room for its relief",
    ),
    "flange on its own bend": (
        TRAY + '  |> sheetMetal::flange(name = "b", on = "left", side = sheetMetal::Side::Bottom, length = 10mm)\n',
        "its own bend",
    ),
    "hollow foot": (PYRAMID.replace("[-40mm, 55mm]", "[-10mm, 15mm]"), "convex"),
    "flange on a pyramid": (
        PYRAMID + '  |> sheetMetal::flange(name = "a", side = sheetMetal::Side::Top, length = 9mm)\n',
        "No panel has this name",
    ),
    "walls that need the same metal": (
        BLANK_ONLY.strip()
        + '\n  |> sheetMetal::flange(name = "back", side = sheetMetal::Side::Top, length = 40mm)'
        + '\n  |> sheetMetal::flange(name = "ear", on = "back", side = sheetMetal::Side::Right, length = 40mm)'
        + '\n  |> sheetMetal::flange(name = "right", side = sheetMetal::Side::Right, length = 20mm)'
        + '\n  |> sheetMetal::flange(name = "horn", on = "right", side = sheetMetal::Side::Left, length = 20mm)\n',
        "overlap in the flat pattern",
    ),
    "hole in a relief": (
        TRAY.replace("(steel, width", "(sheetMetal::material(thickness = 1mm, bendRadius = 3mm), width")
        + "  |> sheetMetal::cutout(shape = sheetMetal::circular(diameter = 3mm), at = [4mm, 4mm])\n",
        "a relief of the flat pattern",
    ),
    "hole that touches an edge": (
        BLANK_ONLY + "  |> sheetMetal::cutout(shape = sheetMetal::circular(diameter = 12mm), at = [6mm, 25mm])\n",
        "reaches an edge",
    ),
    "holes that overlap": (
        BLANK_ONLY
        + "  |> sheetMetal::cutouts(shape = sheetMetal::circular(diameter = 12mm), at = [[40mm, 25mm], [45mm, 25mm]])\n",
        "Cutouts overlap",
    ),
    "hole inside an opening": (
        BLANK_ONLY
        + "  |> sheetMetal::cutout(shape = sheetMetal::rectangular(width = 30mm, height = 20mm), at = [40mm, 25mm])\n"
        + "  |> sheetMetal::cutout(shape = sheetMetal::circular(diameter = 5mm), at = [40mm, 25mm])\n",
        "Cutouts overlap",
    ),
    "clockwise opening": (
        BLANK_ONLY
        + "  |> sheetMetal::cutout(shape = sheetMetal::polygonal([[-5mm, -5mm], [0mm, 5mm], [5mm, -5mm]]), at = [40mm, 25mm])\n",
        "counterclockwise",
    ),
    "crossed opening": (
        BLANK_ONLY
        + "  |> sheetMetal::cutout(shape = sheetMetal::polygonal([[-5mm, -5mm], [5mm, 5mm], [5mm, -5mm], [-5mm, 5mm]]), at = [40mm, 25mm])\n",
        "cross each other",
    ),
    "both lengths": (
        ONE_FLANGE
        + '  |> sheetMetal::flange(name = "b", side = sheetMetal::Side::Bottom, length = 9mm, outsideLength = 9mm)\n',
        "either length or outsideLength",
    ),
    "no length": (
        ONE_FLANGE + '  |> sheetMetal::flange(name = "b", side = sheetMetal::Side::Bottom)\n',
        "either length or outsideLength",
    ),
    "overlapping flanges": (
        BLANK_ONLY.strip()
        + '\n  |> sheetMetal::flange(name = "a", side = sheetMetal::Side::Top, length = 9mm, endGap = 30mm)'
        + '\n  |> sheetMetal::flange(name = "b", side = sheetMetal::Side::Top, length = 9mm, startGap = 40mm)\n',
        "too close",
    ),
}


def program(part, thickness=1, radius=1, fold=1, in_sequence=False):
    header = HEADER.format(thickness=thickness, radius=radius)
    return header + part + f"body = sheetMetal::form(part, fold = {fold}, inSequence = {str(in_sequence).lower()})\n"


def documented_examples():
    """Every example of the library documentation, by the name of its function."""
    pattern = r"/// ```kcl\n(.*?)/// ```\n(?:@[^\n]*\n)?export fn (\w+)"
    for example, name in re.findall(pattern, LIBRARY.read_text(encoding="utf-8"), re.DOTALL):
        code = "".join(line[4:] or "\n" for line in example.splitlines(keepends=True))
        yield name, HEADER.split("steel", maxsplit=1)[0] + code
