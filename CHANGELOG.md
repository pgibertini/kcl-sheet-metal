# Changelog

## 1.1.0

- Parts build about 30 % faster, and calls no longer fill the feature tree. Files that use the library
  need `@diagnostics(allow = [deprecated])` to hide the warnings about `startProfile`.
- Named views no longer show the profiles of the bends.

## 1.0.0

First public version, taken from a Zoo Winter Makeathon project.

- Blanks, flanges, hems, profiles, jogs, rolls, tabs, cutouts and pyramids, with corner and bend reliefs.
- Folded part, flat blank and every state in between from one description, with the bends together or in sequence.
- Flat pattern, bend table, and DXF export without a Zoo account.
