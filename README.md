# SEEDS OF ASH

*A short animated film — written, built, animated and rendered from code, on a foundation of CC0 natural assets.*

In a vertical neon megacity where soil is corporate property, a girl keeps a forbidden rooftop garden and a
tin of heirloom seeds. When a silent war levels the city, the seeds outlive everything — and years later they
turn the ruins into the first garden city the world has seen in a century.

- **Runtime** ≈ 5 min · 2.39:1 · 24 fps · English narration
- **Pipeline**: Blender 4.5 (headless, EEVEE on Mesa software GL) driven by a pure-Python procedural toolkit (`cityfilm/`).
- **Natural assets**: environment lighting, ground and material surfaces, and natural models come from the CC0
  Designer Kit (Poly Haven HDRIs/PBR/scans — `kit/`), adapted per-project through `cityfilm/assets.py`
  (HDRI worlds, metre-UV PBR materials, decimated instanced trees/rocks) with graceful procedural fallbacks.
  CI re-fetches the kit from upstream at render time; no asset files live in this repo.
- **Render farm**: GitHub Actions renders the film shot by shot in chunks — see `.github/workflows/render.yml`.

## Layout

| Path | What |
|---|---|
| `film/screenplay.md` | the screenplay |
| `film/narration_lines.py`, `film/narration.json` | narration text and measured durations |
| `film/timeline.py` | shot list, durations, narration placement (single source of truth) |
| `cityfilm/` | procedural toolkit: rigs (`rig`, `human`, `quad`), sets, look, fx, vehicles, camera, shots, asset adaptation (`assets.py`) |
| `kit/` | Designer Kit manifest + fetch/optimizer (CC0, Poly Haven) |
| `scripts/build_shot.py`, `build_all.sh` | build a shot's scene to `build/shots/<ID>.blend` (+ QA stills) |
| `scripts/render_chunk.py` | resumable PNG frame renderer for one shot |
| `scripts/audio/` | narration (TTS) and the procedural score & sound design |
| `scripts/post/assemble.py` | chunks → intertitles → graded 1080p master with sound |
| `assets/fonts/` | fonts for the neon signage (OFL) |

## Reproduce

```bash
python3 kit/fetch_kit.py --out assets            # fetch the CC0 kit (md5-verified)
blender -b -P kit/optimize.py -- --assets assets  # decimate scans to film scale
scripts/build_all.sh                             # build every shot + QA stills
python3 scripts/audio/make_narration.py          # narration (needs the z-ai CLI)
python3 scripts/audio/make_audio.py               # score, sound design, mix
# render: GitHub Actions → "render" workflow (or locally with xvfb-run)
python3 scripts/post/assemble.py --chunks build/chunks
```
