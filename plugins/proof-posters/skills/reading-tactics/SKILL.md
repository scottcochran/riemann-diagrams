---
name: reading-tactics
description: "Maps a Lean 4 proof to the tactics and proof moves its authors wrote, without building it: counts the tactic steps of each declaration from the source text at a pinned commit by a recorded lexical rule (count-tactics.py), sorts them into families (algebra, order, casts, logic, analysis, simp, search, rewriting, structure, combinators, searches left in, trust), reports every word no family holds, and counts attributes such as @[simp] and the token sorry; then says how the result becomes a pinned derived file a poster can read, and what it cannot claim. Use when asked which tactics, automation or proof techniques a formal proof uses, where a tactic is concentrated, how much of a proof is automation and how much is written by hand, whether searches or sorry were left in, or for a poster of any of these. Not for which statements a proof uses (extracting-lean-deps), or for drawing the poster (recording-expectations)."
---

# Reading tactics

A Lean proof is written in tactics and checked as a term. The term is what the kernel sees and what an export
holds; the tactics are only in the source. So which tactics a proof uses is a fact about its source text, at a
commit, and this skill reads it there. It maps each declaration to the words that open its tactic steps and
each word to a family of moves. It does not say what a tactic did.

To learn it, start with `references/example.md`: a 51-line Lean file, the counts the script gave for it, the one
word it misread and why, and one run on a project of 149,231 files.

## Setup

Read `proof-posters.toml`: the `[[pins.commit]]` whose checkout holds the proof's Lean source, and `[lean]` if
the project has one. The source must be a checkout at that pin with every `.lean` file of the proof present; a
sparse checkout that holds a few files gives counts for those files only, so say which files were read.

Read the Lean source's licence before anything is quoted. Counting words and linking to lines needs none. Showing
a proof's text does: without a licence, count and link, do not quote.

## What can be read, and from where

| Reading | Holds | Does not hold |
|---|---|---|
| The source text, read by `count-tactics.py` | the tactic words as written, per declaration; attributes; `sorry`; searches left in | what each tactic did; tactics run inside others; a macro's expansion |
| The export and the compiled modules (extracting-lean-deps) | proof terms: the lemmas a proof ends up using, the axioms it rests on | any tactic: elaboration leaves a term and discards the script |
| The elaborator's info trees | every tactic that ran, with its goals before and after | nothing, but getting them means elaborating every file: a build |

This skill takes the first reading. The third is exact and needs the project built with its own toolchain; a
project that builds no Lean cannot use it, and says in each output that its counts are of text. Never present the
first reading as the third.

The second reading cannot count tactics, and it still checks two things the first only suggests:

- **Trust.** `sorry` and `native_decide` leave axioms in the term. A count of the words in the source is a hint;
  the axioms a theorem's term depends on, read from the export, are the fact. Where the two disagree, report
  both. This skill has not confirmed the axioms' names in any export: read them from the index, do not type them
  from memory.
- **Footprints.** Some tactics build their proofs from support lemmas in a namespace of their own, so a proof
  term that mentions that namespace was written with that tactic, or with one that calls it. Find the
  namespaces by listing the library declarations the project's proofs reference, grouped by prefix, and reading
  the list; do not start from a table of expected names, which changes with the Lean version. A footprint
  over-counts (a tactic that calls another leaves the other's lemmas) and most tactics leave none (`simp`
  leaves only the lemmas it rewrote with, `exact?` only the lemma it found).

## The rule, and where it is wrong

The script's docstring states the rule in three parts (blanking comments and strings, where a declaration starts
and ends, which lines start a step, by their indentation, and which words are heads) and, after it, each case it misreads with the direction of the
error. Read it before relying on a number. The rule has a number (`RULE` in the script, `about.rule` in the
output); a change to the rule raises it, and every count read under the old rule is read again.

Three consequences to carry into any output:

- **A step is a word, not an act.** `simp` once may close one goal or forty; `nlinarith [h1, h2]` is one step.
  Counts compare how a proof is written, not how hard it is.
- **`unclassified` is read by a person every time.** It holds the tactics the families file lacks (the
  project's own, or ones newer than the file) and the rule's misreadings (a structure field written with arguments after a tactic block).
  Move a real tactic into a family in the project's copy of the file. Leave a misreading where it is, and
  report the size of what remains.
- **Term-mode proofs are not counted.** A declaration with no `by` has no steps. `declarations` against
  `declarations_with_by` says how much of the project that is.

## The families

`references/families.toml` gives each family a sentence and its words. It is this skill's classification, so a
poster shows a family's name and sentence as the poster's own words, not as something read. A project with its
own tactics or grouping copies the file, edits it, and passes it with `--families`; the output records the hash
of the file used. The script stops on a word given to two families. Two families are findings, not styles:

- **left-in**: `exact?`, `apply?`, `simp?` and the like ask the editor for a proof and are normally replaced
  by the answer. Report each one found in a pinned source.
- **trust**: `sorry`, `admit`, `native_decide`. Report every one with its file and declaration, then check it against
  the axioms as above.

### Where a tactic comes from

The families file does not say whether a word is Lean's, Mathlib's or the project's, because that moves between
versions. Read it from the sources the proof pins: its `lean-toolchain`, and the Mathlib commit in its
`lake-manifest.json`. A word defined in the project's own files (`macro`, `syntax`, `elab`) is the project's.
State an origin only for a word found in one of those places at those commits.

## Steps

1. Say which checkout and commit will be read, and whether it holds every `.lean` file of the proof.
2. Run the count:

   ```sh
   python3 ${CLAUDE_SKILL_DIR}/scripts/count-tactics.py --root CHECKOUT --out FILE [GLOB ...]
   ```

   It needs Python 3.11 or later; where `python3` is older, run it as the project runs Python (`uv run`).
   On a large project the per-declaration output is too large to commit (182 MB for 149,231 files):
   `--no-declarations` gives the totals alone, and a GLOB limits the files read.

   Check `about.commit` is the pin and `about.lean_files_differ_from_commit` is false.
3. Read `unclassified` from the top. Sort each word: a tactic (add it to the project's families file and run
   again), or a misreading (leave it). Read `never_seen` too: a family none of whose words appear may mean the
   project spells that move differently.
4. Open a few declarations of the source beside their entries, including the one with the most steps, and
   count by eye. Record which were checked.
5. Report the `trust` and `left-in` steps one by one, with the file, the declaration and its line.
6. For a poster: make the output a derived file like the others. Write a `meta` file with the commit, the
   rule's number and the families file's hash; add a `[[pins.derived]]` entry and its hash pin; have the build
   check all three. The poster then follows recording-expectations: it records what it expects (the top words,
   a family's total, the declarations with the most steps, the count of `sorry`) as literals compared both ways.
7. Join to statements, where a blueprint names each statement's Lean declarations, by name. Report the names
   that match no declaration in the output (a private name, a name made by a macro, a namespace opened in a way
   rule 2 does not follow) rather than drop them.

## What an output says

- That the counts are of tactic words in the source text at the commit, by a lexical rule, with the rule's
  number; that nothing was elaborated; and how many steps were left unclassified.
- That a family is the output's own grouping.
- Nothing about difficulty, effort or importance from a count alone.

## Check before you stop

- The checkout was at the pin and clean, and the files read are named.
- `unclassified` was read, and what remains in it is reported with its size.
- Some declarations were counted by eye against the output, and they are named.
- Every `trust` and `left-in` step is listed, and trust was checked against the axioms or said not to have been.
- An output that reads the file pins its hash, its commit, the rule's number and the families file's hash.
