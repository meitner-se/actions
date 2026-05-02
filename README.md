# meitner-se/actions

Reusable GitHub Actions for Meitner. Each subdirectory is one action; reference it as `meitner-se/actions/<name>@<ref>`.

## Available actions

| Action | Path | Purpose |
|---|---|---|
| Deploy Validation | [`deploy-validation/`](./deploy-validation) | Polls a deployed HTTP endpoint and verifies it reports the expected version. |
| Private Go Module | [`private-go-module/`](./private-go-module) | Sets up SSH + `GOPRIVATE` so workflows can fetch private Go modules from `github.com/meitner-se/*`. |

## Versioning

- Pin to the moving major tag (`@v1`) to pick up patches automatically.
- Pin to an immutable tag (`@v1.0.0`) or a full commit SHA when you need byte-exact reproducibility.
- The `v1` tag is force-updated on each release within `v1.x.y`.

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

See each action's `action.yml` for the full input list.

## Adding a new action

1. Create a new top-level directory: `mkdir <name>`.
2. Add an `action.yml` (composite, JS, or Docker action — all are supported).
3. Update the table in this README.
4. Open a PR. After merge, bump tags: a new minor `v1.x.0` plus force-updating `v1`.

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
