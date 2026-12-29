# Production Standards

## Story and learning design
Every production has a clear audience outcome. Narrative projects define premise, theme, character intent, conflict, emotional progression and an earned ending. Educational projects define learning objectives, prerequisites, explanatory sequence, misconception checks, factual sources, units and validated demonstrations. Game cinematics must respect game-world canon, character identity and interactive context.

## Visual development
Create a visual thesis, annotated reference board, shape/proportion grammar, palette and color script, world/environment logic, character language, material grammar, camera rules, lighting direction, motion language, typography and sound palette. References are studied for technique—not copied.

## Modeling and surfaces
Hero models need purposeful silhouettes, anatomy/proportion, suitable topology, clean deformation, UVs and material response. Distinguish hero assets from background LODs. Preserve source assets and keep modifications traceable. Check normals, color space, texture scale, roughness, displacement and contact shadows in the final lighting.

## Rigging and animation
Build controls for the required performance. Test extreme poses and contacts. Animate with intent: staging, anticipation, clear action, weight, arcs, spacing, overlap, follow-through, gaze and holds. Use physics simulation where appropriate, not as an unreviewed substitute for art direction.

## Cinematography and lighting
Each camera move must have a motivation, path, speed and settle. Compose for a clear focus hierarchy and continuity. Light from believable sources; preserve form, atmosphere and readability. Avoid arbitrary lens/camera movement and effects that compete with the subject.

## FX, sound and finishing
Effects support action and scale. Cache simulations reproducibly. Mix dialogue, ambience, foley and music for clarity and emotional rhythm. Declare color management. Review typography safe areas, subtitle timing, audio peaks/loudness, export codec and platform requirements.

## Scientific accuracy
Record authoritative source(s), equations, units, input parameters, boundary conditions and validation data. Make assumptions and visual simplifications visible. Ensure animations communicate the physical concept without implying unsupported causal relationships.


## Creative acceptance is separate from technical completion
A valid scene file, a rendered image, or a successful CI job does not make a production ready. Every project defines its thesis, audience outcome, story/learning spine, visual grammar, anti-patterns, sequence transitions, shot-level purposes, continuity and review authority. For the Seeds of Ash example, the canonical authored records are `production/creative_contract.json`, `production/shot_cards.json` and `production/continuity.json`.

Every render unit has one card. Cards define the first/second/third visual read, screen-space staging, lens and camera motivation, action beats, light/sound intention, props, continuity in/out and observable acceptance checks. Cards must be reviewed against the actual edit; they are not permission to generate generic imagery.

Art direction is judged at thumbnail, intended playback size and final pixels. Review subject hierarchy, silhouette, values, pose, contact, material scale, procedural repetition and editorial usefulness. The hero layer is authored; supporting and atmospheric detail is restrained by screen-space relevance. Remove any detail that competes with the story.

## Performance and continuity requirements
For story actions, block anticipation → intent/action → contact/event → consequence → recovery/hold. One-time events are state transitions, not endless loops. Define entry/exit state for every shot. Hero props have unique IDs, visible transfers and explicit owners. Character age/costume, location geometry, environmental change, time passage and motif development are tracked.

## Visual approval evidence
Review a vertical slice before scale-out. Review contact sheets, full-resolution stills, full-speed motion and adjacent-shot playback. Record defect severity, timecode, root cause, correction, owner and retest. A preview-review scorecard is authored by a human. Scientific and factual claims also require source and subject-matter review. Only the named approver can authorize picture/sound/final-master status.
