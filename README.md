# meitner-se/actions

Reusable GitHub Actions for Meitner. Each subdirectory is one action; reference it as `meitner-se/actions/<name>@<ref>`.

## Available actions

| Action | Path | Purpose |
|---|---|---|
| Deploy Validation | [`deploy-validation/`](./deploy-validation) | Polls a deployed HTTP endpoint and verifies it reports the expected version. |
| Private Go Module | [`private-go-module/`](./private-go-module) | Sets up SSH + `GOPRIVATE` so workflows can fetch private Go modules from `github.com/meitner-se/*`. |
| Failure Notification | [`failure-notification/`](./failure-notification) | On CI failure: optionally creates a Linear issue (with an `@build` comment) and sends a Slack notification. |
| Workflow Secrets Check | [`workflow-secrets-check/`](./workflow-secrets-check) | Audits `${{ secrets.X }}` references in `.github/workflows/` against secrets defined in the repo and the org; fails on undefined references. |

## Versioning

Versioning is automated. Every push to `main` triggers `.github/workflows/release.yml`, which:

1. Bumps the patch component of the latest `vX.Y.Z` tag.
2. Pushes the new immutable tag (e.g. `v1.0.5`).
3. Force-updates the major tag (`v1`) to point at the new commit.
4. Publishes a GitHub Release with auto-generated notes.

Consumers should:

- Pin to the moving major tag (`@v1`) to pick up patches automatically.
- Pin to an immutable tag (`@v1.0.5`) or a full commit SHA when you need byte-exact reproducibility.

To skip the auto-release for a commit (e.g. a doc-only change that doesn't need its own version), include `[skip-release]` **in the commit subject** (first line). Only the subject is checked — mentions in the PR body are ignored, so explanatory text or test-plan checklists never accidentally suppress a release.

Major and minor bumps are still manual — only needed for breaking input changes or substantive new behavior. Tag manually with `git tag -a v2.0.0 ...` and force-update `v2` (or whichever moving tag).

## Usage

### deploy-validation

```yaml
- uses: meitner-se/actions/deploy-validation@v1
  with:
    version: ${{ github.sha }}
    version_key: version
    url: https://api.example.com/healthz
    retries: '5'        # optional, default '3'
    wait_time: '2'      # optional, default '1.5'
```

### private-go-module

```yaml
- uses: meitner-se/actions/private-go-module@v1
  with:
    repository: github.com/meitner-se/*
    repository_ssh_key_b64: ${{ secrets.GO_MODULE_SSH_KEY_B64 }}
    go_version_file: go.mod
    go_cache: 'true'
    go_cache_dependency_path: go.sum
    code_checkout: 'true'   # optional, default 'true'
    go_setup: 'true'        # optional, default 'true'
```

### failure-notification

```yaml
failure-notification:
  name: Failure Notification
  runs-on: ubuntu-24.04
  if: ${{ failure() && github.ref_name == 'main' }}
  needs: [quality-checks, Build, Deploy]
  steps:
    - uses: actions/checkout@v5
    - uses: meitner-se/actions/failure-notification@v1
      with:
        slack-webhook: ${{ secrets.SLACK_WEBHOOK_URL }}
        # Optional: skip Linear/Build entirely (Slack-only mode)
        # linear-issue: 'false'
        linear-api-key: ${{ secrets.LINEAR_API_KEY }}
        linear-team-id: '4e6ba337-a5c6-4a95-9b70-53fe7b8c6a5a'
```

The target Slack channel and bot identity (username, icon) are determined by the Slack app configuration tied to the webhook URL — they are not per-call inputs.

On a created issue the action posts an `@build can you take a look at this? [repo=<owner/repo>]` comment (with Otto's PR-title and branch-prefix requirements) to delegate the investigation to Build. Disable it with `build-comment: 'false'`; override the repo context with `build-repository`. The old `cursor-comment` / `cursor-repository` inputs still work but are deprecated.

The caller checks out the repo so the action can read `git log` for co-authors. Set `linear-issue: 'false'` for Slack-only notifications (no Linear key needed in that mode).

### workflow-secrets-check

```yaml
workflow-secrets-check:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v5
    - uses: meitner-se/actions/workflow-secrets-check@v1
      with:
        github-token: ${{ secrets.ORG_GITHUB_TOKEN }}
```

The token must have `Repository secrets: Read` and `Organization secrets: Read` — the default `GITHUB_TOKEN` cannot list org secrets. Reusable-workflow secret parameters declared under `on.workflow_call.secrets` are skipped automatically.

See each action's `action.yml` for the full input list.

## Adding a new action

1. Create a new top-level directory: `mkdir <name>`.
2. Add an `action.yml` (composite, JS, or Docker action — all are supported).
3. Update the table in this README.
4. Open a PR. On merge, the release workflow auto-bumps the patch version and updates `v1`.

## Migrating from the old per-action repos

Both `meitner-se/gh-action-deploy-validation` and `meitner-se/gh-action-private-go-module` are archived. Replace any reference of the form `meitner-se/gh-action-<name>@<ref>` with `meitner-se/actions/<name>@v1`.

## Repo settings (must stay enabled)

This is an **INTERNAL** repo, so other `meitner-se` repos cannot use the actions defined here unless org-wide Actions access is explicitly enabled. If you see this error in a consumer workflow:

```
Error: Unable to resolve actions. Cannot access repositories 'meitner-se/actions'.
Enable access using Settings in the Action repository.
```

…it means the access setting got reset. Restore it with:

```bash
gh api repos/meitner-se/actions/actions/permissions/access -X PUT -F access_level=organization
```

Verify with:

```bash
gh api repos/meitner-se/actions/actions/permissions/access
# expected: {"access_level":"organization"}
```

In the GitHub UI this lives under `Settings → Actions → General → Access` of this repo. Do not change it to `none` or `enterprise` without coordinating with consumers.
