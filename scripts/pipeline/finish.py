"""Project-configured FFmpeg finishing filters.

The default path is neutral: resizing and padding only. A project may explicitly
request modest global finishing values in production/project.json -> master.grading.
Shot-level color work should remain in the Blender look/compositing stage.
"""
from __future__ import annotations
import math

DEFAULTS = {"contrast": 1.0, "saturation": 1.0, "brightness": 0.0, "grain": 0.0}


def validate_grading(grading: dict | None) -> dict[str, float]:
    if grading is None:
        grading = {}
    if not isinstance(grading, dict):
        raise ValueError("master.grading must be an object")
    unknown = set(grading) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unsupported master.grading keys: {sorted(unknown)}")
    values = dict(DEFAULTS)
    for key, value in grading.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"master.grading.{key} must be a finite number")
        values[key] = float(value)
    bounds = {"contrast": (0.0, 2.0), "saturation": (0.0, 2.0),
              "brightness": (-1.0, 1.0), "grain": (0.0, 100.0)}
    for key, value in values.items():
        low, high = bounds[key]
        if not low <= value <= high:
            raise ValueError(f"master.grading.{key} must be in {low}..{high}")
    return values


def build_filter_chain(scale_filter: str, pad_filter: str,
                       grading: dict | None = None, preview: bool = False) -> str:
    if not scale_filter or not pad_filter:
        raise ValueError("scale and pad filters are required")
    values = validate_grading(grading)
    filters = [scale_filter]
    if not preview:
        if (values["contrast"], values["saturation"], values["brightness"]) != (1.0, 1.0, 0.0):
            filters.append("eq=" + f"contrast={values['contrast']:.6f}:"
                           + f"saturation={values['saturation']:.6f}:"
                           + f"brightness={values['brightness']:.6f}")
        if values["grain"] > 0:
            filters.append(f"noise=alls={values['grain']:.3f}:allf=t+u")
    filters.append(pad_filter)
    return ",".join(filters)
