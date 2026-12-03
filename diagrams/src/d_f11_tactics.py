"""F11 — How the proof is written: the tactic steps of the Lean source, by family and by word.

Reads src/lean-tactics.json (bp.read_tactics), written by tools/lean-edges/tactics.py from the text of every
`.lean` file of the mirror at MIRROR_COMMIT with the proof-posters plugin's count-tactics.py: the words that open
tactic steps, sorted into the families of the plugin's families.toml. Nothing was elaborated, so a count is of
words as written. Laid out as the families, each family's words, the words used most, the steps that close a
goal without a checked proof or ask the editor for one, and what no family holds. The build fails if the totals,
the steps by family, the words used most or those findings differ from what is recorded here, or if the axioms of
the export are not the ones F8 records."""
import bp
from chapter import band
from lib import Canvas
from tactics import FAMILY_ACCENT, bars, fmt, pct

ID, SLUG = "F11", "tactics"

W = 3400
G = 64
S = 13.5
# The file's totals, as recorded when this poster was written.
TOTALS = {"files": 149231, "declarations": 836131, "declarations_with_by": 608769, "tactic_declarations": 608769, "steps": 8545712, "classified": 8497178, "unclassified": 48534, "unclassified_words": 3412, "sorry_tokens": 7}
# The steps of each family.
COUNTS = {"structure": 5101888, "rewriting": 1737038, "simp": 714721, "order": 226679, "algebra": 173844, "logic": 158883, "combinators": 149757, "search": 145802, "casts": 69309, "analysis": 19250, "trust": 7, "left-in": 0}
# The twelve words with the most steps, in order.
TOP = ["have", "rw", "exact", "simp", "obtain", "intro", "refine", "apply", "let", "omega", "simpa", "unfold"]
# Every step of the families trust and left-in: (file, declaration, word).
FINDINGS = [
    ("comparator/FormalConjecturesChallenge.lean", "RiemannHypothesis.riemannHypothesis", "sorry"),
    ("comparator/FormalConjecturesChallenge.lean", "GRH.generalized_riemann_hypothesis", "sorry"),
    ("src/Challenge.lean", "riemannHypothesis", "sorry"),
    ("src/Challenge.lean", "riemannZeta_eq_zero_re", "sorry"),
    ("src/Challenge.lean", "LFunction_ne_zero_of_half_lt_re", "sorry"),
    ("src/Challenge.lean", "LFunction_eq_zero_re", "sorry"),
    ("src/Challenge.lean", "LFunction_eq_zero_re_of_isPrimitive", "sorry"),
]
TOP_N = 30


def build():
    g = bp.load()
    mirror = bp.read_mirror()
    tc = bp.read_tactics(g)
    hyp = bp.read_hypotheses(g)
    t, fams = tc["totals"], tc["families"]
    if t != TOTALS:
        raise ValueError(f"F11: the totals are {t}, written for {TOTALS}")
    counts = {k: v["steps"] for k, v in fams.items()}
    if counts != COUNTS or list(counts) != list(COUNTS):
        raise ValueError(f"F11: the steps by family are {counts}, written for {COUNTS}")
    words = sorted(((w, f, v) for f, e in fams.items() for w, v in e["words"].items()),
                   key=lambda x: (-x[2]["steps"], x[0]))
    if [w for w, _, _ in words[:len(TOP)]] != TOP:
        raise ValueError(f"F11: the words with the most steps are {[w for w, _, _ in words[:len(TOP)]]}, written "
                         f"for {TOP}")
    found = [(x["file"], x["declaration"], x["word"]) for x in tc["findings"]]
    if found != FINDINGS:
        raise ValueError(f"F11: the trust and left-in steps are {found}, written for {FINDINGS}")
    if sorted(set(FAMILY_ACCENT) - {"unclassified"}) != sorted(fams):
        raise ValueError(f"F11: the families are {sorted(fams)}, the poster colours {sorted(FAMILY_ACCENT)}")
    if "sorryAx" in hyp["axioms"]:
        raise ValueError(f"F11: the export's axioms are {hyp['axioms']}; band 5 says `sorryAx` is not among them")
    trust_files = sorted({x["file"] for x in tc["findings"] if x["family"] == "trust"})
    if any("Challenge" not in f for f in trust_files) or t["sorry_tokens"] != len(FINDINGS):
        raise ValueError(f"F11: band 5 says every `sorry` is a step in a file named for the challenge; the files "
                         f"are {trust_files} and the token occurs {t['sorry_tokens']} times")
    steps, ntac = t["steps"], t["tactic_declarations"]
    table = tc["table"]["families"]

    def src(file, line):
        return f"{bp.MIRROR_URL}/blob/{g.mirror_full}/{file}#L{line}"

    c = Canvas(ID, "How the proof is written: the tactic steps of the Lean source, by family and by word",
               "A Lean proof is written as tactics and checked as a term. The term is what the kernel sees, and "
               "what the other posters of the formal proof read; the tactics are only in the source. This poster "
               f"reads them there: the {fmt(t['files'])} `.lean` files of the mirror hold "
               f"{fmt(t['declarations'])} declarations, {fmt(t['declarations_with_by'])} of them with a tactic "
               f"block, and {fmt(steps)} tactic steps. A **step** is the word that opens it, as written: `simp`, "
               "`rw`, `exact`. Each word is sorted into one of twelve **families**, which are this poster's "
               "grouping and not Lean's. **Nothing was elaborated and no Lean was built**: a count is of words in "
               "the text, by a lexical rule, and says how the proof is written, not what a tactic did or how hard "
               "a step is. The tree counted is the whole source at the later pin, whether or not the main "
               "theorems use a declaration."
               + (" **Map mode**: this poster quotes nothing in either form." if bp.MAP else ""),
               W, f"`diagrams/src/lean-tactics.json`, counted from every `.lean` file of "
               f"`leanprover-community/riemann-hypothesis` at {mirror['commit']} by rule {tc['rule']} of "
               "`count-tactics.py` in this repository's `proof-posters` plugin, and sorted by its `families.toml` "
               f"(sha256 {tc['families_sha256'][:12]}…); `diagrams/src/lean-hypotheses.json`, for the axioms of "
               f"Sutherland's export of the proof at {g.mirror_pin}; `riemann-blueprint` at {g.bp_commit}. Every "
               "count is the diagram's own, and so is every family.",
               state=f"State drawn: the mirror's source at {mirror['commit']}; riemann-blueprint at {g.bp_commit}, "
                     f"which pins the mirror at {g.mirror_pin}")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    CW = (WW - 4 * G) / 5

    def colx(i):
        return X0 + i * (CW + G)

    def span(n):
        return n * CW + (n - 1) * G

    # ---------------------------------------------------------------------------------- reading the poster
    y = c.y
    y = band(c, X0, y, "1 · Reading the poster")
    key = [
        "**A step** is counted where the text starts one: after `by`, on a new line at the column of its block, "
        "after `;`, `<;>` or a bullet, and after a combinator such as `try`. A line indented further continues "
        "the step above. So `nlinarith [h1, h2]` is one step whatever it searches, and `simp` is one step "
        "whether it closes one goal or forty.",
        "**Not counted**: a proof written as a term, with no `by`; a tactic run inside another (the `simp` that "
        "`field_simp` calls); what a macro expands to. **Miscounted**: a structure field written with arguments "
        "after a tactic block is read as a step, and lands in band 6. `count-tactics.py` states the rule and "
        "each such case.",
        "**A family** groups words by the kind of move: `ring` and `field_simp` normalise an identity, "
        "`linarith` and `positivity` prove an inequality. The sentence under each family in band 3 is the "
        "grouping's own. Where a tactic comes from (Lean, Mathlib or this project) is not shown: the count "
        "does not read it.",
    ]
    nums = [
        f"**{fmt(t['declarations'])} declarations** in {fmt(t['files'])} files; "
        f"**{fmt(t['declarations_with_by'])}** ({pct(t['declarations_with_by'], t['declarations'])}) have a tactic "
        "block. The others are definitions, structures, and proofs written as terms.",
        f"**{fmt(steps)} steps**, {fmt(t['classified'])} in a family ({pct(t['classified'], steps)}); "
        f"{fmt(t['unclassified'])} under {fmt(t['unclassified_words'])} words that no family holds.",
        f"**{fmt(steps // ntac)} steps** to a declaration with a tactic block, on average, rounded down. "
        "Diagram F12 gives the spread, and where in the tree the steps are.",
    ]
    hk = max(c.card(0, 0, span(3), "How to read the poster", key, draw=False, size=S),
             c.card(0, 0, span(2), "The source in numbers", nums, draw=False, size=S))
    c.card(colx(0), y, span(3), "How to read the poster", key, "grey", h=hk, size=S, tint=False)
    c.card(colx(3), y, span(2), "The source in numbers", nums, "teal", h=hk, size=S, tint=False)
    y += hk + 50

    # ---------------------------------------------------------------------------------- the families
    top3 = list(fams)[:3]
    y = band(c, X0, y, "2 · The twelve families",
             "Each family's steps, to scale, with its share of all steps and the share of the declarations with a "
             f"tactic block that hold at least one of its steps. The first three, {top3[0]}, {top3[1]} and "
             f"{top3[2]}, hold {pct(sum(fams[f]['steps'] for f in top3), steps)} of the steps.")
    y += bars(c, X0, y, WW, [(f, e["steps"], FAMILY_ACCENT[f],
                              f"{fmt(e['steps'])} steps · {pct(e['steps'], steps)} · in "
                              f"{pct(e['declarations'], ntac)} of declarations") for f, e in fams.items()],
              labelw=200, rowh=34, textw=430) + 50

    # ---------------------------------------------------------------------------------- each family's words
    y = band(c, X0, y, "3 · Each family's words",
             "Every word of the family that the source uses, with its steps, and the family's words it never "
             "uses. The first sentence of each card is the grouping's description of the family.")
    order = list(fams)
    for r in range(0, len(order), 4):
        row = order[r:r + 4]
        cw = (WW - 3 * G) / 4
        bodies = []
        for f in row:
            e = fams[f]
            unseen = [w for w in table[f]["tactics"] if w not in e["words"]]
            body = [f"**The grouping says** it {table[f]['say']}."]
            if e["words"]:
                body.append(" · ".join(f"`{w}` {fmt(v['steps'])}" for w, v in e["words"].items()))
            body.append(("**Never used:** " + ", ".join(f"`{w}`" for w in unseen)) if unseen
                        else "**Every word of the family is used.**")
            bodies.append(body)
        h = max(c.card(0, 0, cw, f, b, draw=False, size=S) for f, b in zip(row, bodies))
        for i, (f, b) in enumerate(zip(row, bodies)):
            acc = FAMILY_ACCENT[f] if FAMILY_ACCENT[f] != "faint" else "grey"
            c.card(X0 + i * (cw + G), y, cw, f"{f} · {fmt(fams[f]['steps'])} steps", b, acc, h=h, size=S, tint=False)
        y += h + 28
    y += 22

    # ---------------------------------------------------------------------------------- the words used most
    y = band(c, X0, y, f"4 · The {TOP_N} words used most",
             f"They hold {pct(sum(v['steps'] for _, _, v in words[:TOP_N]), steps)} of all steps. The bar is the "
             "word's steps, in its family's colour, both columns to the scale of the first word; the last figure is the share of declarations with a tactic "
             "block that use the word at least once.")
    half = TOP_N // 2
    hw = (WW - G) / 2
    for i in range(2):
        part = words[i * half:(i + 1) * half]
        bars(c, X0 + i * (hw + G), y, hw,
             [(w, v["steps"], FAMILY_ACCENT[f],
               f"{fmt(v['steps'])} · {pct(v['steps'], steps)} · {f} · in {pct(v['declarations'], ntac)}")
              for w, f, v in part], labelw=170, mono=True, top=words[0][2]["steps"])
    y += half * 30 + 50

    # ---------------------------------------------------------------------------------- trust and left-in
    y = band(c, X0, y, "5 · Steps that close a goal unchecked, and searches left in",
             "Two families are findings and not styles. **trust**: `sorry`, `admit` and `native_decide` close a "
             "goal without a proof the kernel checks. **left-in**: `exact?`, `simp?` and the like ask the editor "
             "for a proof, and are normally replaced by its answer.")
    trust = [x for x in tc["findings"] if x["family"] == "trust"]
    left = [x for x in tc["findings"] if x["family"] == "left-in"]
    files = sorted({x["file"] for x in trust})
    lw = WW * 0.56
    frows = [{"cells": [x["word"], bp.linked(src(x["file"], x["line"]), f"`{x['declaration']}`"), x["file"],
                        str(x["line"])], "accent": "amber"} for x in trust + left]
    fh = c.table(X0, y, [("Word", 120, {"mono": True}), ("Declaration", lw - 120 - 520 - 100),
                         ("File", 520, {"mono": True}), ("Line", 100)], frows, size=S)
    rx = X0 + lw + G
    said = [
        f"**{len(trust)} trust steps, all `sorry`, in {len(files)} files**: "
        + " and ".join(f"`{f}`" for f in files) + ". Each of these declarations restates a theorem with `sorry` "
        "for its proof; the files' names say they pose the challenge the proof answers. No other declaration of "
        f"the {fmt(t['declarations'])} holds one, and the token `sorry` occurs {t['sorry_tokens']} times in "
        "the source, the same steps.",
        ("**No left-in step.** Never used: " + ", ".join(f"`{w}`" for w in table["left-in"]["tactics"]) + ".")
        if not left else f"**{len(left)} left-in steps**, listed on the left.",
        "**The check that counts** is not this one. A word in the text is a hint; the axioms a theorem's term "
        "rests on are the fact. The export of the proof holds them for everything the main theorems depend "
        "on: " + ", ".join(f"`{a}`" for a in hyp["axioms"]) + ", and no `sorryAx` (diagram F8). The export is of "
        f"the tree at {g.mirror_pin}, an earlier commit than the source counted here.",
    ]
    sh = c.card(rx, y, X1 - rx, "What was found", said, "amber", size=S, tint=False)
    y += max(fh, sh) + 50

    # ---------------------------------------------------------------------------------- unclassified, attributes
    rest = tc["unclassified_rest"]
    y = band(c, X0, y, "6 · What no family holds, and the attributes",
             f"Left: the {len(tc['unclassified'])} words with the most steps that no family holds, of "
             f"{fmt(t['unclassified_words'])}. They are of two kinds, not told apart here: tactics the grouping "
             "lacks, and words the rule misreads as steps, such as the fields `map_smul'` and `map_mul'` of a "
             "structure. Right: the attributes written most, counted where the text writes `@[…]` or "
             "`attribute […]`.")
    uw = WW * 0.62
    un = tc["unclassified"]
    third = (len(un) + 2) // 3
    tw = (uw - 2 * 24) / 3
    uh = 0
    for i in range(3):
        part = un[i * third:(i + 1) * third]
        rows = [[x["word"], fmt(x["steps"]), fmt(x["declarations"])] for x in part]
        if i == 2:
            rows.append([f"… {fmt(rest['words'])} more", fmt(rest["steps"]), ""])
        uh = max(uh, c.table(X0 + i * (tw + 24), y, [("Word", tw - 130 - 150, {"mono": True}), ("Steps", 130),
                                                     ("Declarations", 150)], rows, size=S))
    ax = X0 + uw + G
    aw = X1 - ax
    arows = [[x["attribute"], fmt(x["uses"])] for x in tc["attributes"]]
    ah = c.table(ax, y, [("Attribute", aw - 200, {"mono": True}), ("Times written", 200)], arows, size=S)
    y += max(uh, ah) + 50
    return c
