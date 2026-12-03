#!/usr/bin/env python3
"""Say whether the repositories the posters are pinned to still stand where diagrams/src/bp.py says.

The build reads the sources at their pins and needs no network, so it cannot see two things this does:

- whether the blueprint's default branch has moved past BP_COMMIT, which means there is a newer blueprint to read
  (proof-posters:moving-pins);
- whether MIRROR_PIN and MIRROR_COMMIT are still on the mirror's MIRROR_BRANCH. The mirror's main branch has held
  another, condensed proof since 2026-11-25, and neither pin is on it; the branch that keeps the original proof is
  what keeps the pinned commits, and every link the posters make to them, reachable.

Exit 0 if the blueprint's default branch is at BP_COMMIT and the mirror's branch holds both pins, 1 otherwise. It
only reports: moving a pin is a person's reading, not this tool's. The mirror's branch is fetched without its
trees (a few megabytes of commits) into a temporary directory. Standard library and git only.

    python3 tools/check-upstream.py
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
PINS = ROOT / "diagrams" / "src" / "bp.py"
NAMES = ("BP_COMMIT", "MIRROR_PIN", "MIRROR_COMMIT", "MIRROR_BRANCH", "BP_URL", "MIRROR_URL")


def pins():
    """The pins, the mirror's branch and the two addresses, as bp.py assigns them: read as text, not imported."""
    src = PINS.read_text(encoding="utf-8")
    out = {}
    for name in NAMES:
        m = re.findall(rf'(?m)^{name} = "([^"]+)"$', src)
        if len(m) != 1:
            raise SystemExit(f"ERROR {PINS.relative_to(ROOT)} assigns {name} {len(m)} times, not once")
        out[name] = m[0]
    return out


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=600)


def blueprint(p):
    """1 unless the blueprint's default branch is at BP_COMMIT."""
    r = git("ls-remote", p["BP_URL"], "HEAD")
    head = r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else None
    if head is None:
        print(f"ERROR blueprint: cannot read {p['BP_URL']}: {r.stderr.strip()[:200]}")
        return 1
    if head.startswith(p["BP_COMMIT"]):
        print(f"same    blueprint: its default branch is at {head[:10]}, BP_COMMIT")
        return 0
    print(f"changed blueprint: its default branch is at {head[:10]}, BP_COMMIT is {p['BP_COMMIT']}")
    return 1


def mirror(p):
    """The number of the two mirror pins that are not on the mirror's MIRROR_BRANCH."""
    branch = p["MIRROR_BRANCH"]
    with tempfile.TemporaryDirectory() as tmp:
        git("init", "--quiet", "--bare", tmp)
        r = git("fetch", "--quiet", "--no-tags", "--filter=tree:0", p["MIRROR_URL"], f"refs/heads/{branch}", cwd=tmp)
        if r.returncode:
            print(f"ERROR mirror: cannot fetch the branch {branch} of {p['MIRROR_URL']}: {r.stderr.strip()[:200]}")
            return 2
        tip = git("rev-parse", "FETCH_HEAD", cwd=tmp).stdout.strip()
        bad = 0
        for name in ("MIRROR_PIN", "MIRROR_COMMIT"):
            on = git("merge-base", "--is-ancestor", f"{p[name]}^{{commit}}", "FETCH_HEAD", cwd=tmp).returncode == 0
            if on:
                print(f"same    mirror: {name} {p[name]} is on the branch {branch} (at {tip[:10]})")
            else:
                print(f"changed mirror: {name} {p[name]} is not on the branch {branch} (at {tip[:10]})")
                bad += 1
        return bad


def main():
    p = pins()
    bad = blueprint(p) + mirror(p)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
