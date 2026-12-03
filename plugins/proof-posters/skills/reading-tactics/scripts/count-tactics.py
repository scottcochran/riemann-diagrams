#!/usr/bin/env python3
"""Count the tactic steps written in a Lean 4 project's source, by a lexical rule, without building any Lean.

    python3 count-tactics.py --root CHECKOUT [--families FILE] [--out FILE] [GLOB ...]

Reads every file under CHECKOUT that a GLOB matches (default `**/*.lean`; anything under `.lake/` is left out)
and writes one JSON object, to --out or to standard output: per declaration, the words that open its tactic
steps; and over all files, the count of each word, of each family of words (--families, default
`../references/families.toml` beside this script), of each word no family holds (`unclassified`), of each
attribute, and of the token `sorry`. CHECKOUT's commit is recorded when it is a git tree, with whether a `.lean`
file there differs from it or is untracked. Unchanged files give unchanged bytes.

This reads text. It does not elaborate, so it sees what was written, not what ran. The rule, in order:

1. Comments (`--` to the end of the line, `/- -/` nested, docstrings included) and string literals are blanked.
   A `'` after a letter, digit, `_`, `'`, `?` or `!` is part of a name; otherwise it opens a character literal.
2. A declaration opens at a line starting in column 0 with, after any `@[...]` and modifiers, one of
   `theorem lemma def instance example abbrev structure class inductive opaque axiom`. It runs to the next line
   that starts in column 0 with anything but `| where termination_by decreasing_by deriving with ) ] } ⟩`.
   Its name is the next word, prefixed by the open `namespace`s (a leading `_root_.` removes the prefix); a
   declaration with no name is `<kind>@<line>`. `mutual` blocks and names made by macros are not followed.
3. Inside a declaration nothing is a step before the first `by`. From there a word is the head of a step when
   it comes first after `by`, after a line break, after `;`, `<;>`, a `·` bullet (or a `.` opening a line) or
   `=>`, after a head of the combinators family, after a `|` of a `first` (on its line, or opening the lines
   below it), or after a `(` that is itself in such a place. A head is `[A-Za-z_][A-Za-z0-9_]*['?!]*`, so a
   dotted name is not one. A word is not a head when it is a lone `_`, when [ignore].words of the families
   file holds it, or when it opens a line, no family holds it, and `:=` or `:` follows it (a field or a
   binder). Each `<;>` is counted as a step of its own.

Where the rule is wrong, and in which direction: the first line of a term that continues below a step counts
its opening word as a head (it lands in `unclassified`, or, when the word is also a tactic's name, in that
tactic's count); a term-mode `calc`, `show`, `have`, `match` or `fun x => simp_lemma` after the first `by` is
counted as a step; a tactic written by a macro or a project's own syntax is seen only by its own word; a tactic
run inside another (the `simp` that `field_simp` or `positivity` calls) is not seen at all. Read `unclassified`
before trusting a total: it holds both the tactics the families file lacks and the rule's misreadings.

Exit 1 with an ERROR line when the families file gives a word to two families, when no file matches, or when a
file is not UTF-8. Standard library only, Python 3.11+.
"""
import collections
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tomllib

RULE = 1  # raise when the rule above changes: every count rests on it
KINDS = ("theorem", "lemma", "def", "instance", "example", "abbrev", "structure", "class", "inductive", "opaque",
         "axiom")
MODIFIERS = ("private", "protected", "public", "noncomputable", "unsafe", "partial", "nonrec", "scoped", "local")
CONTINUES = ("|", "where", "termination_by", "decreasing_by", "deriving", "with", ")", "]", "}", "⟩")
NAME_TAIL = re.compile(r"[A-Za-z0-9_'?!]")
TOKEN = re.compile(r"<;>|:=|=>|[A-Za-z_][A-Za-z0-9_]*['?!]*(?:\.[A-Za-z_«][^\s()\[\]{}⟨⟩,;:]*)*|\n|[·;|():]|\S")
HEAD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*['?!]*\Z")
DECL = re.compile(r"((?:@\[[^\]]*\]\s*)*)((?:(?:%s)\s+)*)(%s)\b[ \t]*(\S*)" % ("|".join(MODIFIERS), "|".join(KINDS)))
ATTRIBUTE = re.compile(r"(?:@\[|^attribute\s*\[)([^\]]*)\]", re.M)


def blank(text):
    """`text` with comments and string and character literals replaced by spaces, line breaks kept."""
    out, i, n = [], 0, len(text)

    def skip(j):
        out.append(re.sub(r"[^\n]", " ", text[i:j]))
        return j

    while i < n:
        c = text[i]
        if text.startswith("--", i):
            j = text.find("\n", i)
            i = skip(n if j < 0 else j)
        elif text.startswith("/-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth, j = depth + 1, j + 2
                elif text.startswith("-/", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            i = skip(j)
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            i = skip(min(j + 1, n))
        elif c == "'" and not (i and NAME_TAIL.match(text[i - 1])):
            m = re.compile(r"'(?:\\.[^']*|[^'\\\n])'").match(text, i)
            if m:
                i = skip(m.end())
            else:
                out.append(c)
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def declarations(text):
    """The declarations of blanked `text`, as (kind, name, line number, body), by rule 2."""
    lines = text.split("\n")
    spaces, found, cur = [], [], None
    for no, line in enumerate(lines, 1):
        if not line or line[0] in " \t":
            if cur:
                cur[3].append(line)
            continue
        first = line.split(None, 1)[0]
        m = DECL.match(line)
        if cur and not m and (first in CONTINUES or line[0] in "|)]}⟩"):
            cur[3].append(line)
            continue
        cur = None
        words = line.split()
        if first == "namespace" and len(words) > 1:
            spaces.append(("namespace", words[1]))
        elif first in ("section", "noncomputable") and "section" in words[:2] and not m:
            spaces.append(("section", ""))
        elif first == "end" and spaces:
            spaces.pop()
        if m:
            kind, name = m.group(3), m.group(4).split("(")[0].split("{")[0].split("[")[0].rstrip(":")
            if not name or not re.match(r"[A-Za-z_«]", name):
                name = f"{kind}@{no}"
            elif name.startswith("_root_."):
                name = name[len("_root_."):]
            else:
                name = ".".join([s for k, s in spaces if k == "namespace"] + [name])
            cur = [kind, name, no, [line[m.end(3):]]]
            found.append(cur)
    return [(k, name, no, "\n".join(body)) for k, name, no, body in found]


def steps(body, known, combinators, ignore):
    """The heads of the tactic steps of a declaration's blanked body, in order, by rule 3; and whether it has a `by`."""
    tokens = TOKEN.findall(body)
    heads, seen_by, here, line_start, in_first, depth = [], False, False, False, False, []
    for i, t in enumerate(tokens):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if t == "\n":
            here, line_start = seen_by, True
            continue
        if t == "by":
            seen_by, here, line_start = True, True, False
            continue
        if not seen_by:
            continue
        if line_start and t != "|":
            in_first = False
        if t == "<;>":
            heads.append(t)
            here = True
        elif t in (";", "·", "=>") or (t == "." and line_start):
            here = True
        elif t == "|" and in_first:
            here = True
        elif t == "(":
            depth.append(here)
        elif t == ")":
            if depth:
                depth.pop()
            here = False
        elif here and HEAD.match(t):
            if t in ignore or t == "_" or (line_start and t not in known and nxt in (":=", ":")):
                here = False
            else:
                heads.append(t)
                here = t in combinators
                in_first = in_first or t == "first"
        else:
            here = False
        line_start = False
    return heads, seen_by


def load_families(path):
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    family, twice = {}, []
    for name, entry in sorted(data.get("families", {}).items()):
        for word in entry["tactics"]:
            if word in family:
                twice.append(f"{word} is in {family[word]} and in {name}")
            family[word] = name
    if twice:
        sys.exit("ERROR count-tactics: " + "; ".join(twice) + f" ({path}): a word belongs to one family")
    return data, family


def commit_of(root):
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True)
    if r.returncode != 0:
        return None, None
    d = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", "*.lean"], capture_output=True, text=True)
    return r.stdout.strip(), bool(d.stdout.strip())


def main(argv):
    opts, globs, i = {}, [], 0
    while i < len(argv):
        if argv[i] in ("--root", "--families", "--out"):
            if i + 1 >= len(argv):
                sys.exit(f"count-tactics: {argv[i]} needs a value")
            opts[argv[i]] = argv[i + 1]
            i += 2
        elif argv[i].startswith("--"):
            sys.exit(f"count-tactics: unknown option {argv[i]}")
        else:
            globs.append(argv[i])
            i += 1
    if "--root" not in opts:
        sys.exit("count-tactics: --root CHECKOUT is needed: the directory the Lean sources are read from")
    root = pathlib.Path(opts["--root"]).resolve()
    fam_path = pathlib.Path(opts.get("--families") or pathlib.Path(__file__).resolve().parent.parent / "references" / "families.toml")
    data, family = load_families(fam_path)
    combinators = set(data["families"].get("combinators", {}).get("tactics", []))
    ignore = set(data.get("ignore", {}).get("words", []))
    files = sorted({f for g in (globs or ["**/*.lean"]) for f in root.glob(g)
                    if f.is_file() and ".lake" not in f.relative_to(root).parts})
    if not files:
        sys.exit(f"ERROR count-tactics: no file under {root} matches {globs or ['**/*.lean']}")

    tactics, attributes = collections.Counter(), collections.Counter()
    out_files, n_decl, n_by, n_sorry = {}, 0, 0, 0
    for f in files:
        rel = f.relative_to(root).as_posix()
        raw = f.read_bytes()
        try:
            text = blank(raw.decode("utf-8"))
        except UnicodeDecodeError as e:
            sys.exit(f"ERROR count-tactics: {rel} is not UTF-8 ({e})")
        n_sorry += len(re.findall(r"(?<![A-Za-z0-9_'.])sorry(?![A-Za-z0-9_'?!])", text))
        for m in ATTRIBUTE.finditer(text):
            for part in m.group(1).split(","):
                words = [w for w in part.split() if w not in ("local", "scoped")]
                if words:
                    attributes[words[0]] += 1
        decls = []
        for kind, name, line, body in declarations(text):
            heads, has_by = steps(body, family, combinators, ignore)
            n_decl += 1
            n_by += has_by
            tactics.update(heads)
            if heads:
                decls.append({"name": name, "kind": kind, "line": line,
                              "steps": dict(sorted(collections.Counter(heads).items()))})
        out_files[rel] = {"sha256": hashlib.sha256(raw).hexdigest(), "declarations": decls}

    def ranked(counter):
        return dict(sorted(counter.items(), key=lambda kv: (-kv[1], kv[0])))

    by_family = collections.Counter()
    for word, n in tactics.items():
        if word in family:
            by_family[family[word]] += n
    classified = sum(by_family.values())
    commit, dirty = commit_of(root)
    result = {
        "about": {
            "what": "tactic steps counted from Lean source text by a lexical rule; nothing was elaborated or built",
            "rule": RULE,
            "families_sha256": hashlib.sha256(fam_path.read_bytes()).hexdigest(),
            "commit": commit,
            "lean_files_differ_from_commit": dirty,
            "globs": globs or ["**/*.lean"],
        },
        "totals": {"files": len(files), "declarations": n_decl, "declarations_with_by": n_by,
                   "steps": sum(tactics.values()), "classified": classified,
                   "unclassified": sum(tactics.values()) - classified, "sorry_tokens": n_sorry},
        "families": ranked(by_family),
        "tactics": ranked(collections.Counter({w: n for w, n in tactics.items() if w in family})),
        "unclassified": ranked(collections.Counter({w: n for w, n in tactics.items() if w not in family})),
        "never_seen": sorted(w for w in family if w not in tactics),
        "attributes": ranked(attributes),
        "files": out_files,
    }
    text = json.dumps(result, ensure_ascii=False, indent=1) + "\n"
    if "--out" in opts:
        pathlib.Path(opts["--out"]).write_text(text, encoding="utf-8")
        t = result["totals"]
        print(f"count-tactics: {t['files']} files, {t['declarations']} declarations, {t['declarations_with_by']} with "
              f"a `by`, {t['steps']} steps: {t['classified']} in a family, {t['unclassified']} unclassified under "
              f"{len(result['unclassified'])} words; {t['sorry_tokens']} `sorry`")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
