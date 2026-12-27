"""Create a byte-reproducible, skills-only Agent Plugins ZIP from the canonical skill files."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("secure-code", "security-audit")
PREFIX = ".agents/skills/"
MANIFEST = ROOT / "plugin/plugin.json"


def require(value, message):
    if not value:
        raise ValueError(message)


def read_manifest():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    require(data["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", "Unexpected schema")
    require(data["name"] == "lauren-security-intelligence", "Unexpected package name")
    require(re.fullmatch(r"\d+\.\d+\.\d+", data["version"]), "Use a release version")
    ui = data["extensions"]["com.openai"]["interface"]
    for field, size in {"displayName": 30, "shortDescription": 30, "longDescription": 4000,
                        "developerName": 80}.items():
        require(0 < len(ui[field].strip()) <= size, field)
    require(ui["category"] == "Developer Tools", "Unexpected category")
    require(1 <= len(ui["defaultPrompt"]) <= 3 and
            all(0 < len(p) <= 128 for p in ui["defaultPrompt"]), "Prompt limits")
    for icon in ("logo", "composerIcon"):
        require(ui[icon] == "./assets/lauren.svg", icon)
    svg = ET.parse(ROOT / "plugin/assets/lauren.svg").getroot()
    require(int(svg.attrib["width"]) == int(svg.attrib["height"]) == 512, "Check square icon")
    return data


def contents():
    # Use only tracked files in the two packages. Ignore caches, local state and user files.
    files = {"plugin.json": MANIFEST, "assets/lauren.svg": ROOT / "plugin/assets/lauren.svg"}
    listing = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *(PREFIX + name for name in NAMES)], cwd=ROOT)
    for filename in listing.decode("utf-8").split("\0"):
        if not filename:
            continue
        relative = Path(filename.removeprefix(PREFIX))
        require(relative.parts[0] in NAMES and (relative.suffix in {".py", ".md", ".sh", ".yaml"} or
                relative.as_posix() == "security-audit/references/runtime.json"),
                f"Unexpected skill file {relative}")
        require(not any(p.startswith(".") for p in relative.parts), "Hidden file in bundle")
        files["skills/" + relative.as_posix()] = ROOT / filename
    for name in NAMES:
        require(f"skills/{name}/SKILL.md" in files, f"Missing {name}")
    if (ROOT / "LICENSE").is_file():
        files["LICENSE"] = ROOT / "LICENSE"
    for name, path in sorted(files.items()):
        require(path.resolve() == path and path.is_file(), f"Unsafe source {name}")
        require(0 < path.stat().st_size < 2_000_000, f"Unexpected size {name}")
        yield name, path.read_bytes()


def package():
    buffer = io.BytesIO()
    # Stored entries avoid byte differences across zlib versions. Dates and permissions are fixed.
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, body in contents():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if name.endswith(".sh") else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, body)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the existing release without writing")
    args = parser.parse_args()
    manifest = read_manifest()
    target = ROOT / "dist" / f"{manifest['name']}-{manifest['version']}.zip"
    raw = package()
    fingerprint = hashlib.sha256(raw).hexdigest()
    checksum = target.with_suffix(".zip.sha256")
    line = f"{fingerprint}  {target.name}\n".encode()
    if args.check:
        require(target.read_bytes() == raw, "Package does not match source")
        require(checksum.read_bytes() == line, "Checksum mismatch")
    else:
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(raw)
        checksum.write_bytes(line)
    print(target.name, len(raw), fingerprint)


if __name__ == "__main__":
    main()
