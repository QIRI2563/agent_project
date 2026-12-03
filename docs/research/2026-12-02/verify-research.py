"""Verify local research artifacts without making external requests."""
from collections import Counter
from pathlib import Path
import json
import re


root = Path(__file__).resolve().parent
required = [
    "proposal.md",
    "feature-backlog.md",
    "codex-competitors.md",
    "claude-market.md",
    "coordinator-evidence.md",
]
if (root / "opencode-feasibility.md").exists():
    required.append("opencode-feasibility.md")

documents = []
link_errors = []
for name in required:
    path = root / name
    content = path.read_text(encoding="utf-8")
    assert "\ufffd" not in content, f"Replacement character: {name}"
    assert content.strip(), f"Empty file: {name}"
    documents.append({"file": name, "bytes": path.stat().st_size, "lines": len(content.splitlines())})
    for target in re.findall(r"\]\(([^)]+)\)", content):
        if "://" in target or target.startswith("#"):
            continue
        target_file = path.parent / target.split("#")[0]
        if not target_file.exists():
            link_errors.append({"file": name, "target": target})

feature_text = (root / "feature-backlog.md").read_text(encoding="utf-8")
features = re.findall(r"^\| ([A-Z]\d{2}) \| (P[012]) \|", feature_text, re.M)
assert features, "No feature rows parsed"
ids = [feature_id for feature_id, _ in features]
assert len(ids) == len(set(ids)), "Duplicate feature IDs"
assert not link_errors, link_errors

print(json.dumps({
    "documents": documents,
    "features": len(features),
    "priorities": dict(Counter(priority for _, priority in features)),
    "local_link_errors": link_errors,
}, ensure_ascii=True, indent=2))
