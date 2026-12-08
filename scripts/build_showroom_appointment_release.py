"""Build the two-file appointment-only showroom follow-up."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.build_relocation_release import BASELINE, ROOT, project


CONTACT = "shop/templates/shop/else/contact.html"
SHOWROOM = "shop/showroom.py"
# Installed December relocation release, not the pre-relocation baseline.
PREVIOUS = {
    SHOWROOM: "b58f13d211718a0cf72d69ef9ed09a90be63901b2da5a917470af25963b22aef",
    CONTACT: "379c55df94e01f4106abb97ff868a0de14a9ca799f64eeac3413850558c9d1b9",
}


def build(output):
    output = Path(output)
    audit = json.loads((BASELINE.parent / "runtime-source-manifest.json").read_text())
    baseline = (BASELINE / CONTACT).read_bytes()
    if hashlib.sha256(baseline).hexdigest() != audit["baseline_sha256"][CONTACT]:
        raise ValueError("Audited contact baseline changed")
    files = {
        SHOWROOM: (ROOT / SHOWROOM).read_bytes(),
        CONTACT: project(CONTACT, baseline.decode("utf-8")).encode("utf-8"),
    }
    manifest = {
        "release_files": list(files),
        "expected_production_sha256": PREVIOUS,
        "sha256": {},
    }
    for name, content in files.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        manifest["sha256"][name] = hashlib.sha256(content).hexdigest()
    (output / "sales-flow-release.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    build(parser.parse_args().output)
