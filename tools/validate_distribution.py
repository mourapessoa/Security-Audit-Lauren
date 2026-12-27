"""Check project metadata, references and the release archive using only the standard library."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

from build_plugin import ROOT, NAMES, read_manifest, require


def validate_metadata():
    catalog = json.loads((ROOT / "skills.sh.json").read_text(encoding="utf-8"))
    groups = catalog["groupings"]
    listed = [skill for group in groups for skill in group["skills"]]
    require(sorted(listed) == sorted(NAMES), "List each canonical skill exactly once on Skills.sh")
    require(all(group["title"].strip() and group["skills"] for group in groups), "Empty catalog group")
    require(not set(listed).intersection(catalog.get("hidden", [])), "Hidden canonical skill")
    for name in NAMES:
        root = ROOT / ".agents/skills" / name
        matter = (root / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
        require(len(matter) == 3 and not matter[0] and matter[2].strip(), name)
        # These two manifests use the same deliberately small YAML subset.
        prefix = f"name: {name}\ndescription: >-\n"
        require(matter[1].startswith(prefix), name)
        description = matter[1][len(prefix):].splitlines()
        require(description and all(line.startswith("  ") for line in description), name)
        require(0 < len(" ".join(line.strip() for line in description)) <= 1024, name)
        ui = (root / "agents/openai.yaml").read_text(encoding="utf-8")
        require(f"${name}" in ui and "allow_implicit_invocation: true" in ui, name)
    for p in ROOT.rglob("*.md"):
        if ".git" in p.parts:
            continue
        body = p.read_text(encoding="utf-8")
        require(body.strip() and body.count("```") % 2 == 0, str(p))
        for link in re.findall(r"\]\(([^)\s]+)\)", body):
            if link.startswith(("https://", "#")):
                continue
            path = (p.parent / link.split("#")[0]).resolve()
            require(path.is_relative_to(ROOT) and path.exists(), f"{p.name} broken link {link}")
            # Skills must remain portable when only one directory is installed.
            for name in NAMES:
                skill = ROOT / ".agents/skills" / name
                if p.is_relative_to(skill):
                    require(path.is_relative_to(skill), f"{name} references a file outside its installed directory")
    for base in (ROOT / ".agents/skills", ROOT / "tools", ROOT / "examples"):
        for source in base.rglob("*.py"):
            ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        for script in base.rglob("*.sh"):
            subprocess.run(["bash", "-n", str(script)], check=True)


def verify_package():
    subprocess.run([sys.executable, "-B", str(ROOT / "tools/build_plugin.py"), "--check"], check=True)
    meta = read_manifest()
    path = ROOT / "dist" / f"{meta['name']}-{meta['version']}.zip"
    with zipfile.ZipFile(path) as archive, TemporaryDirectory() as directory:
        require(archive.testzip() is None, "Corrupt archive")
        # The builder compared every byte with the reviewed sources before extraction.
        archive.extractall(directory)
        command = [sys.executable, "-B", "-E", "-s", "skills/security-audit/tests/demo.py"]
        data = json.loads(subprocess.check_output(command, cwd=directory, timeout=30))
        require(data["dashboard"]["remediation"] == {data["finding_id"]: "VERIFIED"}, "Plugin demo")
        print(f"Verified {len(archive.namelist())} ZIP members and packaged demo")


if __name__ == "__main__":
    validate_metadata()
    verify_package()
