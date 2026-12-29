# Asset Boundaries — Public and Private

## Public profile

The public renderer may consume only assets with independently verified public redistribution rights. The existing `kit/` catalog is the public-safe Poly Haven/CC0 profile. Verify the exact source and license for each asset; do not assume a pack-wide license without evidence.

## Private profile

The canonical private library lives in `MZeeshan123418/Blender-Store`. It is checked out only by a reusable workflow called from the private repository. Private workflow artifacts/caches stay within the private caller's run context. A public manual dispatch must never set the private profile.

## Transfer rules

- Treat project source as executable code. In a private render, the selected project ref runs on a runner that can read the private asset vault; only use trusted branches, tags or commit SHAs. Never render untrusted pull-request code or a third-party project ref with private assets.
- A private render caller supplies its own `github.token` to the reusable workflow; it is scoped to that caller and granted `contents: read`.
- Do not add the private store's credential to public repository secrets.
- Keep private checkout at a separate workspace path and set `CITYFILM_ASSETS` to its `assets/` subdirectory.
- Do not copy private asset contents into project source, renderer source, build artifacts, logs, contact sheets or caches visible to public runs.
- In public mode, use only the public project kit or a verified public cache.
- Treat a derived/rendered image or video as potentially confidential. Output publication requires an explicit content/right clearance.

## Reusable workflow contract

The renderer's `render-reusable.yml` is callable by the private repo. Its run and artifacts belong to the caller. The private checkout token is not persisted in Git config (`persist-credentials: false`) and receives no write permission. If project source lives in another private repo, use a separate narrowly scoped, read-only project token.

Before first private production use, test the run ownership, checkout permissions, artifact visibility and logs in GitHub's UI using a small non-sensitive sample.
