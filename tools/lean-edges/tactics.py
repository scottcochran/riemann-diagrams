#!/usr/bin/env python3
"""Write diagrams/src/lean-tactics.json: the tactic steps written in the mirror's Lean source, counted from its text.

usage: tactics.py <blueprint dir> <mirror checkout> --meta <meta.json> > diagrams/src/lean-tactics.json

Reads every `.lean` file of the mirror checkout with the proof-posters plugin's count-tactics.py
(plugins/proof-posters/skills/reading-tactics/scripts/), whose docstring states the lexical rule and where it is
wrong, and sorts the words by that skill's references/families.toml. No Lean is built and nothing is elaborated:
the counts are of words in the text. The checkout must be at the meta file's `mirror` commit with no `.lean` file
changed or untracked; the script's rule number and the families file's hash must be the meta file's; the
blueprint must be at its `blueprint` commit. Otherwise it stops.

The file holds summaries only, so that it stays small:

- `totals`, as count-tactics.py gives them, with `tactic_declarations` (declarations with at least one step);
- `families`: per family its sentence, its steps, the declarations with at least one of its steps, and every
  word of it that was seen with its steps and declarations;
- `never_seen`, the family words not seen; `unclassified`, the UNCLASSIFIED_TOP words no family holds with the
  most steps, and `unclassified_rest`, the steps and words beyond them; `attributes`, the ATTRIBUTES_TOP most used;
- `areas`: per part of the tree (AREA below) its files, declarations, declarations with a `by`, steps, steps by
  family and unclassified steps; `subareas`, the same one directory deeper, for the parts under `src/`;
- `histogram`: the declarations with at least one step, by how many steps they have, in the buckets BUCKETS;
- `longest`: the LONGEST declarations with the most steps (steps, then file, then line), with file, line and
  steps by family;
- `findings`: every step of the families FINDINGS, with its word, file, declaration and line;
- `statements`: the blueprint's Lean names (each statement's `lean` list) against the declarations rule 2 of the
  script names. Per chapter: the names, those declared with at least one step, those declared with none (a
  definition, or a proof written as a term), those not declared under that name (a name made by a macro, a
  field or constructor, a namespace opened in a way the rule does not follow, or a name the tree no longer has),
  and the steps. `absent` lists the last kind in full. A name declared in two files counts once, by the first
  file in path order.

The area of a file: `src/<Dir>/…` is `<Dir>`; a file directly in `src/` is `src`; any other file is its first
directory. Standard library only, Python 3.12+.
"""
import collections
import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "graphs"))
from blueprint_graph import Graph  # noqa: E402

SKILL = pathlib.Path(__file__).resolve().parents[2] / "plugins/proof-posters/skills/reading-tactics"
UNCLASSIFIED_TOP = 40
ATTRIBUTES_TOP = 16
LONGEST = 24
BUCKETS = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]   # lower bounds: 1, 2–3, 4–7, …, 512 and more
FINDINGS = ("trust", "left-in")


def area(rel):
    parts = rel.split("/")
    if parts[0] != "src":
        return parts[0], None
    if len(parts) == 2:
        return "src", None
    return parts[1], (f"{parts[1]}/{parts[2]}" if len(parts) > 3 else f"{parts[1]} (top level)")


def git(path, *args):
    r = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"tactics.py: git {' '.join(args)} failed in {path}: {r.stderr.strip()}")
    return r.stdout.strip()


def ranked(counter):
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))


def main():
    args = sys.argv[1:]
    meta = json.loads(pathlib.Path(args[args.index("--meta") + 1]).read_text())
    del args[args.index("--meta"):args.index("--meta") + 2]
    bp_dir, root = pathlib.Path(args[0]), pathlib.Path(args[1]).resolve()

    spec = importlib.util.spec_from_file_location("count_tactics", SKILL / "scripts" / "count-tactics.py")
    ct = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ct)
    fam_path = SKILL / "references" / "families.toml"
    fam_sha = hashlib.sha256(fam_path.read_bytes()).hexdigest()
    if ct.RULE != meta["rule"] or fam_sha != meta["families_sha256"]:
        sys.exit(f"tactics.py: rule {ct.RULE} and families {fam_sha[:12]}…, the meta file has rule {meta['rule']} "
                 f"and {meta['families_sha256'][:12]}…")
    if git(root, "rev-parse", "HEAD") != meta["mirror"]:
        sys.exit(f"tactics.py: {root} is not at {meta['mirror']}")
    if git(root, "status", "--porcelain", "--", "*.lean"):
        sys.exit(f"tactics.py: a .lean file in {root} differs from the commit or is untracked")
    if git(bp_dir.parent, "rev-parse", "HEAD") != meta["blueprint"]:
        sys.exit(f"tactics.py: {bp_dir.parent} is not at {meta['blueprint']}")

    data, family = ct.load_families(fam_path)
    combinators = set(data["families"]["combinators"]["tactics"])
    ignore = set(data["ignore"]["words"])
    files = sorted(f for f in root.glob("**/*.lean") if f.is_file() and ".lake" not in f.relative_to(root).parts)

    words, word_decls, fam_decls, attributes = (collections.Counter() for _ in range(4))
    areas = collections.defaultdict(collections.Counter)
    subareas = collections.defaultdict(collections.Counter)
    hist = collections.Counter()
    longest, findings, declared, digest = [], [], {}, hashlib.sha256()
    n_decl = n_by = n_tac = n_sorry = 0
    for f in files:
        rel = f.relative_to(root).as_posix()
        raw = f.read_bytes()
        digest.update(f"{hashlib.sha256(raw).hexdigest()}  {rel}\n".encode())
        text = ct.blank(raw.decode("utf-8"))
        n_sorry += len(re.findall(r"(?<![A-Za-z0-9_'.])sorry(?![A-Za-z0-9_'?!])", text))
        for m in ct.ATTRIBUTE.finditer(text):
            for part in m.group(1).split(","):
                ws = [w for w in part.split() if w not in ("local", "scoped")]
                if ws:
                    attributes[ws[0]] += 1
        a, sub = area(rel)
        tallies = [areas[a]] + ([subareas[sub]] if sub else [])
        for t in tallies:
            t["files"] += 1
        for kind, name, line, body in ct.declarations(text):
            heads, has_by = ct.steps(body, family, combinators, ignore)
            n_decl += 1
            n_by += has_by
            declared.setdefault(name, len(heads))
            c = collections.Counter(heads)
            byfam = collections.Counter()
            for w, n in c.items():
                byfam[family.get(w, "unclassified")] += n
            for t in tallies:
                t["declarations"] += 1
                t["with_by"] += has_by
                t["steps"] += len(heads)
                for k, n in byfam.items():
                    t["family:" + k] += n
            if not heads:
                continue
            n_tac += 1
            words.update(c)
            word_decls.update(c.keys())
            fam_decls.update(byfam.keys())
            hist[max(b for b in BUCKETS if b <= len(heads))] += 1
            longest.append((-len(heads), rel, line, name, dict(sorted(byfam.items()))))
            longest = sorted(longest)[:LONGEST]
            for w in sorted(c):
                if family.get(w) in FINDINGS:
                    findings.append({"word": w, "family": family[w], "file": rel, "declaration": name, "line": line,
                                     "steps": c[w]})

    fams = {}
    for name, entry in data["families"].items():
        seen = {w: {"steps": words[w], "declarations": word_decls[w]} for w in entry["tactics"] if words[w]}
        fams[name] = {"say": entry["say"], "steps": sum(v["steps"] for v in seen.values()),
                      "declarations": fam_decls[name],
                      "words": dict(sorted(seen.items(), key=lambda kv: (-kv[1]["steps"], kv[0])))}
    uncl = ranked(collections.Counter({w: n for w, n in words.items() if w not in family}))
    classified = sum(v["steps"] for v in fams.values())

    def tally(t):
        return {"files": t["files"], "declarations": t["declarations"], "with_by": t["with_by"], "steps": t["steps"],
                "unclassified": t["family:unclassified"],
                "families": {k: t["family:" + k] for k in fams if t["family:" + k]}}

    g = Graph(str(bp_dir))
    chapters = collections.defaultdict(collections.Counter)
    absent = []
    for k in sorted(g.nodes):
        for name in g.nodes[k].get("lean") or []:
            t = chapters[g.nodes[k]["_chapter"]]
            t["names"] += 1
            if name not in declared:
                t["absent"] += 1
                absent.append([k, name])
            elif declared[name]:
                t["with_steps"] += 1
                t["steps"] += declared[name]
            else:
                t["no_steps"] += 1

    out = dict(meta)
    out["files_sha256"] = digest.hexdigest()
    out["totals"] = {"files": len(files), "declarations": n_decl, "declarations_with_by": n_by,
                     "tactic_declarations": n_tac, "steps": sum(words.values()), "classified": classified,
                     "unclassified": sum(words.values()) - classified, "unclassified_words": len(uncl),
                     "sorry_tokens": n_sorry}
    out["families"] = dict(sorted(fams.items(), key=lambda kv: (-kv[1]["steps"], kv[0])))
    out["never_seen"] = sorted(w for w in family if not words[w])
    out["unclassified"] = [{"word": w, "steps": n, "declarations": word_decls[w]} for w, n in uncl[:UNCLASSIFIED_TOP]]
    out["unclassified_rest"] = {"words": len(uncl[UNCLASSIFIED_TOP:]), "steps": sum(n for _, n in uncl[UNCLASSIFIED_TOP:])}
    out["attributes"] = [{"attribute": w, "uses": n} for w, n in ranked(attributes)[:ATTRIBUTES_TOP]]
    out["areas"] = {k: tally(areas[k]) for k in sorted(areas)}
    out["subareas"] = {k: tally(subareas[k]) for k in sorted(subareas)}
    out["histogram"] = [{"from": b, "declarations": hist[b]} for b in BUCKETS]
    out["longest"] = [{"declaration": name, "file": rel, "line": line, "steps": -n, "families": byfam}
                      for n, rel, line, name, byfam in longest]
    out["findings"] = sorted(findings, key=lambda x: (x["family"], x["file"], x["line"], x["word"]))
    out["statements"] = {"chapters": {k: {f: chapters[k][f] for f in ("names", "with_steps", "no_steps", "absent", "steps")}
                                      for k in sorted(chapters)},
                         "absent": absent}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
