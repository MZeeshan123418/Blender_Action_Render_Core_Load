# Phenomena and VFX Standard

An effect is a process with a source, evolution, interactions and termination—not a decorative overlay.

## VFX brief
Effect ID/shot; source event; size/mass/density proxy; initial position/velocity; gravity/buoyancy/wind/drag; domain bounds; collision pairs; lifetime/exit; material/light response; sound cue; solver/procedural method; Blender version; cache range/path; deterministic seed; acceptance evidence.

## Phenomena models
- Rain: gravity and wind; exposed-surface splash, wetness/runoff and roof occlusion.
- Steam: hot source, upward buoyancy, wind, expansion and opacity loss.
- Smoke: source impulse, buoyancy, advection, turbulence, expansion and dissipation.
- Ash: weak fall, eddy drift, thermal uplift near source and size-dependent settling.
- Embers: ballistic rise, cooling/fade and landing/extinction.
- Dust: impact-origin wavefront; speed decreases with radius; larger grains settle.
- Explosion: source/energy envelope, directional impulse, fragments, contacts, smoke and thermal light.
- Cloth: named anchors, gravity, wind, body collision, damping and baked state.
- Lantern: visible launch, buoyant rise, coherent wind, finite lifetime/ceiling and fade.
- Growth: attachment to substrate, connected roots/nodes, seasonal states, no scale-through geometry.

Stylization may exaggerate scale or timing but must preserve causal relations. A hologram can pass through solids only when its nonphysical nature is established and the visual rule remains consistent.

Reject visible fmod wraps, mid-frame particle births, smoke without source, sparks without contact, rain through roofs, wind-blind smoke, infinite lantern rise, floating debris, detached cloth and camera shake without impulse.
