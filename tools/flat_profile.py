"""Read the flat profile of a part, offline.

KCL returns no value to Python, but a failed assert reports its message: the numbers travel in it.
"""

import asyncio
import math
import pathlib
import re
import shutil
import tempfile
from dataclasses import dataclass

import kcl

LIBRARY_IMPORT = re.compile(r'import "(?:sheetmetal\.kcl|[^"/]*sheet-?metal/main\.kcl)" as (\w+)')

REPORT = """
fn reportNumber(@value) {{
  return string::toString((value): number(_)) + ","
}}
fn reportPoints(@points) {{
  return reduce(points, initial = "", f = fn(@point, accum) {{
    return accum + reportNumber(point[0] / 1mm) + reportNumber(point[1] / 1mm)
  }})
}}
reportedProfile = {library}::flatProfile({part})
reportedCutouts = reduce(reportedProfile.cutouts, initial = "", f = fn(@one, accum) {{
  return accum + reportNumber(one.radius / 1mm) + reportPoints(one.corners) + ";"
}})
reportedBends = reduce(reportedProfile.bends, initial = "", f = fn(@one, accum) {{
  return accum + reportNumber(one.angle / 1deg) + reportNumber(one.bendRadius / 1mm) + reportPoints([one.start, one.end]) + ";"
}})
assertIs(false, error = "<<" + reportPoints(reportedProfile.outline) + "|" + reportedCutouts + "|" + reportedBends + ">>")
"""


@dataclass(frozen=True)
class Cutout:
    """Corners grown outwards by a radius, in millimeters."""

    radius: float
    corners: list


@dataclass(frozen=True)
class Bend:
    """Bend line. A positive angle, in degrees, folds up."""

    angle: float
    radius: float
    start: tuple
    end: tuple


@dataclass(frozen=True)
class FlatProfile:
    outline: list
    cutouts: list
    bends: list

    def area(self):
        return shoelace(self.outline) - sum(cutout_area(cutout) for cutout in self.cutouts)


def shoelace(points):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(points, points[1:] + points[:1], strict=True)) / 2


def cutout_area(cutout):
    corners = cutout.corners
    around = sum(math.dist(a, b) for a, b in zip(corners, corners[1:] + corners[:1], strict=True))
    return shoelace(corners) + around * cutout.radius + math.pi * cutout.radius**2


def numbers(text):
    return [float(re.match(r"-?[\d.]+(?:e-?\d+)?", item)[0]) for item in text.split(",") if item]


def points(values):
    return list(zip(values[::2], values[1::2], strict=True))


def parsed(message):
    outline, cutouts, bends = message.split("|")
    rows = [numbers(row) for row in cutouts.split(";") if row]
    folds = [numbers(row) for row in bends.split(";") if row]
    return FlatProfile(
        outline=points(numbers(outline)),
        cutouts=[Cutout(row[0], points(row[1:])) for row in rows],
        bends=[Bend(row[0], row[1], *points(row[2:])) for row in folds],
    )


def read_profile(source, part):
    """Profile of the variable `part` in the KCL file `source`.

    :param source: KCL file that imports the library
    :param part: name of a part, before `form`
    :return: the flat profile, in millimeters
    """
    source = pathlib.Path(source)
    code = source.read_text(encoding="utf-8")
    library = LIBRARY_IMPORT.search(code)
    if not library:
        raise ValueError(f"{source} does not import the sheet metal library with a name")
    with tempfile.TemporaryDirectory() as folder:
        project = pathlib.Path(folder, "project")
        shutil.copytree(source.parent, project, ignore=shutil.ignore_patterns(".*"))
        entry = project / "main.kcl"
        entry.write_text(code + REPORT.format(library=library[1], part=part), encoding="utf-8")
        try:
            asyncio.run(execute(entry))
        except Exception as error:
            # The report wraps long lines and frames them.
            found = re.search(r"<<([^<>\"]*)>>", re.sub(r"(\\n|\s|│)+", "", str(error)))
            if not found:
                raise
            return parsed(found[1])
    raise ValueError("The profile was not reported")


async def execute(entry):
    await kcl.mock_execute(str(entry))
