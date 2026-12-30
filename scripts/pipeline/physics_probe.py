#!/usr/bin/env python3
"""Validate a rigid-body sim baked to deterministic animation for render farms.

Rigid-body simulation is evaluated sequentially once, then Blender's supported
Bake to Keyframes operator converts the result into frame-addressable transforms.
A fresh Blender process reopens the .blend and samples frames out of order. This
avoids dependence on an in-memory rigid-body cache on distributed render workers.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import bpy


def parse_args():
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend-out", default="build/physics-probe.blend")
    parser.add_argument("--report", default="build/physics-probe.json")
    parser.add_argument("--frame-end", type=int, default=96)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--prepare-only", action="store_true")
    modes.add_argument("--bake-only", action="store_true")
    modes.add_argument("--replay-only", action="store_true")
    parser.add_argument("--expected-report", default="build/physics-probe.json")
    return parser.parse_args(argv)


def move_to_collection(obj, target):
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    target.objects.link(obj)


def add_rigid_body(obj, body_type):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    result = bpy.ops.rigidbody.object_add(type=body_type)
    if "FINISHED" not in result or obj.rigid_body is None:
        raise RuntimeError(f"failed to add {body_type} rigid body to {obj.name}")


def remove_rigid_body(obj):
    if obj.rigid_body is None:
        return
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    result = bpy.ops.rigidbody.object_remove()
    if "FINISHED" not in result or obj.rigid_body is not None:
        raise RuntimeError(f"failed to remove rigid-body settings from {obj.name}")


def scene_objects():
    scene = bpy.context.scene
    world = scene.rigidbody_world
    floor = bpy.data.objects.get("probe_floor")
    cube = bpy.data.objects.get("probe_drop_cube")
    if world is None or floor is None or cube is None:
        raise RuntimeError("saved probe file is missing its rigid-body world or probe objects")
    if floor.rigid_body is None or cube.rigid_body is None:
        raise RuntimeError("saved probe objects are missing rigid-body components")
    return scene, world, floor, cube


def prepare_scene(args):
    blend_path = Path(args.blend_out).resolve()
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    if args.frame_end < 48:
        raise ValueError("--frame-end must be at least 48 frames")

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = args.frame_end
    scene.render.fps = 24
    scene.render.fps_base = 1.0
    scene.gravity = (0.0, 0.0, -9.81)

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    collection = bpy.data.collections.new("PHYSICS_PROBE_BODIES")
    scene.collection.children.link(collection)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.5))
    floor = bpy.context.object
    floor.name = "probe_floor"
    move_to_collection(floor, collection)
    add_rigid_body(floor, "PASSIVE")
    floor.rigid_body.collision_shape = "BOX"
    floor.rigid_body.friction = 0.85
    floor.rigid_body.restitution = 0.0

    bpy.ops.mesh.primitive_cube_add(size=0.5, location=(0.0, 0.0, 4.0))
    cube = bpy.context.object
    cube.name = "probe_drop_cube"
    move_to_collection(cube, collection)
    add_rigid_body(cube, "ACTIVE")
    cube.rigid_body.collision_shape = "BOX"
    cube.rigid_body.mass = 1.0
    cube.rigid_body.friction = 0.65
    cube.rigid_body.restitution = 0.0
    cube.rigid_body.linear_damping = 0.18
    cube.rigid_body.angular_damping = 0.25

    world = scene.rigidbody_world
    if world is None:
        bpy.ops.rigidbody.world_add()
        world = scene.rigidbody_world
    world.enabled = True
    world.collection = collection
    world.substeps_per_frame = 16
    world.solver_iterations = 30
    world.time_scale = 1.0

    bpy.ops.object.select_all(action="DESELECT")
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("PHYSICS PREPARED " + json.dumps({
        "blend": str(blend_path),
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "motion_bake": "sequential_evaluated_transform_keyframing",
    }, sort_keys=True), flush=True)


def bake_saved_scene(args):
    scene, world, floor, cube = scene_objects()
    start, end = scene.frame_start, scene.frame_end

    # Evaluate the physical system sequentially and capture the evaluated
    # world-space matrices (the rigid-body solver does not write these back to
    # the original object's editable transform channels).
    simulated = {}
    solver_matrices = {}
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated_cube = cube.evaluated_get(depsgraph)
        matrix = evaluated_cube.matrix_world.copy()
        solver_matrices[frame] = matrix
        simulated[frame] = tuple(float(v) for v in matrix.translation)

    final_z = simulated[end][2]
    settled = 0.20 <= final_z <= 0.32
    if not settled:
        raise RuntimeError(
            f"rigid-body probe did not settle on the floor: center z={final_z:.6f} m"
        )

    # Remove solver membership only after capturing the evaluated trajectory.
    # Write transforms directly through the data API; the built-in UI operator
    # requires an animation-editor context unavailable to headless CI workers.
    remove_rigid_body(cube)
    remove_rigid_body(floor)
    cube.rotation_mode = "QUATERNION"
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        matrix = solver_matrices[frame]
        cube.location = matrix.to_translation()
        cube.rotation_quaternion = matrix.to_quaternion()
        cube.scale = matrix.to_scale()
        cube.keyframe_insert(data_path="location", frame=frame, group="Rigid Body Bake")
        cube.keyframe_insert(data_path="rotation_quaternion", frame=frame, group="Rigid Body Bake")
        cube.keyframe_insert(data_path="scale", frame=frame, group="Rigid Body Bake")

    action = cube.animation_data.action if cube.animation_data else None
    if action is None:
        raise RuntimeError("sequential transform sampling did not create an animation action")
    z_curve = next(
        (fc for fc in action.fcurves if fc.data_path == "location" and fc.array_index == 2),
        None,
    )
    if z_curve is None or len(z_curve.keyframe_points) < (end - start + 1):
        raise RuntimeError("rigid-body transform bake did not produce a full-frame Z curve")

    for curve in action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"

    baked = {}
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        baked[frame] = tuple(float(v) for v in cube.matrix_world.translation)

    max_bake_error = max(
        math.dist(simulated[frame], baked[frame]) for frame in range(start, end + 1)
    )
    if max_bake_error > 1e-4:
        raise RuntimeError(
            f"baked keyframes diverge from the rigid-body solver by {max_bake_error:.8f} m"
        )

    scene.frame_set(start)
    bpy.context.view_layer.update()
    blend_path = Path(bpy.data.filepath).resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    report = {
        "status": "rigid_body_bake_to_keyframes_pass",
        "scope": "isolated rigid-body contact simulation baked to transform keys for deterministic render chunks",
        "blender_version": bpy.app.version_string,
        "frame_rate": scene.render.fps,
        "fps_base": scene.render.fps_base,
        "gravity_m_s2": list(scene.gravity),
        "solver": {
            "substeps_per_frame": world.substeps_per_frame,
            "solver_iterations": world.solver_iterations,
            "time_scale": world.time_scale,
            "dynamic_mass_kg": 1.0,
            "collision_shape": "BOX",
        },
        "bake": {
            "method": "sequential_evaluated_transform_keyframing",
            "frame_start": start,
            "frame_end": end,
            "keyframes_per_location_axis": len(z_curve.keyframe_points),
            "rigid_body_components_removed_after_bake": True,
            "max_solver_to_keyframe_error_m": max_bake_error,
        },
        "sampled_positions_m": {str(k): list(v) for k, v in baked.items()
                                 if k in {1, 8, 16, 24, 32, 48, 72, end}},
        "frame_positions_m": {str(k): list(v) for k, v in baked.items()},
        "final_center_z_m": baked[end][2],
        "settled_on_floor": settled,
        "fresh_process_replay_required": True,
    }
    report_path = Path(args.report).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PHYSICS BAKE REPORT " + json.dumps({
        "status": report["status"],
        "max_solver_to_keyframe_error_m": max_bake_error,
        "final_center_z_m": baked[end][2],
        "keyframes_per_location_axis": len(z_curve.keyframe_points),
    }, sort_keys=True), flush=True)


def replay_saved_bake(args):
    scene = bpy.context.scene
    cube = bpy.data.objects.get("probe_drop_cube")
    floor = bpy.data.objects.get("probe_floor")
    if cube is None or floor is None:
        raise RuntimeError("saved bake file is missing probe objects")
    if cube.rigid_body is not None or floor.rigid_body is not None:
        raise RuntimeError("saved bake still contains live rigid-body components")
    action = cube.animation_data.action if cube.animation_data else None
    if action is None:
        raise RuntimeError("fresh Blender process did not find the baked transform action")

    expected = json.loads(Path(args.expected_report).read_text(encoding="utf-8"))
    expected_positions = expected.get("frame_positions_m", {})
    if not expected_positions:
        raise RuntimeError("first-pass report contains no per-frame reference positions")
    frames = sorted(int(frame) for frame in expected_positions)
    if frames != list(range(scene.frame_start, scene.frame_end + 1)):
        raise RuntimeError("saved bake report does not cover every timeline frame")

    z_curve = next(
        (fc for fc in action.fcurves if fc.data_path == "location" and fc.array_index == 2),
        None,
    )
    if z_curve is None or len(z_curve.keyframe_points) < len(frames):
        raise RuntimeError("fresh process did not load the full-frame transform animation")

    count = len(frames)
    replay_order = sorted(frames, key=lambda frame: ((frame * 37) % count, -frame))
    max_error = 0.0
    sample_positions = {}
    for frame in replay_order:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        actual = tuple(float(v) for v in cube.matrix_world.translation)
        reference = tuple(float(v) for v in expected_positions[str(frame)])
        error = math.dist(actual, reference)
        max_error = max(max_error, error)
        if frame in {scene.frame_start, scene.frame_end, scene.frame_end // 2}:
            sample_positions[str(frame)] = list(actual)

    deterministic = max_error <= 1e-5
    report = {
        "status": "fresh_process_keyframe_replay_pass" if deterministic else "fresh_process_keyframe_replay_failed",
        "scope": "reopened .blend with rigid-body transforms baked to frame-addressable keyframes",
        "blender_version": bpy.app.version_string,
        "live_rigid_body_components_after_reopen": False,
        "action_name": action.name,
        "frames_checked_out_of_order": len(frames),
        "replay_max_error_m": max_error,
        "sample_positions_m": sample_positions,
    }
    output = Path(args.report).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PHYSICS FRESH-PROCESS KEYFRAME REPLAY " + json.dumps(report, sort_keys=True), flush=True)
    if not deterministic:
        raise SystemExit(2)


def main():
    args = parse_args()
    if args.prepare_only:
        prepare_scene(args)
    elif args.bake_only:
        bake_saved_scene(args)
    elif args.replay_only:
        replay_saved_bake(args)
    else:
        raise SystemExit("Select --prepare-only, --bake-only or --replay-only")


if __name__ == "__main__":
    main()
