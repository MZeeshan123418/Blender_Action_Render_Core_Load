"""Render-engine sample controls shared by the Blender chunk renderer."""
from __future__ import annotations


def configure_samples(scene, samples: int | None) -> tuple[str, int | None]:
    """Apply a requested sample count using the active Blender render engine.

    Workbench does not expose an Eevee/Cycles-style sample count, so its own
    settings remain authoritative. Unknown engines fail explicitly rather than
    silently applying an Eevee-only property.
    """
    if samples is None:
        return "engine_default", None
    if isinstance(samples, bool) or not isinstance(samples, int) or not 1 <= samples <= 128:
        raise ValueError("samples must be an integer from 1 to 128")

    engine = str(scene.render.engine)
    if engine in {"BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"}:
        settings = getattr(scene, "eevee", None)
        if settings is None or not hasattr(settings, "taa_render_samples"):
            raise RuntimeError(f"{engine} scene has no taa_render_samples setting")
        settings.taa_render_samples = samples
        return "eevee_taa_render_samples", samples

    if engine == "CYCLES":
        settings = getattr(scene, "cycles", None)
        if settings is None or not hasattr(settings, "samples"):
            raise RuntimeError("Cycles scene has no samples setting")
        settings.samples = samples
        return "cycles_samples", samples

    if engine == "BLENDER_WORKBENCH":
        return "workbench_engine_default", None

    raise ValueError(
        f"sample override is not implemented for render engine {engine!r}; "
        "add a tested engine adapter instead of applying Eevee settings"
    )
