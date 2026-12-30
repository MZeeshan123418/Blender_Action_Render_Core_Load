#!/usr/bin/env python3
"""Sample evaluated Blender scene bounds and kinematic motion for a built shot.

This is a measurement aid. It does not infer semantic collision pairs, prove contact,
or validate fluid/rigid-body realism. It reports observed object AABBs and transform
speed/acceleration so reviewers can define/check motion domains with actual scene data.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="build/qa/scene-motion.json")
    parser.add_argument("--frame-step", type=int, default=1)
    return parser.parse_args(argv)


def animated_in_chain(obj):
    current = obj
    visited = set()
    while current is not None and current.name not in visited:
        visited.add(current.name)
        data = current.animation_data
        if data and (data.action is not None or len(data.drivers) > 0):
            return True
        shape_keys = getattr(getattr(current, "data", None), "shape_keys", None)
        shape_anim = getattr(shape_keys, "animation_data", None)
        if shape_anim and (shape_anim.action is not None or len(shape_anim.drivers) > 0):
            return True
        particle_systems = getattr(current, "particle_systems", None)
        if particle_systems and len(particle_systems) > 0:
            return True
        current = current.parent
    return False


def is_simulated(obj):
    if obj.rigid_body is not None:
        return True
    particle_systems = getattr(obj, "particle_systems", None)
    if particle_systems and len(particle_systems) > 0:
        return True
    return any(mod.type in {"CLOTH", "FLUID", "SOFT_BODY"} for mod in obj.modifiers)


def world_points(obj_eval, matrix):
    corners = []
    try:
        local = list(obj_eval.bound_box)
    except (AttributeError, TypeError):
        local = []
    if local and all(math.isfinite(float(c)) for p in local for c in p):
        corners = [matrix @ Vector(p) for p in local]
    else:
        corners = [matrix.translation.copy()]
    if not corners:
        corners = [matrix.translation.copy()]
    return corners


def merge_bounds(bounds, points):
    for point in points:
        xyz = tuple(float(point[i]) for i in range(3))
        if not all(math.isfinite(v) for v in xyz):
            raise ValueError("non-finite world-space transform/bound detected")
        for i in range(3):
            bounds["min"][i] = min(bounds["min"][i], xyz[i])
            bounds["max"][i] = max(bounds["max"][i], xyz[i])


def empty_bounds():
    inf = float("inf")
    return {"min": [inf, inf, inf], "max": [-inf, -inf, -inf]}


def public_bounds(bounds):
    if bounds["min"][0] == float("inf"):
        return None
    return {"min": bounds["min"], "max": bounds["max"]}


def main():
    args = parse_args()
    if args.frame_step < 1:
        raise ValueError("--frame-step must be positive")
    scene = bpy.context.scene
    fps = float(scene.render.fps) / float(scene.render.fps_base)
    if fps <= 0 or not math.isfinite(fps):
        raise ValueError("scene effective FPS must be finite and positive")

    candidates = [
        obj for obj in scene.objects
        if animated_in_chain(obj) or is_simulated(obj)
    ]
    candidates.sort(key=lambda obj: obj.name)
    frames = list(range(scene.frame_start, scene.frame_end + 1, args.frame_step))
    if frames[-1] != scene.frame_end:
        frames.append(scene.frame_end)
    sample_frames = sorted(set((frames[0], frames[len(frames)//2], frames[-1])))

    all_scene_bounds = empty_bounds()
    animated_bounds = {obj.name: empty_bounds() for obj in candidates}
    states = {
        obj.name: {
            "previous_center": None, "previous_velocity": None,
            "max_speed_m_s": 0.0, "max_acceleration_m_s2": 0.0,
            "samples": []
        } for obj in candidates
    }

    # Include static scene geometry once, then expand the scene bounds with every
    # sampled animated/simulated object position and evaluated bounding box.
    scene.frame_set(scene.frame_start)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        evaluated = obj.evaluated_get(depsgraph)
        merge_bounds(all_scene_bounds, world_points(evaluated, evaluated.matrix_world))

    for frame in frames:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        seconds = (frame - scene.frame_start) / fps
        for obj in candidates:
            evaluated = obj.evaluated_get(depsgraph)
            matrix = evaluated.matrix_world.copy()
            points = world_points(evaluated, matrix)
            merge_bounds(animated_bounds[obj.name], points)
            merge_bounds(all_scene_bounds, points)
            center = matrix.translation.copy()
            state = states[obj.name]
            if state["previous_center"] is not None:
                dt = seconds - state["previous_time"]
                if dt > 0:
                    velocity = (center - state["previous_center"]) / dt
                    speed = velocity.length
                    state["max_speed_m_s"] = max(state["max_speed_m_s"], speed)
                    if state["previous_velocity"] is not None:
                        acceleration = (velocity - state["previous_velocity"]).length / dt
                        state["max_acceleration_m_s2"] = max(
                            state["max_acceleration_m_s2"], acceleration
                        )
                    state["previous_velocity"] = velocity.copy()
            state["previous_center"] = center
            state["previous_time"] = seconds
            if frame in sample_frames:
                state["samples"].append({
                    "frame": frame, "time_seconds": seconds,
                    "center_m": [float(v) for v in center]
                })

    rigid_objects = [obj for obj in scene.objects if obj.rigid_body is not None]
    cloth_fluid_objects = [
        obj for obj in scene.objects
        if any(mod.type in {"CLOTH", "FLUID", "SOFT_BODY"} for mod in obj.modifiers)
    ]
    world = scene.rigidbody_world
    report = {
        "status": "scene_motion_sampled_not_collision_validated",
        "scope": "evaluated object bounds and transform kinematics; no semantic contact or visual approval",
        "blender_version": bpy.app.version_string,
        "project_id": scene.get("project_id", "unknown"),
        "scene_name": scene.name,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "frame_step": args.frame_step,
        "effective_fps": fps,
        "coordinate_assumption": "1 Blender unit = 1 metre; confirm any scaled proxies separately",
        "scene_object_count": len(scene.objects),
        "animated_or_simulated_object_count": len(candidates),
        "scene_observed_bounds_m": public_bounds(all_scene_bounds),
        "animated_observed_bounds_m": {
            name: public_bounds(value) for name, value in animated_bounds.items()
        },
        "object_motion": {
            name: {
                "max_speed_m_s": state["max_speed_m_s"],
                "max_acceleration_m_s2": state["max_acceleration_m_s2"],
                "samples": state["samples"],
            } for name, state in states.items()
        },
        "rigid_body_world": None if world is None else {
            "enabled": world.enabled,
            "collection": world.collection.name if world.collection else None,
            "substeps_per_frame": world.substeps_per_frame,
            "solver_iterations": world.solver_iterations,
            "cache_baked": world.point_cache.is_baked,
            "cache_frame_start": world.point_cache.frame_start,
            "cache_frame_end": world.point_cache.frame_end,
        },
        "rigid_body_object_count": len(rigid_objects),
        "cloth_fluid_softbody_object_count": len(cloth_fluid_objects),
        "required_follow_up": [
            "compare these observed bounds with the authored domain specification",
            "inspect hand/foot/prop and obstacle contacts frame-by-frame",
            "verify solver cache and non-sequential replay for each simulated shot",
            "watch full-speed and slow-motion playback; this report cannot detect artistic defects"
        ],
    }
    output = Path(args.report)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("SCENE MOTION PROBE " + json.dumps({
        "status": report["status"], "frames": len(frames),
        "animated_or_simulated_objects": len(candidates),
        "rigid_body_objects": len(rigid_objects),
        "cloth_fluid_objects": len(cloth_fluid_objects),
        "scene_bounds_m": report["scene_observed_bounds_m"],
    }, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
