# Physics and Motion Validation

## Static contract
- [ ] Every render unit has one motion/physics contract.
- [ ] Units and effective FPS are declared.
- [ ] Every moving entity has a mode and domain.
- [ ] Every domain has entry, exit and boundary behavior.
- [ ] Every causal event records source → motion → contact → consequence.
- [ ] Hero props are unique with explicit ownership transfers.
- [ ] No unexplained path clamp or visible wrap.
- [ ] Solver objects belong to the assigned collection.

## Blender solver and bake strategy
- [ ] Rigid Body World contains intended objects and constraints.
- [ ] Collision shapes, mass, friction, restitution and damping are recorded.
- [ ] Gravity, substeps, iterations and time scale are recorded.
- [ ] For distributed rigid-body shots, run the solver sequentially, sample evaluated world transforms and write explicit per-frame location/rotation/scale keys at step 1; save the resulting transform animation and remove live solver membership only after validating the baked curves.
- [ ] Reopen the baked rigid-body scene in a fresh Blender process and sample frames out of order; every sample must match the sequential solver reference within a declared tolerance.
- [ ] Cloth, soft-body and fluid caches use their own solver-specific persistent cache path; verify saved cache existence, frame coverage, freshness and fresh-process replay separately.
- [ ] Cloth anchors/colliders/self-collision policy/cache range are explicit.
- [ ] Fluid bounds/resolution/border behavior/cache range/volume shader are explicit.
- [ ] Stateful simulation is built sequentially for the full affected range and its baked representation is saved immutably.
- [ ] Fresh Blender process reopens the saved bake and evaluates non-sequential frames.
- [ ] Adjacent render-chunk boundary frames agree.

## Per-frame numerical checks
- [ ] Positions remain inside domains or use declared exits.
- [ ] Contact-pair clearance is sampled for hero interactions.
- [ ] Feet/paws/wheels are planted during support/rolling.
- [ ] Hands/props remain connected through transfers.
- [ ] No velocity/acceleration discontinuity at path joins.
- [ ] No tunnelling/jitter/penetration at maximum relative speed.
- [ ] Particles fade before recycle.
- [ ] Each active body settles, exits or enters a named state.

## Visual review
Review first, middle, contact, final and adjacent-shot frames at normal speed and slow motion. Reject penetration, hovering, sliding, abrupt stops, teleport, unexplained recoil, duplicated props, VFX through forbidden boundaries, visible particle wraps, effect without a source, cache flicker and chunk discontinuity.

A human signs the review record. Solver completion is not a realism verdict.

### Pinned Blender 4.5.18 rigid-body note
The current headless toolchain crashes when Python assigns `Scene.rigidbody_world.point_cache.use_disk_cache`. Do not use that property as the rigid-body farm strategy on the pinned 4.5.18 build. The automated smoke test samples evaluated solver matrices and writes exact-frame transform curves through Blender's data API, then verifies the ordinary transform curves from a fresh process. The built-in operator is not used because its internal keyframe insertion requires an animation-editor context absent in headless CI. Revisit the disk-cache route only after a different pinned Blender build passes the same regression test. This limitation is specific to the pinned runtime and must not be generalized to cloth/fluid modifier caches.
