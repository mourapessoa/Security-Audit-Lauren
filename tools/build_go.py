"""Maintainer packaging only. Neither Go artifact requires Python on the receiving host."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

from build_plugin import ROOT, read_manifest, require

SKILL = ROOT / ".agents/skills/security-audit"
ENV = {**os.environ, "GOWORK": "off", "GOTOOLCHAIN": "local", "GOPROXY": "off",
       "CGO_ENABLED": "0", "GOOS": "linux", "GOARCH": "amd64", "GOAMD64": "v1",
       "GOFLAGS": "", "GOEXPERIMENT": ""}
VERSION = read_manifest()["version"]


def go(*args, cwd=ROOT):
    return subprocess.check_output(["go", *args], cwd=cwd, env=ENV, timeout=180)


def sources():
    package = json.loads(go("list", "-json", "."))
    files = ["go.mod", *package["GoFiles"], *package["TestGoFiles"], *package["EmbedFiles"]]
    cli = json.loads(go("list", "-json", "./cmd/lauren"))
    files.extend("cmd/lauren/" + name for name in cli["GoFiles"] + cli["TestGoFiles"])
    require(all(f.endswith((".go", ".mod", ".json", ".md")) for f in files), "Unexpected Go source")
    return {name: (ROOT / name).read_bytes() for name in files}


def archive(name, items, check):
    path = ROOT / "dist" / f"lauren-go-{VERSION}-{name}.zip"
    buffer = BytesIO()
    with ZipFile(buffer, "w") as out:
        for filename, data in sorted(items.items()):
            meta = ZipInfo(filename)
            meta.create_system = 3
            meta.external_attr = (stat.S_IFREG | (0o755 if filename == "lauren" else 0o644)) << 16
            out.writestr(meta, data)
    data = buffer.getvalue()
    checksum = path.with_suffix(".zip.sha256")
    line = f"{sha256(data).hexdigest()}  {path.name}\n"
    if check:
        require(path.read_bytes() == data and checksum.read_text() == line, f"Rebuild {path.name}")
    else:
        path.write_bytes(data)
        checksum.write_text(line)
    print(line.strip())
    return data


def parity(binary, folder):
    """Run a real round trip against both command-line implementations in isolated state."""
    sys.path.insert(0, str(SKILL / "scripts"))
    from checklist import catalog, extended_controls
    from workers import specialist

    native = json.loads(subprocess.check_output([binary, "catalog"]))["controls"]
    original = {**catalog(), **extended_controls()}
    require(native.keys() == original.keys(), "Catalog IDs")
    for key, spec in original.items():
        base = spec.get("base", key)
        require(native[key]["worker"] == specialist(base) and all(
            native[key][field] == spec[field] for field in ("title", "description", "expected_result")
        ), f"Inconsistent control {key}")
    project = folder / "fixture"
    project.mkdir()
    samples = (SKILL / "references/go-only.md").read_text().split("```json\n")[1:]
    scope, message = [json.loads(block.split("```")[0]) for block in samples]
    scope.pop("policy")
    scope.pop("read_metadata")
    outputs = []
    for label, cli in (("python", [sys.executable, "-B", SKILL / "scripts/engine.py"]), ("go", [binary])):
        def invoke(action, body=None):
            args = [*cli, action, "--state", folder / label, "--project", project, "--audit", "sample"]
            return json.loads(subprocess.check_output(args, input=json.dumps(body or {}).encode(), timeout=10))

        invoke("init", scope)
        task = invoke("plan")
        packet = invoke("packet", {"task": task["task"], "worker": task["worker"]})
        receipt = invoke("submit", dict(message, task=task["task"], worker=task["worker"]))
        following = invoke("plan")
        next_packet = invoke("packet", {"task": following["task"], "worker": following["worker"]})
        outputs.append((task["worker"], task["check"], packet["contract"], packet["language_profiles"]["go"]["topics"],
                        len(receipt["evidence"]), next_packet["test"]["title"]))
    require(outputs[0] == outputs[1], "Inconsistent planner response")
    print(f"Verified {len(native)} controls, Worker routing and first review round")


def main(check):
    require(go("env", "GOVERSION").strip() == b"go1.26.12", "Use Go 1.26.12 for release reproducibility")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        src = folder / "src"
        blob = archive("source", sources(), check)
        with ZipFile(BytesIO(blob)) as z:
            z.extractall(src)
        binary = folder / "lauren"
        go("test", "-count=1", "./...", cwd=src)
        go("build", "-buildvcs=false", "-trimpath", "-ldflags=-s -w -buildid=", "-o", binary, "./cmd/lauren", cwd=src)
        require(json.loads(subprocess.check_output([binary, "version"]))["version"] == VERSION, "Inconsistent version")
        skill = subprocess.check_output([binary, "skill"])
        require(skill == (SKILL / "references/go-only.md").read_bytes(), "Go guide mismatch")
        archive("linux-amd64", {"lauren": binary.read_bytes(), "security-audit/SKILL.md": skill}, check)
        parity(binary, folder)
        outcome = json.loads(subprocess.check_output([binary, "demo"], env={"PATH": "", "TMPDIR": tmp}, timeout=10))
        require(outcome["state"] == "closed" and list(outcome["remediation"].values()) == ["VERIFIED"], "Native demo")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    main(parser.parse_args().check)
