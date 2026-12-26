# SPDX-License-Identifier: GPL-3.0-or-later
# Modular Seam Check, 2026. Created by OpenAI Codex for huangyuanv.
"""Measure a pair of open, corresponding join profiles. No edits, file I/O or network."""
import bisect
import math

bl_info = {
    "name": "Modular Seam Check",
    "description": "Compare SEAM_OUT on the active mesh with SEAM_IN on the other selected mesh",
    "author": "huangyuanv (AI-assisted, OpenAI Codex)",
    "version": (1, 0, 0),
    "blender": (5, 3, 0),
    "location": "3D View > Sidebar > Item > Modular Seam Check",
    "category": "Object",
}


def order_chain(indices, edges):
    """Return the indices in chain order. The orientation is resolved during comparison."""
    linked = {i: [] for i in indices}
    if len(linked) < 2:
        raise ValueError("Select at least two vertices with a positive group weight.")
    for a, b in edges:
        if a in linked and b in linked:
            linked[a].append(b)
            linked[b].append(a)
    ends = [i for i, adj in linked.items() if len(adj) == 1]
    if len(ends) != 2 or any(len(adj) not in (1, 2) for adj in linked.values()):
        raise ValueError("Expected one open edge chain without branches or isolated vertices.")
    point, previous, order = min(ends), None, []
    while point is not None:
        order.append(point)
        previous, point = point, next((i for i in linked[point] if i != previous), None)
    if len(order) != len(linked):
        raise ValueError("Disconnected geometry. Check for a second chain or loop.")
    return order


def knots(points):
    if len(points) < 2:
        raise ValueError("A profile needs at least two points.")
    arc = [0.0]
    for p, q in zip(points, points[1:]):
        span = math.dist(p, q)
        if not math.isfinite(span) or span <= 0.0 or arc[-1] + span <= arc[-1]:
            raise ValueError("Zero-length or invalid segment in a join profile.")
        arc.append(arc[-1] + span)
    return [x / arc[-1] for x in arc]


def at(points, times, t):
    if t <= 0:
        return points[0]
    if t >= 1:
        return points[-1]
    k = bisect.bisect_right(times, t)
    weight = (t - times[k - 1]) / (times[k] - times[k - 1])
    return tuple(a + (b - a) * weight for a, b in zip(points[k - 1], points[k]))


def compare(outgoing, incoming, tolerance_mm=1.0, meters_per_unit=1.0):
    """Match by fraction of total length and choose the smaller of two orientation peaks."""
    if not math.isfinite(meters_per_unit) or meters_per_unit <= 0:
        raise ValueError("The unit scale must be positive.")
    if not math.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Invalid tolerance.")
    if any(len(p) != 3 or not all(math.isfinite(x) for x in p)
           for seq in (outgoing, incoming) for p in seq):
        raise ValueError("Each position needs three finite coordinates.")
    scale = meters_per_unit * 1000
    a = knots(outgoing)
    best = None
    for flip in (False, True):
        seq = incoming[::-1] if flip else incoming
        b = knots(seq)
        # Between successive knots the difference vector is affine. Its norm
        # is convex, so every interval maximum is attained at an endpoint.
        peak = None
        for t in sorted(set(a).union(b)):
            left, right = at(outgoing, a, t), at(seq, b, t)
            delta = tuple((y - x) * scale for x, y in zip(left, right))
            length = math.hypot(*delta)
            if peak is None or length > peak["peak_mm"]:
                peak = dict(peak_mm=length, delta_mm=delta, position=t, reversed_input=flip,
                            out_point=left, in_point=right)
        if best is None or peak["peak_mm"] < best["peak_mm"]:
            best = peak
    best.update(passed=best["peak_mm"] <= tolerance_mm, tolerance_mm=tolerance_mm,
                out_size=len(outgoing), in_size=len(incoming))
    return best


def profile(obj, name):
    if obj.type != "MESH":
        raise ValueError("Use two meshes.")
    if obj.data.shape_keys or any(m.show_viewport or m.show_render for m in obj.modifiers):
        raise ValueError(f"{obj.name}: select a static reference mesh without modifiers or shape keys.")
    group = obj.vertex_groups.get(name)
    if group is None:
        raise ValueError(f"{obj.name}: missing {name}.")
    verts = obj.data.vertices
    indices = [v.index for v in verts if any(g.group == group.index and g.weight > 0
                                           for g in v.groups)]
    seq = order_chain(indices, (e.vertices[:] for e in obj.data.edges))
    return [tuple(obj.matrix_world @ verts[i].co) for i in seq]


def measure(context, tolerance_mm):
    out = context.active_object
    selection = context.selected_objects
    if context.mode != "OBJECT" or len(selection) != 2 or out not in selection:
        raise ValueError("In Object Mode, select two meshes with the outgoing mesh active.")
    other = next(o for o in selection if o != out)
    if context.scene.unit_settings.system == "NONE":
        raise ValueError("Choose Metric or Imperial units to define the scale.")
    return compare(profile(out, "SEAM_OUT"), profile(other, "SEAM_IN"),
                   tolerance_mm, context.scene.unit_settings.scale_length)


def summarize(result):
    flag = "PASS" if result["passed"] else "REVIEW"
    peak = result["peak_mm"]
    x, y, z = result["delta_mm"]
    return (f"{flag} | {peak:.4f} mm at {result['position']:.1%} | "
            f"XYZ {x:+.4f}, {y:+.4f}, {z:+.4f} mm")


try:
    import bpy
except ModuleNotFoundError:
    bpy = None

if bpy is not None:
    class OBJECT_OT_modular_seam_check(bpy.types.Operator):
        """Read the two mesh profiles and compare their assembled world positions"""
        bl_idname = "object.modular_seam_check"
        bl_label = "Measure join"
        bl_options = {"REGISTER"}
        tolerance: bpy.props.FloatProperty(name="Tolerance (mm)", default=1, min=0, precision=4)

        def execute(self, context):
            try:
                result = measure(context, self.tolerance)
            except ValueError as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            self.report({"INFO" if result["passed"] else "WARNING"}, summarize(result))
            return {"FINISHED"}

        def invoke(self, context, event):
            return context.window_manager.invoke_props_dialog(self)


    class VIEW3D_PT_modular_seam_check(bpy.types.Panel):
        bl_label = "Modular Seam Check"
        bl_idname = "VIEW3D_PT_modular_seam_check"
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "Item"

        def draw(self, context):
            col = self.layout.column()
            col.label(text="Active mesh: SEAM_OUT")
            col.label(text="Other mesh: SEAM_IN")
            col.operator("object.modular_seam_check", icon="DRIVER_DISTANCE")


def register():
    bpy.utils.register_class(OBJECT_OT_modular_seam_check)
    bpy.utils.register_class(VIEW3D_PT_modular_seam_check)


def unregister():
    bpy.utils.unregister_class(VIEW3D_PT_modular_seam_check)
    bpy.utils.unregister_class(OBJECT_OT_modular_seam_check)


if __name__ == "__main__" and bpy is not None:
    register()
