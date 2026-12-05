# Fork pull request workflow approval

Workflows triggered by a pull request from a fork can run repository code with the maintainer's CI
runners and, depending on the workflow, its secrets. This rule exists so that no stranger's pull
request runs a workflow here until the maintainer has looked at it.

## The rule

**Every repo, and the organization, requires approval before workflows run for fork pull requests
from all external contributors** (GitHub's strictest option, API value `all_external_contributors`;
in the UI: *Settings → Actions → General → Fork pull request workflows from outside collaborators →
Require approval for all external contributors*).

- **Organization:** set once at `kvgenius` (*Organization settings → Actions → General*). New repos
  inherit it.
- **Every public repo:** set explicitly at the repo level too, so the repo stays strict even if the
  organization default changes. A new public repo gets this setting as part of being created.
- **Private repos:** GitHub rejects the repo-level setting for private repos (HTTP 422, "Fork PR
  approval is not allowed for private repositories"), so there is nothing to set there. If a private
  repo is ever made public, set it in the same step.
- Never loosen it (for example to "first-time contributors") to get a contributor's pull request
  through. Approve that one run instead.

## Setting and checking it

```powershell
# organization
gh api -X PUT /orgs/kvgenius/actions/permissions/fork-pr-contributor-approval -f approval_policy=all_external_contributors
gh api /orgs/kvgenius/actions/permissions/fork-pr-contributor-approval --jq .approval_policy

# one public repo
gh api -X PUT /repos/kvgenius/<repo>/actions/permissions/fork-pr-contributor-approval -f approval_policy=all_external_contributors
gh api /repos/kvgenius/<repo>/actions/permissions/fork-pr-contributor-approval --jq .approval_policy
```

Both should print `all_external_contributors`. An audit checks every public repo and the org this way.
