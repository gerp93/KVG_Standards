# Repo scope

A reference matrix of which KVG_Standards standards apply to each active
app repo. Cells reflect **scope** (does this standard apply to this repo,
based on its category — see the `app-standards` skill's "Release / CI
pipeline" table) not verified current compliance — this pass didn't
re-check every repo's actual state. Treat this as the map of what *should*
be true; a future session should periodically re-audit each repo against
it, note actual compliance/drift here (or back in a per-standard section
below), and keep it current as repos are added, retired, or reclassified.

Scope: the 20 active app repos (KVGrainy, KVGroove, gameshell-deploy,
Sweeper, KVG_Converter, KVGenius, KVGauge, gameshell-framework, card-judge,
timeline-trivia, TrackDraft, airport, KVG_RGB, radbot, RolePlaymate,
FileShuttle, Bracketeer, hArdpoInt, KVGuzzler, Playtime-ROI). VisualAssault is the theme producer,
not a consumer. kvgrep and Valutique are excluded (no code yet).

**Claude Code plugins** are a separate category with their own standard, [`claude-plugins.md`](claude-plugins.md), and aren't part of the 19-app matrix below. Tracked here: [Shipwatch](https://github.com/kvgenius/Shipwatch) (mod; build/PR dashboard; wired 2026-10-05 — see its section at the end).

**Debian-package tools** (headless scripts + systemd timers, shipped as a `.deb`, no GUI) are another separate category, covered by [`deb-packaging.md`](deb-packaging.md) (theming, logo, update-check, installer, menu and DB location are N/A). Tracked here: [Netwatch](https://github.com/kvgenius/Netwatch) (home-network monitor for the house server; added 2026-11-18, see its section at the end).

**Server infrastructure / config repos** (rebuild kits for a machine: bootstrap scripts, systemd units, Docker Compose, runbooks; no app, nothing versioned or released) have **no KVG_Standards category yet**; they are audited against the all-repo rules only (licensing, secrets, `TODO.md`, docs linking back). Tracked here: [Holocron](https://github.com/kvgenius/Holocron) (house-server rebuild kit; added 2026-11-23, see its section at the end).

**Node services shipped as a `.deb`** (a headless server as one self-contained program with its own Node runtime, `amd64` package with systemd units, optional Windows `.exe`) are covered by [`node-service-deb.md`](node-service-deb.md) and `release-node-deb.yml` (approved 2026-11-27). FileShuttle's hub/worker server will be the first consumer; not yet wired.

**Go services shipped as a `.deb`** (one static binary, `amd64` package with a systemd unit) are covered by [`go-service-deb.md`](go-service-deb.md) and `release-go-deb.yml` (approved 2026-11-28), which also sets the rules for a box's one internet-facing service, its remote MCP gateway. Tracked here: [kvg-mcp-gateway](https://github.com/kvgenius/kvg-mcp-gateway) (the house server's MCP gateway; added 2026-11-28, see its section at the end).

**Cloudflare Workers** (MCP connectors and the like) are another separate category, [`cloudflare-workers.md`](cloudflare-workers.md). Tracked here: RecipeConnector (see its section at the end).

**Holocron deploy** (apps deploy onto the house server from GitHub Actions through one self-hosted org-level runner; `deploy-holocron.yml`, [`holocron-deploy.md`](holocron-deploy.md); added 2026-12-02) **replaces** the 15-minute updater below. The org runner is registered (runner group `holocron`); the workflow was hardened 2026-12-02 (push to the default branch only, environment `holocron`, docker through a root helper) and no repo has migrated yet, so there are no per-repo rows.

**Holocron auto-install (superseded)** (an opted-in server `.deb` release installs itself on the house server, with a health check and rollback) is an opt-in standard, [`holocron-auto-install.md`](holocron-auto-install.md), with `release-holocron-manifest.yml` and `packages/holocron/holocron-updater` (drafted 2026-12-01, awaiting the owner's approval). No repo has opted in yet, so there are no per-repo rows.

**Static sites** (the `directory-engine` generator and the niche repos built with it) are another separate category with their own standard, [`static-sites.md`](static-sites.md). Tracked here: [directory-engine](https://github.com/kvgenius/directory-engine) (engine; see its section at the end).

**Python MCP servers / headless uv packages** are another separate category with their own standard, [`python-mcp-servers.md`](python-mcp-servers.md) (no GUI, so theming, logo, update-check and installer are N/A). Tracked here: [ColorBookForge](https://github.com/kvgenius/ColorBookForge) (MCP server for KDP coloring-book interiors; added 2026-11-18, first consumer of `release-python-mcp.yml` and `ci-python.yml`).

**Tooling note (2026-08-17):** the scheduled audit that maintains this file
checks each repo's "Automatically delete head branches" setting as part of
its sweep, but has no GitHub tool available to it that reads or writes
repository settings (only file/PR/commit operations) — only `gh api`/
`gh repo edit` can do that, and this session doesn't have `gh` CLI access.
That check has been skipped every run since; a human (or a session with
`gh` access) needs to verify it directly until a suitable tool is added.

## Scope matrix

| Repo | Category | Theming | Licensing | Update-check | Application menu | Logo & branding | Release notes | VERSION_BUMP.md | DB location | TODO.md |
|---|---|---|---|---|---|---|---|---|---|---|
| KVGrainy | Python/PyInstaller GUI | Yes | Yes | Yes | N/A — not Electron | Yes | Yes | Yes | N/A | Yes |
| KVGroove | Python/PyInstaller GUI | Yes | Yes | Yes | N/A — not Electron | Yes | Yes | Yes | N/A | Yes |
| gameshell-deploy (`gui/`) | Go/Wails GUI | Yes | Yes | Yes | N/A — not Electron | Yes | Yes | Yes | N/A | Yes |
| Sweeper | Electron GUI | Yes | Yes | Yes | Fixed 2026-10-05 — [PR #58](https://github.com/kvgenius/Sweeper/pull/58) merged ([PR #30](https://github.com/kvgenius/Sweeper/pull/30), the earlier attempt, was closed unmerged), ports RolePlaymate/Bracketeer's `setupApplicationMenu`/`attachContextMenu` pattern into new `src/main/menu.ts` | Yes | Yes | Yes | Yes — now includes the file-size display next to the path | Yes |
| KVG_Converter | Python/PyInstaller GUI | Yes | Yes | Yes | N/A — not Electron | Yes | Yes | Yes | N/A | Yes |
| KVGenius | Electron GUI — **reclassified 2026-09-28**, see below | Yes | Yes | Yes | Yes — `src/main/menu.ts` matches the standard exactly (View+Help only, context-menu fallback) | TBD — still no `assets/logo.png`/`build/icon.png`; `main.ts`/`package.json` reference a `build/icon.png` that doesn't exist yet; TODO.md itself documents this and says not to fabricate artwork | Yes (inherits `release-electron.yml`'s patch job) | Yes | Yes — `src/main/dbLocation.ts`, now with file-size display ([PR #45](https://github.com/kvgenius/KVGenius/pull/45)) | Yes |
| KVGauge | Stream Deck plugin | TBD — needs a decision, see below | Yes | N/A by design | N/A — not Electron | N/A-shaped — plugin uses its own `manifest.json` icon conventions, not the generic checklist; already populated | Yes | Yes | N/A | Yes |
| gameshell-framework | Go library | Yes (vendored CSS, covers card-judge + timeline-trivia) | Yes | N/A | N/A — not Electron | N/A — library, no shipped app surface | N/A — tag-only release, no build | N/A | N/A | Yes |
| card-judge | Go web app | Yes (inherits from gameshell-framework) | Yes | N/A — deployed via DO push, no client binary | N/A — not Electron | TBD — only a favicon, no `assets/logo.png`; low priority per web-app category | N/A — CI gate only, no release pipeline | N/A | N/A — uses MariaDB (server-side), not SQLite | Yes |
| timeline-trivia | Go web app | Yes (inherits from gameshell-framework) | Yes | N/A | N/A — not Electron | TBD — no `assets/logo.png`/README hero image, only a `favicon.png`; low priority per web-app category | N/A | N/A | N/A — uses MariaDB (server-side, `go-sql-driver/mysql`), not SQLite | Yes |
| TrackDraft | Electron GUI | Yes | Yes | Yes | Fix opened 2026-09-14 — [PR #9](https://github.com/kvgenius/TrackDraft/pull/9) (draft), ports RolePlaymate/Bracketeer/Sweeper's `setupApplicationMenu`/`attachContextMenu` pattern into new `src/main/menu.ts` | Yes — resolved 2026-08-15, see below | Yes | Yes | Yes | Yes |
| RolePlaymate | Electron GUI | Yes | Yes | Yes | Yes — origin of the standard (`setupApplicationMenu`/`attachContextMenu` in `src/main/main.ts`); see `electron-menu.md`. Re-verified 2026-09-28 intact after the group-chat DB migration. | TBD — no `assets/logo.png` at all; the in-app logo `<img>` tags degrade gracefully (hidden on load failure) rather than showing a broken image or a fabricated placeholder | Yes | Yes | Yes — now includes the file-size display next to the path ([PR #26](https://github.com/kvgenius/RolePlaymate/pull/26)) | Yes |
| airport | Godot game | Not yet covered (see `game-repos.md`) | Yes | Yes (`packages/godot/kvg_update`, vendored, notify-only) | N/A — not Electron | Not yet covered (see `game-repos.md`) | Yes | Yes | N/A | Yes |
| KVG_RGB | Python CLI + pywebview desktop GUI (Flask embedded as local content layer) — now effectively Python/PyInstaller GUI-shaped, see below | Yes — VisualAssault vendored 2026-08-15 | Yes — LICENSE (AGPL-3.0) added 2026-08-15 | Yes — `kvg_updater` wrapper added 2026-08-15 | N/A — not Electron | TBD — still no logo/icon assets anywhere | Yes — `release-python-gui.yml` wired 2026-08-15 | Yes — added 2026-08-15 | Yes — `kvg_dblocation` wired 2026-08-15 | Yes (predates template, but present) |
| radbot | Python hardware/robotics control stack (Pi + simulator) — no existing category match, see below | TBD | TBD | TBD | N/A — not Electron | TBD | TBD | TBD | N/A | No |
| FileShuttle | Electron GUI | Yes (`themes.css` vendored @ `v0.2.0`) | Yes (AGPL-3.0) | Yes (`electron-updater`) | Fixed 2026-09-19 — [PR #19](https://github.com/kvgenius/FileShuttle/pull/19) merged ports RolePlaymate/Bracketeer's `setupApplicationMenu`/`attachContextMenu` pattern; previously no `Menu.setApplicationMenu` call at all (only a `Tray` context menu) | Yes (2026-09-14 check) — `assets/logo.png` in README, `assets/icon.png` set as `BrowserWindow`/`Tray` icon, `src/renderer/components/Layout.tsx` uses the generated logo in the nav rail, `build/icon.png` generated by `scripts/generate-icons.js` for electron-builder's packaged-binary icon | Yes (2026-09-14 check) — inherited automatically via `release-electron.yml@main`'s `release-notes` patch job, nothing repo-local to wire | Yes | Yes — see fix below | Yes |
| Bracketeer | Electron GUI | Yes (`themes.css` vendored @ `v0.2.0`, same pattern as FileShuttle) | Yes (AGPL-3.0) | Yes — `electron-updater` wired in `src/main/main.ts` (`setupAutoUpdater`/`checkForUpdatesNow`), and (2026-09-13) actually surfaced in the Settings UI with a "Check for Updates" button, version display, and status messages — was previously wired but not exposed | Yes — added 2026-09-13, adopting the pattern from RolePlaymate (`src/main/menu.ts`); second adopter after RolePlaymate itself | TBD — no `assets/logo.png` at all; `scripts/generate-icons.js` exists and matches the standard Node/sharp script but has nothing to run against yet (its own header comment says so); gap is tracked in Bracketeer's own `TODO.md` | Yes — `auto-release.yml`/`cut-release.yml` both call `release-electron.yml@main`, which patches release notes automatically | Yes | Yes — `src/main/dbLocation.ts` follows Sweeper's reference pattern, Settings UI exposes current path/choose existing/choose new/reset | Yes |
| hArdpoInt | Electron GUI — **new repo, added to scope 2026-09-28** | Yes — vendored via `scripts/update-visual-assault-css.sh`, pinned `v0.2.0` | Yes (AGPL-3.0, all deps checked clean) | Yes (`electron-updater`, silent check + Help-menu item) | Fix opened, not yet merged — [PR #1](https://github.com/kvgenius/hArdpoInt/pull/1) (draft) adds the missing context-menu fallback for cut/copy/paste/select-all and gates dev-tools menu items behind `!app.isPackaged`; the View+Help template itself was already correct | Yes — full placement checklist verified (source mark, `scripts/generate-icons.js`, README image, in-app window icon, in-app UI usage, packaged-binary icon) | Yes (inherits `release-electron.yml`'s patch job) | Yes | N/A — no SQLite; persists a single JSON config file (`app-config.json` in Electron `userData`) with mount configs only | Yes |
| KVGuzzler | Avalonia/.NET GUI — **new repo, added to scope 2026-10-18**, see [`dotnet-avalonia.md`](dotnet-avalonia.md) | Yes — VisualAssault Avalonia package, vendored from a tag | Yes (AGPL-3.0 planned; deps to check) | Yes — Velopack, used directly | N/A by design — no menu bar, in-window Help/About | TBD — needs real artwork, not fabricated | Yes (inherits `release-avalonia.yml`'s install-instructions patch step) | Yes | Yes — `packages/dotnet/KvgDbLocation`, vendored | Yes |
| Playtime-ROI | Electron GUI — **new repo, added to scope 2026-11-16** | Yes — `themes.css` vendored via `scripts/update-visual-assault-css.sh` | Yes (AGPL-3.0) | Yes (`electron-updater`) | Yes — `src/main/menu.ts` (View+Help, dev-tools gated) | TBD — no `assets/logo.png` yet; `scripts/generate-icons.js` wired but inert; tracked in its `TODO.md`, not fabricated | Yes (`auto-release.yml`/`cut-release.yml` call `release-electron.yml@main`) | Yes | Yes — `src/main/dbLocation.ts`, Settings UI (`node:sqlite`) | Yes |

**Licensing standard now exists** — [`licensing.md`](licensing.md): AGPL-3.0
by default, checked against each repo's actual dependencies (a dependency
under a GPL-2.0-only, non-commercial, or otherwise incompatible license
would block it — none found anywhere in this audit). VisualAssault and
KVG_Standards itself are both AGPL-3.0 too.

**Update-check standard now exists** — [`packages/python/kvg_updater`](packages/python/kvg_updater)
and [`packages/go/kvgupdate`](packages/go/kvgupdate), documented in
`update-check-versioning.md` and enforced via the `app-standards` skill.
The rest of this doc's per-repo items reflect that; the old "needs design"
section is gone.

## Action items by repo

Detailed findings/history, including the full 2026-08-07 sweep that
re-audited all 11 active repos (and discovered TrackDraft, previously
untracked) against every standard. Draft PRs are open per-repo for every
mechanical fix found; items still needing a human decision are marked
`[ ]` with an explicit note.

### KVGrainy
- [x] Migrate `updater.py` to a thin wrapper around `kvg_updater` — see
  [PR #19](https://github.com/kvgenius/KVGrainy/pull/19). Pinned `@main`
  (KVG_Standards has no tagged releases yet, see
  `update-check-versioning.md`'s interim-exception note); switch to a tag
  once one exists.
- [x] **2026-08-07 re-audit**: full checklist re-verified, fully compliant.
  Theming pinned `@v0.2.0` (tag, not `@main`); logo & branding passes the
  entire placement checklist (source mark, generated icons via a checked-in
  script, README hero, in-app window icon, in-app UI usage, packaged-binary
  icon); `TODO.md`/`VERSION_BUMP.md` present; `CLAUDE.md` explicitly states
  it follows KVG_Standards. No PR needed — this repo is a clean reference
  implementation (cited by name in the `app-standards` skill for its
  icon-generation and window-icon patterns).

### KVGroove
- [x] Added `kvg-updater` (`@main`, no tag yet), an `updater.py` wrapper,
  and a "Check for Updates..." Help-menu entry + startup check — see
  [PR #5](https://github.com/kvgenius/KVGroove/pull/5). Also fixed a missing
  `version_file: _version.py` on both release workflows in the same PR
  (without it, `CURRENT_VERSION` could never resolve past `"0.0.0-dev"`).
- **2026-08-07 re-audit** — [PR #6](https://github.com/kvgenius/KVGroove/pull/6) (draft):
  - [x] Added missing `TODO.md` and `VERSION_BUMP.md`, added a README
    pointer stating the repo follows KVG_Standards (previously absent).
  - [ ] **Needs a human decision**: logo & branding fails the full
    placement checklist — no `assets/logo.png` anywhere;
    `ui/main_window.py:38` calls `self.root.iconbitmap("icon.ico")` on a
    file that doesn't exist (silently swallowed by `try/except`, so no
    window icon is actually set); no in-app logo usage; no `icon_path`
    passed to `release-python-gui.yml` in either workflow. Needs a real
    source mark designed before the KVGrainy-style icon plumbing can be
    wired in.
- **2026-08-17 re-audit**: [PR #6](https://github.com/kvgenius/KVGroove/pull/6)
  merged, but it turned out to be docs-only (`TODO.md`/`VERSION_BUMP.md`/
  README pointer) — the logo & branding gap above is untouched and still
  needs the same human decision. Everything else (theming pinned `@v0.2.0`,
  licensing, update-check wiring) re-checked, still compliant.

### gameshell-deploy (Wails GUI)
- [x] Added `github.com/kvgenius/KVG_Standards/packages/go/kvgupdate` (pinned
  `@main`, interim exception) to `gui/go.mod`, wired via
  `App.CheckForUpdate`/`ApplyUpdate` + a header button — see
  [PR #13](https://github.com/kvgenius/gameshell-deploy/pull/13) (draft).
  `go build`, `wails generate module`, and `tsc --noEmit` all verified
  clean.
- [ ] **Before relying on this**: verify it against a real tagged release —
  the package's extract/replace path has not been run end-to-end yet. Test
  on all three OSes if possible, Windows especially (the self-delete-batch
  trick is the fiddliest part).
- [ ] **New gap found (needs a design decision)**: `release-go-gui.yml` has
  no version-stamping mechanism (unlike Python's `version_file` input), so
  `CheckForUpdate` will report "up to date" forever until that shared
  workflow gets one — this is a KVG_Standards-side change, not something to
  patch locally in gameshell-deploy.
- [x] Added a version-pin comment + `gui/scripts/update-visual-assault-css.mjs`
  re-vendor script for `gui/frontend/src/themes.css` (values were already
  byte-identical to VisualAssault `@v0.2.0`, now formally vendored/pinned)
  — same PR #13.
- [x] Added `LICENSE` (AGPL-3.0) — [gameshell-deploy #12](https://github.com/kvgenius/gameshell-deploy/pull/12),
  merged 2026-08-14.
- [x] **2026-08-07 re-audit**, same PR #13: added missing `TODO.md`/
  `VERSION_BUMP.md`; added a README "Standards" section (previously no
  mention of KVG_Standards anywhere); fixed stale docs (`CLAUDE.md`
  described releases as manual-only, predating `auto-release.yml`;
  `gui/README.md` referenced a since-removed `release.yml`).
- [ ] **Needs a human decision**: logo & branding — no `assets/logo.png` or
  any icon surface wired at all.
- **2026-08-17 re-audit**: LICENSE gap above confirmed resolved (merged
  same day as PR #13). Logo/branding still open, unchanged. Noted for a
  human: `gui/go.mod` now pins `kvgupdate` to a Go pseudo-version off a
  commit hash rather than `@main` or a tag — functionally fine (still an
  interim pin), just a different shape than other repos' `@main` pins.
  Also still true: the repo's default branch remains
  `migration/control-plane-scripts` rather than `main`, unusual this long
  after the stated migration. Needs a real source mark, not fabricated.
- **2026-09-04**: Root-caused and fixed the self-update bug that had been
  silently re-swapping the GUI binary on every "Check for Update" click
  while `create.sh`/`delete.sh`/`templates/` underneath it drifted further
  out of date — two compounding causes, both fixed on the KVG_Standards
  side (the version-stamping gap noted above, plus the deeper one it was
  masking): `release-go-gui.yml` never stamped `main.appVersion`, so a
  built binary always reported the zero value, which `kvgupdate` parses as
  lower than any real release — `CheckForUpdate` reported an update
  "available" unconditionally, even when already current; and
  `ApplyUpdateAndRestart` only ever replaced the executable, discarding
  the rest of the staged download (`DownloadAndExtract` had already
  fetched it in full). `release-go-gui.yml` now passes
  `-ldflags "-X main.appVersion=..."`, and `ApplyUpdateAndRestart` now
  takes a `targetDir` + `preserve` list and syncs everything staged except
  the running binary and preserved paths into `targetDir` — gameshell-deploy
  passes its OpsDir and preserves `games/`. Also added a real Windows
  installer (`Setup.exe` via the shared `windows-installer` action,
  `perUser` scope so the unelevated self-update can still write into its
  own install directory, `games` in `preserve_paths`) in place of "download
  a zip, extract it, run the exe inside" — closes the human-flagged gap
  above. None of this has been run against a real tagged gameshell-deploy
  release yet; verify end-to-end (ideally on Windows) before relying on it
  silently. See kvgenius/gameshell-deploy's matching `claude/game-shell-deploy-cleanup-0xynn7`
  branch for the app-side half of this (the `App.GetOpsDir`/`ApplyUpdate`
  wiring and the `create.sh`/`templates/setup.sh` revert below).

### FileShuttle
- **Not previously tracked in this file.** Electron GUI (rewritten from a
  Python/Flet app in PR #9), sql.js SQLite DB — same category and DB-layer
  as Sweeper/TrackDraft/RolePlaymate.
- [x] **2026-09-10: traced and fixed a real data-loss incident.** The
  user's mappings appeared to vanish from the packaged/installed build.
  Root cause: `app.setName('fileshuttle')` alone doesn't reliably keep dev
  and packaged builds pointed at the same (or intentionally different)
  userData folder, and `initDatabase()` silently creates a fresh empty
  database with no warning if the resolved path doesn't exist — so any
  path-resolution mismatch looks exactly like "my data disappeared." (On
  this machine the actual data was intact the whole time — confirmed via
  direct SQLite inspection — but the mechanism is real and this repo had
  zero protection against it actually happening.) Fixed by adding the
  three-part pattern now written up in `db-location-versioning.md`'s
  "Instance isolation" section: `pinUserDataPath()` (dev gets an isolated
  `fileshuttle-dev` folder, never shares a file with the packaged app),
  `app.requestSingleInstanceLock()` (was already present here, kept as-is),
  and a startup guard that blocks with a dialog instead of silently
  seeding an empty DB when a *configured* custom db path is missing. See
  `src/main/dbLocation.ts` (`pinUserDataPath`, `getConfiguredDbPath`) and
  `src/main/main.ts`.
- [x] **2026-09-12: found the actual root cause of the recurring reports**
  (the 2026-09-10 fix above was real hardening but not the culprit).
  Caught live with the user's help — had them open DevTools on an actual
  broken launch, which showed "No handler registered for 'mappings:list'"
  etc. in the console. Root cause: `second-instance` is a synchronous
  listener active from process start, well before `initDatabase()`
  resolves; a second launch landing in that window makes it create an
  orphaned second `BrowserWindow` whose renderer calls the API before
  `registerIPCHandlers()` has run in the still-starting first process.
  That window is stuck forever showing defaults (blue_oval theme, zero
  mappings) — while the real database was fine the entire time, and the
  original startup flow creates its *own* correct window moments later
  (both coexist — this is also what "two taskbar icons" turned out to
  be). See `db-location-versioning.md`'s expanded write-up under item 2.
  Fixed with an `appInitialized` guard; verified via 5 rapid-fire
  launches 60ms apart (reliably broken before, reliably one working
  window after).
- [ ] Not re-checked this session: logo & branding surface coverage,
  release-notes patch job wiring, CLAUDE.md presence (README already
  states it follows KVG_Standards).

**2026-09-14 audit** (6 new commits since 2026-09-07: db-instance-isolation
polish, dialog-focus fix, loading-screen-on-launch, startup-diagnostic
logging, a startup watchdog + its own follow-up fix, and the Electron
28→44 upgrade):
- [x] **Electron version: confirmed current.** [PR #18](https://github.com/kvgenius/FileShuttle/pull/18)
  (merged) bumped `electron` `^28.0.0` → `^44.0.0` (current per `npm view
  electron version` at audit time) and `electron-builder` 24→26 for
  compatibility, as the live test case named in `electron-versioning.md`
  for whether a current Electron/V8 build affects the unreproducible
  startup hang chased across #13-17. Not proof the hang is gone (it was
  intermittent under 28 too), but 6 consecutive clean launches at 15-25ms
  each is a real positive signal. No further action needed here — this
  was the flagged gap and it's closed.
- [x] **Application menu: still the flagged gap, now fixed.** None of the
  6 recent commits touched `src/main/main.ts`'s menu setup — confirmed by
  reading it directly, no `Menu.setApplicationMenu` call existed anywhere
  in `src/main/`. Opened [PR #19](https://github.com/kvgenius/FileShuttle/pull/19)
  (draft): new `src/main/menu.ts` ports RolePlaymate/Bracketeer's
  `setupApplicationMenu()`/`attachContextMenu()` verbatim (View + Help
  only, macOS app-name menu, right-click cut/copy/paste/select-all
  replacing the dropped Edit menu), wired into `main.ts` (`setupApplicationMenu()`
  in `whenReady()`, `attachContextMenu(mainWindow)` at the end of
  `createWindow()` so it covers both the initial loading-screen window and
  any window recreated later via `showWindow()`). `tsc --noEmit` clean for
  both `tsconfig.main.json` and `tsconfig.json`; not yet manually
  exercised in a real launch (draft PR, flagged in its own test plan).
- [x] **Logo & branding: actually checked, fully compliant.** `assets/logo.png`
  (README, near the top), `assets/icon.png`/`icon.ico` (both committed,
  used as the `BrowserWindow`/`Tray` `icon`), `src/renderer/components/Layout.tsx`
  imports the generated `src/renderer/assets/logo.png` for the nav rail
  (in-app usage), and `scripts/generate-icons.js` (Node/sharp, matches the
  Sweeper reference shape) generates `build/icon.png` for electron-builder's
  packaged-binary icon — all four surfaces covered, nothing hand-exported.
  No gap.
- [x] **Release notes: inherited, confirmed.** `.github/workflows/auto-release.yml`
  and `cut-release.yml` both call `release-electron.yml@main`, which
  already patches release notes via its `release-notes` job — nothing
  repo-local to wire. No gap.
- [x] **CLAUDE.md: absent, not a violation.** README's second paragraph
  already states the repo follows KVG_Standards by name with a link — the
  "README and/or CLAUDE.md" requirement is satisfied by the README alone.
- [x] Theming, licensing, DB-location/instance-isolation, `TODO.md`,
  `VERSION_BUMP.md` spot-checked against the current commit
  (`3f70d32`/PR #18 merge) — all still compliant, no drift from the prior
  session's findings.

### Sweeper
- [x] Re-vendored `src/renderer/themes.css` from VisualAssault
  `packages/css/themes.css` @ `v0.2.0` — see
  [PR #18](https://github.com/kvgenius/Sweeper/pull/18) (draft). The old copy
  was confirmed stale: missing `--color-surface`/`--color-border`/
  `--color-text-muted`/`--color-accent-muted` on all 14 theme blocks, and
  had no header comment. Straight overwrite (no "Classic" section here,
  unlike gameshell-framework's `colors.css`); header comment now cites the
  source tag.
- [x] Update-check: confirmed already best-in-class (`electron-updater` in
  `src/main/main.ts`) — nothing to do.
- [x] Added `LICENSE` (AGPL-3.0) — see [PR #17](https://github.com/kvgenius/Sweeper/pull/17), merged.
- [x] Already has a working SQLite relocate feature (`src/main/dbLocation.ts`)
  — this became the reference pattern written up in
  `db-location-versioning.md`.
- [x] **2026-09-10: added the "instance isolation" half of the pattern**
  (previously only the relocate/adopt/reset bookkeeping existed). Sweeper's
  old comment on `app.setName('sweeper')` explicitly said dev and packaged
  *should* share one data folder — that's backwards for a finance app with
  no other protection: no `app.requestSingleInstanceLock()` existed at
  all, so two copies (or a dev run against a live packaged install) could
  silently clobber each other via sql.js's whole-file overwrite-on-save.
  Fixed to match FileShuttle's new reference shape: `pinUserDataPath()`
  isolates dev into `sweeper-dev`, added the single-instance lock, and
  `initDatabase()` is now guarded against a missing *configured* custom
  path. See `src/main/dbLocation.ts` / `src/main/main.ts`.
- [x] **2026-09-12: applied the actual root-cause fix** found and
  confirmed in FileShuttle — an `appInitialized` guard on the
  `second-instance` handler, closing a real race where a second launch
  attempt during startup creates an orphaned, permanently-broken window.
  See `db-location-versioning.md`'s expanded write-up and FileShuttle's
  REPO_SCOPE entry for the full mechanism.
- [x] Re-checked newer standards (2026-08-07 audit), all now fixed in
  [PR #18](https://github.com/kvgenius/Sweeper/pull/18) (**merged
  2026-08-07** — corrected below; this file previously said "draft/open",
  which was stale):
  neither `README.md` nor a `CLAUDE.md` mentioned KVG_Standards at all
  (violation of "docs must point back here"); README was missing the logo
  image and described a removed `.github/workflows/build.yml` instead of
  the current `auto-release.yml`/`cut-release.yml`; `TODO.md` and
  `VERSION_BUMP.md` were both missing despite `auto-release.yml` being
  present; `package.json` still declared `"license": "MIT"` despite the
  AGPL-3.0 `LICENSE` file. Logo & branding and release-notes patch job were
  otherwise already fully wired (window icon, sidebar, packaged-binary
  icon, `release-electron.yml`'s `release-notes` job) — no gap there.
- **2026-09-14 re-audit**, following 16 new commits since 2026-09-07 (HELOC
  Reserves feature across 4 PRs, plus the same `second-instance` race fix
  and `whenReady` lock-loser guard TrackDraft/FileShuttle got):
  - [x] Confirmed PR #18 above is merged, not open — this file's prior
    "draft" note was stale. Its fixes (theming re-vendor, license,
    TODO/VERSION_BUMP.md, KVG_Standards docs pointer) are all live on
    `main` and were unaffected by the recent feature commits.
  - [x] **Application menu gap (flagged 2026-09-13, confirmed still
    present)** — fixed in
    [PR #30](https://github.com/kvgenius/Sweeper/pull/30) (draft): ported
    RolePlaymate/Bracketeer's `setupApplicationMenu`/`attachContextMenu`
    pattern verbatim into a new `src/main/menu.ts` (View + Help only, macOS
    app-name menu, right-click context menu for cut/copy/paste/select-all),
    wired into `src/main/main.ts`. `tsc -p tsconfig.main.json --noEmit` and
    `npm run build:electron` both verified clean; not launched interactively
    (no display in this environment) — worth a quick manual click-through
    before merging.
  - [ ] **Electron version still `^28.0.0`** — confirmed stale per
    `electron-versioning.md`, but that file explicitly defers Sweeper's
    upgrade until after FileShuttle's 28→44 jump is validated as the live
    test case. Not touched this pass; this is a documented, deliberate
    hold, not a silently-skipped gap.
  - [x] No other standards drift found in the 16 recent commits — the
    HELOC Reserves feature (new IPC handlers, new DB table/service, new
    Reserves nav page) and the instance-isolation/race-fix commits don't
    touch theming, licensing, release/CI, update-check, DB location, logo,
    or docs-pointer surfaces.
- **2026-09-28 re-audit** (triggered by new commits since 2026-09-21, both
  renderer chart/UI only — no menu or Electron-version changes):
  re-confirmed theming, licensing, release/CI, update-check, db-location
  (now also shows file size next to the path), VERSION_BUMP.md, TODO.md,
  logo/branding, and docs-pointer all still compliant. Two gaps found:
  - [x] **Fixed**: still no `Menu.setApplicationMenu` anywhere in
    `src/main/` (the gap first flagged 2026-09-13) — merged 2026-10-05 as
    [PR #58](https://github.com/kvgenius/Sweeper/pull/58) (was draft at audit time), adding an
    explicit View+Help template (dev tools gated behind `!app.isPackaged`,
    zoom, fullscreen; Help has repo/issues links + version; macOS app-name
    menu) plus a `context-menu` handler for cut/copy/paste/select-all,
    following RolePlaymate's `src/main/main.ts` as the reference. Flagged
    for manual smoke-test — no Electron display available in the audit
    environment; it has since merged.
  - [ ] **Needs a human decision**: `package.json` still pinned
    `"electron": "^28.0.0"`; current upstream is `44.4.5` (16 majors
    behind). Per `electron-versioning.md` this needs its own dedicated PR
    with a real test pass (sandbox/context-isolation defaults, Node bump
    affecting `sql.js`'s WASM runtime), not a version-string edit bundled
    with other changes — not attempted here.

### KVG_Converter
- [x] Added `visual-assault-tkinter` + a theme picker (`theming.py`,
  adapted for plain `tk` widgets rather than `ttk` since this UI doesn't
  use `ttk`), plus `kvg-updater` + an `updater.py` wrapper and a Help
  menu — see [PR #5](https://github.com/kvgenius/KVG_Converter/pull/5).
  Not exercised live (no `tkinter`/display in the dev environment used);
  verify the theme picker and update flow manually before merging.
- **2026-08-07 re-audit** — [PR #6](https://github.com/kvgenius/KVG_Converter/pull/6) (draft):
  - [x] Statically re-verified PR #5's theming/updater wiring (theme keys
    resolve against `visual_assault_tkinter.THEMES`; `updater.py`'s calls
    match `kvg_updater`'s real API) — still not run against a real display,
    that verification remains outstanding.
  - [x] Added missing `TODO.md` and `VERSION_BUMP.md`; added a
    KVG_Standards pointer paragraph to README (previously absent).
  - [ ] **Needs a human decision**: logo & branding entirely absent — no
    `assets/logo.png`, no icon-generation script, no in-app window icon, no
    packaged-binary icon (`icon_path` unset in both release workflows).
    From-scratch design gap, not a mechanical fix.

### KVGenius
- [x] Removed the dead `flet_kvg_themes` import, added VisualAssault's
  `packages/flet` (pinned `@v0.2.0`), and wired `kvg_updater`'s bundle mode
  in — see [PR #7](https://github.com/kvgenius/KVGenius/pull/7). Also fixed
  a real bug found along the way: `ft.ColorScheme(background=...)` isn't
  valid on flet 0.86.x (filed upstream: [VisualAssault#8](https://github.com/kvgenius/VisualAssault/pull/8)),
  and added `release-flet.yml`'s missing `version_file` input (this repo).
- [ ] **Still open**: verify the update-check against a real `flet build`
  output. Confirm `Path(sys.executable).resolve().parent` actually points
  at the bundle root, and that `_find_bundle_binary`'s per-platform lookup
  finds the right executable for the Flet version in use, before relying
  on this in production.
- [x] Added `LICENSE` (AGPL-3.0) — see [PR #8](https://github.com/kvgenius/KVGenius/pull/8), merged.
- **2026-08-07 re-audit** — [PR #9](https://github.com/kvgenius/KVGenius/pull/9) (draft):
  - [x] Wired `kvg_dblocation` into `src/database/chat_history.py` (pinned
    `@main`, interim exception), reusing `core.CACHE_DIR`'s parent as the
    data directory. Added a Database Location section to the Settings tab
    (choose existing file, choose new location, reset to default, restart
    prompt) — same shape as Sweeper's.
  - [x] **Found and fixed a real bug**: the update-check wiring claimed
    done in PR #7 only existed in `ui/tabs/settings.py`, which is dead code
    — `desktop_app.py` (the actual `release-flet.yml` entry point) never
    imported `updater.py` at all, and its own `SettingsTab` had no
    version/check-updates UI, so `main()`'s
    `settings_tab.check_for_updates_silently()` call raised `AttributeError`
    in a background thread on every launch. Ported the working
    implementation into `desktop_app.py`'s real `SettingsTab`.
  - [ ] **Still open**: live verification of update-check against a real
    `flet build` output (needs a display/build toolchain) — unchanged from
    before.
  - [x] Fixed README: added a KVG_Standards back-link (previously absent)
    and corrected the License section (said "Open source for educational
    purposes", contradicting the AGPL-3.0 `LICENSE` file).
  - [x] Added missing `VERSION_BUMP.md` and `TODO.md`.
  - [ ] **Needs a human decision**: no `assets/logo.png` or any icon
    anywhere in the repo (no README image, no window/taskbar icon, no
    packaged-binary icon) — needs real artwork, not fabricated by an
    automated pass.
  - Repo-health note (not a standards item, not fixed): `ui/tabs/chat.py`,
    `ui/tabs/settings.py`, `ui/tabs/prompts.py` are dead code — unused
    duplicate `ChatTab`/`SettingsTab`/`PromptLibraryTab` classes shadowed
    by `desktop_app.py`'s own local versions. This is how the update-check
    bug above went unnoticed. Worth deciding whether to delete or
    consolidate.
- **2026-08-17 re-audit**: only new commit was a test-only PR (214 unit
  tests added, no other files touched). Logo/branding gap and the dead-code
  duplicate tabs above are both unchanged.
- **2026-09-28 re-audit — MAJOR: KVGenius was fully rewritten from
  Flet/Python to Electron/TypeScript+React on 2026-09-19** ("Remove the
  Flet app from main: KVGenius is being rebuilt on Electron" /
  "Scaffold the Electron rewrite"), before the queue/batches/prompt-library/
  favorites/time-estimates feature burst that triggered this re-audit. The
  old Flet app is preserved on a `legacy-flet-app` branch; everything above
  this entry describes the retired Flet app and is now historical only.
  The dead-code duplicate-tabs note above is moot — there's no Python code
  left. **Scope matrix category reclassified from "Flet GUI" to "Electron
  GUI"** to match. Re-audited from scratch against the Electron checklist:
  theming (VisualAssault CSS vendored in `src/renderer/themes.css`, pinned
  `@v0.2.0`), release/CI (`auto-release.yml`+`cut-release.yml` →
  `release-electron.yml@main`), update-check (`electron-updater` in
  `main.ts`), Electron menu (`src/main/menu.ts` matches the standard:
  View+Help only, context-menu fallback), SQLite location
  (`src/main/dbLocation.ts`, Sweeper's reference pattern — every new
  feature from the recent burst, including the new `timing_stats` table,
  favorites-folder moves, and video serving, was checked and derives its
  paths exclusively from `dbLocation.ts`'s getters, no new hardcoded
  paths), licensing (AGPL-3.0, deps all permissive), docs (README/CLAUDE.md
  both state the repo follows KVG_Standards as a whole), TODO.md/
  VERSION_BUMP.md present and well-maintained — all compliant.
  - [x] **Fixed**: the Database Location Settings panel had no file-size
    display next to the path (standard added 2026-09-17) — wired `getDbInfo`
    into a new `sizeBytes` field, rendered via the app's `formatBytes()`
    util. [PR #45](https://github.com/kvgenius/KVGenius/pull/45) (draft),
    `npm run typecheck` verified clean.
  - [ ] **Needs a human decision**: logo & branding gap carries over from
    the Flet era, now against the new Electron surfaces — no
    `assets/logo.png`, no `build/icon.png` (referenced by `main.ts`/
    `package.json` but doesn't exist). TODO.md already documents this and
    explicitly says not to fabricate artwork.

### KVGauge (Stream Deck plugin)
- [ ] **Needs a decision, not just an implementation** on theming: does a
  Stream Deck plugin's property inspector (`propertyinspector.html`) even
  want a VisualAssault theme, given Stream Deck has its own UI
  chrome/conventions? Update-check is already resolved as N/A (see gap
  matrix) — recommend treating theming the same way (out of scope) unless
  there's a specific reason to want it.
  **2026-08-07 detail**: `propertyinspector.html` currently uses a
  hand-rolled dark palette (`#2d2d2d` bg, `#d8d8d8` text, `#3a3a3a` inputs,
  `#0e7cff` focus blue) — it's styled, just not via VisualAssault. Decision
  needed: adopt VisualAssault, keep the hand-rolled palette deliberately, or
  formally mark theming out-of-scope like update-check.
- [x] **2026-08-07 re-audit** — [PR #5](https://github.com/kvgenius/KVGauge/pull/5) (draft):
  licensing (AGPL-3.0, deps clean), release pipeline (`auto-release.yml` +
  `cut-release.yml` calling `release-streamdeck.yml`), and release notes
  were already compliant. `manifest.json`'s icon fields (CategoryIcon,
  Icon, per-action icons) are populated and valid — Stream Deck's own icon
  convention, not the generic desktop checklist. Fixed: `TODO.md` and
  `VERSION_BUMP.md` were both missing despite the matrix saying "Yes";
  README never mentioned KVG_Standards.
- **2026-08-17 re-audit**: TODO.md/VERSION_BUMP.md/README pointer confirmed
  still present. The theming decision above is still open —
  `propertyinspector.html` is unchanged, still the same hand-rolled dark
  palette, no VisualAssault reference anywhere in the repo. Nobody has
  picked "adopt" or "formally out of scope" yet.

### timeline-trivia
- [x] Compliance audit (2026-08-07): CI (`ci-go.yml@main`, `working_directory: src`)
  matches `templates/ci.yml` exactly, no vestigial release-binary workflow
  present — deploy confirmed via `gameshell-deploy`/DO App Platform push
  (README's own "Deployment" section). Theming confirmed inherited from
  `gameshell-framework`'s vendored CSS (`/gs/` mount via
  `gsBootstrap.MountStaticAssets`) — no local `colors.css`/hand-rolled
  palette. Licensing: `LICENSE` present (AGPL-3.0, matches boilerplate),
  dependencies (`gameshell-framework`, `google/uuid`, `gorilla/websocket`,
  `go-sql-driver/mysql`, `golang.org/x/crypto`) all permissive/MPL-2.0, no
  blocker. DB location: confirmed MariaDB (server-side), standard doesn't
  apply. Found and fixed missing `TODO.md` and docs never mentioning
  KVG_Standards — see
  [PR #3](https://github.com/kvgenius/timeline-trivia/pull/3) (draft).
  Logo/branding gap noted in the matrix above but left as-is (low
  priority per web-app category, no fix implemented).
- **2026-08-17 re-audit**: recent commit was a scroll/timer UI bugfix, no
  standards-relevant files touched. LICENSE, theming inheritance, and the
  TODO.md/KVG_Standards pointer from PR #3 (merged, not draft) all still
  intact.
- **2026-08-24 re-audit**: substantial new feature work landed —
  [PR #5](https://github.com/kvgenius/timeline-trivia/pull/5) (timelines/
  eras/per-timeline categories) and
  [PR #6](https://github.com/kvgenius/timeline-trivia/pull/6) (deck-creation
  timeline prompt, `/decks` page override with a timeline column/filter,
  JSON import matched by era abbreviation), plus a `gameshell-framework`
  bump to v0.19.0 to pick up its new `DeckCreationHook` extension point.
  No drift found. Theming: the new `timelines.html` and
  `deck-list-timeline-fields.html` (new `/decks` timeline column/filter +
  create-time picker) use only `var(--color-border, ...)` /
  `var(--color-accent-red, ...)` — both real `gameshell-framework`
  `colors.css` tokens, fallback values matching the framework's own
  `chat.css` usage of the same pattern; no hand-rolled hex palette. No new
  `.css` files touched by either PR. `go.mod` pinned to
  `gameshell-framework v0.19.0` (real tag, no `replace`); `go build ./...`
  and `go vet ./...` both pass clean. No new dependencies added. LICENSE,
  TODO.md, and the README KVG_Standards pointer all still present. The
  JSON import format change (era matched by abbreviation, not full name)
  is documented in-app on the deck's Import Cards panel. Pre-existing,
  unrelated note: `tests/theme-validator/go.mod` (separate module, not
  touched by PR #5/#6) is still pinned to `gameshell-framework v0.3.0`
  under its original `grantfbarnes/card-judge` module path — worth a
  human look eventually, not new drift from this feature work.

### card-judge
- Fork status checked: GitHub lists it as a fork of `GrantFBarnes/card-judge`
  (unrelated original author; module path confirms it) — legitimate
  history, not a stray fork. gerp93 forked a standalone game and grew it
  into the first gameshell-framework consumer before the framework was
  later extracted out.
- [x] **2026-08-07 audit** — [PR #14](https://github.com/kvgenius/card-judge/pull/14)
  (draft, based on `f-framework-breakout`, the repo's actual default branch
  — `main` predates the in-flight framework migration in open PR #12). CI
  (`ci.yml` → `ci-go.yml@main`) compliant, no vestigial release-binary
  workflow to remove. Theming confirmed inherited from gameshell-framework's
  vendored CSS (no hex/rgb colors or `--color-*` tokens in card-judge's own
  CSS) — correct inheritance, not a duplicated palette. Licensing
  compliant. DB location resolved: MariaDB (server-side, `CARD_JUDGE_SQL_*`
  env vars), no SQLite anywhere — standard doesn't apply (matrix updated
  from TBD to N/A). Fixed: missing `TODO.md`; README/CLAUDE.md only
  mentioned `gameshell-framework` in passing, added explicit KVG_Standards
  pointers.
- [ ] Logo gap noted (only a favicon, no `assets/logo.png`) — low priority
  per web-app category, not fixed.
- [ ] Orphaned cruft flagged, not removed: `version_bump.sh` and a stale
  `CLAUDE.md` line both reference a `release.yml` that doesn't exist in
  this repo — didn't want to blind-delete something possibly still
  referenced externally; needs a human look.
- **2026-08-17 re-audit**: `main` (`adca1ac...`) is still well behind
  `f-framework-breakout` (`ff356af...`, the branch that got the recent
  `gameshell-framework` v0.18.0 bump) — [PR #12](https://github.com/kvgenius/card-judge/pull/12)
  (the framework-breakout → main merge) is still open, so is
  [PR #14](https://github.com/kvgenius/card-judge/pull/14) (draft, targets
  `f-framework-breakout`, adds the `TODO.md`/KVG_Standards pointers from
  the 2026-08-07 audit) — that's why a fresh clone of `f-framework-breakout`
  today still shows no `TODO.md`: the fix exists, it's just sitting in an
  unmerged draft, not a regression. v0.18.0 pinned cleanly in `src/go.mod`
  with no leftover `replace` directive. New, unrelated bug spotted (not a
  standards item, not fixed): `src/static/html/pages/body/stats.html:4`
  links `/static/css/home.css`, which doesn't exist — `home.html:4` uses
  `/gs/css/home.css` instead, suggests a copy-paste slip. Also:
  `CLAUDE.md`'s "Gameshell Framework split (in progress)" section is now
  stale post-tag and could use a rewrite once #12 lands.
- **2026-08-24 re-audit**: only new commit since 08-17 was a
  `gameshell-framework` bump to v0.19.0 (touches only `go.mod`/`go.sum`,
  no CSS/template changes) — pin is clean, no `replace` directive, no
  theming drift. PR #12 (still open, not draft) and PR #14 (still open,
  draft) both unchanged and not stale/conflicting with each other. The
  `stats.html` broken-CSS-link bug and stale `CLAUDE.md` framework-split
  section from the 2026-08-17 note are both still present, still
  unaddressed, left for a human as before.
  **New finding, fixed**: CI (`ci / build`) has never actually passed on
  this repo — every run back through v0.16.0 (2026-08-05) fails with
  `undefined: database.SeedDevUsersIfEmpty`, a function that doesn't
  exist anywhere in this repo's history or in gameshell-framework itself;
  its own call site was already commented `TODO(remove-me) ... Flagged
  for likely removal`. The 2026-08-07 audit's "CI compliant" finding
  checked that `ci.yml` was wired correctly, not that it actually went
  green. Fixed by removing the dead call and its now-unused `database`
  import in `src/main.go` — `go build ./...`/`go vet ./...` clean, and
  CI went green on the fix's own run (first successful run in this
  repo's history). Draft PR:
  [card-judge #15](https://github.com/kvgenius/card-judge/pull/15)
  (`fix/remove-undefined-seed-dev-users` → `f-framework-breakout`). Once
  #15 merges, PR #12 (currently showing the same failure, since it's
  built off `f-framework-breakout`) should go green too.
- **2026-09-28 re-audit**: no new commits since 2026-08-17 — skipped per
  the standing "only re-check repos with recent activity" rule.

### gameshell-framework
- [x] **2026-08-07 audit** — [PR #4](https://github.com/kvgenius/gameshell-framework/pull/4)
  (draft). Theming: vendored `colors.css` diffed against VisualAssault's
  actual latest tag (`v0.2.0`) — content-identical (only block order
  differs), not stale; the framework-native "Classic" section correctly
  preserved untouched. Licensing compliant (AGPL-3.0, deps all
  MPL-2.0/BSD, no blocker). Release/CI was non-compliant: repo carried a
  hand-rolled `version_bump.sh` + `version-bump.yml` (reimplementing
  tag-bump logic, also mutating a `README.md` version line) plus a
  vestigial `release.yml` (build+vet+empty GitHub Release) that a Go
  library doesn't need per the standard. Replaced with `templates/cut-tag.yml`
  verbatim; `go build ./...`/`go vet ./...` verified clean. Also fixed:
  missing `TODO.md`; README/CLAUDE.md only mentioned KVG_Standards
  incidentally for theming, added explicit pointers.
- No items left needing a human decision — everything found had a clear
  mechanical fix, all landed in PR #4.

### TrackDraft
- **Not previously tracked in this file** — discovered during the
  2026-08-07 sweep. It's a real, mature Electron desktop app (React/Vite
  renderer, sql.js SQLite DB, Claude/Ollama-assisted lyric writing), not a
  stub like kvgrep — added to the scope matrix above as an Electron GUI
  app, same category as Sweeper.
- [x] Already compliant on: theming (VisualAssault CSS vendored & pinned
  `@v0.2.0`), licensing (AGPL-3.0, all deps MIT/BSD/Apache-2.0), release/CI
  (`auto-release.yml`+`cut-release.yml` → `release-electron.yml@main`),
  update-check (`electron-updater` directly), DB location
  (`src/main/dbLocation.ts` + `Settings.tsx` already implement the full
  relocate/adopt/reset UI, matching Sweeper's reference shape).
- [x] **2026-09-10: added the same instance-isolation fix as Sweeper/
  FileShuttle** — had the identical gap (unconditional `app.setName`, no
  single-instance lock, no guard against a missing configured db path).
  `pinUserDataPath()` now isolates dev into `trackdraft-dev`, added
  `app.requestSingleInstanceLock()`, and `initDatabase()` is guarded. See
  `db-location-versioning.md`'s "Instance isolation" section.
- [x] **2026-09-12: applied the actual root-cause fix** found and
  confirmed in FileShuttle — an `appInitialized` guard on the
  `second-instance` handler, closing a real race where a second launch
  attempt during startup creates an orphaned, permanently-broken window.
  See `db-location-versioning.md`'s expanded write-up and FileShuttle's
  REPO_SCOPE entry for the full mechanism.
- [x] Fixed — [PR #1](https://github.com/kvgenius/TrackDraft/pull/1) (draft):
  added a `CLAUDE.md` "Standards" section (repo had zero docs mentioning
  KVG_Standards); added missing `TODO.md` and `VERSION_BUMP.md`.
- [x] **Resolved 2026-08-15** ("fix/logo-relative-paths" PR): real assets
  landed, not just a path fix — `assets/icon.png` (256×256) wired into
  `src/main/main.ts:51`'s window icon, `build/icon.png` (1024×1024) wired
  into `package.json:52`'s electron-builder `icon` for the packaged
  installer, plus `assets/logo.png`/`public/logo.png` for in-app branding
  and a checked-in `scripts/generate-icons.js`. Logo & branding is now
  fully compliant — no outstanding human decision here.
- **2026-09-14 re-audit**, following PR #7 (merged 2026-09-11) and PR #8
  (merged 2026-09-13):
  - [x] Confirmed PR #7/#8 landed the real, complete pattern — not
    partial. `src/main/main.ts` has `pinUserDataPath()` +
    `app.setName('trackdraft')` at module load, `requestSingleInstanceLock()`
    with a `process.exit(0)` fallback, an `appInitialized` guard on
    `second-instance`, an explicit `if (!gotLock) return;` at the top of
    the `app.whenReady()` callback, and the `getConfiguredDbPath()` /
    missing-file dialog guard — matching Sweeper/FileShuttle's shape
    exactly.
  - [x] **Application menu gap (flagged 2026-09-13, confirmed still
    present)** — fixed in
    [PR #9](https://github.com/kvgenius/TrackDraft/pull/9) (draft): ported
    RolePlaymate/Bracketeer/Sweeper's `setupApplicationMenu`/
    `attachContextMenu` pattern verbatim into a new `src/main/menu.ts`
    (View + Help only, macOS app-name menu, right-click context menu for
    cut/copy/paste/select-all), wired into `src/main/main.ts`.
    `tsc -p tsconfig.main.json --noEmit` and `npm run build:electron` both
    verified clean; not launched interactively (no display in this
    environment) — worth a quick manual click-through before merging.
  - [ ] **Electron version still `^28.0.0`** — confirmed stale per
    `electron-versioning.md`, but that file explicitly defers TrackDraft's
    upgrade until after FileShuttle's 28→44 jump (FileShuttle #18) is
    validated as the live test case. Not touched this pass — a documented,
    deliberate hold, not a silently-skipped gap. Note: TrackDraft uses
    `sql.js` (not `node:sqlite`), but `electron-versioning.md`'s hold isn't
    stack-specific — it's gated on FileShuttle's validation outcome, so
    that doesn't change the calculus here.
  - [x] No other standards drift found in the recent commits — release/CI,
    theming, licensing, update-check, DB location, logo & branding,
    `TODO.md`/`VERSION_BUMP.md`, and docs linking back to KVG_Standards all
    remain compliant.
- **2026-09-28 re-audit**: no new commits since 2026-09-13 — skipped per
  the standing "only re-check repos with recent activity" rule.

### RolePlaymate
- **New repo, built 2026-08-17.** A character-writing notepad for AI chatbot
  characters — name/portrait plus three independently versioned fields
  (personality, scenario, opening greeting), each with its own version
  history, active-version marker, and word-level diff view. Directly modeled
  on TrackDraft's Song/Part/PartVersion split (Character↔Song,
  CharacterField↔Part, CharacterFieldVersion↔PartVersion), same Electron GUI
  category as TrackDraft/Sweeper — built by porting TrackDraft's own
  main-process/IPC/schema shape rather than inventing a new pattern.
- First implementation attempt was a Next.js/Prisma web app, built before
  this repo (or TrackDraft) was known to the building session — caught and
  corrected before merge once the human clarified "similar to TrackDraft"
  meant the actual `kvgenius/TrackDraft` repo, not a generic reference. Worth
  a mention here in case the git history looks like a hard pivot: it is one,
  intentionally.
- [x] Compliant on: theming (VisualAssault CSS vendored & pinned `@v0.2.0`
  via `scripts/update-visual-assault-css.sh`), licensing (AGPL-3.0, all deps
  MIT/BSD-3/Apache-2.0 — no `@anthropic-ai/sdk` dependency at all since this
  app doesn't use AI, so its dependency tree is a strict subset of
  TrackDraft's already-clean one), release/CI (`auto-release.yml` +
  `cut-release.yml` → `release-electron.yml@main`), update-check
  (`electron-updater` directly), DB location (`src/main/dbLocation.ts` +
  `Settings.tsx`, same relocate/adopt/reset shape as TrackDraft/Sweeper),
  `TODO.md`, `VERSION_BUMP.md`, `CLAUDE.md`/`README.md` both state the repo
  follows KVG_Standards.
- **2026-09-10 note, no action needed:** already ahead of the
  "instance isolation" pattern added to `db-location-versioning.md` this
  session (found while fixing the same class of bug in FileShuttle/Sweeper/
  TrackDraft). RolePlaymate independently built: `app.setName(app.isPackaged
  ? 'roleplaymate' : 'roleplaymate-dev')` (dev isolation), an explicit
  `enforceDevDatabaseIsolation()` runtime check that resets dev's db path
  if it's ever pointed at the packaged app's database, and — notably —
  uses Node's built-in `node:sqlite` (`DatabaseSync`, WAL mode, real
  incremental file writes) instead of `sql.js`. That last part is a bigger
  deal than the other two: `sql.js` is the actual root cause of *why*
  concurrent-instance protection is so critical for the other three apps
  (it keeps the whole DB in memory and overwrites the file wholesale on
  every save, so a stale second writer clobbers everything with no merge).
  `node:sqlite` doesn't have that failure mode at all. Worth a deliberate
  follow-up decision (not done in this session): whether new Electron
  apps should default to `node:sqlite` instead of `sql.js`, and whether
  migrating Sweeper/TrackDraft/FileShuttle off `sql.js` is worth the
  effort given the tactical fix already landed. See RolePlaymate's
  `src/main/dbLocation.ts` and `src/main/database/schema.ts`.
- [ ] **Needs a human decision**: logo & branding entirely absent — no
  `assets/logo.png` exists yet. `scripts/generate-icons.js` is wired
  (verbatim copy of TrackDraft's sharp-based generator) but inert until a
  real source mark is supplied; deliberately not fabricated. Unlike
  TrackDraft, the in-app logo `<img>` tags have an `onError` handler that
  hides them rather than showing a broken image, so the app looks clean in
  the meantime — but the packaged-binary icon and window/taskbar icon are
  still unset.
- **2026-09-28 re-audit** (triggered by new commits since 2026-09-21: a
  Hardpoint-embed CSP fix — allowing the new companion app kvgenius/hArdpoInt
  to iframe into RolePlaymate — and a substantial "group chat" feature with
  a DB migration making `scenarios` nullable-owner): re-verified the
  Electron menu (`setupApplicationMenu`/`attachContextMenu`) and the
  db-location pattern (`getEffectiveDbPath()`) were both untouched by the
  migration — the migration operates on the already-open `db` handle and
  doesn't hardcode any path. Theming, licensing, release/CI, update-check,
  TODO.md/VERSION_BUMP.md, and docs-pointer all re-confirmed compliant.
  - [x] **Fixed**: the Database Location Settings panel had no file-size
    display next to the path (standard added 2026-09-17, same gap found in
    KVGenius and Sweeper) — `dbLocation:get` now stats the file and returns
    `sizeBytes`; `Settings.tsx` displays it next to "Current File".
    [PR #26](https://github.com/kvgenius/RolePlaymate/pull/26) (draft),
    `tsc --noEmit` verified clean on both tsconfigs.
  - [ ] **Needs a human decision** (logo gap, unchanged, see above).
  - [ ] **Needs a human decision**: `electron-versioning.md` — still pinned
    `^35.7.5`; current upstream is now `44.4.5` (9 majors behind, worse
    than the "not current" framing from the last audit). Needs its own PR
    with a real test pass per the standard's guidance (sandbox/
    context-isolation defaults, Node bump affecting `node:sqlite`) — not
    attempted here, same reasoning as Sweeper's open Electron-version gap.

### airport (Godot game)
- [x] Release/CI: `auto-release.yml` + `cut-release.yml` both call
  `release-godot.yml@main` correctly. `VERSION_BUMP.md` present.
- [x] Update-check: `addons/kvg_update/kvg_update.gd` vendored via
  `scripts/update-kvg-update.sh`, pin comment present. `LICENSE`
  (AGPL-3.0), `TODO.md`, and docs linking back to KVG_Standards all
  present.
- [ ] Theming and icon generation are open gaps, not a violation — Godot
  isn't covered for either yet (see `game-repos.md`). Prototype has no art
  assets, so not currently blocking.
- Audited 2026-08-10 following the `release-godot.yml`/
  `packages/godot/kvg_update` addition on 2026-08-09.
- **2026-08-17 re-audit**: the `iso3d-mvp` merge (2026-08-15) added 12
  procedurally-generated `.glb` meshes (control tower, terminal, stands,
  taxiway pieces, aircraft), all flat-material/untextured, rendered
  isometrically via `Render3D.gd`. Not a standards violation — Godot
  theming/icon-gen still isn't covered — but the "no art assets yet"
  half of that exception's reasoning no longer holds; worth a human
  revisiting whether Godot theming needs scoping now that a real repo has
  shipped visuals. Fixed the README's now-stale "placeholder shapes only"/
  "no sprites" claims — [airport #3](https://github.com/kvgenius/airport/pull/3)
  (draft, docs-only). Release/CI, update-check, LICENSE, TODO.md,
  VERSION_BUMP.md all re-confirmed intact.

### KVG_RGB
- **Not previously tracked in this file** ([kvgenius/KVG_RGB](https://github.com/kvgenius/KVG_RGB))
  — added to scope 2026-08-15 after the `app-standards` skill was found to
  mischaracterize it (see open question below). It's a real, separate app: an OpenRGB device controller
  (Python CLI + Flask web UI + Windows installer/exe), unrelated to
  VisualAssault/UI theming despite the name.
- Audited 2026-08-15 (repo inspection only, no fixes applied — none of this
  repo's gaps have a clean mechanical fix given the open category/pipeline
  question below):
  - Theming: `kvg_rgb/static/style.css` is a hand-rolled dark palette
    (`--primary-color: #6366f1` etc.), not VisualAssault.
  - Licensing: `pyproject.toml` declares `license = {text = "MIT"}` but
    there's no `LICENSE` file in the repo at all. Every other repo defaults
    to AGPL-3.0; reconciling this needs the dependency check `licensing.md`
    describes (starting with `openrgb-python`) before picking a license.
  - Update-check: none. Distribution is a hand-rolled `installer.py` /
    `build_installer.py` / `release.py`, not `kvg_updater` or a KVG_Standards
    release workflow.
  - Release/CI: no `.github/workflows` directory exists — no CI, no
    automated release, nothing to compare against `templates/`.
  - Logo & branding: no `assets/logo` or icon anywhere.
  - VERSION_BUMP.md: missing. Version is hardcoded in
    `kvg_rgb/__init__.py` (`__version__ = "0.1.2"`).
  - DB location: SQLite, but hardcoded to `~/.kvg_rgb/rgb_controller.db`
    (`kvg_rgb/paths.py`) — no relocate/adopt/reset UI like Sweeper's
    reference pattern.
  - TODO.md: exists, but predates this repo's addition to scope and doesn't
    follow the KVG_Standards TODO.md template.
  - Repo has had no commits since 2025-10-18 (~10 months) — worth
    confirming with the human whether this is active or dormant before
    investing in bringing it into compliance.
- **2026-08-17 re-audit — the repo answered its own dormancy and category
  questions.** The `pywebview-desktop-app` merge (2026-08-15, the day after
  the audit above) turned out to be "native desktop window (pywebview) +
  KVG_Standards compliance" bundled together, self-resolving most of the
  gaps just listed:
  - Theming: `kvg_rgb/static/vendor/visual-assault-themes.css` now vendored
    and linked in `templates/index.html`; `style.css`'s custom properties
    now alias VisualAssault's `--color-*` tokens; a
    `scripts/update-visual-assault-css.py` re-vendor script was added.
  - Licensing: `LICENSE` (AGPL-3.0) added at repo root; `pyproject.toml`
    now declares `license = {text = "AGPL-3.0-or-later"}` (was `MIT`).
  - Update-check: `kvg_rgb/updater.py` now wraps `kvg-updater` (pinned
    `@main`, the standard interim exception).
  - Release/CI: `.github/workflows/auto-release.yml` and `cut-release.yml`
    added, calling `kvgenius/KVG_Standards/.github/workflows/release-python-gui.yml@main`
    with `entry_point: kvg_rgb/gui.py`, `windowed: true` — same reusable
    workflow KVGrainy/KVGroove/KVG_Converter use.
  - `VERSION_BUMP.md` added.
  - DB location: `kvg_rgb/paths.py` now goes through `kvg_dblocation` for
    relocate/adopt/reset, replacing the old hardcoded path.
  - Still open: logo & branding — no icon/logo assets anywhere yet.
  - **What actually changed**: `kvg_rgb/gui.py` now `import webview`s,
    starts the existing Flask app (`kvg_rgb/web.py`'s `create_app()`) on a
    background thread against a local port, and opens it in a native
    `webview.create_window()` instead of a browser tab. Flask isn't
    replaced, just demoted to an embedded content layer; `web` mode
    remains as a browser-tab fallback CLI subcommand. `requirements.txt`
    now pins `pywebview>=5.0`, `requirements-dev.txt` pins
    `pyinstaller>=6.0.0`.
  - Repo is confirmed active (this was the first commit since 2025-10-18,
    and it's a substantial one) — dormancy question #3 below is answered.
- **2026-09-28 re-audit**: no new commits since 2026-09-13 — skipped per
  the standing "only re-check repos with recent activity" rule.

### radbot
- **New repo, discovered 2026-08-17** ([kvgenius/radbot](https://github.com/kvgenius/radbot),
  created 2026-08-13). Agentic control
  stack for a retrofitted Toymax RAD 1.0 robot — a Raspberry Pi + Pi Pico
  hardware project: Python control/deliberation code (Claude-driven
  planning, a reflex layer, a skills layer) validated against a simulator,
  meant to later run on the physical robot. Has its own `pyproject.toml`
  (hatchling build, `uv`-based), a `.github/workflows/ci.yml` (test +
  scenario-eval gates, no release pipeline), and a substantial `README.md`/
  test suite (314 tests per the README).
- Housekeeping, not a standards item: the repo's initial commit carried a
  leftover `HOLDING_BRANCH.md` — a note from whichever session first built
  this that explained it was parked on a KVG_Standards holding branch
  before being moved to its own repo, and said to delete the note once
  that happened. The move had already happened (this repo's `main` has the
  code; the holding branch in KVG_Standards is gone) but the note itself
  was never deleted. Removed directly, no PR needed for a file whose own
  content told us to remove it.
- **No pipeline category fits, per `CLAUDE.md`'s "New tech stacks" process
  — needs a human decision before any gaps get filled.** Existing
  categories are all either a shipped GUI app (Python/PyInstaller, Flet,
  Electron, Wails), a Go web app, or a library. radbot is none of those: no
  GUI, no web server, and — unlike a library — it does have a real runtime
  surface (a CLI that drives actual hardware). Its `ci.yml` is entirely
  self-contained (no KVG_Standards reusable workflow calls), and it has no
  LICENSE file, no TODO.md, no VERSION_BUMP.md, no logo/branding, and no
  update-check — but none of those are being called out as violations yet,
  because there's no approved standard for this shape of repo to violate.
  Per `CLAUDE.md`: design the standard (does a headless Pi-deployed Python
  project need a release/CI workflow at all, or just CI gates as it has
  now? does licensing/AGPL-3.0 apply the same way? is there a "no update-
  check, deployed by hand to the robot" precedent like KVGauge's N/A?),
  get it approved, then wire it in — not something to paper over locally
  or mechanically fix in this pass.
- One thing worth a human's attention independent of the above:
  `pyproject.toml`'s `sim` extra pins `httpx2>=0.28` alongside `fastapi`/
  `uvicorn` — `httpx2` is an unusual package name next to those (`fastapi`/
  `uvicorn` typically pull in plain `httpx`); worth confirming that's
  intentional and not a typo before it ships.
- **2026-09-28 re-audit**: no new commits since 2026-08-17 — skipped per
  the standing "only re-check repos with recent activity" rule; the
  category decision above is still open.

### hArdpoInt
- **New repo, discovered 2026-09-28** (created 2026-09-20). A standalone
  Electron app — a local AI services dashboard (start/stop/monitor local
  AI services like Ollama/Chatterbox/ComfyUI, GPU/CPU process monitoring)
  that exposes a loopback HTTP API so other apps can iframe-embed its UI.
  Ported out of a nested scaffold that originally lived inside
  kvgenius/RolePlaymate. Stack: Electron + Vite + React + TypeScript,
  default branch `main`. Added to the scope matrix above as an Electron
  GUI app, same category as Sweeper/TrackDraft/RolePlaymate/FileShuttle/
  Bracketeer.
- First-pass full audit (no prior REPO_SCOPE.md history to lean on):
  - [x] Licensing: compliant. `LICENSE` = AGPL-3.0, matches
    `package.json`. Dependencies checked individually (`npm view <pkg>
    license`): react/react-dom/vite/electron-builder/electron-updater/
    wait-on/concurrently = MIT, sharp/typescript = Apache-2.0. No
    GPL-2.0-only or non-commercial deps.
  - [x] Theming: compliant. `src/renderer/themes.css` vendored via
    `scripts/update-visual-assault-css.sh`, pinned `v0.2.0` (current tag,
    not `@main`).
  - [x] Release/CI: compliant. Both `auto-release.yml` and
    `cut-release.yml` present, both call `release-electron.yml@main`.
    `VERSION_BUMP.md` present with real dated entries.
  - [x] Update-check: compliant. `electron-updater` wired in
    `src/main/main.ts` — silent launch check plus an in-app "Check for
    Updates…" Help-menu item.
  - [x] Windows installer: inherited via `release-electron.yml`/
    electron-builder, nothing repo-local to check.
  - [x] Logo & branding: compliant, every surface verified —
    `assets/logo.png` source mark, `scripts/generate-icons.js` (sharp)
    generates `build/icon.png` (installer), `assets/icon.png` (in-app
    window icon via `BrowserWindow({icon})`), `public/logo.png` (in-app UI,
    `Layout.tsx`); README has the logo before the H1; `package.json`'s
    `build.icon` set for the packaged binary.
  - [x] Release notes: compliant by inheritance via
    `release-electron.yml@main`'s patch job.
  - [x] TODO.md: present, correctly scoped as product backlog.
  - [x] Docs → KVG_Standards: compliant. README.md, CLAUDE.md, and a
    repo-local `REPO_SCOPE.md` all explicitly state the repo follows
    KVG_Standards as a whole.
  - N/A: SQLite database location — no SQLite anywhere; persistence is a
    single JSON config file (`app-config.json` in Electron `userData`)
    holding mount configs only, stateless/config-only, no relocate/adopt/
    reset UI needed.
  - [x] **Electron application menu — violation, fixed.**
    `Menu.setApplicationMenu` was already used with a minimal View+Help
    template (no File/Edit/Window) — good — but (a) dropping the Edit menu
    had no `context-menu` handler, so cut/copy/paste/select-all were
    unreachable anywhere in the app; (b) `reload`/`forceReload`/
    `toggleDevTools` were not gated behind `!app.isPackaged` and would ship
    in production builds. Both fixed —
    [PR #1](https://github.com/kvgenius/hArdpoInt/pull/1) (draft, branch
    `audit/electron-menu-context-menu`), mirroring RolePlaymate's
    `setupApplicationMenu`/`attachContextMenu` reference. `npm run
    typecheck` verified clean.
  - [ ] **Needs a human decision**: Electron version — pinned `^35.7.5`
    (correct caret-range form) vs. current upstream `44.4.5`, ~9 majors
    behind already at creation. Per `electron-versioning.md` this needs its
    own dedicated PR with a real test pass, not a version-string edit — not
    attempted here.

### Bracketeer
- **Created 2026-09-13** at [kvgenius/Bracketeer](https://github.com/kvgenius/Bracketeer)
  (this doc recorded it as planned ahead of repo creation; now scaffolded
  and largely built). A Roth IRA conversion planner for households
  approaching or entering retirement — full year-by-year projection of a
  household's federal + Minnesota tax, IRMAA, and Social Security
  taxation under user-controlled conversion amounts. Calculates only,
  does not recommend or optimize, in v1. Not distributed to the general
  public; may be public on GitHub but not advertised.
- **Category: Electron GUI** — fits the existing category cleanly, no new
  standard was needed. `auto-release.yml` + `cut-release.yml` calling
  `release-electron.yml`, `VERSION_BUMP.md`, `electron-updater` (following
  Sweeper's `src/main/main.ts`), VisualAssault `themes.css` vendored @
  `v0.2.0`, AGPL-3.0 `LICENSE`, SQLite via Sweeper's `src/main/dbLocation.ts`
  pattern (scenarios stored locally, user-relocatable via the same
  get/browseExisting/browseNew/set/resetToDefault IPC shape), and
  `TODO.md`/`README.md`/`CLAUDE.md` all pointing back to KVG_Standards.
- **Logo & branding gap, deliberate and tracked** (as of 2026-09-13; the
  2026-10-05 1.0-readiness pass found `assets/logo.png` now exists on
  `main` — the matrix cell above is not yet re-verified): no `assets/logo.png`
  at the time, per explicit direction to defer it. `scripts/generate-icons.js` is
  in place and every consuming surface (window icon, in-app usage,
  packaged-binary icon) is already wired to read from it the moment a
  source mark is added — same "TBD, not silently skipped" treatment as
  other repos' outstanding logo gaps elsewhere in this doc.
- **Release notes**: inherited automatically from `release-electron.yml`
  (its `gh api` PATCH step already carries `body`/`generate_release_notes`)
  — nothing for the app repo to do, same as every other consumer of that
  reusable workflow.
- Substantial engine work beyond standards compliance: a federal +
  Minnesota tax engine (70 tests passing, including one hand-computed
  end-to-end scenario), a year-by-year projection with the "widow's
  penalty" filing-status switch modeled explicitly, and a marginal-rate
  analyzer computed by finite difference on the real engine. Tax figures
  are 2025 estimates not yet verified against MN DOR/IRS publications —
  see the repo's own `TODO.md`, not a KVG_Standards concern.

## 1.0 readiness — first evaluation (2026-10-05)

First pass against [`app-1-0-readiness.md`](app-1-0-readiness.md), run
when the standard was written. **Partial, not a full audit:** only M2 (age)
and the presence of a test-running CI workflow (M4) were checked directly
against GitHub; the rest of the "known gaps" column is carried over from
this file's own matrix and notes, not re-verified; M3, M5, M6 (beyond a
`TODO.md` read), M7, and all attested gates were not evaluated. Since no
repo has a `READINESS.md` yet, **A1–A5 fail for every app, so none can be
`READY-FOR-1.0` regardless of the rest** — the table shows how far each is
from the mechanical gates, not a final score.

Out of scope (`N/A`): card-judge, timeline-trivia (web apps),
gameshell-framework (library), radbot (no approved category).

| App | Latest | Verdict | Age (M2 needs 90d) | Test-running CI (M4) | Known gaps |
|---|---|---|---|---|---|
| KVGrainy | v1.0.12 | PREMATURE-1.0 | 63d — reaches 90d on 2026-11-01 | No CI workflow found | Closest to ready: last audit was clean, default-branch runs all green. Missing test CI and age. |
| Sweeper | v1.0.56 | PREMATURE-1.0 | 68d | None; no test files found by file-name heuristic | Default Electron menu; Electron 28; `sql.js` data store |
| KVGroove | v0.0.7 | PRE-1.0 | 304d (only app past 90d) | No CI workflow found | No logo; 2 of the last 4 default-branch runs failed |
| gameshell-deploy | v0.1.30 | PRE-1.0 | 75d | No CI workflow found | No logo; default branch is `migration/control-plane-scripts`, not `main` |
| KVG_Converter | v0.0.3 | PRE-1.0 | 61d | No CI workflow found | No logo; theming/updater never exercised on a real display |
| KVGenius | v0.0.59 | PRE-1.0 | 61d | No CI workflow found (has a `test` script) | No logo; unresolved "Needs real-world verification" in `TODO.md` (M6) |
| KVGauge | v0.0.2 | PRE-1.0 | 61d | Not checked | Theming scope decision still open |
| airport | v0.0.4 | PRE-1.0 | 57d | Not checked | Theming/icon-gen not covered for Godot |
| TrackDraft | v0.0.9 | PRE-1.0 | 59d | No CI workflow found | Default Electron menu; Electron 28 |
| RolePlaymate | v0.0.48 | PRE-1.0 | 49d | Has `ci.yml` (contents not inspected); 2 of the last 8 runs failed | No logo; Electron 35 |
| FileShuttle | v0.0.25 | PRE-1.0 | 47d | No CI workflow found | Default Electron menu (tray menu only) |
| KVG_RGB | v0.3.2 | PRE-1.0 | 41d | No CI workflow found | No logo |
| Bracketeer | v0.0.9 | PRE-1.0 | 22d | Has `ci.yml` (contents not inspected); `vitest` configured | Electron 28 |

Things this pass surfaced that aren't 1.0 gates themselves:

- **`REPO_SCOPE.md` is stale for KVGenius:** the matrix still lists it as a
  Flet GUI, but its `package.json` is Electron (`^44.4.3`) now — the
  category cell, and likely the update-check/theming/logo cells, need a
  re-audit.
- **`REPO_SCOPE.md`'s logo cell is stale for Bracketeer:** it says TBD, but
  `assets/logo.png` exists on `main`.
- **No shared workflow runs tests.** Every release workflow builds and
  publishes without a test step, and the only reusable CI workflow is
  `ci-go.yml`. A shared `ci-node.yml`/`ci-python.yml` would let M4 be
  satisfied by one `uses:` line; that's a separate shared-API design, not
  part of this standard.
- **The routine that audits this is not in this repo** (it's a Claude
  routine) and, per the tooling note at the top of this file, may lack
  Actions/Dependabot/issues access. M4, M5, and M7 are the gates most
  likely to be reported `NOT COMPUTABLE`.

## Windows installer (new standard, 2026-09-01)

`release-python-gui.yml`, `release-go-gui.yml`, and `release-flet.yml` now
wrap their Windows build in a proper `Setup.exe` via a new shared
`windows-installer` composite action (Inno Setup) — see README.md's
"Windows installer" section for the mechanics. No matrix column added for
this: unlike the other standards above, it isn't a per-repo customization —
every current consumer of those three workflows (KVGrainy, KVGroove,
KVG_Converter, KVG_RGB, gameshell-deploy, KVGenius) inherits it automatically
on its next release, since the workflows are called by tag (`@main`) and the
installer step lives inside them. Nothing to change in any of those repos.
Electron consumers (Sweeper, TrackDraft, RolePlaymate) already ship a real
installer via `electron-builder`, unaffected. Godot (`airport`) and the
Stream Deck plugin (`KVGauge`) are deliberately excluded, same rationale as
their existing theming/icon-gen exceptions.

**2026-09-28 note:** KVGenius's Flet→Electron rewrite moves it out of this
paragraph's "inherits Windows installer automatically" list (that was a
Flet-era fact) and into the "Electron ships via electron-builder" bucket
with Sweeper/TrackDraft/RolePlaymate/FileShuttle/Bracketeer/hArdpoInt —
unaffected either way, just noting the list above is now stale for KVGenius
specifically.

## Open questions (theming)

1. Should the CSS re-vendor script (`gameshell-framework/scripts/update-visual-assault-css.sh`)
   move into `KVG_Standards` as a shared, parameterized script (taking a
   target file path as an argument) instead of living per-repo? Sweeper and
   gameshell-deploy's `gui/frontend` would both want it too.
2. KVGauge theming scope decision (see above).

## Open questions (KVG_RGB)

1. **Resolved 2026-08-15** — [KVG_Standards #8](https://github.com/kvgenius/KVG_Standards/pull/8)
   corrected the `app-standards` skill's mischaracterization of KVG_RGB as
   a superseded theme dependency; it's now documented as the unrelated
   OpenRGB lighting-device controller it actually is.
2. **Effectively resolved by the repo itself, needs a human sign-off to
   close formally.** The `pywebview-desktop-app` merge (2026-08-15, see the
   2026-08-17 re-audit above) turned KVG_RGB into a native-windowed desktop
   app (pywebview + PyInstaller, entry point `kvg_rgb/gui.py`) with Flask
   demoted to an embedded content layer — and wired it to
   `release-python-gui.yml`, the same reusable workflow the other
   Python/PyInstaller GUI repos use. Per `CLAUDE.md`'s "New tech stacks"
   process, a human still needs to explicitly approve reclassifying
   KVG_RGB's category from "no pipeline fits" to Python/PyInstaller GUI —
   but there's no longer a real design gap blocking it; the shape already
   matches the existing category's conventions. Once approved, the scope
   matrix's Category cell above should drop the "see below" hedge.
3. **Resolved.** Repo is confirmed active — the pywebview merge was a
   substantial commit landing the day after the prior audit flagged the
   ~10-month gap.

## Open questions (Electron version)

1. **New, 2026-09-28.** Three Electron repos now have an explicitly flagged
   major-version gap needing a dedicated upgrade PR (not bundled with other
   fixes, per `electron-versioning.md`): Sweeper (`^28.0.0` → current
   `44.4.5`), RolePlaymate (`^35.7.5` → `44.4.5`), and the brand-new
   hArdpoInt (`^35.7.5` at creation — already ~9 majors behind). TrackDraft
   and Bracketeer were flagged on Electron 28 as of the 2026-09-14 audit
   and haven't been re-checked this pass (no new commits). Worth a human
   deciding whether to schedule a coordinated upgrade effort across all of
   these rather than handling each ad hoc as its own re-audit turns it up.

## Claude Code plugins

### Shipwatch
- **New repo, 2026-10-05**, the first Claude Code plugin/mod under the standards. Version-less
  (commit-as-version), single-plugin marketplace, `ci.yml` + `auto-release.yml` +
  `cut-release.yml` calling the new `ci-claude-plugin.yml` / `release-claude-plugin.yml`,
  `VERSION_BUMP.md`, `TODO.md`, AGPL-3.0, README states it follows KVG_Standards.
- Not applicable by category: theming, installer, update-check, DB location, Electron items,
  logo placement.

## Static sites

### directory-engine
- **New repo, 2026-10-13**, the engine behind niche directory sites; private. Go module, `ci.yml`
  calling `ci-go.yml` with `run_tests: true` (the new optional input), `cut-tag.yml` for semver
  tags, AGPL-3.0 (deps: `yaml.v3`, `x/text`, both compatible), `TODO.md`, docs state it follows
  KVG_Standards.
- Not applicable by category: theming package (the engine's visitor-selectable themes (light, dark, neon) instead, see the
  "Theming (decision to confirm)" section of `static-sites.md`), update-check, installer,
  Electron items, DB location, logo generation, release notes, 1.0 readiness.
- Open: reusable build/publish workflow for niche repos (engine is private, so it needs a
  cross-repo token design), and the first `cut-tag.yml` run so niches can pin a tag.

## Cloudflare Workers

### RecipeConnector
- **Onboarded 2026-11-08** ([kvgenius/RecipeConnector](https://github.com/kvgenius/RecipeConnector), private, AGPL-3.0): an MCP
  server on a Cloudflare Worker (free plan) that lets Claude voice chat read, search and save recipes in the public
  `kvgenius/recipes` repo. First app on the new category, [`cloudflare-workers.md`](cloudflare-workers.md), with
  `deploy-cloudflare-worker.yml` and `templates/deploy-cloudflare-worker.yml`. Design added at the owner's request; still wants
  the owner's sign-off per `CLAUDE.md`'s "New tech stacks" process.
- Applies: CI/deploy via the shared workflow, licensing (`LICENSE` added), `TODO.md`, docs state it follows KVG_Standards.
- Not applicable by category: theming, update-check, installer, Electron items, DB location, logo placement, release notes,
  `auto-release.yml`/`cut-release.yml`/`VERSION_BUMP.md` (no release artifact), 1.0 readiness.
- Unverified: the shared workflow's first real run (the repo's previous local workflow was verified by a manual deploy).

## .NET / Avalonia desktop apps

### KVGuzzler
- **New repo, 2026-10-18** ([kvgenius/KVGuzzler](https://github.com/kvgenius/KVGuzzler), created empty, public): a
  cross-platform (Windows + Linux) PC power-consumption monitor and electricity-cost estimator, and the first app on the
  new Avalonia/.NET stack. The stack was designed and approved first, per `CLAUDE.md`'s "New tech stacks" process:
  [`dotnet-avalonia.md`](dotnet-avalonia.md), `release-avalonia.yml`, `ci-dotnet.yml`,
  `packages/dotnet/KvgDbLocation`, and VisualAssault's `packages/avalonia` (`v0.3.0`).
- Not yet scaffolded: the repo is empty. It still needs the standard files (`LICENSE`, `README.md`/`CLAUDE.md`
  pointing here, `TODO.md`, `VERSION_BUMP.md`, `auto-release.yml` + `cut-release.yml`, `ci.yml`) and the wiring in
  `dotnet-avalonia.md`.
- [ ] **Needs a human decision**: logo & branding - real artwork for `assets/logo.png`; do not fabricate one.
- The repo is **public** (checked 2026-10-18), which Velopack self-update needs: the updater reads the releases without a
  token, and a token cannot safely ship inside the app. Making it private later would break updates. See
  `dotnet-avalonia.md`.
- [ ] VisualAssault's `v0.3.0` tag still has to be created (the Avalonia package is merged on `main`, commit `7de3267`, but
  the session that merged it could not push tags). `scripts/update-visual-assault-avalonia.sh v0.3.0` fails until it exists.
- [ ] The Windows leg of `release-avalonia.yml`, `vpk upload` for the second platform, and self-update end to end are
  unverified until the first real release (listed in `dotnet-avalonia.md`).
- **Exception granted 2026-10-18** (owner decision): KVGuzzler installs **per-machine with an admin prompt** and ships a
  background **collector Windows service**, so power is recorded when nobody is logged in; history lives in
  `%ProgramData%\KVGuzzler`. This is specific to this app and recorded in `dotnet-avalonia.md` ("Exception: per-machine
  install"). Not an audit violation. Unverified until the first Windows release.

### Playtime-ROI
- **New repo, 2026-11-15** ([kvgenius/Playtime-ROI](https://github.com/kvgenius/Playtime-ROI), public, AGPL-3.0): Electron app showing cost-per-hour for a Steam library. First-pass audit 2026-11-16: compliant on theming, licensing, update-check, menu, DB location, release CI and TODO/VERSION_BUMP; only gap is the missing `assets/logo.png` (documented in its `TODO.md`).

## Python desktop app with a headless script and a .deb

### SoSmartButNeverPunctual
- **New repo, 2026-10-21** ([kvgenius/SoSmartButNeverPunctual](https://github.com/kvgenius/SoSmartButNeverPunctual), public,
  AGPL-3.0): keeps Samsung appliance clocks in sync through SmartThings. A Tkinter/PyInstaller desktop app
  (`release-python-gui.yml`, VisualAssault `v0.3.0`, `kvg_updater` pinned `@main`, logo/icons generated from
  `assets/logo.png`) over a standard-library-only headless script, `punctual.py`, which also runs on Linux
  servers from cron.
- First consumer of [`deb-packaging.md`](deb-packaging.md) / `release-deb.yml` (design approved by the owner
  2026-10-27): the `.deb` packages `punctual.py` from the same tag as the desktop build.
- Known: the shared Windows installer is `perMachine`, so the in-app updater needs admin (owner accepted this,
  recorded in the repo's `TODO.md`); the unsigned PyInstaller exe was quarantined once by Microsoft Defender as
  `Trojan:Win32/Bearfoos.A!ml` (a machine-learning false positive on an unsigned onefile build). Signing or a
  `--onedir` build would be a change to `release-python-gui.yml`, not to the app repo.

## Debian-package tools

### Netwatch
- **Added 2026-11-18** ([kvgenius/Netwatch](https://github.com/kvgenius/Netwatch), **private** by the owner's choice,
  AGPL-3.0): per-minute connection checks (ping, DNS, TCP push-port, HTTPS) and a 2-hourly speed test, run by
  systemd timers as a `netwatch` user, plus a `netwatch-report` command. Shell scripts, no GUI, no pip dependencies.
- Category: scripts + systemd + `.deb`, the system-package shape of [`deb-packaging.md`](deb-packaging.md)
  (`release-deb.yml` extended with `install_map`, `symlinks`, `conffiles`, `scripts_dir`, `version_plain_file`).
  Both `auto-release.yml` and `cut-release.yml` (tag job, then the `deb` job, which creates the Release), plus a
  `VERSION_BUMP.md`, a `ci.yml` (shellcheck, `tests/run.sh`, and the package built with `publish: false` then
  installed, upgraded over an old `install.sh` box, removed and purged), `TODO.md`, AGPL-3.0 `LICENSE`, and a README
  that states it follows KVG_Standards.
- N/A by design: theming, logo, update-check (apt upgrades it), installer, application menu, DB location (CSV logs),
  1.0 readiness (not a desktop GUI app).
- Known: the repo is private, so the box cannot download a release asset itself; the `.deb` goes
  `gh release download` on the PC, `scp`, `apt install` (documented in its README). The shared `.deb` has no long
  description or changelog (`lintian` errors `extended-description-is-empty`, `no-changelog`), same as
  SoSmartButNeverPunctual's. Not yet run on Debian 13 or on the house server (see its `TODO.md`).

## Server infrastructure (no category yet)

### Holocron
- **Added 2026-11-23** ([kvgenius/Holocron](https://github.com/kvgenius/Holocron), created 2026-11-17, AGPL-3.0): the rebuild
  kit for the house server `holocron` (Debian 13): `bootstrap.sh`, systemd units, Samba config, Docker Compose for
  Immich / shared MariaDB / Uptime Kuma, `scripts/check.sh` drift check, and the `RESTORE.md` runbook. No app, no releases.
- Category: **none yet**. No KVG_Standards category covers a server infrastructure/config repo (closest is Netwatch's
  scripts + systemd shape, minus the `.deb`), so it is audited against the all-repo rules only.
- Applies: AGPL-3.0 `LICENSE`; secrets (the `.env.example` files hold placeholders only, and the real `.env` files are generated on the box
  with mode 0600; the repo had **no `.gitignore` at all**, and the standard lines are added in
  [PR #14](https://github.com/kvgenius/Holocron/pull/14), draft); `TODO.md`; README states it follows KVG_Standards (also #14);
  repo-local `ci.yml` (bash -n, ShellCheck, testparm, systemd-analyze verify, heartbeat test, compose config).
- N/A by design: theming, logo, update-check, installer, application menu, DB location, release notes, `VERSION_BUMP.md`,
  tests-at-release (no release workflow), 1.0 readiness (not versioned or released).
- Open question for the owner: whether to standardize a "server infrastructure" category (e.g. a shared
  ShellCheck/compose-config CI workflow). Possible improvement, not a violation: CI parses only the Uptime Kuma compose
  file; Immich and MariaDB could be parsed too with `--env-file services/<x>/.env.example`.

## Weekly audit — 2026-11-23

Re-audited the repos with default-branch commits since 2026-11-16 (plus newly created Holocron), mainly against this
week's new rules (`secrets.md` `.gitignore` baseline, `test_command` at release). All PRs are drafts.

- **ColorBookForge** — secrets `.gitignore` lines ([PR #3](https://github.com/kvgenius/ColorBookForge/pull/3)). Otherwise compliant; no user-entered keys yet (a future backend key would need the Python `keyring` helper standardized here first).
- **Holocron** — new; see its section above ([PR #14](https://github.com/kvgenius/Holocron/pull/14)).
- **KVGenius** — `test_command: node node_modules/ffmpeg-static/install.js && npm test` (529 tests; ffmpeg needed because the release installs with `--ignore-scripts`) and secrets `.gitignore` lines ([PR #184](https://github.com/kvgenius/KVGenius/pull/184)). The 1.0 table's "No CI workflow found" is stale: `ci.yml` runs typecheck + `npm test`. Owner question: the app-generated loopback API token sits in plain text in `userData/app-config.json` (not 0600); `secrets.md` only covers user-entered keys.
- **KVGuzzler** — secrets `.gitignore` lines; the known OpenEI/carbon key gap recorded in its `TODO.md` ([PR #198](https://github.com/kvgenius/KVGuzzler/pull/198)). Its section here is stale ("Not yet scaffolded"): the repo is fully scaffolded and now also holds `server/` (Go), `web/`, `contract/` and the `shell/` Electron viewer, released by a local `release-viewer.yml` (`viewer-vX.Y.Z`) pending a tag-prefix option in `release-electron.yml`.
- **Netwatch** — secrets `.gitignore` lines ([PR #4](https://github.com/kvgenius/Netwatch/pull/4)). Open: `release-deb.yml` has no `test_command` input, so releases don't run `tests/run.sh` (shared-workflow change, needs owner approval); `/etc/netwatch.conf` is 0644 while `HEARTBEAT_URL` may carry a token (owner: 0640 vs. the README's documented "use a token you can expose").
- **Sweeper** — secrets `.gitignore` lines and `test_command: npm test` (22 tests) ([PR #70](https://github.com/kvgenius/Sweeper/pull/70)). Electron 28 still on deliberate hold.
- **card-judge** — secrets `.gitignore` lines and a new `TODO.md` ([PR #18](https://github.com/kvgenius/card-judge/pull/18)). **`main` is an upstream mirror again** (PR #17, synced to upstream v1.29.3+); the gameshell-framework port lives only on `f-framework-breakout` (PR #12, "DO NOT MERGE"). On `main` the theming/CI cells in the matrix don't hold (upstream palette, no `ci.yml`, upstream `release.yml`/`version_bump.sh`). Owner decision: do the standards apply to `main` or only to the framework branch?
- **gameshell-deploy** — secrets `.gitignore` lines and `test_command` running `go vet`/`go test` on all packages but the Wails root (its `go:embed` needs a built frontend) ([PR #31](https://github.com/kvgenius/gameshell-deploy/pull/31)). New `holocron` deploy target reviewed: names-only, compliant. Default branch is now `main`; references to `migration/control-plane-scripts` here are stale.
- **"Automatically delete head branches"** — still not checked: this run also had no `gh` access to repo settings (see the tooling note at the top).

## Go services shipped as a .deb

### kvg-mcp-gateway
- **Added 2026-11-28** ([kvgenius/kvg-mcp-gateway](https://github.com/kvgenius/kvg-mcp-gateway), AGPL-3.0): the Holocron's remote MCP
  gateway, so Claude on the owner's phone can reach the house server's apps (Holocron status, KVGuzzler, game
  health, and File Shuttle's own MCP server as a passthrough) through one door. Go, one static binary.
- Category: Go service `.deb` ([`go-service-deb.md`](go-service-deb.md), first consumer of `release-go-deb.yml`),
  under that standard's remote MCP gateway rules: Cloudflare Tunnel + Access with the pass re-checked in the gateway
  (GitHub OAuth fallback built in, off by default), allow list, read-only by default, prepare/confirm for anything
  that changes something, call log, rate and size limits. Sweeper is refused by the settings check.
- Both `auto-release.yml` and `cut-release.yml`, `ci.yml` (`ci-go.yml` with tests, plus the package built with
  `publish: false`), `VERSION_BUMP.md`, `TODO.md`, AGPL-3.0 `LICENSE`, `.gitignore` with the secrets entries.
- N/A by design: theming, logo, update-check (apt upgrades it), installer, application menu, DB location (no
  database; a JSON-lines call log in `/var/lib/kvg-mcp-gateway`), 1.0 readiness (not a desktop GUI app).
- Known: not live yet. The domain is not picked, so `public_host` and the Access settings are empty and the packaged
  service stays stopped until they are filled in. Not yet installed on the Holocron.
