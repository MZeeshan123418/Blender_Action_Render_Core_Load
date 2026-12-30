# Motion, Physics and World-Interaction System

**Mandatory for new work and major revisions.** The film remains a development prototype; this framework is not proof of visually verified physics.

## Motion model selection
Every moving entity declares one mode:
- Authored/kinematic: explicit transforms for acting, camera, choreography and stylized timing.
- Path-kinematic: follows a spline/track/lane; controlled motion, not physics simulation; requires speed, tangent, endpoints and clearance.
- Rigid-body: solids respond to gravity, mass, forces, impulses and collisions for debris or consequential loose objects.
- Cloth/soft-body: deformation responds to gravity, wind, stiffness, damping and collisions.
- Fluid/gas: bounded solver domain for smoke, water, splashes or fire where coherent volume evolution matters.
- Bounded particle field: rain, ash, dust, sparks and fireflies with spawn, velocity, lifetime, fade and exit.
- Hybrid: authored event timing plus baked solver response.

Do not enable rigid bodies for everything. Hero-character acting and camera paths usually remain kinematic. Use physics where force/contact response is visually consequential. A keyframed object that passes through a collider is not physically simulated.

## Units and time
Use 1 Blender unit = 1 metre unless a scaled proxy is declared. Record import conversion. Use kg, m/s, m/s², seconds and radians. Effective frame rate = scene.render.fps / scene.render.fps_base. Frame time = (frame - frame_start) / effective_fps. Never hard-code 24 FPS. Particle lifetimes, light pulses and camera-noise periods are seconds.

Gravity baseline is 9.81 m/s² downward unless the story declares otherwise. Wind, drag, buoyancy, friction, restitution, damping, mass, density and temperature need units and plausible ranges. Stylization can alter parameters but not silently break cause and effect.

## Entity motion sheet
For every actor, prop, vehicle, effect, camera and phenomenon record: stable ID/owner; mode; dimensions and pivot; mass/density proxy; start position/velocity; acceleration/force; contact pairs; allowed movement volume; trigger/end condition; speed profile; boundary response; deterministic seed; solver/cache version; screen-space importance.

## Domains and collision pairs
A domain defines where and when an entity may exist. Examples: rooftop walkable surface, street plane, stairwell, rail envelope, drone corridor, smoke volume, rain volume, impact region, fluid domain and camera/title-safe volume.

Every domain declares world bounds, owner, active interval, permitted entities, spawn/entry, exit/death, boundary response and collision pairs. List important interactions: foot-ground, hand-prop, character-wall, vehicle-track, cloth-anchor/body, debris-ground/building, rain-roof, smoke-source/wind/domain. Do not pass through solids because a pair was omitted. Use simplified collision proxies and exclusions for stability.

Blender 4.5 Fluid domains have explicit border behavior; the domain must fit the phenomenon. See the official [domain settings](https://docs.blender.org/manual/en/4.5/physics/fluid/type/domain/settings.html).

## Cause → motion → contact → consequence
Every event records trigger; motion response; contact location/time/surface; consequence (displacement, rebound, deformation, splash, dust, damage or sound); end state (settle, hold, dissipate or exit). A loud impact without visible contact is not an impact. Camera shake without an impulse is decoration. A hero prop transfer without one continuous object is a continuity defect.

## Characters and creatures
Keep hero acting kinematic but world-space feet marks must remain stable during stance; swing feet clear the ground; support polygon and centre-of-mass shift agree with torso lean. Stops require weight settling, not accidental path clamping. Receiver touches the prop before giver releases; one prop follows one continuous transform. Animals need bounded territory, attention targets, response delays and believable foot contacts. Crowds need lanes and destinations, not synchronized colliding loops.

## Rigid bodies, cloth and fluids
Blender 4.5 Rigid Body World has assigned object/constraint collections, substeps per frame, solver iterations and time scale. Set collision shapes, mass, friction, restitution and damping. Use passive colliders for floors/walls and active bodies for debris. See [Rigid Body World API](https://docs.blender.org/api/4.5/bpy.types.RigidBodyWorld.html) and [world manual](https://docs.blender.org/manual/nb/4.5/physics/rigid_body/world.html).

Cloth needs participating collision objects in the same evaluation context, named anchors, collision quality/distance and a baked range. Self-collision is expensive. See [cloth collision requirements](https://docs.blender.org/manual/id/4.5/physics/cloth/settings/collisions.html).

Fluid/gas requires a source, tight domain, resolution, boundary behavior, wind/buoyancy, cache range and volume material. Rigid bodies do not create smoke or deform a building automatically.

Bake solver results before final rendering. Blender recommends baking to preserve results and avoid recalculation inconsistencies. See [physics baking](https://docs.blender.org/manual/en/4.5/physics/baking.html). For distributed rigid-body shots, evaluate the full simulation sequentially, then sample each evaluated solver transform sequentially and write ordinary location, quaternion rotation and scale keyframes for every frame using Blender's data API. This is the headless-safe equivalent of Bake to Keyframes. Save that animation in the scene, verify the sampled solver-to-keyframe error, and reopen it in a fresh process to test out-of-order frame evaluation before dispatch. Blender documents that rigid-body motion can be baked to normal keyframes for stable playback ([Rigid Body tips](https://docs.blender.org/manual/en/4.5/physics/rigid_body/tips.html); [operator API](https://docs.blender.org/api/5.2/bpy.ops.rigidbody.html)). For cloth, soft-body and fluid simulations, use the appropriate persistent solver caches and run their own fresh-process cache tests. Do not expect a chunk beginning at frame 500 to reconstruct an unbaked state by jumping straight to frame 500.

**Pinned Blender 4.5.18 limitation:** setting `Scene.rigidbody_world.point_cache.use_disk_cache` from the headless Python API crashes the current pinned runtime. The pipeline therefore uses bake-to-keyframes for rigid-body render-farm delivery instead of attempting to persist the scene-owned rigid-body point cache through that property. This is an explicit compatibility decision, not a silent cache bypass.

## Phenomena and VFX
- Rain: gravity + wind; roof occlusion; splash, wetness and runoff.
- Steam: hot source; buoyancy; wind; expansion and opacity loss.
- Smoke: source impulse; buoyancy/advection; turbulence; expansion and dissipation.
- Ash/embers: size-dependent gravity/buoyancy, wind, finite lifetime, settling/fade.
- Dust: impact-origin wavefront; outward velocity decays; grains settle.
- Explosion: source/energy envelope, directional impulse, fragments, collision, smoke and thermal light.
- Cloth/tarp: named anchors, wind, gravity, body collision and bake.
- Lantern: visible release, finite buoyant rise, coherent wind, ceiling and fade.

Every particle has emitter domain, initial state, velocity, acceleration, interaction list, lifetime and boundary policy. A modulo wrap is allowed only outside camera view with the particle hidden during reset.

## Camera
Camera motion is authored separately. Any impact response is a bounded, decaying offset from a stable base path. Never accumulate random offsets onto an already perturbed transform. Maintain clearance, focus and lens continuity.

## Determinism and validation
Record Blender version/engine, FPS/fps_base, gravity, solver settings, domain bounds, cache range/path, collision collections, seeds and source hashes. Bake sequentially before chunk rendering. Kinematic motion must be a pure function of absolute scene time or deterministic keyframes.

Required checks: unit math, FPS, domain bounds, contact clearance, foot/hand/prop continuity, velocity jumps, solver/cache state, frame probes at contacts/chunk boundaries, full-speed and slow-motion playback. A green CI badge is not realism approval.
