# Generic project starter

Copy the files in this directory into a new project's production folder. Set `creative_validation_profile` to `generic_v1` in `production/project.json` and point `production_documents` to these files.

1. Choose a supported project format; do not inherit Seeds of Ash characters, story, palette or pacing.
2. Complete the brief with primary references, access dates, design thesis, constraints and anti-patterns.
3. Create one render-unit card for every renderable row in the project's timeline.layout(), in the same order.
4. Declare only motion modes that the project uses; create a domain and boundary record for each render unit.
5. Record system/entity state only where continuity matters. Empty `entities` is valid for work with no persistent entities.
6. Run validate_project.py, validate_creative.py, validate_motion.py, unit tests and a representative Blender preview.

The generic validator intentionally does not demand acts, dialogue, characters, hero props or narration. The motion validator allows any positive number of units and keeps the legacy `shots` property only for the existing film. This starter is not a substitute for project-specific domain, solver, scientific, educational, rights or visual-review evidence.
