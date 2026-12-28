# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["zoo-mcp"]
# ///
"""Build the test parts in the Zoo engine: each must be one solid, with the volume computed by hand.

Needs a Zoo account: log in once with `uvx zoo-mcp auth login`.
Usage: uv run tests/check_engine.py [name-filter]
"""

import asyncio
import json
import os
import pathlib
import shutil
import sys
import tempfile
from math import pi, radians, tan

import parts
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EXAMPLE_SOLIDS = {"example-pyramid": 4, "example-sequence": 5}
SERVER = StdioServerParameters(command="zoo-mcp", args=[], env=dict(os.environ))


def cases():
    """Name, code, expected volume if known, and expected number of solids."""
    yield "blank only", parts.program(parts.BLANK_ONLY), 4000, 1
    known = {
        "tray": (parts.TRAY, parts.tray_flat_area),
        "features": (parts.FEATURES, parts.features_flat_area),
        "bracket": (parts.BRACKET, None),
        "pyramid": (parts.PYRAMID, parts.pyramid_flat_area),
    }
    for thickness, radius in parts.SHEETS:
        for name, (part, area) in known.items():
            for fold in parts.FOLDS:
                volume = area(thickness, radius) * thickness if area and fold == 0 else None
                yield (
                    f"{name} T{thickness} R{radius} fold {fold}",
                    parts.program(part, thickness, radius, fold),
                    volume,
                    1,
                )
    for name in ("tray", "features", "bracket"):
        for fold in (0.1, 0.4, 0.5, 0.83):
            yield f"{name} in sequence {fold}", parts.program(known[name][0], fold=fold, in_sequence=True), None, 1
    yield "every length", parts.program(parts.EVERY_LENGTH), None, 1
    curl = pi * 5.5 * 80
    yield "tab on a roll", parts.program(parts.CURLED), 80 * 50 + curl + 10 * 4, 1
    # The flat length of a bend follows the neutral fiber, its folded volume the middle of the thickness.
    for fold, bend_radius in ((0, 1.44), (1, 1.5)):
        area = 80 * 50 - 1.5**2 + 80.8 * 20 + 52 * 20 + pi / 2 * bend_radius * (78.5 + 48.5)
        yield f"corner fold {fold}", parts.program(parts.CORNER, fold=fold), area, 1
        # A blank tapered by 10 degrees on its right side, except for its first 1 mm next to the bend.
        area = 30 * 50 - 49**2 * tan(radians(10)) / 2 + 30 * 20 + pi / 2 * bend_radius * 30
        yield f"tapered blank fold {fold}", parts.program(parts.TAPERED, fold=fold), area, 1
        area = 80 * 50 + 80 * 40 + 40**2 * tan(radians(20)) + pi / 2 * bend_radius * 80
        yield f"flared wall fold {fold}", parts.program(parts.FLARED, fold=fold), area, 1
    area = 80 * 50 + 80 * 40 - 40**2 * tan(radians(30)) + pi / 2 * 1.44 * 80 - (62 + 34) / 2 * 24
    yield "window in a mitered wall", parts.program(parts.WINDOW, fold=0), area, 1
    # A flange in the middle of an edge, at lengths that once made the engine fail.
    for width, gap in ((489, 202), (650, 101), (729, 202)):
        flange = parts.BLANK_ONLY.replace("80mm", f"{width}mm").strip() + (
            f'\n  |> sheetMetal::flange(name = "lip", side = sheetMetal::Side::Top, length = 8mm, startGap = 20mm, endGap = {gap}mm)\n'
        )
        yield f"flange {gap} mm from the end of {width} mm", parts.program(flange), None, 1
    for name, code in parts.documented_examples():
        if "form(" in code or "extrude(" in code:
            yield f"documentation: {name}", code, None, 1
    for path in sorted(parts.LIBRARY.parent.glob("example-*.kcl")):
        yield path.stem, path.read_text(encoding="utf-8"), None, EXAMPLE_SOLIDS.get(path.stem, 1)


async def evaluate(session, code):
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy(parts.LIBRARY, folder)
        pathlib.Path(folder, "main.kcl").write_text(code, encoding="utf-8")
        result = await session.call_tool(
            "evaluate_kcl",
            {
                "kcl_path": folder,
                "physical_properties_request": {"properties": ["volume"], "unit_volume": "mm3"},
                "exports": [{"format": "step", "destination_dir": f"{folder}/step"}],
            },
        )
        data = json.loads(result.content[0].text)
        if not data["ok"]:
            return 0, 0, data["message"]
        solids = sum(step.read_text().count("MANIFOLD_SOLID_BREP(") for step in pathlib.Path(folder).rglob("*.step"))
        return data["inspection"]["physical_properties"]["volume"]["value"], solids, ""


async def main(name_filter):
    failures = 0
    async with stdio_client(SERVER) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        # The server loads the saved login in the background after start.
        await asyncio.sleep(3)
        for name, code, volume, expected_solids in cases():
            if name_filter not in name:
                continue
            measured, solids, message = await evaluate(session, code)
            # Zoo measures volume on facets, which shifts holes by less than 0.1 %.
            passed = solids == expected_solids and (volume is None or abs(measured / volume - 1) < 0.001)
            failures += not passed
            detail = "" if passed else f" volume {measured} expected {volume} solids {solids} {message[:400]}"
            print(f"{'PASS' if passed else 'FAIL'} {name}{detail}", flush=True)
    print(f"{failures} failed")
    return failures


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "")) else 0)
