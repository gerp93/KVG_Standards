# Holocron auto-install (a published release installs itself)

> **Superseded.** Apps now deploy onto the Holocron from GitHub Actions through one self-hosted runner, with
> [`holocron-deploy.md`](holocron-deploy.md) and `.github/workflows/deploy-holocron.yml`. That replaces the 15-minute
> updater timer described below as the way to get an app onto the box. This document, `release-holocron-manifest.yml`
> and `packages/holocron/holocron-updater` stay **only for apps that have not migrated yet**; the migration happens
> after the org-level runner is registered and the repo is in the org (steps in `holocron-deploy.md`). Do not opt a
> new repo in to this updater.

An opt-in standard for apps that run on the Holocron, the always-on home Debian server. When a repo publishes a
GitHub release, the box notices, installs the new `.deb`, checks that the app answers, and puts the previous
version back if it does not. The box reaches out to GitHub over HTTPS; nothing reaches into the house.
Builds on [`deb-packaging.md`](deb-packaging.md), [`go-service-deb.md`](go-service-deb.md) and
[`node-service-deb.md`](node-service-deb.md): read the one that matches the app first. Manual
`sudo apt install ./new.deb` stays the default; this is what a repo opts in to.

The pieces: [`.github/workflows/release-holocron-manifest.yml`](.github/workflows/release-holocron-manifest.yml)
(the repo side) and [`packages/holocron/holocron-updater`](packages/holocron/holocron-updater) (the box side).

## Why pull, not push

The Holocron is reachable only over Tailscale, with nothing open to the internet. A push deploy (CI that connects
to the box) would need a credential for the house stored in GitHub, and a path from GitHub into it. A leaked
workflow secret or a hostile pull request would then be a way in. With a pull model the worst case of a compromised
repo is a bad release that the box's own checks and rollback have to catch. GitHub never holds an address or a key
for the house, and the firewall stays closed.

## Two keys: both are needed

1. **The repo publishes a manifest.** The release carries `holocron.json` (made by the workflow above). A release
   without it is never installed automatically.
2. **The box lists the repo.** The repo and package are in `/etc/holocron-updater/config.json`, which only the
   owner can write on the box.

If either is missing, nothing installs. A repo cannot put itself on the box, and the box never installs from a repo
that did not publish a manifest. Adding the workflow to a repo changes nothing on the box until the owner adds the
config line, and removing the config line stops it at once, whatever the repo does.

## What a release must attach

On the same GitHub Release as the other assets, for the tag `vX.Y.Z`:

| Asset | What |
|---|---|
| `<package>_X.Y.Z_amd64.deb` | From `release-deb.yml`, `release-go-deb.yml` or `release-node-deb.yml`. Exactly one per release |
| `<package>_X.Y.Z_amd64.deb.sha256` | `sha256sum` format, made by the manifest workflow |
| `holocron.json` | The manifest, made by the manifest workflow |

`holocron.json` (schema version 1):

```json
{
  "schema_version": 1,
  "package": "exampleapp",
  "version": "1.2.3",
  "deb": { "asset": "exampleapp_1.2.3_amd64.deb", "sha256": "<64 hex digits>" },
  "health": { "url": "http://127.0.0.1:8080/api/v1/status", "version_field": "server_version", "timeout_seconds": 60 },
  "units": ["exampleapp.service"],
  "snapshot_paths": ["/var/lib/exampleapp"]
}
```

`health`, `units` and `snapshot_paths` are optional (`null` or empty). The version is the tag without the leading
`v`. The workflow builds the JSON with `jq --arg`, so no input is spliced into JSON text, and it validates every
input before writing it. The box validates all of it again, because the workflow is not trusted either.

## What the updater does

A systemd timer runs `holocron_updater.py` every 15 minutes (with a few minutes of jitter) as a oneshot. It takes an
exclusive lock first, and a second run that finds the lock held exits quietly. For each repo in the config that is
not on hold:

1. Ask `api.github.com` for the repo's latest release (latest non-draft, non-prerelease).
2. If the package is not installed, skip it. **The first install is always manual** (below).
3. If the release has no `holocron.json`, skip it (not opted in).
4. Validate the manifest. Skip if the installed version is the same or newer, or if that version already failed once.
5. Make sure a way back exists: the installed version's `.deb` must be in the cache.
6. Download the new `.deb`, verify it, move it into the cache.
7. Snapshot the data paths, if any, with the units stopped.
8. `apt-get install` it, restart the units, run the health check.
9. On any failure, roll back and record the version as failed.
10. Write `status.json`.

Nothing here runs through a shell: every command is an argument list. One repo failing never stops the next.

## Checks before anything is installed

All of these must pass, and each failure is a refusal with a reason in the status file, never a partial install:

- `schema_version` is 1; `package` equals the configured package; `version` equals the tag minus the leading `v`.
- The deb asset name is exactly `<package>_<version>_amd64.deb`.
- The download's SHA-256 equals the manifest's. If the release also has the `.sha256` asset, it must agree with the
  manifest (two independent statements of one value, so a half-edited release is caught).
- `dpkg-deb -f` on the downloaded file reports the same `Package` and `Version`, and `Architecture: amd64`.
- `health.url` is `http://127.0.0.1` or `http://localhost` with an optional port and path, nothing else.
- Unit names match `^[A-Za-z0-9@._-]+\.(service|timer)$`.
- Snapshot paths are absolute paths under `/var/lib/`, with no `..`, and not `dpkg`, `apt`, `systemd` or the
  updater's own folder.
- **A way back exists.** The installed version's `.deb` is in the cache. If it is not (the first run after the
  opt-in, or the cache was cleared), the updater fetches it from the release tagged `v<installed>` (or
  `<installed>`) when that release has the `.deb` and its `.sha256`, and verifies it the same way. If it cannot be
  fetched, the package is **not upgraded**. There is no upgrade without a way back.

The download is written to a `.part` file in the state folder and renamed into place only after it verifies.

## Health check

After install the updater restarts the manifest's units, then requires:

- every listed unit is `active` (`systemctl is-active`), and
- if `health.url` is set, the URL answers HTTP 200 within `timeout_seconds` (polled every 2 seconds), and, if
  `health.version_field` is set, the JSON answer's field of that name equals the new version.

The probe goes to loopback only, ignores proxy settings and does not follow redirects. The version field is what
catches the common failure of a service that is up but still running the old binary. An app with no health URL gets
the unit check only. An app that has neither is installed with no check at all, which this standard does not
recommend.

## Rollback

On a failed install or a failed health check the updater:

1. reinstalls the previous version from the cache with `apt-get install --allow-downgrades`;
2. if a snapshot was taken: stops the units, empties the snapshot paths and unpacks the snapshot over them, and
   starts the units again (otherwise it restarts them);
3. runs the health check again against the old version;
4. records the bad version as **failed** in `status.json`, deletes its cached file, and does not try it again.

A newer release, with a different version, is tried normally. The result is `rolled_back` when the old version
answers again and `failed` when it does not; in that case, and when the previous file is gone, the log says so loudly
and the box is left as it is, for a human. Rollback restores **files and packages, not meaning**: a database migration
the new version already ran is not undone beyond what the optional snapshot covers. An app whose upgrades migrate
data should list its data folder in `snapshot_paths`, or keep migrations backward compatible for one version.

The snapshot is a plain tar of the listed paths, taken with the units stopped so files are consistent, kept only for
the most recent upgrade of each package. It is meant for small data (settings, a SQLite file), not for a media library.

## Holding and pausing

- **One repo:** set `"hold": true` on its entry in `/etc/holocron-updater/config.json`. It is skipped, and the status
  says `skipped:hold`. Set it back to `false` to resume.
- **Everything:** `sudo systemctl stop holocron-updater.timer`.
- **Stop for good:** remove the repo's entry. The repo's own side (the manifest) can stay.
- **Try without installing:** `sudo python3 /usr/local/lib/holocron-updater/holocron_updater.py --dry-run`
  (optionally `--repo owner/name`) checks and downloads but installs, snapshots and rolls back nothing, and writes
  no status.

Manual installs still work and the updater respects them: a version installed by hand that is newer than the
latest release is left alone.

## Status and logs

- `systemctl list-timers holocron-updater.timer` shows the next run.
- `journalctl -u holocron-updater` has the log, including a truncated tail of apt's output for each install.
- `/var/lib/holocron-updater/status.json` has, per package: the installed version, the last check time, the last
  result (`up_to_date`, `upgraded`, `rolled_back`, `failed` or `skipped:<reason>`), the failed versions and the last
  error. It is replaced atomically, so a reader never sees half a file.

Nothing secret is in any of them: error text is cleaned, and the token is never part of a URL or message.

## The GitHub token

Some of the apps' repos are private, so the box needs to read their releases.

- A **fine-grained personal access token**, **Contents: read-only**, limited to **the repos that are opted in**
  (a new opt-in means editing that token's repo list). Nothing else: no write access, no other repos, no account
  permissions. Give it an expiry and put the renewal on the calendar.
- Stored in `/etc/holocron-updater/github-token`, **mode 0600, owned by root**. The updater refuses to run (exit 2)
  if the file is readable by group or others or is not owned by root. The box's secrets vault may write the file.
  If every opted-in repo is public the file can be left out.
- **Never** in a repo, a pull request, a workflow, a log, the status file or an error text (see
  [`secrets.md`](secrets.md)).
- It is sent only to `api.github.com`, as a bearer header. The release-asset download is redirected by GitHub to a
  storage host; the updater **drops the header on any redirect that leaves `api.github.com`** (the standard library
  would keep it) and refuses redirects to anything but https GitHub asset hosts. The API base is a constant in code,
  not a setting, and never comes from a manifest.

The release workflow needs no token of its own beyond the built-in `GITHUB_TOKEN` with `contents: write`. It is
never called with `secrets: inherit`.

## First install stays manual

The updater only **upgrades** packages that are already installed. A new app is installed by hand, once:

```bash
sudo apt install ./exampleapp_1.0.0_amd64.deb
```

then its settings and secrets are filled in (an address, a key, a sign-in), then its repo is added to the updater
config. That keeps unattended code from creating a service that has no configuration or credentials yet, and means a
repo cannot cause a new service to appear on the box. A service that is enabled but deliberately not started until
its config check passes (see `go-service-deb.md`) is restarted by the updater only after it has been through a
manual install and the owner has opted it in.

## Config files on upgrade

An unattended `apt-get install` has no terminal to answer dpkg's "keep your version or take the package's" question,
so the updater passes `-o Dpkg::Options::=--force-confold`: **the box's copy of a conffile always wins**. This is the
rule already written in [`deb-packaging.md`](deb-packaging.md) (keep a conffile's packaged default unchanged between
releases) seen from the other side. A release that needs a changed setting must not rely on the package replacing a
conffile: add the setting in code with a default, or document the manual edit in the release notes. The updater never
edits a conffile.

## Apps that do not ship a .deb yet

Only a package installed by `apt` can be upgraded this way. An app that is deployed by `scp` of a binary, a raw
release binary, a script, or a clone must first adopt the right packaging standard:

- a Go server: [`go-service-deb.md`](go-service-deb.md) (`release-go-deb.yml`), which replaces a hand-copied binary in
  `/usr/local/bin` with a package, a unit and conffiles;
- a Node server: [`node-service-deb.md`](node-service-deb.md);
- a Python or script tool: [`deb-packaging.md`](deb-packaging.md).

The manual-deploy script (build, copy, restart, check the version answers, restore the previous binary on failure)
that such an app has today is the model for the health check and rollback here; once the app ships a package and
opts in, the script is no longer the way to upgrade it. Taking over a binary that was installed by hand is the
"taking over an older install" case in `deb-packaging.md`, done once, by hand.

## Opting a repo in

In the repo, add a job after its deb job in **both** `auto-release.yml` and `cut-release.yml`, with the same inputs
in each:

```yaml
  holocron:
    needs: go-deb            # the job that attached the .deb to the release
    uses: kvgenius/KVG_Standards/.github/workflows/release-holocron-manifest.yml@main
    with:
      tag: ${{ needs.version.outputs.new_tag }}    # cut-release.yml: needs.tag.outputs.version
      package: exampleapp
      health_url: http://127.0.0.1:8080/api/v1/status
      health_version_field: server_version
      units: exampleapp.service
      snapshot_paths: /var/lib/exampleapp          # optional
    permissions:
      contents: write
```

Inputs: `tag` and `package` are required; `health_url`, `health_version_field`, `units`, `snapshot_paths` and
`health_timeout_seconds` (default 60) are optional. The health URL must be loopback. Then, on the box, after the
first manual install: add the repo and package to `/etc/holocron-updater/config.json` and the repo to the token's
list. Both are the owner's steps, not the repo's.

The app should expose its running version in the health answer (a `server_version` field, as `housed` does), so the
check proves the new code is the code that is running.

## Installing the updater itself

The box's own setup repo vendors `packages/holocron/holocron-updater` at a pinned commit (see its README) and
installs the script, the two units and a config. The updater is **not** self-updating: it changes only when the
owner re-vendors it, on purpose. A bug in it is fixed here and re-vendored.

## Not covered (yet)

- A signed apt repository, and verifying signatures on the `.deb`. Integrity today is the manifest's SHA-256, which
  proves the file is the one the release names, not who made the release.
- GitHub artifact attestations (build provenance) as a further check.
- arm64 (the package and the updater are amd64 only, like the deb workflows).
- Push or inbound deploys of any kind, and any CI access into the house.
- Undoing data migrations beyond the optional snapshot, and snapshots of anything large.
- A notification (email, push) when a rollback happens (the status file and the journal are the
  record for now), and staged or canary rollouts across several boxes.
