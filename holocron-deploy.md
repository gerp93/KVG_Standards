# Holocron deploy (GitHub Actions to the house server, through one self-hosted runner)

How an app gets onto the Holocron (the always-on home Debian server): a reusable workflow,
[`.github/workflows/deploy-holocron.yml`](.github/workflows/deploy-holocron.yml), runs on **one self-hosted GitHub
runner on the box**, labeled `holocron`. The runner connects **outward** to GitHub; GitHub never connects in.
**There is no SSH from GitHub and no inbound port**, anywhere in this design.

This **replaces** the 15-minute updater timer of [`holocron-auto-install.md`](holocron-auto-install.md) as the way
apps are deployed. That document stays only for apps that have not migrated yet (see "Migrating").

## How it works

```
 trigger (push to main / v* tag / release / workflow_run / workflow_dispatch)
   │
   ▼
 build    ubuntu-latest (GitHub-hosted)   validate inputs; deb: fetch + check the release's .deb, hand it on as an
   │                                       artifact; docker: check the image tag exists in GHCR; script: nothing
   ▼
 deploy   [self-hosted, holocron]         the ONLY job on the box. install / restart through two root helpers,
                                          then a health check that fails the job loudly
```

- The runner holds no deploy key and GitHub holds no address or credential for the house.
- One concurrency group per app (`holocron-deploy-<app>`, `cancel-in-progress: false`): two deploys of the same app
  never run at once, and a running deploy is never cancelled. (GitHub keeps one running and one pending job per group;
  a newer pending run replaces an older pending one, which is what you want for "deploy the latest".)
- `permissions:` are `contents: read` and `packages: read`, nothing else. The jobs never write to the repo.

## The contract with the box

These names are fixed. The Holocron repo (`gerp93/Holocron`) installs them; this workflow assumes them.

| What | Value |
|---|---|
| Runner label | `holocron` (the job says `runs-on: [self-hosted, holocron]`) |
| Runner user | `gh-runner`, non-root; home and work dir under `/var/lib/gh-runner/` |
| Sudo | **None in general.** Exactly two root helpers, and nothing else |
| Install helper | `sudo /usr/local/sbin/holocron-install-deb <path-to-.deb>`: the file must be under `/var/lib/gh-runner/`; it installs only packages named in `/etc/holocron/runner-allowed-packages` |
| Restart helper | `sudo /usr/local/sbin/holocron-restart-service <unit>`: only units listed in `/etc/holocron/runner-allowed-services` |
| Docker | `docker` commands run directly (`gh-runner` is in the `docker` group) |
| Tools the workflow uses on the box | `curl`, `python3`, `dpkg-deb`, `sha256sum`, `git` (script type), `docker` with the compose plugin (docker type) |

The deb path calls the two helpers, never `apt` or `systemctl` directly (only the read-only `systemctl is-active`
and `systemctl status` for the health check). It runs them as `sudo -n`, so a missing sudoers entry fails at once
instead of waiting for a password.

**Adding a new app to the Holocron means adding its package to `/etc/holocron/runner-allowed-packages` and its unit to
`/etc/holocron/runner-allowed-services` in the Holocron repo**, applying that on the box, and only then wiring the app's
repo to this workflow. Until then the helper refuses and the deploy fails with a message naming the missing entry.
That is deliberate: a repo cannot put itself on the box, the box's own files decide what it may install or restart.
(A docker app that is restarted with `docker compose` needs no allowlist entry for its unit, but its compose file and
the host paths it mounts are the Holocron repo's to provide.)

## Security rules (all enforced by the workflow, and the caller must keep its side)

1. **Never deploy for a pull request, a fork, or `pull_request_target`.** Both jobs carry an explicit `if:` guard that
   lets a run through only when **all** of these hold, otherwise the jobs are skipped and nothing touches the box:
   - the repo is not a fork, and the run is on the repository itself (`github.repository` equals the event's repository);
   - the event is one of:
     - `push` to the default branch, or to a `v*` tag;
     - `release` published (not a prerelease), on a tag;
     - `workflow_dispatch` on the default branch or a `v*` tag;
     - `workflow_run` of a **successful** run of the default branch of this same repo, started by a `push`, `release`
       or `workflow_dispatch`.
2. **The caller must trigger only on those events.** The guard is a second lock, not the first. A caller workflow
   with `on: pull_request` or `on: pull_request_target` that calls this workflow is a violation, even though the guard
   would skip it. For `workflow_run`, list only the trusted workflow(s) in `workflows:` and restrict `branches:` to the
   default branch.
3. **Code from the repo runs on the box only for the `script` type, and only if the commit is on the default
   branch.** The script type refuses a commit that is not an ancestor of the default branch (a tag or manual run can
   point anywhere). The `deb` type installs a `.deb` from the repo's own release (checked: exact package name,
   architecture, sha256 carried from the hosted job to the box job) and the box's allowlist decides whether that
   package may be installed at all. The `docker` type pulls only `ghcr.io/<this repo's owner>/...`.
4. **No secrets in workflow files, none echoed.** Tokens are masked with `::add-mask::` before use. The docker login
   uses the run's own `GITHUB_TOKEN` (`packages: read`) or the optional `GHCR_TOKEN` secret, in a private
   Docker config directory that is deleted at the end, never in `gh-runner`'s own `~/.docker`. Any other secret an app
   needs at deploy time lives on the box (the Holocron's Infisical vault), not in GitHub. Never pass `secrets: inherit`.
5. **Inputs are never spliced into shell.** Every input goes through `env:` and is validated against a strict pattern
   (app name, unit names, image reference, loopback-only health URL, absolute compose path, relative script path
   without `..`).
6. **Least privilege, pinned actions.** `contents: read` and `packages: read`; actions are pinned the way the rest
   of this repo's workflows are (first-party `actions/*` by major tag). No third-party actions are used.
7. **No SSH, no inbound ports, no tunnel from GitHub.** The only network path is the runner's outbound HTTPS to GitHub.
8. **Review the runner's blast radius.** Anyone who can merge to a repo's default branch can run code as `gh-runner`
   on the `script` type, and anyone who can publish a release can offer a `.deb` that the allowlist permits.
   Protect the default branch of every repo that deploys here.

## Inputs

All inputs are strings except `health_timeout_seconds` (number). `app` and `type` are required.

| Input | Types | Default | Meaning |
|---|---|---|---|
| `app` | all | required | App name: lowercase letters, digits, `-`. Names the concurrency group and the artifact |
| `type` | all | required | `deb`, `docker` or `script` |
| `tag` | deb, docker | `''` | deb: release tag to deploy. Empty = the triggering tag or release, else the **latest** release. docker: the image tag if `image_tag` is empty |
| `package` | deb | `app` | Debian package name; must be in `runner-allowed-packages` |
| `deb_asset_pattern` | deb | `<package>_*_amd64.deb` | Glob of the release asset; must match exactly one |
| `service` | deb, docker (no compose) | `''` | systemd unit (`myapp.service`) restarted through the helper and checked with `systemctl is-active`; must be in `runner-allowed-services` |
| `image` | docker | required for docker | `ghcr.io/<repo owner>/<name>`, lowercase, no tag |
| `image_tag` | docker | `tag`, else `latest` | Tag to pull |
| `compose_file` | docker | `''` | Absolute path of a compose file **on the box**; if set, the app is restarted with `docker compose up -d --no-build`. The file must reference the same `image:tag` that is pulled |
| `compose_service` | docker | `''` | Limit `up -d` to this compose service |
| `container` | docker | `''` | Container that must be running (and healthy, if it has a healthcheck) |
| `script_path` | script | required for script | Repo-relative path of the deploy script, run as `bash <script>` from the repo root |
| `health_url` | all | `''` | `http://127.0.0.1[:port][/path]` or `http://localhost...` only; must answer HTTP 200 |
| `health_version_field` | all | `''` | Top-level JSON key in the answer that must equal the expected version (catches "up but still the old binary"). Needs `health_url` |
| `expected_version` | all | deb: the `.deb`'s version | Version the field must equal. Required with `health_version_field` for docker and script |
| `health_timeout_seconds` | all | `60` | How long to retry (5 to 600), every 2 seconds |

Secret (optional, docker only): `GHCR_TOKEN`, a token that can read the image when the repo's own `GITHUB_TOKEN`
cannot (a package not linked to the repo). Pass it explicitly, never `secrets: inherit`.

**At least one of `service`, `health_url` or `container` is required**: a deploy that nothing checks is refused.
The health check passes only when every configured check passes at the same time, and otherwise fails the job
after the timeout with the reason (`::error::`) and a summary on the run page.

## Per type

**deb.** The build job downloads the release's `.deb` (`gh release download`, `GITHUB_TOKEN`), requires exactly one
match, checks `Package`, `Architecture` (`amd64` or `all`) and `Version` with `dpkg-deb -f`, and uploads it as a
one-day artifact. The deploy job downloads it into the runner's temp dir (under `/var/lib/gh-runner/`), re-checks the
sha256, runs `holocron-install-deb`, then `holocron-restart-service` for `service`, then the health check. Use it
with the `.deb` from `release-deb.yml`, `release-go-deb.yml` or `release-node-deb.yml`.

**docker.** The build job checks the tag exists in GHCR. The deploy job logs in with a throwaway config, `docker pull`s
`image:tag`, then either `docker compose -f <compose_file> up -d --no-build [compose_service]` or restarts `service`
through the helper, then the health check.

**script.** The deploy job checks out the triggering commit (full history, no persisted credentials), refuses it unless
it is on the default branch, and runs `bash <script_path>` from the repo root. The script runs as `gh-runner` with the
same limits (no sudo except the two helpers) and gets `HOLOCRON_APP`, `HOLOCRON_TAG`, `HOLOCRON_SHA` and
`HOLOCRON_REPOSITORY` in its environment. Then the health check. Use it when the app is neither a package nor an
image; prefer `deb` or `docker` when you can.

## When it runs: call it from the right place

The release assets must exist before `deb` runs. A tag that the auto-release workflow pushes with `GITHUB_TOKEN` does
**not** start other workflows, so the reliable shapes are:

1. **A job in the release workflow itself**, after the deb job (`needs:`), passing the new tag. Event is `push` to the
   default branch, which the guard allows. This is the usual shape.
2. **A separate workflow on `workflow_run`** of the release workflow (default branch only), with `tag` empty (latest
   release) or read from the run.
3. **A `workflow_dispatch` workflow** for manual deploys and rollbacks (pass `tag`).

## Caller examples

Put the caller in the repo that owns the app. Every caller grants `contents: read` and `packages: read` (a called
workflow cannot have more permission than its caller). Trigger only on the events listed above.

### deb: a job after the release's deb job

```yaml
# in .github/workflows/auto-release.yml (and cut-release.yml), after the job that attached the .deb
  deploy:
    needs: [version, go-deb]          # whichever jobs made the tag and the .deb
    uses: gerp93/KVG_Standards/.github/workflows/deploy-holocron.yml@main
    with:
      app: exampleapp
      type: deb
      tag: ${{ needs.version.outputs.new_tag }}   # cut-release.yml: needs.tag.outputs.version
      service: exampleapp.service
      health_url: http://127.0.0.1:8080/api/v1/status
      health_version_field: server_version
    permissions:
      contents: read
      packages: read
```

### docker: manual deploy and after the image workflow

```yaml
# .github/workflows/deploy.yml
name: Deploy to the Holocron
on:
  workflow_run:
    workflows: ["Publish image"]     # the one trusted workflow that pushes the image
    types: [completed]
    branches: [main]
  workflow_dispatch:
    inputs:
      tag:
        description: 'Image tag to deploy (empty = latest)'
        required: false
jobs:
  deploy:
    uses: gerp93/KVG_Standards/.github/workflows/deploy-holocron.yml@main
    with:
      app: exampleapp
      type: docker
      image: ghcr.io/gerp93/exampleapp
      image_tag: ${{ inputs.tag }}
      compose_file: /opt/holocron/exampleapp/compose.yml
      container: exampleapp
      health_url: http://127.0.0.1:8080/health
    permissions:
      contents: read
      packages: read
```

### script: on every push to main, plus manual runs

```yaml
# .github/workflows/deploy.yml
name: Deploy to the Holocron
on:
  push:
    branches: [main]
  workflow_dispatch:
jobs:
  deploy:
    uses: gerp93/KVG_Standards/.github/workflows/deploy-holocron.yml@main
    with:
      app: exampleapp
      type: script
      script_path: deploy/holocron.sh
      service: exampleapp.service
      health_url: http://127.0.0.1:8080/health
    permissions:
      contents: read
      packages: read
```

## Rolling back

There is **no automatic rollback** (the old updater had one). A failed health check fails the run and leaves the box as
it is, for a human. To go back: run the caller's `workflow_dispatch` with the previous `tag`. The Holocron's install
helper must allow a lower version for that to work (see below); until it does, roll back by hand with
`sudo apt install --allow-downgrades ./old.deb`.

## Future: one runner at org level

The runner is installed on the box by the Holocron repo, but **not registered yet**. The plan is to create a GitHub
organization, **move the app repos into it first**, and register the runner **once at the org level** with the label
`holocron`, so one runner serves every repo. Until that is done a job with `runs-on: [self-hosted, holocron]` finds no
runner and **waits in the queue** (GitHub fails it after 24 hours), so **do not wire a repo to this workflow before its
repo is in the org and the runner is registered**. The workflow itself needs no change for the move (`uses:` keeps
pointing at KVG_Standards, which is public, so private repos can call it with no access setting). Org-level runner
groups should be set to allow only the repos that deploy here, and not public repos' forks.

## Migrating from the 15-minute updater

1. Register the org runner (above) and move the repo into the org.
2. Add the app's package and unit to the two allowlists in the Holocron repo and apply them on the box.
3. Add a caller from the examples above and run it once by hand (`workflow_dispatch`).
4. Take the repo off `/etc/holocron-updater/config.json` and remove its `holocron` (manifest) job. Leaving both on
   would install the same release twice.
5. When no repo is left on the updater, stop `holocron-updater.timer` and remove it from the Holocron repo.

Until a repo migrates, the 15-minute updater stays valid for it. Nothing in `release-holocron-manifest.yml` or
`packages/holocron/holocron-updater` is removed by this change.

## Not covered (yet)

- Automatic rollback and data snapshots (the updater had both). Apps that migrate data should keep migrations backward
  compatible for one version, or take their own backup in the `script`.
- A signed apt repository, artifact attestations, arm64 (the `.deb` workflows are amd64 only).
- Notifications when a deploy fails (GitHub's own failure emails and the run page are the record for now).
- Running this against a real runner: written and linted before the runner existed. The first real deploy is the test.
