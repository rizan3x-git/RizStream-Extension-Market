# RizStream Extension Market

Public CloudStream-compatible catalog maintained by **rizan3x-git**. This repository indexes upstream metadata and links; it does not re-host third-party `.cs3` binaries.

## Endpoints after first successful workflow
- RizStream catalog: `https://rizan3x-git.github.io/RizStream-Extension-Market/catalog.json`
- CloudStream manifest: `https://rizan3x-git.github.io/RizStream-Extension-Market/repo.json`
- CloudStream plugin list: `https://rizan3x-git.github.io/RizStream-Extension-Market/plugins.json`

## Setup
1. Create a **public** GitHub repository named `RizStream-Extension-Market` under `rizan3x-git`, default branch `main`.
2. Upload the contents of this ZIP to the repository root and commit.
3. Open Settings → Pages; set Source to **GitHub Actions**.
4. Open Actions → Build Extension Catalog → Run workflow.
5. When successful, open the Pages URL above.

No personal access token is needed. The workflow uses its scoped `GITHUB_TOKEN` for Pages deployment.

## Discovery
The builder reads `recloudstream/cs-repos` community database plus the explicitly configured official CloudStream repository. It fetches repository manifests, then their `plugins.json` lists, validates structure/URLs/metadata, deduplicates by `internalName`, and emits a RizStream `catalog.json` and CloudStream-compatible `repo.json`/`plugins.json`.

Community sources are candidates, not endorsements. A valid manifest or SHA-256 does not prove executable extension code is safe. Review provenance and licenses. The app must verify hashes and validate `.cs3` archives before loading, with explicit user confirmation.

Edit `config/sources.json` to add curated sources or block sources. Only HTTPS URLs on configured hosts are accepted. Failed aggregation refuses to publish an empty catalog.

Scheduled workflow: every third day, plus manual and config/script pushes. GitHub may delay scheduled runs during peak load.
