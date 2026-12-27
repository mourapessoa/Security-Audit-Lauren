"""Optional read-only visibility check. No project files, account tokens or audit data are read."""
from datetime import datetime, timezone
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

REPO = "mourapessoa/Security-Audit-Lauren"
NAMES = ("security-audit", "secure-code")


def fetch(url):
    request = Request(url, headers={"User-Agent": "Lauren-distribution-check/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read(2_000_000))


def status():
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "repository": REPO}
    try:
        metadata = fetch("https://api.github.com/repos/" + REPO)
        report["github"] = {k: metadata[k] for k in ("stargazers_count", "forks_count", "default_branch")}
    except (OSError, KeyError, TypeError, ValueError):
        report["github"] = "unavailable"
    for name in NAMES:
        try:
            query = urlencode({"q": name, "limit": 100, "owner": REPO.split("/")[0]})
            skills = fetch("https://skills.sh/api/search?" + query)["skills"]
            exact = (REPO + "/" + name).lower()
            entry = next((item for item in skills if str(item["id"]).lower() == exact), None)
            report[name] = {"search": "not-returned"} if entry is None else {
                "search": "found", "id": entry["id"], "reported_installs": entry.get("installs")}
        except (OSError, KeyError, TypeError, ValueError):
            report[name] = {"search": "unavailable"}
    return report


if __name__ == "__main__":
    print(json.dumps(status(), indent=2))
