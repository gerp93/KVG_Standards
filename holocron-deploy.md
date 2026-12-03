# Holocron deploy (GitHub Actions to the house server, through one self-hosted runner)

How an app gets onto the Holocron (the always-on home Debian server): a reusable workflow,
[`.github/workflows/deploy-holocron.yml`](.github/workflows/deploy-holocron.yml), runs on **one self-hosted GitHub
runner on the box**, labeled `holocron`. The runner connects **outward** to GitHub; GitHub never connects in.
**There is no SSH from GitHub and no inbound port**, anywhere in this design.

This **replaces** the 15-minute updater timer of [`holocron-auto-install.md`](holocron-auto-install.md) as the way
apps are deployed. That document stays only for apps that have not migrated yet (see "Migrating").

## How it works

```
 trigger: push to the default branch, or workflow_run of a successful push run on the default branch. Nothing else.
   │
   ▼
 build    ubuntu-latest (GitHub-hosted)   validate inputs; deb: fetch + check the release's .deb, hand it on as an
   │                                       artifact; docker: check the image tag exists in GHCR; script: nothing
   ▼
 deploy   [self-hosted, holocron]         the ONLY job on the box, in the protected environment `holocron`.
          environment: holocron           install / restart / deploy through root helpers, then a health check that
                                          fails the job loudly
```

- The runner holds no deploy key and GitHub holds no address or credential for the house.
- One concurrency group per app (`holocron-deploy-<app>`, `cancel-in-progress: false`): two deploys of the same app
  never run at once, and a running deploy is never cancelled. (GitHub keeps one running and one pending job per group;
  a newer pending run replaces an older pending one, which is what you want for "deploy the latest".)
- `permissions:` are `contents: read` (deploy job) and `contents: read` + `packages: read` (build job), nothing else.
  The jobs never write to the repo.
- The workflow takes **no secrets**.

## The contract with the box

These names are fixed. The Holocron repo (`kvgenius/Holocron`) installs them; this workflow assumes them.

| What | Value |
|---|---|
| Runner label | `holocron` (the job says `runs-on: [self-hosted, holocron]`) |
| Runner user | `gh-runner`, non-root; home and work dir under `/var/lib/gh-runner/`. **Not in the `docker` group** |
| Sudo | **None in general.** Exactly three root helpers, and nothing else |
| Install helper | `sudo -n /usr/local/sbin/holocron-install-deb <path-to-.deb>`: the file must be under `/var/lib/gh-runner/`; it installs only packages named in `/etc/holocron/runner-allowed-packages` |
| Restart helper | `sudo -n /usr/local/sbin/holocron-restart-service <unit>`: only units listed in `/etc/holocron/runner-allowed-services` |
| Docker helper | `sudo -n /usr/local/sbin/holocron-deploy-docker <app> <image_tag>`: exactly these two arguments. Allowed apps: `/etc/holocron/runner-allowed-docker-apps`. The helper validates `<app>` and `<image_tag>`, pulls the image named in the **root-owned** compose file `/etc/holocron/compose/<app>/compose.yaml` (tag from `<image_tag>`) and runs `docker compose up -d` from it. The caller supplies **no** compose file, path, image name or flag |
| Docker credential | The GHCR pull credential belongs to the **root** docker config on the box (the vault). It is never a workflow secret, and the runner cannot read it |
| Tools the workflow uses on the box | `curl`, `python3`, `dpkg-deb`, `sha256sum`, `git` (script type). **No `docker`**: docker and compose commands no longer run as the runner |

The deb path calls the two deb helpers, never `apt` or `systemctl` directly (only the read-only `systemctl is-active`
and `systemctl status` for the health check). The docker path calls only `holocron-deploy-docker`. All run as
`sudo -n`, so a missing sudoers entry fails at once instead of waiting for a password.

**Adding a new app to the Holocron means adding its package to `/etc/holocron/runner-allowed-packages`, its unit to
`/etc/holocron/runner-allowed-services` (deb), or its name to `/etc/holocron/runner-allowed-docker-apps` together with
its compose file at `/etc/holocron/compose/<app>/compose.yaml` (docker)** in the Holocron repo, applying that on the
box, and only then wiring the app's repo to this workflow. Until then the helper refuses and the deploy fails with a
message naming the missing entry. That is deliberate: a repo cannot put itself on the box, the box's own files decide
what it may install, restart or run. An app's compose file lives **only in the private Holocron repo**, never in the
app's own repo.

## Security rules (all enforced by the workflow, and the caller must keep its side)

1. **Only a push to the default branch deploys.** Both jobs carry an explicit `if:` guard. The jobs run only when **all**
   of these hold, otherwise they are skipped and nothing touches the box:
   - the repo is not a fork, and the run is on the repository itself (`github.repository` equals the event's repository);
   - the ref is the default branch (`refs/heads/<default_branch>`), and the event is one of:
     - `push` (to the default branch);
     - `workflow_run` whose triggering run was itself a **successful `push` run** (`workflow_run.event == 'push'`,
       `conclusion == 'success'`) on the default branch (`head_branch == default_branch`) **of this same repository**
       (`head_repository.full_name == github.repository`).
   - **Not allowed, removed on purpose:** `release`, tags (`refs/tags/v*`), `workflow_dispatch`, `pull_request`,
     `pull_request_target`, a run from a fork. There is no manual deploy button: to redeploy, re-run the workflow run on
     the default branch from the Actions page, or push a commit.
2. **The caller must trigger only on those events.** The guard is a second lock, not the first. A caller workflow
   with `on: pull_request` or `on: pull_request_target` that calls this workflow is a violation, even though the guard
   would skip it. **Never use `pull_request_target`** in a repo that deploys here. For `workflow_run`, list only the
   trusted workflow(s) in `workflows:` and restrict `branches:` to the default branch.
3. **The deploy job runs in the environment `holocron`** (`environment: holocron`, fixed in the workflow, not an
   input). The environment is plain (no secrets, no reviewers) and restricted to deployments from the default branch,
   so GitHub itself refuses a deployment from any other ref, even if the guard were edited away in a branch.
4. **Code from the repo runs on the box only for the `script` type, and only if the commit is on the default
   branch.** The script type refuses a commit that is not an ancestor of the default branch. The `deb` type installs a
   `.deb` from the repo's own release (checked: exact package name, architecture, sha256 carried from the hosted job to
   the box job) and the box's allowlist decides whether that package may be installed at all. The `docker` type passes
   only an app name and an image tag to the box; the box decides which image and compose file that means.
5. **No secrets in workflow files, none echoed.** The workflow takes no secrets. The docker deploy credential for GHCR
   is the root docker config on the box, not GitHub's. The build job's tag check uses the run's own `GITHUB_TOKEN`
   (`packages: read`), masked, in a throwaway Docker config on a GitHub-hosted runner. Any other secret an app needs at
   deploy time lives on the box (the Holocron's Infisical vault), not in GitHub. Never pass `secrets: inherit`.
6. **Inputs are never spliced into shell.** Every input goes through `env:` and is validated against a strict pattern
   (app name, unit names, image reference, image tag, loopback-only health URL, relative script path without `..`).
7. **Least privilege, pinned actions.** `contents: read` (and `packages: read` for the hosted build job); actions are
   pinned the way the rest of this repo's workflows are (first-party `actions/*` by major tag). No third-party actions.
8. **No SSH, no inbound ports, no tunnel from GitHub.** The only network path is the runner's outbound HTTPS to GitHub.
9. **No docker on the runner.** `gh-runner` is not in the `docker` group (that would be root-equivalent). Docker work
   happens in `holocron-deploy-docker` as root, against a compose file that only root can change.
10. **Review the runner's blast radius.** Anyone who can merge to a repo's default branch can run code as `gh-runner`
    on the `script` type, and anyone who can publish a release can offer a `.deb` that the allowlist permits.
    Protect the default branch of every repo that deploys here.

### Public repos on the runner: how it is locked down

The runner is shared by six **public** repos (KVG_Standards, FileShuttle, Sweeper, Shipwatch,
SoSmartButNeverPunctual, KVGuzzler) and two private ones (Netwatch, kvg-mcp-gateway). A public repo is the hard case,
because anyone can open a pull request against it. What stops an outsider from running code on the box:

| Layer | Setting |
|---|---|
| Org and repo: fork PR approval | "Require approval for fork pull request workflows from **all outside collaborators**" is on, at org level and on each repo. A fork PR's workflows do not run until a maintainer approves, and fork PRs get no secrets and a read-only token |
| `main` protection (the six public repos) | A pull request is required, 0 approvals, no required status checks, admins not enforced, no force push. Nobody pushes to `main` directly, and what is on `main` came through a PR a maintainer merged |
| Environment `holocron` | Restricted to deployments from `main`. The deploy job names it, so a deployment from any other branch or tag is refused by GitHub |
| Push-to-`main`-only guard | The job `if:` above: no tags, releases, manual runs, PRs or forks |
| No `pull_request_target` | Never used in this workflow, and forbidden in callers. It is the usual way a fork PR gets secrets or write access |
| Runner group `holocron` | The org runner belongs to the group `holocron`, whose members are only the eight repos above. Any other repo in the org (public or private) cannot even queue a job on it |
| Box side | No general sudo for `gh-runner`; each helper has an allowlist root controls; no docker group; the runner holds no secrets |

**What the free plan cannot enforce on private repos.** On a private repo on the free plan GitHub does not apply
branch protection or environment deployment-branch restrictions (the API refuses to set the environment's branch
policy, and protection rules on private repos need a paid plan). Netwatch and kvg-mcp-gateway therefore rely on the
workflow guard (push to the default branch only), on the runner group, on the box's allowlists, and on the owner being
the only person with write access. Treat a collaborator with write access to either as having `gh-runner` access.

**Further tightening (not enabled; another decision).** A runner group can be restricted to specific workflows
("Selected workflows"), e.g. only `kvgenius/KVG_Standards/.github/workflows/deploy-holocron.yml@refs/heads/main`. A repo
would then not be able to run *any other* workflow on the runner, such as a hand-written job with
`runs-on: [self-hosted, holocron]`. That setting is **not** turned on by this document or this workflow; whoever
administers the org decides whether to turn it on. If it is on, a caller must keep calling this workflow, and a
change of its path or ref has to be mirrored in the group's setting.

## Inputs

All inputs are strings except `health_timeout_seconds` (number). `app` and `type` are required. The workflow has **no
secrets** (the old optional `GHCR_TOKEN` secret is gone).

| Input | Types | Default | Meaning |
|---|---|---|---|
| `app` | all | required | App name: lowercase letters, digits, `-`. Names the concurrency group and the artifact; for docker it is also the `<app>` passed to `holocron-deploy-docker` |
| `type` | all | required | `deb`, `docker` or `script` |
| `tag` | deb, docker | `''` | deb: release tag to deploy. Empty = the **latest** release. docker: the image tag if `image_tag` is empty |
| `package` | deb | `app` | Debian package name; must be in `runner-allowed-packages` |
| `deb_asset_pattern` | deb | `<package>_*_amd64.deb` | Glob of the release asset; must match exactly one |
| `service` | deb: restarted + checked; docker, script: checked only | `''` | systemd unit (`myapp.service`) checked with `systemctl is-active`; for deb also restarted through the helper, and must be in `runner-allowed-services` |
| `image` | docker | required for docker | `ghcr.io/<repo owner>/<name>`, lowercase, no tag. Used **only** to check in the build job that the tag exists in GHCR. The image the box pulls is the one in its own compose file |
| `image_tag` | docker | `tag`, else `latest` | Tag passed to `holocron-deploy-docker` |
| `script_path` | script | required for script | Repo-relative path of the deploy script, run as `bash <script>` from the repo root |
| `health_url` | all | `''` | `http://127.0.0.1[:port][/path]` or `http://localhost...` only; must answer HTTP 200 |
| `health_version_field` | all | `''` | Top-level JSON key in the answer that must equal the expected version (catches "up but still the old binary"). Needs `health_url` |
| `expected_version` | all | deb: the `.deb`'s version | Version the field must equal. Required with `health_version_field` for docker and script |
| `health_timeout_seconds` | all | `60` | How long to retry (5 to 600), every 2 seconds |

**Removed** in the hardening change: `compose_file`, `compose_service` (the compose file lives on the box, root-owned),
`container` (checking a container needs docker access, which the runner no longer has: use `health_url` and/or
`service`), and the `GHCR_TOKEN` secret. A caller that still passes a removed input or secret fails at workflow
validation, which is the intended loud signal to update it.

**At least one of `service` or `health_url` is required**: a deploy that nothing checks is refused. The health check
passes only when every configured check passes at the same time, and otherwise fails the job after the timeout with
the reason (`::error::`) and a summary on the run page. For a docker app, `health_url` (and `health_version_field`
with `expected_version`) is the way to prove the new container is up and is the new version; give the compose service
a published loopback port for it.

## Per type

**deb.** The build job downloads the release's `.deb` (`gh release download`, `GITHUB_TOKEN`), requires exactly one
match, checks `Package`, `Architecture` (`amd64` or `all`) and `Version` with `dpkg-deb -f`, and uploads it as a
one-day artifact. The deploy job downloads it into the runner's temp dir (under `/var/lib/gh-runner/`), re-checks the
sha256, runs `holocron-install-deb`, then `holocron-restart-service` for `service`, then the health check. Use it
with the `.deb` from `release-deb.yml`, `release-go-deb.yml` or `release-node-deb.yml`.

**docker.** The build job checks the tag exists in GHCR (with the run's `GITHUB_TOKEN`, so the package must be linked
to the repo or readable by it). The deploy job runs **exactly one command**:
`sudo -n /usr/local/sbin/holocron-deploy-docker <app> <image_tag>`, then the health check. It does not run docker or
compose, does not log in to GHCR and does not know the compose file. The box pulls with its own root credential.

**script.** The deploy job checks out the triggering commit (full history, no persisted credentials), refuses it unless
it is on the default branch, and runs `bash <script_path>` from the repo root. The script runs as `gh-runner` with the
same limits (no sudo except the helpers, no docker) and gets `HOLOCRON_APP`, `HOLOCRON_TAG`, `HOLOCRON_SHA` and
`HOLOCRON_REPOSITORY` in its environment. Then the health check. Use it when the app is neither a package nor an
image; prefer `deb` or `docker` when you can.

## When it runs: call it from the right place

The workflow runs **only** for a push to the default branch, or a `workflow_run` of a successful push run on it. The
consequence for **deb** apps: **the release (and its `.deb` asset) must already exist when the deploy runs**, because
the deploy fetches it from GitHub Releases. A deploy that starts before the release is published fails with "release
not found". There is no tag or `release` trigger to fall back on.

1. **Recommended: a separate caller workflow on `workflow_run` of the app's own release workflow**, when that release
   workflow is triggered by a push to the default branch (the usual auto-release setup). `workflow_run` fires only
   after the release workflow has finished, so the release exists; the guard additionally requires that run to be a
   successful `push` run on the default branch of this repo. Leave `tag` empty: that deploys the **latest release**.
   (If the release workflow is started by anything other than a push, such as `workflow_dispatch` or a schedule, the
   guard skips the deploy by design.)
2. **Also fine: a job in the release workflow itself**, after the job that attached the `.deb` (`needs:`), passing the
   new tag, when that workflow is triggered by a push to the default branch.
3. **docker and script:** a caller on `push` to the default branch, or on `workflow_run` of the workflow that pushed the
   image (docker: the image must be in GHCR before the deploy, same reasoning).

A tag pushed by the auto-release workflow with `GITHUB_TOKEN` does **not** start other workflows, which is one more
reason not to rely on tag triggers. Manual deploys and rollbacks are not available through this workflow (see
"Rolling back").

## Caller examples

Put the caller in the repo that owns the app. Every caller grants `contents: read` and `packages: read` (a called
workflow cannot have more permission than its caller). Trigger only on the events listed above.

### deb (recommended): a separate workflow after the release workflow

```yaml
# .github/workflows/deploy.yml
name: Deploy to the Holocron
on:
  workflow_run:
    workflows: ["Release"]           # the one trusted release workflow, triggered by a push to main
    types: [completed]
    branches: [main]
jobs:
  deploy:
    uses: kvgenius/KVG_Standards/.github/workflows/deploy-holocron.yml@main
    with:
      app: exampleapp
      type: deb                      # tag left empty = the latest release
      service: exampleapp.service
      health_url: http://127.0.0.1:8080/api/v1/status
      health_version_field: server_version
    permissions:
      contents: read
      packages: read
```

### deb: a job after the release's deb job (same workflow, push to main)

```yaml
# in .github/workflows/auto-release.yml (and cut-release.yml), after the job that attached the .deb
  deploy:
    needs: [version, go-deb]          # whichever jobs made the tag and the .deb
    uses: kvgenius/KVG_Standards/.github/workflows/deploy-holocron.yml@main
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

This only deploys when that workflow itself ran on a push to the default branch; a `workflow_dispatch` run of the
release workflow skips the deploy.

### docker: after the image workflow

```yaml
# .github/workflows/deploy.yml
name: Deploy to the Holocron
on:
  workflow_run:
    workflows: ["Publish image"]     # the one trusted workflow that pushes the image, run on a push to main
    types: [completed]
    branches: [main]
jobs:
  deploy:
    uses: kvgenius/KVG_Standards/.github/workflows/deploy-holocron.yml@main
    with:
      app: exampleapp                # must be in /etc/holocron/runner-allowed-docker-apps on the box
      type: docker
      image: ghcr.io/kvgenius/exampleapp
      image_tag: latest              # or the tag the image workflow pushed
      health_url: http://127.0.0.1:8080/health
    permissions:
      contents: read
      packages: read
```

The compose file for `exampleapp` is `/etc/holocron/compose/exampleapp/compose.yaml` on the box, kept in the private
Holocron repo. Nothing about it is passed from here.

### script: on every push to main

```yaml
# .github/workflows/deploy.yml
name: Deploy to the Holocron
on:
  push:
    branches: [main]
jobs:
  deploy:
    uses: kvgenius/KVG_Standards/.github/workflows/deploy-holocron.yml@main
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

There is **no automatic rollback** (the old updater had one), and **no manual `workflow_dispatch` deploy** any more. A
failed health check fails the run and leaves the box as it is, for a human. To go back: on the box, by hand,
`sudo apt install --allow-downgrades ./old.deb` (deb), or `sudo holocron-deploy-docker <app> <old-tag>` (docker); or
revert on the default branch and let the normal push deploy the previous state.

## The org runner

The runner is registered **once at the org level** (`kvgenius`) with the label `holocron`, in the runner group
`holocron`, so one runner serves every repo in the group. A job with `runs-on: [self-hosted, holocron]` from a repo
that is not in the group finds no runner and **waits in the queue** (GitHub fails it after 24 hours), so do not wire a
repo to this workflow before it is a member of the group. `uses:` keeps pointing at KVG_Standards, which is public, so
private repos can call it with no access setting.

## Migrating from the 15-minute updater

1. Make sure the repo is in the org and in the runner group `holocron`.
2. Add the app's package and unit (deb) or app name and compose file (docker) to the allowlists in the Holocron repo
   and apply them on the box.
3. Add a caller from the examples above and push to the default branch once.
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
- Running this against the real runner and the real helpers: the workflow is linted (`actionlint`) but no real deploy
  has been run with this version. The docker helper in particular needs a first real deploy as its test.
