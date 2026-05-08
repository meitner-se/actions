#!/usr/bin/env python3
import os, re, subprocess, sys, pathlib, yaml

SECRET_REF = re.compile(r"\$\{\{\s*secrets\.([A-Z_][A-Z0-9_]*)\s*\}\}")

def local_params(doc):
    on = doc.get("on", doc.get(True))
    wc = (on or {}).get("workflow_call") if isinstance(on, dict) else None
    return set((wc or {}).get("secrets") or {})

referenced = {}
for path in sorted(pathlib.Path(".github/workflows").glob("*.y*ml")):
    text = path.read_text()
    local = local_params(yaml.safe_load(text) or {})
    for m in SECRET_REF.finditer(text):
        name = m.group(1)
        if name == "GITHUB_TOKEN" or name in local:
            continue
        line = text.count("\n", 0, m.start()) + 1
        referenced.setdefault(name, []).append((str(path), line))

repo = os.environ["GITHUB_REPOSITORY"]
owner = repo.split("/")[0]

def gh(path):
    out = subprocess.check_output(
        ["gh", "api", "--paginate", path, "-q", ".secrets[].name"], text=True)
    return set(out.split())

defined = gh(f"/repos/{repo}/actions/secrets") | gh(f"/orgs/{owner}/actions/secrets")

missing = {n: locs for n, locs in referenced.items() if n not in defined}
for name, locs in sorted(missing.items()):
    for f, line in locs:
        print(f"::error file={f},line={line}::Secret '{name}' is not defined in repo or org")
sys.exit(1 if missing else 0)
