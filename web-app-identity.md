# Web app identity (home-screen icon, manifest, favicon)

Every app that serves a web page a person opens in a browser or adds to a phone home screen (a hub, a
dashboard, a settings page, a game lobby) ships a **web identity**. This includes headless/server builds and
Electron apps with a web mode. Without it, iOS shows a grey letter tile (or a screenshot) instead of the app's
icon, and the browser tab shows nothing. Origin: FileShuttle's hub was added to an iPhone home screen with no icon.

**Does not apply** to: desktop-only UIs that are never served over HTTP (Electron renderers, Wails, Avalonia,
Tkinter/Flet/pywebview windows), loopback-only helper servers that serve no page (APIs, media, OAuth callbacks),
Stream Deck property inspectors, libraries, MCP servers, and Godot games without a web export. Say "N/A, no web UI"
in the repo's `REPO_SCOPE.md` row rather than leaving it blank.

## The rules

1. **`apple-touch-icon`**: a 180x180 PNG with **no transparency** (solid background, artwork centred with padding;
   iOS fills alpha with black), linked from the page `<head>`.
2. **Web app manifest** `manifest.webmanifest`, linked from the head, with `name`, `short_name`, `start_url`,
   `display: "standalone"`, `background_color`, `theme_color`, icons at 192x192 and 512x512 plus a 512x512
   `maskable` icon with safe-zone padding (artwork inside the central ~60%).
3. **Favicon**: `favicon.ico` (16/32/48) and/or `<link rel="icon">` to a PNG.
4. **iOS/Android meta tags**: `apple-mobile-web-app-capable` and `mobile-web-app-capable`,
   `apple-mobile-web-app-title` (= the app name), `apple-mobile-web-app-status-bar-style`, `theme-color`, and a
   correct `viewport` (`width=device-width, initial-scale=1`).
5. **One name**: the `<title>` prefix, manifest `name`/`short_name` and `apple-mobile-web-app-title` agree.
6. **Generated, not drawn**: every file comes from the app's single `assets/logo.png` (see the logo & branding
   section of the `app-standards` skill) by the repo's icon script (`npm run icons`), so sizes never drift. The
   outputs are committed or built in CI. They are served **without sign-in**: exempt exactly these static paths
   from any auth gate (`/manifest.webmanifest`, `/apple-touch-icon.png`, `/favicon.ico`, `/icons/*`), nothing else.
   iOS fetches the icon itself, without the page's cookies; behind a login it receives the login page, not a PNG.
7. **A test** that the head links resolve (including when signed out), the PNG sizes are right, and the
   apple-touch-icon has no alpha (`sharp(...).metadata().hasAlpha === false`, or all alpha = 255).
8. **iOS behaviour to remember**: a shortcut already on the home screen never refreshes its icon. After any icon
   change, remove the shortcut and add it again (Share, Add to Home Screen).

## Snippet

```html
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>App Name</title>
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/icons/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#081d46">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="App Name">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
```

```json
{
  "name": "App Name",
  "short_name": "App",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "background_color": "#081d46",
  "theme_color": "#081d46",
  "icons": [
    { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png" },
    { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png" },
    { "src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
```

## Generating the files and the test (templates, tested)

Copy both from [`templates/web-app-identity/`](templates/web-app-identity) into the app's `scripts/` and add npm scripts:

- `generate-web-icons.js`: Node + `sharp`. Reads `assets/logo.png`, writes `apple-touch-icon.png` (180, flattened onto the
  brand colour, 3 channels so no alpha), `icons/icon-192.png`, `icon-512.png`, `icon-maskable-512.png` (artwork inside the
  safe zone), `icons/favicon-32.png`, a multi-size `favicon.ico` (PNG-in-ICO) and `manifest.webmanifest`, into `--out`
  (default `public/`, the folder the server serves as root). Flags: `--logo`, `--out`, `--bg "#rrggbb"`, `--name`, `--short`.
  Run it from the repo's `npm run icons`, or fold it into the existing `scripts/generate-icons.js`.
- `web-app-identity.test.js`: `node --test`; checks the head links exist, the apple-touch-icon is 180x180 with
  `hasAlpha === false`, the manifest fields and the 192/512/maskable icons at their sizes, the favicon, the iOS meta tags
  and that `apple-mobile-web-app-title` equals the manifest name. `WEB_ROOT` and `HEAD_HTML` point it at the served folder and the page
  with the head. The "served without sign-in" rule is tested in the app's own server tests (request the links with no
  session, expect 200).

Both were run against FileShuttle's logo on 2026-11-29 (5/5 tests pass). For Python apps use the same sizes with Pillow
(`Image.new('RGB', ...)` and paste the logo, which keeps the result opaque).

## Stacks

- **Electron with a web mode** (FileShuttle hub, hArdpoInt): the files live in the renderer's `public/` and the
  built-in HTTP server must serve them before its auth check. The desktop window itself needs none of this.
- **Go with embedded UI** (KVGuzzler `web/public/`, game apps via the shared `gameshell-framework` base template):
  put the files where the build copies them into the served root; for the framework, add the head tags once in
  `base.html` and each game app supplies its own icon files.
- **Flask / FastAPI / PowerShell servers** (KVG_RGB, radbot, wf2s): serve the files from the static folder and add
  explicit routes for `/apple-touch-icon.png`, `/favicon.ico`, `/manifest.webmanifest`; generate with Pillow or the
  same `sharp` command in a small Node script.
- **Static sites / Astro** (KVGrainy `web/`): `public/`.
- **Avalonia/.NET, Wails, Tkinter, Flet, Godot**: no web UI, standard does not apply. If a .NET service serves a
  page (for example a Kestrel dashboard), it follows the server rules above.

## 1.0 readiness

No new gate: a web app missing this is an open `app-standards` violation, which fails **M1**.

## Audit, 2026-11-29 (read-only, GitHub `main` as of today)

Items: 1 apple-touch-icon opaque 180, 2 manifest + 192/512/maskable, 3 favicon, 4 iOS meta tags, 5 consistent
name, 6 generated from `assets/logo.png` and served without sign-in, 7 test, 8 documented re-add note.
"Missing" means absent on `main`; open PRs are noted but not counted.

| App | Web UI? | Present | Missing | Where it goes |
|---|---|---|---|---|
| FileShuttle | Yes: hub/remote web mode (`src/main/remote/server.ts` serves the built renderer) | viewport, title; logo source `assets/logo.png` | 1-4, 6 (icon files and exemption), 7, 8. **PR #46 (`claude/ios-icon`) is open and covers this** | `index.html`, `public/`, `scripts/generate-icons.js`, static allow-list in `server.ts` |
| KVGuzzler (housed) | Yes: house dashboard, Go-embedded `web/` | viewport, `color-scheme`, title | 1-4, 6, 7, 8; no logo yet (`assets/` is a README only) | `web/index.html`, `web/public/`, `scripts`, `server/internal/webui` |
| Shipwatch (server) | Yes: report page on the box (`server/src/service.ts`, `src/core/report.ts`) | viewport, title | 1-4, 6, 7; the loading page has no viewport | `src/core/report.ts` head, `server/src/service.ts` static routes, `assets/logo.png` |
| KVGrainy `web/` | Yes: Astro web app | 1 (180x180, fully opaque), 3 partly (32px PNG link, no `.ico`), viewport, title | 2, 3 (`.ico`), 4, 6 (not generated by the icon script), 7 | `web/src/layouts/Page.astro`, `web/public/` |
| KVG_RGB | Yes: Flask UI (loopback, opened in a browser window) | 3 partly (`logo.png` as icon), viewport, title | 1, 2, 3 (`.ico`), 4, 6, 7 | `kvg_rgb/templates/index.html`, `kvg_rgb/static/`, `web.py` routes |
| radbot | Yes: FastAPI UI (`radbot/ui/static/index.html`), reached from a phone on the Pi | viewport, title ("RAD") | 1-4, 6, 7; no logo source | `radbot/ui/static/`, `server.py` routes |
| wf2s | Yes: settings UI + login page served by `scripts/ui.ps1` | viewport, title | 1-4, 6, 7; no logo source; login page needs the same head | `ui/index.html`, `ui/login.html`, route table in `scripts/ui.ps1` |
| card-judge | Yes: Go game web app (phones) | 3 (`/static/images/favicon.png`, 256px, has alpha) | 1, 2, 4, 6, 7 | `src/static/images/`, base template |
| timeline-trivia | Yes: Go game web app (phones) | 3 (same favicon) | 1, 2, 4, 6, 7 | `src/static/images/`, base template |
| gameshell-framework | Yes: shared `base.html` for both games | 3 link only | 1, 2, 4 head tags (fix once here) | `static/html/pages/base.html` |
| hArdpoInt | Borderline: Electron serves its renderer on loopback only (`src/main/apiServer.ts`) | 3 (`logo.png`, 512px) | Only matters if it gains a remote page; then 1, 2, 4, 6, 7 | `index.html`, `public/` |
| Not applicable (no web UI) | Sweeper, TrackDraft, RolePlaymate, Bracketeer, KVGenius (loopback media/API only), KVGauge (Stream Deck), gameshell-deploy (Wails), KVGroove, KVG_Converter, airport, SoSmartButNeverPunctual (OAuth callback only), Netwatch, Holocron, ColorBookForge, kvg-mcp-gateway, RecipeConnector (Worker/MCP), RecipeViewer (README only), VisualAssault (theme library) | | | |

Biggest gaps: KVGuzzler, Shipwatch, FileShuttle (fix already in PR #46), radbot and wf2s (also need a logo), then
the two game apps through `gameshell-framework`. Limits of this audit: file lists and heads were read from GitHub
`main` and local `origin/main`; apps were not run; "no web UI" for Electron apps comes from the absence of any
HTTP server code or page files.
