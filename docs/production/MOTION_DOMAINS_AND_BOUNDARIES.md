# Motion Domains and Boundaries

A path is not a domain. The domain defines where an entity may exist and what happens at its edges.

## Domain definition
- Domain ID, owner and affected shots:
- World-space bounds in metres:
- Active time/frame interval:
- Origin, up/forward axes:
- Gravity and wind:
- Spawn/entry region:
- Permitted entities and collision proxy collection:
- Exclusions/forbidden geometry:
- Exit/death/settle region:
- Boundary response:
- Cache, seed and source revision:

## Interaction matrix
| Entity A | Entity B | Interaction | Response | Forbidden behavior | Evidence |
|---|---|---|---|---|---|
| Foot | Ground | Support | Planted stance / swing | Penetration or sliding | World-space foot samples |
| Hand | Hero prop | Grip | One continuous transform | Pop or duplicate | Transform continuity |
| Vehicle | Track | Guidance/contact | Tangent and support | Hover/derail | Route clearance |
| Rain | Roof | Impact/occlusion | Splash/runoff | Rain through roof | Frame samples |
| Debris | Building/ground | Collision | Bounce/slide/settle | Pass-through/tunnelling | Baked review |
| Smoke | Atmosphere domain | Advection | Expand/fade at boundary | Hard pop | Volume bounds |

## Boundary response vocabulary
Choose one: collide, slide, bounce, stick, settle, fade_out, kill_at_exit, continue_tangent, hold_at_mark, loop_outside_camera_only, transfer_to_named_owner.

A visible path clamp is unacceptable unless the character deliberately reaches a mark. A wrap is acceptable only outside the visible region and while the particle is hidden.
