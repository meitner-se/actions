#!/usr/bin/env python3
import os, re, subprocess, sys, pathlib, yaml

SECRET_REF = re.compile(r"\$\{\{\s*secrets\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def local_params(doc):
    on = doc.get("on", doc.get(True))
    wc = (on or {}).get("workflow_call") if isinstance(on, dict) else None
    return set((wc or {}).get("secrets") or {})


def find_referenced(workflows_dir):
    referenced = {}
    for path in sorted(pathlib.Path(workflows_dir).glob("*.y*ml")):
        text = path.read_text()
        local = {p.upper() for p in local_params(yaml.safe_load(text) or {})}
        for m in SECRET_REF.finditer(text):
            name = m.group(1).upper()
            if name == "GITHUB_TOKEN" or name in local:
                continue
            line = text.count("\n", 0, m.start()) + 1
            referenced.setdefault(name, []).append((str(path), line))
    return referenced


def gh_secrets(api_path):
    out = subprocess.check_output(
        ["gh", "api", "--paginate", api_path, "-q", ".secrets[].name"], text=True)
    return {name.upper() for name in out.split()}


def main():
    referenced = find_referenced(".github/workflows")
    repo = os.environ["GITHUB_REPOSITORY"]
    owner = repo.split("/")[0]
    defined = gh_secrets(f"/repos/{repo}/actions/secrets") | gh_secrets(f"/orgs/{owner}/actions/secrets")
    missing = {n: locs for n, locs in referenced.items() if n not in defined}
    for name, locs in sorted(missing.items()):
        for f, line in locs:
            print(f"::error file={f},line={line}::Secret '{name}' is not defined in repo or org")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
