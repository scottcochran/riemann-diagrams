#!/usr/bin/env python3
"""Check the proof-posters plugin, and stage a release of it: the plugin's own release track (PLAN.md, Phase 5b).

    python3 tools/plugin-release.py check [--base REF] [--tag TAG]
    python3 tools/plugin-release.py stage TAG DIR

`check` reads the tree and prints an ERROR line, and exits 1, for:

- plugins/proof-posters/.claude-plugin/plugin.json that does not parse, has no name, or whose version is not
  MAJOR.MINOR.PATCH;
- a marketplace (.claude-plugin/marketplace.json) that does not list the plugin by that name at ./plugins/proof-posters;
- a skill folder with no SKILL.md, or whose SKILL.md front matter has no `name` equal to the folder's or no
  `description`, or a description over 1024 characters;
- a skill the plugin's README does not link (skills/<name>/SKILL.md);
- a script under a skill's scripts/ that does not parse as Python;
- copies of `load_config`, `pin_value` or `tree_prefix` in the scripts that differ (the README says they are kept identical);
- with --base REF: a file under the plugin's skills/ or .claude-plugin/ that differs from REF while the version is
  not greater than REF's. Those two folders are what an install loads, and an install finds an update by the
  version alone. The plugin's README and licences may change without one;
- with --tag TAG: a tag that is not proof-posters-v<the version>, or a version not greater than every earlier
  proof-posters-v* tag's.

`stage` writes into DIR what a release publishes, from the tree at HEAD, which the caller has checked out at TAG:

- proof-posters-<version>.zip, the plugin folder, as an install copies it;
- proof-posters-<version>-<skill>.zip per skill, the skill's folder alone, to upload as a skill elsewhere;
- plugin-release.json: the tag, the version, the commit, the skills and the run;
- SHA256SUMS over the others.

It also writes the release's notes to notes.md beside DIR: the tag's message, how to install at the tag, and
the skills.

A zip holds the files git tracks, in path order, each dated by the tagged commit and with git's mode, so the same
tag gives the same bytes. Standard library only, Python 3.11+.
"""
import ast
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGIN = "plugins/proof-posters"
PREFIX = "proof-posters-v"
SHARED = ("load_config", "pin_value", "tree_prefix")
LOADED = (f"{PLUGIN}/skills", f"{PLUGIN}/.claude-plugin")


def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"plugin-release: git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.strip() if r.returncode == 0 else None


def semver(s):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def manifest(text):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None


def front_matter(text):
    """The `key: value` lines between the first two `---` lines; a value in double quotes is unquoted as JSON."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---" or "---" not in [l.strip() for l in lines[1:]]:
        return None
    out = {}
    for line in lines[1:[l.strip() for l in lines[1:]].index("---") + 1]:
        key, sep, value = line.partition(":")
        if sep and re.fullmatch(r"[A-Za-z_-]+", key.strip()):
            value = value.strip()
            if value.startswith('"'):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    pass
            out[key.strip()] = value
    return out


def skills():
    return sorted(p.name for p in (ROOT / PLUGIN / "skills").iterdir() if p.is_dir())


def check(argv):
    errors = []
    opt = {argv[i]: argv[i + 1] for i in range(0, len(argv) - 1) if argv[i] in ("--base", "--tag")}
    pj = manifest((ROOT / PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    if pj is None or not pj.get("name"):
        sys.exit(f"ERROR {PLUGIN}/.claude-plugin/plugin.json does not parse, or has no name")
    version = pj.get("version")
    if not semver(version):
        errors.append(f"plugin.json: version {version!r} is not MAJOR.MINOR.PATCH")
    mk = manifest((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")) or {}
    if not any(p.get("name") == pj["name"] and p.get("source") == f"./{PLUGIN}" for p in mk.get("plugins", [])):
        errors.append(f".claude-plugin/marketplace.json does not list {pj['name']} at ./{PLUGIN}")

    readme = (ROOT / PLUGIN / "README.md").read_text(encoding="utf-8")
    copies = {name: {} for name in SHARED}
    for s in skills():
        d = ROOT / PLUGIN / "skills" / s
        if not (d / "SKILL.md").is_file():
            errors.append(f"skills/{s}: no SKILL.md")
            continue
        fm = front_matter((d / "SKILL.md").read_text(encoding="utf-8"))
        if fm is None:
            errors.append(f"skills/{s}/SKILL.md: no front matter")
        else:
            if fm.get("name") != s:
                errors.append(f"skills/{s}/SKILL.md: name is {fm.get('name')!r}, the folder is {s}")
            if not fm.get("description"):
                errors.append(f"skills/{s}/SKILL.md: no description")
            elif len(fm["description"]) > 1024:
                errors.append(f"skills/{s}/SKILL.md: the description is {len(fm['description'])} characters, over 1024")
        if f"skills/{s}/SKILL.md" not in readme:
            errors.append(f"README.md does not link skills/{s}/SKILL.md")
        for f in sorted((d / "scripts").glob("*.py")) if (d / "scripts").is_dir() else []:
            rel = f.relative_to(ROOT / PLUGIN).as_posix()
            src = f.read_text(encoding="utf-8")
            try:
                tree = ast.parse(src, filename=rel)
            except SyntaxError as e:
                errors.append(f"{rel}: not Python ({e.msg}, line {e.lineno})")
                continue
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and node.name in copies:
                    copies[node.name][rel] = ast.get_source_segment(src, node)
    for name, found in copies.items():
        if len(set(found.values())) > 1:
            groups = {}
            for rel, text in found.items():
                groups.setdefault(hashlib.sha256(text.encode()).hexdigest()[:8], []).append(rel)
            errors.append(f"the copies of {name} differ: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in sorted(groups.items())))

    if "--base" in opt and semver(version):
        base = opt["--base"]
        changed = (git("diff", "--name-only", f"{base}...HEAD", "--", *LOADED) or "").split("\n")
        changed = [c for c in changed if c]
        old = manifest(git("show", f"{base}:{PLUGIN}/.claude-plugin/plugin.json", check=False))
        old_v = semver((old or {}).get("version"))
        if changed and old_v and semver(version) <= old_v:
            errors.append(f"{len(changed)} files an install loads differ from {base} ({changed[0]}"
                          f"{', …' if len(changed) > 1 else ''}) and the version is still {version}: raise it in "
                          "plugin.json, or an install will not see the change")
    if "--tag" in opt and semver(version):
        tag = opt["--tag"]
        if tag != PREFIX + version:
            errors.append(f"the tag is {tag}, plugin.json's version makes it {PREFIX}{version}")
        for other in (git("tag", "-l", PREFIX + "*") or "").split("\n"):
            v = semver(other[len(PREFIX):])
            if other and other != tag and v and v >= semver(version):
                errors.append(f"{other} exists, and {version} is not greater")

    for e in errors:
        print("ERROR " + e)
    print(f"plugin-release: {pj['name']} {version}, {len(skills())} skills, "
          f"{sum(len(v) for v in copies.values())} shared function copies"
          + (f", against {opt['--base']}" if "--base" in opt else "") + (f", tag {opt['--tag']}" if "--tag" in opt else ""))
    return 1 if errors else 0


def write_zip(path, folder, prefix, when):
    """The files git tracks under `folder`, as prefix/<path under folder>, dated `when`, with git's modes."""
    listing = git("ls-files", "-s", "-z", "--", folder)
    entries = []
    for rec in listing.split("\0"):
        if rec:
            meta, name = rec.split("\t", 1)
            entries.append((name, meta.split()[0]))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, mode in sorted(entries):
            info = zipfile.ZipInfo(f"{prefix}/{name[len(folder) + 1:]}", date_time=when)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100755 if mode == "100755" else 0o100644) << 16
            z.writestr(info, (ROOT / name).read_bytes(), compresslevel=9)
    return len(entries)


def stage(tag, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    pj = json.loads((ROOT / PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    version, name = pj["version"], pj["name"]
    if tag != PREFIX + version:
        sys.exit(f"plugin-release: the tag is {tag}, plugin.json's version makes it {PREFIX}{version}")
    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--", PLUGIN):
        sys.exit(f"plugin-release: {PLUGIN} differs from the commit")
    t = git("show", "-s", "--format=%cd", "--date=format-local:%Y %m %d %H %M %S", "HEAD")
    env_tz = os.environ.get("TZ")
    if env_tz != "UTC":
        sys.exit("plugin-release: run stage with TZ=UTC, so that the zips' dates do not depend on the machine")
    when = tuple(int(x) for x in t.split())
    n = write_zip(out / f"{name}-{version}.zip", PLUGIN, name, when)
    per = {}
    for s in skills():
        per[s] = write_zip(out / f"{name}-{version}-{s}.zip", f"{PLUGIN}/skills/{s}", s, when)
    server, repo = os.environ.get("GITHUB_SERVER_URL", "https://github.com"), os.environ.get("GITHUB_REPOSITORY", "")
    run = os.environ.get("GITHUB_RUN_ID")
    record = {"tag": tag, "plugin": name, "version": version, "commit": commit,
              "commit_url": f"{server}/{repo}/commit/{commit}" if repo else None,
              "files": n, "skills": per,
              "run": {"id": run, "url": f"{server}/{repo}/actions/runs/{run}"} if run and repo else None}
    (out / "plugin-release.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    names = sorted(p.name for p in out.iterdir() if p.name != "SHA256SUMS")
    (out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((out / f).read_bytes()).hexdigest()}  {f}\n" for f in names),
                                    encoding="utf-8")
    message = git("tag", "-l", "--format=%(contents)", tag) or ""
    slug = repo or "scottcochran/riemann-diagrams"
    notes = [message.strip(), "", "## Installing this release", "",
             "In a Claude Code session, add the marketplace at this tag, then install:", "", "```",
             f"/plugin marketplace add {slug}#{tag}", f"/plugin install {name}@riemann-diagrams", "```", "",
             f"Added without `#{tag}`, the marketplace follows the default branch, which may be ahead of this "
             "release.", "", "## What is in it", "",
             f"`{name}` {version}, {n} files, at [{commit[:10]}]({record['commit_url'] or commit}).", "",
             "| Skill | Files | Its folder alone |", "|---|---|---|"]
    notes += [f"| `{s}` | {per[s]} | `{name}-{version}-{s}.zip` |" for s in per]
    notes += ["", f"`{name}-{version}.zip` is the plugin folder as an install copies it. Each skill's zip can be "
              "uploaded as a skill where plugins are not used. `SHA256SUMS` covers every other asset, and "
              "`plugin-release.json` records the tag, the commit and the run.", ""]
    if record["run"]:
        notes += [f"Checked and staged by [run {run}]({record['run']['url']}).", ""]
    notes += ["The scripts are under the Apache License 2.0 (`LICENSE`) and the Markdown under CC BY 4.0 "
              "(`LICENSE-DOCS`), both in the plugin's folder.", ""]
    (out.parent / "notes.md").write_text("\n".join(notes), encoding="utf-8")
    print(f"plugin-release: staged {name} {version} at {commit[:10]}: {len(names)} assets and SHA256SUMS in {out}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["check"]:
        sys.exit(check(a[1:]))
    if a[:1] == ["stage"] and len(a) == 3:
        sys.exit(stage(a[1], a[2]))
    sys.exit(__doc__)
