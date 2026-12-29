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

## Blender solver and cache
- [ ] Rigid Body World contains intended objects and constraints.
- [ ] Collision shapes, mass, friction, restitution and damping are recorded.
- [ ] Gravity, substeps, iterations and time scale are recorded.
- [ ] Cloth anchors/colliders/self-collision policy/cache range are explicit.
- [ ] Fluid bounds/resolution/border behavior/cache range/volume shader are explicit.
- [ ] Cache is built sequentially for the full range and saved immutably.
- [ ] Fresh Blender process reopens scene/cache and evaluates non-sequential frames.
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
