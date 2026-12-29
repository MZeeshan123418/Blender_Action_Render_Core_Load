#!/usr/bin/env python3
"""Run a small baked rigid-body drop test inside Blender 4.5.

This validates Blender's solver, collection wiring, cache bake and deterministic
replay in isolation. It does not certify any narrative shot's physics.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend-out", default="build/physics-probe.blend")
    parser.add_argument("--report", default="build/physics-probe.json")
    parser.add_argument("--frame-end", type=int, default=96)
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


def main():
    args = parse_args()
    blend_path = Path(args.blend_out).resolve()
    report_path = Path(args.report).resolve()
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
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
    cache.use_disk_cache = False

    # Save before baking so Blender has a stable project location for cache state.
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    result = bpy.ops.ptcache.bake_all(bake=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"rigid-body cache bake failed: {result}")
    if not cache.is_baked:
        raise RuntimeError("rigid-body point cache did not report is_baked=True")

    sequential = {}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        sequential[frame] = tuple(float(v) for v in cube.matrix_world.translation)

    # Re-evaluate frames in a deliberately non-sequential order.
    replay_order = [scene.frame_end, scene.frame_start, scene.frame_end // 2,
                    scene.frame_start + 7, scene.frame_end - 3]
    replay = {}
    max_error = 0.0
    for frame in replay_order:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        point = tuple(float(v) for v in cube.matrix_world.translation)
        replay[frame] = point
        error = math.sqrt(sum((point[i] - sequential[frame][i]) ** 2 for i in range(3)))
        max_error = max(max_error, error)

    final_z = sequential[scene.frame_end][2]
    settled = 0.40 <= final_z <= 0.62
    deterministic = max_error <= 1e-5
    report = {
        "status": "solver_probe_pass" if settled and deterministic else "solver_probe_failed",
        "scope": "isolated rigid-body smoke test; not a narrative shot or visual quality approval",
        "blender_version": bpy.app.version_string,
        "frame_rate": scene.render.fps,
        "fps_base": scene.render.fps_base,
        "gravity_m_s2": list(scene.gravity),
        "rigid_body_world": {
            "enabled": world.enabled,
            "collection": world.collection.name if world.collection else None,
            "substeps_per_frame": world.substeps_per_frame,
            "solver_iterations": world.solver_iterations,
            "cache_baked": cache.is_baked,
            "cache_frame_start": cache.frame_start,
            "cache_frame_end": cache.frame_end,
            "frame_skip": cache.is_frame_skip,
        },
        "objects": [
            {"name": floor.name, "type": floor.rigid_body.type, "shape": floor.rigid_body.collision_shape},
            {"name": cube.name, "type": cube.rigid_body.type, "shape": cube.rigid_body.collision_shape,
             "mass_kg": cube.rigid_body.mass},
        ],
        "sampled_positions_m": {str(k): list(v) for k, v in sequential.items()
                                 if k in {1, 8, 16, 24, 32, 48, 72, scene.frame_end}},
        "replay_order": replay_order,
        "replay_max_error_m": max_error,
        "final_center_z_m": final_z,
        "settled_on_floor": settled,
        "deterministic_replay": deterministic,
    }
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PHYSICS PROBE " + json.dumps(report, sort_keys=True), flush=True)
    if not settled or not deterministic:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
