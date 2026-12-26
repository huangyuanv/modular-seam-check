# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in Blender with --background --factory-startup --disable-autoexec.
Creates two temporary test objects in an empty scene. Does not save a blend file."""
import bpy
import importlib.util
import math
import sys
from pathlib import Path

def load_checker():
    spec = importlib.util.spec_from_file_location("modular_seam_check",
                                                 Path(__file__).with_name("modular_seam_check.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

checker = load_checker()


def make_panel(right, height, material=None):
    half = 0.92
    xs = (0, 2.55 if right else -2.55)
    ys = [half, half / 2, 0., -half / 2, -half] if right else [-half, 0., half]
    positions = [(x, y, height * (1.0 - abs(y) / half) if x == 0 else 0.0)
                 for x in xs for y in ys]
    n = len(ys)
    faces = [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]
    data = bpy.data.meshes.new("Deck mesh")
    data.from_pydata(positions, [], [f[::-1] for f in faces])
    data.update()
    obj = bpy.data.objects.new("Enter" if right else "Exit", data)
    bpy.context.collection.objects.link(obj)
    if material:
        data.materials.append(material)
    group = obj.vertex_groups.new(name="SEAM_IN" if right else "SEAM_OUT")
    group.add(list(range(n)), 1., "REPLACE")
    return obj


def select_pair(left, right):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    left.select_set(True)
    right.select_set(True)
    bpy.context.view_layer.objects.active = left
    bpy.context.view_layer.update()


def test():
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.
    checker.register()
    try:
        left, right = make_panel(False, 0.), make_panel(True, 0.024)
        select_pair(left, right)
        before = checker.measure(bpy.context, 1.)
        assert before["reversed_input"] and before["out_size"] == 3 and before["in_size"] == 5
        assert not before["passed"] and math.isclose(before["peak_mm"], 24, abs_tol=0.0001)
        assert abs(before["position"] - .5) < 1e-6
        copy = [tuple(v.co) for v in right.data.vertices]
        assert bpy.ops.object.modular_seam_check(tolerance=1.) == {"FINISHED"}
        assert copy == [tuple(v.co) for v in right.data.vertices]
        for v in right.data.vertices:
            v.co.z = 0
        bpy.context.view_layer.update()
        after = checker.measure(bpy.context, 1.)
        assert after["passed"] and after["peak_mm"] < .0001
        assert bpy.ops.object.modular_seam_check(tolerance=1.) == {"FINISHED"}
        root = bpy.data.objects.new("Transform", None)
        bpy.context.collection.objects.link(root)
        left.parent = right.parent = root
        root.rotation_euler.z = math.pi / 2
        root.scale = (2, 1, 1)
        right.location.x = .002
        bpy.context.view_layer.update()
        moved = checker.measure(bpy.context, 1.)
        assert math.isclose(moved["delta_mm"][1], 4, abs_tol=0.0001)
        scene.unit_settings.scale_length = .01
        assert math.isclose(checker.measure(bpy.context, 1.)["peak_mm"], .04, abs_tol=0.0001)
        scene.unit_settings.system = "NONE"
        assert bpy.ops.object.modular_seam_check(tolerance=1.) == {"CANCELLED"}
        scene.unit_settings.system = "METRIC"
        right.modifiers.new("Test", "BEVEL")
        assert bpy.ops.object.modular_seam_check(tolerance=1.) == {"CANCELLED"}
        right.modifiers.clear()
        right.vertex_groups.clear()
        assert bpy.ops.object.modular_seam_check(tolerance=1.) == {"CANCELLED"}
        right.select_set(False)
        assert bpy.ops.object.modular_seam_check(tolerance=1.) == {"CANCELLED"}
        print("VERIFIED | Blender", bpy.app.version_string, "| join, operator, no edits, transforms, scale, exclusions")
    finally:
        checker.unregister()


if __name__ == "__main__":
    test()
