"""F12 — Where the tactics are: the steps of the Lean source by part of the tree, and how long its proofs run.

Reads src/lean-tactics.json (bp.read_tactics), the same count as F11: the words that open tactic steps in the
text of every `.lean` file of the mirror at MIRROR_COMMIT, sorted into families. Laid out as the parts of the
source tree with each one's mix of families, the directories under them with the most steps, how many steps a
declaration's tactic block has, the declarations with the most, and the blueprint's Lean names against the
declarations counted. Nothing was elaborated. The build fails if the steps by part, the spread, the longest
declarations or the blueprint names with no declaration differ from what is recorded here."""
import bp
import d_f10_drift
from chapter import band
from lib import Canvas
from tactics import FAMILY_ACCENT, MAIN, OTHER, bars, fmt, pct, stacked, swatches

ID, SLUG = "F12", "tactic-areas"

W = 3400
G = 64
S = 13.5
# The steps in each part of the tree.
COUNTS = {"CompanionTheory": 116079, "Development": 6193270, "Formalism": 1482939, "GroundTheory": 410077, "Lemmata": 4670, "PositivityTheory": 26506, "ReciprocityTheory": 312069, "Supplements": 0, "comparator": 95, "scripts": 0, "src": 7, "tools": 0}
# The declarations with a tactic block by their steps: 1, 2 to 3, 4 to 7, and so on, the last 512 and more.
HISTOGRAM = [44386, 115533, 175322, 119616, 85503, 48201, 17413, 2666, 126, 3]
# The three declarations with the most steps.
LONGEST = ["Formalism.FourierDecayAlt.P.Dx2.DF.YA_gram",
           "Formalism.HermitianLattices.GlobalBoundRefinements.exceptional_zero_estimates",
           "Formalism.RepresentationBoundsCohomology.ringDataObjects.ring_objects_of_matrix_data"]
# The blueprint's Lean names that no declaration of the source has, by the rule's naming: (statement, name).
ABSENT = [
    ("def-riemann-hypothesis", "RiemannHypothesis"),
    ("lem-theta-constant-term-big-cone", "GlobalTheory.T.exists_isCT_integral_eq_cone_integral_add_hasLaw"),
    ("lem-theta-constant-term-big-cone", "GlobalTheory.ThK.unfoldCTBigCone"),
    ("lem-zeta-nonvanishing", "UpperTheory.zeta_ne_zero_of_everyCharacter"),
    ("prop-intermediate-constructions-exist", "GlobalTheory.T.all_stages_at_member_of_specializations_alt"),
    ("prop-theta-integrals-along-towers", "GlobalTheory.ThK.ctBigCone"),
    ("thm-critical-line-primitive", "Formalism.VW.critLine"),
    ("thm-critical-line-primitive", "Formalism.VW.gammaFactor_ne_zero"),
    ("thm-family-membership-admissible-data", "GlobalTheory.T.large_unramified_exponent_bundles_exist_alt"),
    ("thm-good-towers-from-arakelov-inputs", "GlobalTheory.T.volume_theorem_of_inputs"),
    ("thm-riemann-hypothesis", "Formalism.VW.rh_of_every"),
    ("thm-riemann-hypothesis", "Formalism.VW.rh_of_right"),
    ("thm-riemann-hypothesis", "UpperTheory.riemannHypothesis_of_everyCharacter"),
    ("thm-riemann-hypothesis", "UpperTheory.FinalTheorems.riemannHypothesis"),
]
SUB_N = 28
SHORT = {
    "main-theorems": "Main theorems", "architecture": "Outline", "chap-zero-free": "Zero-free",
    "chap-families": "Families", "chap-theta": "Theta", "chap-heights": "Heights", "chap-sha": "Sha",
    "chap-galois": "Galois", "chap-literature": "Literature",
}


def build():
    g = bp.load()
    mirror = bp.read_mirror()
    tc = bp.read_tactics(g)
    t, areas, subs = tc["totals"], tc["areas"], tc["subareas"]
    counts = {k: v["steps"] for k, v in areas.items()}
    if counts != COUNTS:
        raise ValueError(f"F12: the steps by part of the tree are {counts}, written for {COUNTS}")
    hist = [h["declarations"] for h in tc["histogram"]]
    if hist != HISTOGRAM or sum(hist) != t["tactic_declarations"]:
        raise ValueError(f"F12: the declarations by their steps are {hist}, written for {HISTOGRAM}")
    longest = tc["longest"]
    if [x["declaration"] for x in longest[:len(LONGEST)]] != LONGEST:
        raise ValueError(f"F12: the declarations with the most steps are "
                         f"{[x['declaration'] for x in longest[:len(LONGEST)]]}, written for {LONGEST}")
    absent = [tuple(x) for x in tc["statements"]["absent"]]
    if absent != ABSENT:
        raise ValueError(f"F12: the blueprint's Lean names with no declaration are {absent}, written for {ABSENT}")
    if set(MAIN + OTHER) - {"unclassified"} != set(tc["families"]):
        raise ValueError(f"F12: the families are {sorted(tc['families'])}, the poster colours {MAIN + OTHER}")
    steps, ntac = t["steps"], t["tactic_declarations"]

    def src(file, line):
        return f"{bp.MIRROR_URL}/blob/{g.mirror_full}/{file}#L{line}"

    def mix(v):
        return dict(v["families"], unclassified=v["unclassified"])

    big = sorted((k for k in areas if areas[k]["steps"] * 1000 >= steps), key=lambda k: (-areas[k]["steps"], k))
    small = sorted(k for k in areas if k not in big)
    lead = big[0]

    c = Canvas(ID, "Where the tactics are: the steps of the Lean source by part of the tree, and how long its "
               "proofs run",
               f"Diagram F11 counts the tactic steps of the mirror's Lean source, {fmt(steps)} of them, by family "
               "and by word. This poster asks where they are. The source is a tree of directories: "
               f"{len(big)} parts under `src/` hold nearly every step, and `{lead}` alone holds "
               f"{pct(areas[lead]['steps'], steps)}. It shows each part's mix of families, the directories with "
               "the most steps, how many steps a declaration's tactic block runs to, and the longest. A **step** "
               "is a word that opens a tactic, counted from the text; a **family** is the poster's own grouping "
               "(F11 has both in full). **Nothing was elaborated and no Lean was built**: a long tactic block is "
               "a long text, not a hard proof."
               + (" **Map mode**: this poster quotes nothing in either form." if bp.MAP else ""),
               W, f"`diagrams/src/lean-tactics.json`, counted from every `.lean` file of "
               f"`leanprover-community/riemann-hypothesis` at {mirror['commit']} by rule {tc['rule']} of "
               "`count-tactics.py` in this repository's `proof-posters` plugin, and sorted by its `families.toml` "
               f"(sha256 {tc['families_sha256'][:12]}…); `riemann-blueprint` at {g.bp_commit} (every statement's "
               "chapter and `lean` list). Every count is the diagram's own, and so is every family.",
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
        "**A part** is a directory directly under `src/`. A file's steps are counted under the part its path is "
        "in, which is where the text is and not which theorem uses it: the count reads no dependency.",
        "**A mix** is a part's steps by family, drawn as one bar cut in ten: nine families in their colours, and "
        "the rest together in grey (" + ", ".join(OTHER) + "). Two bars of the same length compare shares, not "
        "amounts; the figure after a bar gives the amount.",
        "**Steps per declaration** counts the steps of one declaration's tactic blocks, nested ones included. A "
        "declaration with no `by` is not in the spread of band 4.",
    ]
    nums = [
        f"**{fmt(t['files'])} files**, {fmt(sum(areas[k]['files'] for k in big))} of them in the {len(big)} "
        f"parts drawn; the other {len(small)} parts ("
        + ", ".join(f"`{k}`" for k in small) + f") hold {fmt(sum(areas[k]['steps'] for k in small))} steps.",
        f"**{fmt(len(subs))} directories** one level down, of which band 3 draws the {SUB_N} with the most steps.",
        f"**{fmt(ntac)} declarations** with a tactic block; half of them have fewer than "
        f"{next(h['from'] * 2 for i, h in enumerate(tc['histogram']) if sum(hist[:i + 1]) * 2 >= ntac)} steps.",
    ]
    hk = max(c.card(0, 0, span(3), "How to read the poster", key, draw=False, size=S),
             c.card(0, 0, span(2), "The tree in numbers", nums, draw=False, size=S))
    c.card(colx(0), y, span(3), "How to read the poster", key, "grey", h=hk, size=S, tint=False)
    c.card(colx(3), y, span(2), "The tree in numbers", nums, "teal", h=hk, size=S, tint=False)
    y += hk + 50

    # ---------------------------------------------------------------------------------- the parts
    y = band(c, X0, y, "2 · The parts of the tree",
             "Top: each part's files, declarations and steps. Bottom: each part's mix of families, and the whole "
             "tree's for comparison.")
    fixed = 280 + 130 + 170 + 190 + 170 + 190 + 170
    acols = [("Part", 280, {"mono": True}), ("Files", 130), ("Declarations", 170), ("With a tactic block", 190),
             ("Steps", 170), ("Share of all steps", 190), ("Steps per declaration with a block", 170)]
    fw = (WW - fixed) / len(MAIN)
    acols += [(f, fw) for f in MAIN]

    def arow(name, v):
        return [name, fmt(v["files"]), fmt(v["declarations"]),
                f"{fmt(v['with_by'])} ({pct(v['with_by'], v['declarations'])})", fmt(v["steps"]),
                pct(v["steps"], steps), fmt(v["steps"] // v["with_by"]) if v["with_by"] else "none"] + \
               [pct(v["families"].get(f, 0), v["steps"]) if v["steps"] else "" for f in MAIN]

    whole = {"files": t["files"], "declarations": t["declarations"], "with_by": t["declarations_with_by"],
             "steps": steps, "families": {f: e["steps"] for f, e in tc["families"].items()},
             "unclassified": t["unclassified"]}
    y += c.table(X0, y, acols, [arow(k, areas[k]) for k in big] + [arow("the whole tree", whole)], size=S) + 30
    y += swatches(c, X0, y) + 14
    y += stacked(c, X0, y, WW, [(k, mix(areas[k]), f"{fmt(areas[k]['steps'])} steps") for k in big]
                 + [("the whole tree", mix(whole), f"{fmt(steps)} steps")], labelw=260) + 50

    # ---------------------------------------------------------------------------------- the directories
    ranked = sorted(subs, key=lambda k: (-subs[k]["steps"], k))
    y = band(c, X0, y, f"3 · The {SUB_N} directories with the most steps",
             f"One level under the parts. They hold {pct(sum(subs[k]['steps'] for k in ranked[:SUB_N]), steps)} of "
             f"all steps; the first, `{ranked[0]}`, holds {pct(subs[ranked[0]]['steps'], steps)}. Left: steps, to "
             "scale. Right: the mix of families.")
    hw = (WW - G) / 2
    bars(c, X0, y, hw, [(k, subs[k]["steps"], "grey", f"{fmt(subs[k]['steps'])} · {fmt(subs[k]['files'])} files")
                        for k in ranked[:SUB_N]], labelw=420, mono=True, textw=250)
    stacked(c, X0 + hw + G, y, hw, [(k.split("/", 1)[1] if "/" in k else k, mix(subs[k]),
                                     pct(subs[k]["families"].get("structure", 0), subs[k]["steps"]) + " structure")
                                    for k in ranked[:SUB_N]], labelw=330, rowh=30)
    y += SUB_N * 30 + 50

    # ---------------------------------------------------------------------------------- the spread
    y = band(c, X0, y, "4 · How many steps a tactic block runs to",
             f"The {fmt(ntac)} declarations with a tactic block, by their steps. Each bar is a range twice as "
             "wide as the one before.")
    hrows = []
    for i, h in enumerate(tc["histogram"]):
        lo = h["from"]
        last = i == len(hist) - 1
        label = f"{lo} and more" if last else (str(lo) if lo == 1 else f"{lo} to {lo * 2 - 1}")
        hrows.append((label + (" step" if lo == 1 else " steps"), h["declarations"], "teal",
                      f"{fmt(h['declarations'])} declarations · {pct(h['declarations'], ntac)}"))
    y += bars(c, X0, y, WW * 0.62, hrows, labelw=200) + 50

    # ---------------------------------------------------------------------------------- the longest
    y = band(c, X0, y, f"5 · The {len(longest)} declarations with the most steps",
             "Each name opens the declaration in the mirror at the commit counted. The last column gives its "
             "three largest families.")
    lrows = []
    for x in longest:
        tops = sorted(x["families"].items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        lrows.append([bp.linked(src(x["file"], x["line"]), f"`{x['declaration']}`"), x["file"].split("/")[1],
                      x["file"].rsplit("/", 1)[1], fmt(x["steps"]),
                      ", ".join(f"{f} {fmt(n)}" for f, n in tops)])
    lcols = [("Declaration", 1180), ("Part", 220, {"mono": True}), ("File", 760, {"mono": True}), ("Steps", 130),
             ("Largest families", WW - 1180 - 220 - 760 - 130)]
    y += c.table(X0, y, lcols, lrows, size=S) + 50

    # ---------------------------------------------------------------------------------- the blueprint's names
    chs = tc["statements"]["chapters"]
    chapters = sorted(g.chapters, key=lambda ch: (g.nodes[ch].get("order", 0), ch))
    tot = {f: sum(v[f] for v in chs.values()) for f in ("names", "with_steps", "no_steps", "absent", "steps")}
    y = band(c, X0, y, "6 · The blueprint's Lean names",
             f"Each statement of the blueprint names Lean declarations: {fmt(tot['names'])} names in all. Left: "
             "per chapter, how many are declarations with a tactic block, how many are declared with none (a "
             "definition, or a proof written as a term), and how many no declaration has under that name. The "
             f"named declarations hold {fmt(tot['steps'])} steps, {pct(tot['steps'], steps)} of the tree's: the "
             "steps are in the helpers under them, which diagram F9 counts by size. Right: the names with no "
             "declaration.")
    lw = WW * 0.5
    ccols = [("Chapter", 240), ("Names", 150), ("With a tactic block", 220), ("Declared, no step", 220),
             ("No declaration", 200), ("Steps", lw - 240 - 150 - 220 - 220 - 200)]
    crows = [[f"**{SHORT[ch]}**"] + [fmt(chs[ch][f]) for f in ("names", "with_steps", "no_steps", "absent", "steps")]
             for ch in chapters if ch in chs]
    crows.append(["**All**"] + [fmt(tot[f]) for f in ("names", "with_steps", "no_steps", "absent", "steps")])
    ch_h = c.table(X0, y, ccols, crows, size=S)
    rx = X0 + lw + G
    rw = X1 - rx
    ln = bp.read_drift(g)["lean_names"]
    status = {name: d_f10_drift.status_of(ln[name]) for _, name in absent}
    nrows = [[k, name, status[name]] for k, name in absent]
    nh = c.table(rx, y, [("Statement", 500, {"mono": True}), ("Lean name with no declaration", rw - 500 - 330,
                                                               {"mono": True}), ("In the compiled proof", 330)],
                 nrows, size=S)
    there = sorted(name for name in status if ln[name]["compiled_later"])
    note = ("**Why a name has no declaration.** The last column is diagram F10's status of the name, from the "
            f"compiled proof and not from the text. {len(absent) - len(there)} of the {len(absent)} names are not "
            "among the declarations compiled at the commit counted, so the text has nothing to find. "
            + (f"The other {len(there)} are compiled there (" + ", ".join(f"`{n}`" for n in there) + "): the "
               "rule names a declaration by the `namespace`s open around it, and misses a name made another way, such as by `alias`."
               if there else "") )
    y += max(ch_h, nh) + 24
    y += c.card(X0, y, WW, "Read with care", [note], "grey", size=S, tint=False) + 50
    return c
