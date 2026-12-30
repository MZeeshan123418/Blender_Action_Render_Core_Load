#!/usr/bin/env python3
"""Create, bake and fresh-process replay an isolated Blender rigid-body cache.

The three modes deliberately run in separate Blender processes:
  --prepare-only creates and saves the scene,
  --bake-only opens that saved scene and writes a persistent point cache,
  --replay-only reopens and verifies deterministic out-of-order playback.
This validates the solver/cache toolchain only; it does not approve any project shot.
"""
from __future__ import annotations

import argparse
import faulthandler
import json
import math
from pathlib import Path

import bpy

faulthandler.enable()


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
    floor.display_type = "WIRE"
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

    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    world = scene.rigidbody_world
    world.enabled = True
    world.collection = collection
    world.substeps_per_frame = 16
    world.solver_iterations = 30
    world.time_scale = 1.0

    cache = world.point_cache
    cache.frame_start = scene.frame_start
    cache.frame_end = scene.frame_end
    cache.frame_step = 1

    bpy.ops.object.select_all(action="DESELECT")
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("PHYSICS PREPARED " + json.dumps({
        "blend": str(blend_path),
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "cache_uses_disk_cache_before_bake": bool(cache.use_disk_cache),
    }, sort_keys=True), flush=True)


def bake_saved_scene(args):
    scene, world, floor, cube = scene_objects()
    cache = world.point_cache
    if scene.frame_end < scene.frame_start + 47:
        raise RuntimeError("saved probe frame range is shorter than 48 frames")
    if cache.frame_start != scene.frame_start or cache.frame_end != scene.frame_end:
        raise RuntimeError("saved point-cache range does not match the scene timeline")

    # This is a separate Blender process opening a saved .blend. PointCache's
    # disk-cache option explicitly requires the blend file to exist first.
    print("PHYSICS BAKE PROCESS: enabling disk cache on reopened .blend", flush=True)
    print("PHYSICS CACHE PROPERTY: before use_disk_cache assignment", flush=True)
    cache.use_disk_cache = True
    print("PHYSICS CACHE PROPERTY: after use_disk_cache assignment", flush=True)
    cache = bpy.context.scene.rigidbody_world.point_cache
    if not cache.use_disk_cache:
        raise RuntimeError("Blender did not enable disk cache on the reopened project")

    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    print("PHYSICS BAKE PROCESS: starting bake_all", flush=True)
    result = bpy.ops.ptcache.bake_all(bake=True)
    print("PHYSICS BAKE PROCESS: bake_all returned " + str(result), flush=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"rigid-body cache bake failed: {result}")

    scene, world, floor, cube = scene_objects()
    cache = world.point_cache
    if not cache.is_baked:
        raise RuntimeError("rigid-body point cache did not report is_baked=True")
    if cache.is_outdated:
        raise RuntimeError("rigid-body point cache became outdated immediately after baking")
    if cache.is_frame_skip:
        raise RuntimeError("rigid-body cache reports skipped frames")

    sequential = {}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        sequential[frame] = tuple(float(v) for v in cube.matrix_world.translation)

    final_z = sequential[scene.frame_end][2]
    settled = 0.20 <= final_z <= 0.32
    blend_path = Path(bpy.data.filepath).resolve()
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    report = {
        "status": "solver_bake_pass_pending_fresh_process_replay" if settled else "solver_probe_failed",
        "scope": "isolated rigid-body smoke test; fresh-process replay is a separate mandatory step",
        "blender_version": bpy.app.version_string,
        "frame_rate": scene.render.fps,
        "fps_base": scene.render.fps_base,
        "gravity_m_s2": list(scene.gravity),
        "rigid_body_world": {
            "enabled": world.enabled,
            "collection": world.collection.name if world.collection else None,
            "substeps_per_frame": world.substeps_per_frame,
            "solver_iterations": world.solver_iterations,
            "cache_baked": bool(cache.is_baked),
            "cache_uses_disk_cache": bool(cache.use_disk_cache),
            "cache_outdated": bool(cache.is_outdated),
            "cache_frame_start": cache.frame_start,
            "cache_frame_end": cache.frame_end,
            "cache_frame_skip": bool(cache.is_frame_skip),
            "cache_info": cache.info,
            "cache_filepath": cache.filepath,
        },
        "objects": [
            {"name": floor.name, "type": floor.rigid_body.type, "shape": floor.rigid_body.collision_shape},
            {"name": cube.name, "type": cube.rigid_body.type, "shape": cube.rigid_body.collision_shape,
             "mass_kg": cube.rigid_body.mass},
        ],
        "sampled_positions_m": {str(k): list(v) for k, v in sequential.items()
                                 if k in {1, 8, 16, 24, 32, 48, 72, scene.frame_end}},
        "frame_positions_m": {str(k): list(v) for k, v in sequential.items()},
        "final_center_z_m": final_z,
        "settled_on_floor": settled,
        "fresh_process_replay_required": True,
    }
    report_path = Path(args.report).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PHYSICS BAKE REPORT " + json.dumps({
        "status": report["status"],
        "cache_baked": cache.is_baked,
        "cache_outdated": cache.is_outdated,
        "cache_uses_disk_cache": cache.use_disk_cache,
        "cache_info": cache.info,
        "final_center_z_m": final_z,
        "frame_count": len(sequential),
    }, sort_keys=True), flush=True)
    if not settled:
        raise SystemExit(2)


def replay_saved_cache(args):
    scene, world, floor, cube = scene_objects()
    cache = world.point_cache
    cache_folder = Path(bpy.path.abspath("//")) / ("blendcache_" + Path(bpy.data.filepath).stem)
    diagnostics = {
        "cache_is_baked": bool(cache.is_baked),
        "cache_is_outdated": bool(cache.is_outdated),
        "cache_is_frame_skip": bool(cache.is_frame_skip),
        "cache_info": str(cache.info),
        "cache_filepath": str(cache.filepath),
        "cache_use_disk_cache": bool(cache.use_disk_cache),
        "cache_frame_start": int(cache.frame_start),
        "cache_frame_end": int(cache.frame_end),
        "blend_filepath": bpy.data.filepath,
        "cache_folder": str(cache_folder),
        "cache_folder_exists": cache_folder.is_dir(),
        "cache_folder_files": (
            sorted(path.name for path in cache_folder.iterdir() if path.is_file())[:20]
            if cache_folder.is_dir() else []
        ),
    }
    print("PHYSICS CACHE REOPEN DIAGNOSTICS " + json.dumps(diagnostics, sort_keys=True), flush=True)
    if not cache.is_baked:
        raise RuntimeError("fresh Blender process did not find a baked rigid-body cache")
    if cache.is_outdated:
        raise RuntimeError("saved rigid-body cache is marked outdated: " + json.dumps(diagnostics, sort_keys=True))
    if cache.is_frame_skip:
        raise RuntimeError("saved rigid-body cache reports skipped frames")
    if not cache.use_disk_cache:
        raise RuntimeError("saved rigid-body cache is not configured for disk storage")
    if not diagnostics["cache_folder_exists"] or not diagnostics["cache_folder_files"]:
        raise RuntimeError("baked cache directory is missing or empty")

    expected = json.loads(Path(args.expected_report).read_text(encoding="utf-8"))
    expected_positions = expected.get("frame_positions_m", {})
    if not expected_positions:
        raise RuntimeError("first-pass report contains no per-frame reference positions")
    frames = sorted(int(frame) for frame in expected_positions)
    if cache.frame_start != scene.frame_start or cache.frame_end != scene.frame_end:
        raise RuntimeError("saved cache range does not match the reopened scene range")

    count = len(frames)
    replay_order = sorted(frames, key=lambda frame: ((frame * 37) % count, -frame))
    max_error = 0.0
    sample_positions = {}
    for frame in replay_order:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        actual = tuple(float(v) for v in cube.matrix_world.translation)
        reference = tuple(float(v) for v in expected_positions[str(frame)])
        error = math.sqrt(sum((actual[i] - reference[i]) ** 2 for i in range(3)))
        max_error = max(max_error, error)
        if frame in {scene.frame_start, scene.frame_end, scene.frame_end // 2}:
            sample_positions[str(frame)] = list(actual)

    deterministic = max_error <= 1e-5
    report = {
        "status": "fresh_process_replay_pass" if deterministic else "fresh_process_replay_failed",
        "scope": "reopened .blend and baked rigid-body cache; isolated solver test, not film-shot approval",
        "blender_version": bpy.app.version_string,
        "cache_baked_after_reopen": bool(cache.is_baked),
        "cache_outdated_after_reopen": bool(cache.is_outdated),
        "cache_uses_disk_cache_after_reopen": bool(cache.use_disk_cache),
        "cache_frame_skip": bool(cache.is_frame_skip),
        "cache_frame_start": cache.frame_start,
        "cache_frame_end": cache.frame_end,
        "frames_checked_out_of_order": len(frames),
        "replay_max_error_m": max_error,
        "sample_positions_m": sample_positions,
    }
    output = Path(args.report).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PHYSICS FRESH-PROCESS REPLAY " + json.dumps(report, sort_keys=True), flush=True)
    if not deterministic:
        raise SystemExit(2)


def main():
    args = parse_args()
    if args.prepare_only:
        prepare_scene(args)
    elif args.bake_only:
        bake_saved_scene(args)
    elif args.replay_only:
        replay_saved_cache(args)
    else:
        raise SystemExit("Select --prepare-only, --bake-only or --replay-only")


if __name__ == "__main__":
    main()
