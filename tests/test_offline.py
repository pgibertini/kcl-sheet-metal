"""Contracts of the library, checked without the Zoo engine.

Usage: uvx --python 3.13 --with zoo-kcl --with ezdxf pytest tests
"""

import asyncio
import math
import pathlib
import re
import shutil
from math import pi

import ezdxf
import kcl
import parts
import pytest
from export_dxf import drawing
from ezdxf import path as dxf_path
from flat_profile import read_profile, shoelace

ROOT = parts.LIBRARY.parent

FLAT_AREAS = {
    "tray": (parts.TRAY, parts.tray_flat_area),
    "features": (parts.FEATURES, parts.features_flat_area),
    "pyramid": (parts.PYRAMID, parts.pyramid_flat_area),
}
EXAMPLES = sorted(ROOT.glob("example-*.kcl"))


def project(folder, code):
    shutil.copy(parts.LIBRARY, folder)
    main = pathlib.Path(folder, "main.kcl")
    main.write_text(code, encoding="utf-8")
    return main


def execute(path):
    """Execute without the engine, and return the warnings."""

    async def run():
        return await kcl.mock_execute(str(path))

    return asyncio.run(run()).report_all()


def refusal(folder, code):
    with pytest.raises(kcl.KclError) as caught:
        execute(project(folder, code))
    return re.sub(r"(\\n|\s|│)+", " ", str(caught.value))


@pytest.mark.parametrize(("thickness", "radius"), parts.SHEETS)
@pytest.mark.parametrize("name", FLAT_AREAS)
def test_flat_area_matches_the_one_computed_by_hand(tmp_path, name, thickness, radius):
    part, area = FLAT_AREAS[name]
    profile = read_profile(project(tmp_path, parts.program(part, thickness, radius)), "part")
    assert profile.area() == pytest.approx(area(thickness, radius), rel=1e-6)


@pytest.mark.parametrize("fold", parts.FOLDS)
@pytest.mark.parametrize("in_sequence", [False, True])
@pytest.mark.parametrize("part", [parts.TRAY, parts.BRACKET, parts.FEATURES], ids=["tray", "bracket", "features"])
def test_every_fold_runs_without_a_warning(tmp_path, part, in_sequence, fold):
    assert execute(project(tmp_path, parts.program(part, fold=fold, in_sequence=in_sequence))) == []


@pytest.mark.parametrize("name", parts.REFUSED)
def test_part_that_cannot_be_made_is_refused(tmp_path, name):
    part, message = parts.REFUSED[name]
    assert message in refusal(tmp_path, parts.program(part))


def test_unchecked_material_folds_but_still_refuses_the_flat_pattern(tmp_path):
    part, message = parts.REFUSED["walls that need the same metal"]
    unchecked = part.replace(
        "(steel, width", "(sheetMetal::material(thickness = 1mm, bendRadius = 1mm, isChecked = false), width"
    )
    assert unchecked != part
    assert execute(project(tmp_path, parts.program(unchecked))) == []
    assert message in refusal(tmp_path, parts.program(unchecked) + "flat = sheetMetal::flatPattern(part)\n")


def test_pyramid_does_not_fold_in_sequence(tmp_path):
    assert "close together" in refusal(tmp_path, parts.program(parts.PYRAMID, in_sequence=True))


@pytest.mark.parametrize("name", parts.CALCULATIONS)
def test_calculation(tmp_path, name):
    check = f'assert({parts.CALCULATIONS[name]}, tolerance = 0.001, error = "wrong {name}")\n'
    assert execute(project(tmp_path, parts.program(parts.ONE_FLANGE) + check)) == []


@pytest.mark.parametrize(("name", "code"), parts.documented_examples(), ids=lambda value: value.split("\n")[0][:30])
def test_documented_example_runs(tmp_path, name, code):
    assert execute(project(tmp_path, code)) == []


def test_every_function_has_an_example():
    exported = re.findall(r"^export fn (\w+)", parts.LIBRARY.read_text(encoding="utf-8"), re.MULTILINE)
    assert sorted(exported) == sorted(name for name, _ in parts.documented_examples())


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.stem)
def test_example_file_runs_without_a_warning(tmp_path, path):
    assert execute(project(tmp_path, path.read_text(encoding="utf-8"))) == []


def test_library_works_from_a_subfolder(tmp_path):
    folder = tmp_path / "kcl-sheet-metal"
    folder.mkdir()
    for name in ("main.kcl", "sheetmetal.kcl"):
        shutil.copy(ROOT / name, folder)
    code = parts.program(parts.TRAY).replace("sheetmetal.kcl", "kcl-sheet-metal/main.kcl")
    main = tmp_path / "main.kcl"
    main.write_text(code, encoding="utf-8")
    assert execute(main) == []
    assert len(read_profile(main, "part").bends) == 6


def profile_of(folder, part, radius=1):
    return read_profile(project(folder, parts.program(part, radius=radius)), "part")


def test_inches_give_the_same_part_as_millimeters(tmp_path):
    code = parts.program(parts.EVERY_LENGTH)
    inches = re.sub(r"(-?[\d.]+)mm", lambda length: f"({float(length[1]) / 25.4!r}in)", code)
    inches = re.sub(r"\((-?[\d.e-]+in)\)", r"\1", inches)
    assert inches.count("in,") > 20
    one, other = (read_profile(project(tmp_path, text), "part") for text in (code, inches))
    assert one.outline == [pytest.approx(point, abs=1e-6) for point in other.outline]
    assert [cut.corners for cut in one.cutouts] == [
        [pytest.approx(corner, abs=1e-6) for corner in cut.corners] for cut in other.cutouts
    ]
    assert [bend.radius for bend in one.bends] == pytest.approx([bend.radius for bend in other.bends])


def test_flange_of_a_tapered_blank_keeps_its_own_walls(tmp_path):
    ear = '  |> sheetMetal::flange(name = "ear", on = "front", side = sheetMetal::Side::Right, length = 10mm)\n'
    profile = profile_of(tmp_path, parts.TAPERED + ear)
    # The right side of the front wall is on the left, seen from above.
    assert min(x for x, _ in profile.outline) == pytest.approx(-10 - pi / 2 * 1.44)


def test_bend_is_trimmed_only_where_it_reaches_a_corner(tmp_path):
    part = parts.BLANK_ONLY.strip() + "".join(
        f'\n  |> sheetMetal::flange(name = "{name}", side = sheetMetal::Side::{side}, length = 20mm{gap})'
        for name, side, gap in (
            ("left", "Left", ""),
            ("right", "Right", ""),
            ("a", "Bottom", ", endGap = 50mm"),
            ("b", "Bottom", ", startGap = 50mm"),
        )
    )
    bends = profile_of(tmp_path, part + "\n").bends
    assert [math.dist(bend.start, bend.end) for bend in bends[2:]] == pytest.approx([28.5, 28.5])


@pytest.mark.parametrize("name", FLAT_AREAS)
def test_dxf_cuts_the_area_of_the_flat_blank(tmp_path, name):
    part, area = FLAT_AREAS[name]
    profile = read_profile(project(tmp_path, parts.program(part)), "part")
    drawing(profile).saveas(tmp_path / "part.dxf")
    document = ezdxf.readfile(tmp_path / "part.dxf")
    assert not document.audit().has_errors
    cuts = [
        abs(shoelace([(p.x, p.y) for p in dxf_path.make_path(entity).flattening(0.0001)][:-1]))
        for entity in document.modelspace().query('*[layer=="CUT"]')
    ]
    assert 2 * max(cuts) - sum(cuts) == pytest.approx(area(1, 1), rel=1e-5)
    bends = document.modelspace().query('*[layer ? "BEND_.*"]')
    assert len(bends) == len(profile.bends)


@pytest.mark.parametrize("path", [parts.LIBRARY, ROOT / "main.kcl", *EXAMPLES], ids=lambda path: path.stem)
def test_code_is_formatted_and_has_no_lint_finding(path):
    code = path.read_text(encoding="utf-8")
    assert kcl.format(code) == code
    assert kcl.lint(code) == []
