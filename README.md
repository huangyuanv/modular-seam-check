# Modular Seam Check

[Inspect a raised seam and its flat control](https://huangyuanv.github.io/modular-seam-check/)

In a modular walkway, the endpoints of a join can match while the center sits a step too high. This single-file Blender add-on compares two labeled open edge chains in their assembled positions. It reports the largest corresponding offset in millimeters and the signed XYZ difference at that location. The check does not edit the meshes.

![Original two-module walkway test](assembly.webp)

## Try it in Blender 5.3

1. Download [modular_seam_check.py](modular_seam_check.py). In Preferences → Add-ons, use Install from Disk and enable Modular Seam Check. See the [Blender manual](https://docs.blender.org/manual/en/5.3/editors/preferences/addons.html).
2. Choose Metric or Imperial scene units. Set the unit scale to match the assets.
3. In each mesh, assign the vertices of one open chain to a vertex group. Use `SEAM_OUT` on the first mesh and `SEAM_IN` on the second. Any positive weight includes the vertex. Edges between included vertices belong to the chain.
4. In Object Mode, select both meshes, with the outgoing mesh active. Open the Item tab in the 3D View sidebar, choose **Measure join**, and set the tolerance in mm. The operator reports either PASS or REVIEW. A warning about unsupported geometry cancels the check.
5. Read XYZ as the incoming point minus the outgoing point in world space. The percentage starts at the outgoing endpoint with the smaller vertex index. Run the command again after edits.

## Why sample the middle?

The example has three points on the left and five on the right. The right profile is indexed in the opposite direction. Both endpoints agree. The raised mesh has a peak of 24.00 mm at 50% of the seam and the flat control measures 0.00 mm, rounded to two decimals. The red cut face is part of the demonstration scene. The add-on reports measurements without coloring your mesh.

The code parameterizes each polyline by its fraction of total arc length. It tries both directions and picks the smaller peak. On each interval between consecutive breakpoints from either profile, both polylines are affine functions of the same parameter. The norm of their difference is convex on that interval. Testing all interval ends therefore covers the maximum, even with different vertex counts.

See the [recorded operator inputs and outputs](measurements.json) for the two geometries and three camera views. The demo graph interpolates the symmetric example at a given fraction of the join. It does not process uploaded models.

## Reproduce

Run these from this directory in separate processes. The first command requires ordinary Python 3 and the standard library. The second uses Blender's bundled Python and modifies only the temporary in-memory test scene.

```text
python -B test_seam.py
blender --background --factory-startup --disable-autoexec --python-exit-code 21 -P verify_blender.py
```

The 11 Python tests include deterministic comparisons against dense sampling for 60 pairs, reversed orientation, varying density, topology errors and scale. The Blender script builds the bare profiles, registers the operator temporarily, checks its results and verifies parent transforms, scene scale, invalid selections, missing groups and exclusion of modified meshes. It unregisters the tool on exit. Tested with Python 3.12.10 and Blender 5.3.0 on Windows. The check was run in background mode. The interactive installation dialog was not tested.

## Limits

Use static mesh reference profiles. The tool rejects visible modifiers and shape keys, loops, branches, disconnected chains, zero-length segments and scenes without physical units. Compare corresponding positions on two profiles, not nearest surface distances. It does not assess collisions, surface normals, structural load or construction safety. Results near a tolerance boundary depend on stored mesh precision. The full-precision value determines pass or review.

For a reproducible issue, provide the Blender version, unit scale, tolerance and a small synthetic example. Keep private production assets out of public issues.

## Credits and license

Original implementation, example geometry, renders and tests created by OpenAI Codex for huangyuanv. This is an independent technical study. The code is distributed under [GPL 3.0 or later](COPYING). The rendered examples illustrate this study.
