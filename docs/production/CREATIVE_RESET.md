# Seeds of Ash — Creative Reset and Review Baseline

**Current status: development prototype.** This records the historical test-render critique. The new branch changes are corrective work, not proof of approval.

## Historical render review
Reviewed the prior test render from run `52430897227`, source commit `bc9087ea8e23caff5eb992b4f20a8ac55b20a581`, sampling S01, S03, S12, S15 and S17. Findings apply to those historical clips only:
- **S01:** repeated lit-window grids dominate; architecture lacks designed hierarchy and a distinctive focal event.
- **S03:** rooftop set scale overwhelms the character group; Mira, Nana and Pico’s relationship is not the first read.
- **S12:** sparse, toy-like set and simplified mannequin character; little visible hand/soil progression in the sample.
- **S15:** facades and bright environmental details compete with Mira and Yuna.
- **S17:** finale begins as a distant static tableau instead of earning the aerial rise through an intimate beat.

## Source-level defects
- Screenplay runtime and act windows disagreed with timeline-derived runtime.
- The seven-year narration cue was assigned to the siege-engine shot rather than shelter time passage.
- S04/S04b duplicated planting instead of separating the tin handoff and seed insert.
- S12 repeated a one-time planting action through modulo motion.
- Yuna’s paper pot was disabled/missing in S15.
- S06 overwrote Mira’s left-hand pose intended to hold the tin.
- Time-based movement contained hidden 24-fps conversions.
- No shot-card/continuity contracts enforced purpose, action, camera, prop ownership, narration or visible change.

## Corrective work on this branch
The branch adds a creative contract, 30 shot cards, continuity records, shot-card schema, structural validator and CI tests; fixes S06/S12/S15 action and prop defects; adds age progression in S09a; aligns narration and runtime; and removes hard-coded FPS conversions from the audited shot modules.

## Still requires visual proof
No new Blender image sequence has been verified. CI cannot approve anatomy, acting, staging, material quality, hierarchy, edit rhythm, emotion, sound synchronization or originality. Keep status at `development_prototype` until preview frames are inspected and full-speed sequences reviewed. Final master requires separate human approval.
