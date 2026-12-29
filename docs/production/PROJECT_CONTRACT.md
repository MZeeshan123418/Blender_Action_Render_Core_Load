# Project Contract

The renderer should be reusable across narrative animation, cartoons, game cinematics, explainers, documentaries and scientific visualizations. A project declares its own format and production needs; the engine does not assume every project is a feature film.

## Project root

```
production/project.json        machine-readable project metadata
film/                          timeline, screenplay, narration (narrative film example)
cityfilm/                      existing Seeds of Ash procedural scene builder
scripts/                       project-specific commands, where required
assets/                         public-safe assets only; normally generated/cached
build/                          ignored working outputs
```

The current reusable renderer expects a timeline module at `film/timeline.py` exposing `FPS`, `SHOTS`, and `dur(shot_id)`. The existing project builder is `scripts/build_shot.py` and is specific to `cityfilm`. Future project formats should declare a build entry point and implement the same CLI/result contract rather than forcing a non-film task into this film timeline.

## Project manifest

`production/project.json` carries stable ID, title, format, description, frame rate, resolution, aspect ratio, render engine, timeline module, shot builder and deliverables. The accompanying JSON Schema validates structural fields. A project should also keep a project brief, visual bible, reference/source register, shot cards and quality-gate evidence.

## Extension path

A generic future contract should expose:
- project validation and dependency discovery;
- deterministic scene build for a named unit (shot/lesson/simulation segment);
- frame range render;
- project-level chunk verification;
- final assembly and media-QA hooks.

Do not claim a generic plugin system until it exists and has tests. For now, preserve the known `cityfilm` contract and implement new formats through explicit tested entry points.
