"""Record installed distributions and license evidence without importing packages."""

import hashlib
import json
from importlib.metadata import distributions
from pathlib import Path

records = []
for dist in sorted(distributions(), key=lambda d: d.metadata["Name"].lower()):
    if dist.metadata["Name"] == "chunkforge":
        continue
    evidence = []
    for file in dist.files or []:
        if "license" in file.name.lower() or file.name.lower() in {"copying", "notice"}:
            path = Path(dist.locate_file(file))
            if path.is_file():
                evidence.append(
                    {"path": str(file), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                )
    records.append(
        {
            "name": dist.metadata["Name"],
            "version": dist.version,
            "license": dist.metadata.get("License-Expression") or dist.metadata.get("License"),
            "license_classifiers": [
                x for x in dist.metadata.get_all("Classifier", []) if x.startswith("License ::")
            ],
            "evidence": evidence,
        }
    )
Path("docs/dependency-inventory.json").write_text(json.dumps(records, indent=2) + "\n")
