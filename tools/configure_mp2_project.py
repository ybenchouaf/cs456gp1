"""Apply the recorded native GitHub blockers and existing project-board entries.

Run from an authenticated workstation: python tools/configure_mp2_project.py
Use --check for read-only verification, or --dependencies-only to skip Projects.
No token is read or printed by this script; GitHub CLI owns authentication.
"""

import argparse
import json
import shutil
import subprocess
from pathlib import Path


MANIFEST = Path(__file__).with_name("mp2_project.json")


def gh(*arguments):
    result = subprocess.run(
        ["gh", *map(str, arguments)], capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "GitHub CLI command failed.")
    return json.loads(result.stdout) if result.stdout.strip() else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--dependencies-only", action="store_true")
    parser.add_argument("--project-number", type=int)
    args = parser.parse_args(argv)
    if shutil.which("gh") is None:
        parser.error("Install GitHub CLI, then sign in with gh auth login.")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    repo = manifest["repository"]
    nodes = {issue["number"]: issue for issue in manifest["issues"]}
    missing = []

    # Confirm the recorded identities before making any change.
    for issue in nodes.values():
        current = gh("api", f"repos/{repo}/issues/{issue['number']}")
        if current["id"] != issue["id"]:
            raise RuntimeError(f"Issue #{issue['number']} identity changed; inspect the manifest.")

    for issue in nodes.values():
        endpoint = f"repos/{repo}/issues/{issue['number']}/dependencies/blocked_by"
        blockers = gh("api", endpoint + "?per_page=100")
        existing = {entry["id"] for entry in blockers}
        for parent_number in issue["blocked_by"]:
            parent = nodes[parent_number]
            if parent["id"] in existing:
                continue
            if args.check:
                missing.append(f"#{issue['number']} blocked by #{parent_number}")
            else:
                gh("api", endpoint, "--method", "POST", "-F", f"issue_id={parent['id']}")
                print(f"Linked #{issue['number']} blocked by #{parent_number}", flush=True)
        # Add only this plan's relationships; do not remove unrelated blockers.

    if not args.dependencies_only:
        owner = manifest["project_owner"]
        number = args.project_number or manifest["project_number"]
        board = gh("project", "item-list", number, "--owner", owner, "--limit", 1000, "--format", "json")
        urls = {item.get("content", {}).get("url") for item in board.get("items", [])}
        for issue in nodes.values():
            url = f"https://github.com/{repo}/issues/{issue['number']}"
            if url in urls:
                continue
            if args.check:
                missing.append(f"#{issue['number']} on project {number}")
            else:
                gh("project", "item-add", number, "--owner", owner, "--url", url, "--format", "json")
                print(f"Added #{issue['number']} to project {number}", flush=True)

    if missing:
        print("Pending native metadata:\n" + "\n".join(missing))
        return 1
    if not args.check:
        # Verify server state after applying the plan, not only command exit codes.
        verification = ["--check"]
        if args.dependencies_only:
            verification.append("--dependencies-only")
        if args.project_number:
            verification += ["--project-number", str(args.project_number)]
        return main(verification)
    print("Native issue blockers and requested project entries verified.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, ValueError) as error:
        raise SystemExit(f"Could not finish GitHub metadata: {error}")
