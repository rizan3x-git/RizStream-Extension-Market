# RizStream app integration

Catalog endpoint: `https://rizan3x-git.github.io/RizStream-Extension-Market/catalog.json`

Fetch and cache `plugins[]`. Each entry includes `id`, `name`, `version`, `apiVersion`, `status`, `authors`, `description`, `language`, `tvTypes`, `iconUrl`, `repository`, `repositoryUrl`, `url`, `fileHash`, `fileSize`, `sourceTrust`, and `packageVerification`.

Client requirements:
1. Bounded HTTP response size and timeouts; cache last successful catalog.
2. Search/filter locally; show stale-cache status when offline.
3. Install only after explicit user action.
4. Verify SHA-256 at download time when `fileHash` exists.
5. Validate `.cs3` archive structure (`manifest.json`, `classes.dex`), size limits and API compatibility.
6. Never extract untrusted paths; never silently auto-update or execute extensions.
7. `sourceTrust` is provenance metadata, not a security verdict.

Catalog discovery does not guarantee that an extension is compatible with RizStream or that its provider can play streams.
