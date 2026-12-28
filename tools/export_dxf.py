# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["zoo-kcl", "ezdxf"]
# ///
"""Write the flat blank of a part as a DXF file in millimeters, ready for a laser cutter. Runs offline.

Closed cutting lines are on the layer CUT, bend lines on BEND_UP and BEND_DOWN.
Usage: uv run tools/export_dxf.py example-tray.kcl tray [-o tray.dxf]
"""

import argparse
import math
import pathlib

import ezdxf
from ezdxf import units
from flat_profile import read_profile

LAYERS = {"CUT": 7, "BEND_UP": 5, "BEND_DOWN": 1}


def cutting_path(cutout):
    """Points and bulges of a cutout with rounded corners."""
    corners = cutout.corners
    path = []
    for i, corner in enumerate(corners):
        before, after = corners[i - 1], corners[(i + 1) % len(corners)]
        arrival = math.atan2(corner[1] - before[1], corner[0] - before[0]) - math.pi / 2
        turn = (math.atan2(after[1] - corner[1], after[0] - corner[0]) - math.pi / 2 - arrival) % math.tau
        for angle, bulge in ((arrival, math.tan(turn / 4)), (arrival + turn, 0)):
            path.append(
                (corner[0] + cutout.radius * math.cos(angle), corner[1] + cutout.radius * math.sin(angle), bulge)
            )
    return path


def drawing(profile):
    document = ezdxf.new("R2000", units=units.MM)
    for name, color in LAYERS.items():
        document.layers.add(name, color=color)
    space = document.modelspace()
    space.add_lwpolyline(profile.outline, format="xy", close=True, dxfattribs={"layer": "CUT"})
    for cutout in profile.cutouts:
        if len(cutout.corners) == 1:
            space.add_circle(cutout.corners[0], cutout.radius, dxfattribs={"layer": "CUT"})
        elif cutout.radius == 0:
            space.add_lwpolyline(cutout.corners, format="xy", close=True, dxfattribs={"layer": "CUT"})
        else:
            space.add_lwpolyline(cutting_path(cutout), format="xyb", close=True, dxfattribs={"layer": "CUT"})
    for bend in profile.bends:
        layer = "BEND_UP" if bend.angle > 0 else "BEND_DOWN"
        space.add_line(bend.start, bend.end, dxfattribs={"layer": layer})
    return document


def main():
    parser = argparse.ArgumentParser(description="Write the flat blank of a sheet metal part as a DXF file.")
    parser.add_argument("source", type=pathlib.Path, help="KCL file that describes the part")
    parser.add_argument("part", help="name of the variable that holds the part, before form")
    parser.add_argument("-o", "--output", type=pathlib.Path, help="DXF file, <part>.dxf by default")
    arguments = parser.parse_args()
    output = arguments.output or pathlib.Path(f"{arguments.part}.dxf")
    profile = read_profile(arguments.source, arguments.part)
    drawing(profile).saveas(output)
    print(f"{output}: {len(profile.cutouts)} cutouts, {len(profile.bends)} bends")
    for bend in profile.bends:
        print(
            f"  bend {bend.angle:+.1f} deg, inside radius {bend.radius:g} mm, {math.dist(bend.start, bend.end):.2f} mm long"
        )


if __name__ == "__main__":
    main()
