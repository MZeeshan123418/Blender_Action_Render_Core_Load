# Render Delivery, Color and Finishing Contract

**Current implementation status: editorial/review delivery, not archival master finishing.**

## Current implemented path

The current farm renders Blender frame sequences as PNG, encodes per-unit H.264 chunk videos, verifies chunk frame ranges and reassembles/re-encodes an H.264 MP4. The master assembler defaults to neutral resize/pad and only applies global contrast/saturation/brightness/grain when the project explicitly declares `master.grading`. An optional `mix.wav` can be included; without a supplied mix, the output is picture-only.

This path is useful for rapid review, client approvals and ordinary web delivery. It is not a high-bit-depth, lossless or archival finishing master. Intermediate 8-bit raster frames and H.264 chunk encodes limit highlight, gradient and compositing headroom; a second encode also means the MP4 should not be treated as a pristine picture source.

## Required master profile before picture lock

A production project that needs color-critical finishing must declare and implement a separate profile with:

1. **High-bit-depth intermediate:** OpenEXR half/float or a documented 16-bit image format from Blender; preserve alpha when required. Do not silently downgrade an HDR/linear render into 8-bit PNG.
2. **Color-management contract:** OCIO config/version and hash, scene working space, view transform/look, display, output transform, intended display color space, transfer function, primaries, matrix and range. Keep the view transform identical across chunks and render workers.
3. **Lossless/mezzanine chunk path:** retain image sequences or use a documented mezzanine codec with adequate bit depth/chroma. Avoid H.264 as an intermediate for color-critical masters.
4. **Explicit final delivery profile:** codec/container, profile/level, pixel format, bit depth, chroma subsampling, frame rate, dimensions, color metadata, bitrate/quality target, audio format and subtitle policy.
5. **Color and audio QC:** verify tags and bit depth with ffprobe; inspect gradients/highlights; measure integrated loudness and true peak; check sample rate/channel layout; review dialogue/music/foley and subtitle timing.
6. **Exact-master evidence:** checksum, encoder/version, source commit, render settings, OCIO hash, frame count, duration, audio report, subtitle file and signed visual review record.

The current H.264 path must remain available as a fast review profile. Do not silently change it for all projects; choose delivery based on the actual commission.

## Project-type safeguards

- Scientific/data visualization must preserve numeric mapping, labels, units and uncertainty. Never apply unrequested contrast/grain/vignette that alters perception.
- Educational work must maintain text legibility, safe areas, captions and accessible contrast.
- Narrative film may specify an intentional grade, grain or creative finishing pass, but the look belongs to the project brief and should be reviewed on calibrated displays.
- Product/architecture work must preserve material, reflection and highlight detail; avoid a universal look preset.
- Real-time/game outputs need their target engine's capture/encoding and frame-pacing validation, not only this offline MP4 assembler.

## Release gate

Do not label the current MP4 as a final archival master. It may be approved as a review or distribution deliverable only when its project-specific requirements are met. A new high-bit-depth profile requires its own tests, sample renders, chunk-boundary checks and visual approval before it is enabled in a project.
