# Seeds of Ash — Creative Reset and Review Baseline

**Current status: development prototype.** This document records problems in the historical test render. These branch changes are corrective work, not proof that a new film render is approved.

## Historical review sample
The prior render sample was from run `52430897227`, source commit `bc9087ea8e23caff5eb992b4f20a8ac55b20a581`. Sampled clips included S01, S03, S12, S15 and S17. These observations apply to those historical frames, not a new render.

## Defects observed
- **S01:** repeated lit-window grids dominate the aerial; quantity substitutes for distinctive architecture, a focal subject and readable city geography.
- **S03:** rooftop set scale overwhelms the small character group; Mira, Nana and Pico’s relationship is not the first read.
- **S12:** the planting action reads as a sparse set with a simplified mannequin character and little visible hand/soil progression in sampled frames.
- **S15:** bright façades and environmental detail compete with Mira and Yuna; the human market story is visually secondary.
- **S17:** the finale begins as a distant, largely static tableau instead of earning its city-scale rise through an intimate relationship beat.

## Structural defects identified
- Screenplay runtime and act windows did not match the timeline-derived duration.
- The seven-year narration cue was assigned to the siege-engine shot rather than shelter time passage.
- S04 and S04b repeated planting rather than separating the tin handoff from the seed insert.
- S12 repeated a one-time planting gesture through modulo-driven motion.
- Yuna’s paper pot was disabled/missing in S15 despite being specified in the screenplay.
- S06 overwrote the hand pose intended to keep the tin at Mira’s chest.
- Time-based motion contained hard-coded 24-fps conversions outside the project FPS contract.
- No structured per-unit shot plan or continuity ledger enforced purpose, camera, action, prop ownership, narration or visible change.

## Corrective work on this branch
- Align runtime, act boundaries, screenplay narration and timeline cues.
- Move the seven-year line to S09a and show age/state progression in the shelter sequence.
- Make S04 the tin handoff and S04b the planting macro insert.
- Replace S12 modulo planting with one staged reach/press/recovery action.
- Build and attach a paper pot to Yuna in S15.
- Preserve one authoritative chest-level hand pose and attach the tin in S06.
- Use the declared project FPS for time conversions.
- Require one shot card per render unit, explicit continuity and narration agreement, and structural CI validation.

## What still requires human review
No new Blender visual render has yet been verified. Python and CI cannot confirm anatomy, silhouette, performance, material quality, hierarchy, edit rhythm, emotional impact, sound sync or originality. Keep status at `development_prototype` until new previews are rendered, watched and scored; full-speed cut and exact-master review are separate gates.
