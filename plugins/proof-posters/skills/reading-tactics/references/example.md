# An example that was run

A 51-line Lean file written for this page, and what `count-tactics.py` (rule 2, with
`families.toml` as shipped) gave for it. The file is not from any project and was not compiled: the script
reads text, so it does not need to be. After it, one run on a real project.

## The file

`Sample/Basic.lean`:

```lean
/-! A sample for count-tactics.py. Not from any project; nothing here was compiled. -/
import Mathlib

namespace Sample

/-- A docstring that says simp and ring: neither is counted. -/
@[simp]
theorem two_mul' (a : ℝ) : 2 * a = a + a := by
  ring

theorem sq_nonneg' (a b : ℝ) (h : 0 ≤ a) : 0 ≤ a ^ 2 + b ^ 2 := by
  have h2 : 0 ≤ b ^ 2 := by positivity
  nlinarith [sq_nonneg a, h2]

lemma cast_le (m n : ℕ) (h : m ≤ n) : (m : ℝ) ≤ n := by
  exact_mod_cast h

theorem split (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  constructor <;> first | exact hp | exact hq

theorem cases_demo (n : ℕ) : n = 0 ∨ 0 < n := by
  rcases n with _ | k
  · left; rfl
  · right
    exact Nat.succ_pos
      k

theorem by_search (a b : ℕ) (h : a ≤ b) : a < b + 1 := by
  my_project_tactic
  exact?

-- term mode: no `by`, so nothing is counted
theorem term_mode (a : ℕ) : a = a := rfl

theorem unfinished : (1 : ℕ) + 1 = 2 := by
  try simp
  sorry

end Sample

instance : Inhabited Unit where
  default := by
    exact ()

def double : ℕ →+ ℕ where
  toFun n := 2 * n
  map_zero' := by simp
  map_add' a b := by
    ring

def message : String := "by simp -- not a step"
```

## The run

```
$ python3 scripts/count-tactics.py --root sample --out out.json
count-tactics: 1 files, 11 declarations, 9 with a `by`, 24 steps: 22 in a family, 2 unclassified under 2 words; 1 `sorry`
```

| Declaration | Line | Steps |
|---|---|---|
| `Sample.two_mul'` | 8 | `ring` 1 |
| `Sample.sq_nonneg'` | 11 | `have` 1, `nlinarith` 1, `positivity` 1 |
| `Sample.cast_le` | 15 | `exact_mod_cast` 1 |
| `Sample.split` | 18 | `<;>` 1, `constructor` 1, `exact` 2, `first` 1 |
| `Sample.cases_demo` | 21 | `exact` 1, `left` 1, `rcases` 1, `rfl` 1, `right` 1 |
| `Sample.by_search` | 28 | `exact?` 1, `my_project_tactic` 1 |
| `Sample.unfinished` | 35 | `simp` 1, `sorry` 1, `try` 1 |
| `instance@41` | 41 | `exact` 1 |
| `double` | 45 | `map_add'` 1, `ring` 1, `simp` 1 |

By family: structure 9, combinators 3, algebra 2, order 2, simp 2, casts 1, left-in 1, search 1, trust 1. Unclassified: `map_add'` 1, `my_project_tactic` 1. Attributes: `simp` 1. Of the families file's words,
130 were never seen. The directory was not a git tree, so `about.commit` was `null`: for a
real reading that is a stop.

## What to see in it

- **11 declarations, 9 with a `by`.** `term_mode` is proved by a term and has no steps. `message` holds
  `by simp` inside a string, which rule 1 blanks, as it blanks the docstring that names `simp` and `ring`.
- **Nested blocks are followed.** `positivity` after `have … := by` is a step of `sq_nonneg'`.
- **Combinators count, and so does what they run.** In `split`: `constructor`, `<;>`, `first` and both
  `exact`s after its `|`. In `unfinished`: `try` and the `simp` it runs.
- **A continued line is not a step.** In `cases_demo` the term `Nat.succ_pos k` is broken over two lines. The
  `k` that opens the second stands to the right of its block, so it continues the `exact` above.
- **The names carry the namespace**, and the instance with no name is `instance@41`.
- **One misreading.** In `double`, `map_add' a b := by` is a field of the structure, not a step. It starts at
  the column the scan takes for a block, and arguments stand between its name and its `:=`, so its name is
  counted. It lands in `unclassified`, beside `my_project_tactic`, which is a real step that no family holds.
  Reading `unclassified` is how the two are told apart: the first is left there, the second goes into the
  project's copy of the families file. (`map_zero' := by simp` is not counted: `:=` follows the name.)
- **Two findings.** `exact?` in `by_search` (left-in) and `sorry` in `unfinished` (trust). The `sorry` is
  counted twice over, as a step and in `sorry_tokens`, which also counts a `sorry` written as a term.
- **What the counts do not say.** `two_mul'` has one step and `cases_demo` five; nothing follows about which
  is harder. `nlinarith [sq_nonneg a, h2]` is one step whatever it searches.

## One run on a real project

The mirror of the Riemann Hypothesis proof, leanprover-community/riemann-hypothesis, at `c900e67c2f`
(riemann-diagrams' `MIRROR_COMMIT`), a full checkout, on 2026-12-03, with `families.toml` as shipped:

```
count-tactics: 149231 files, 836131 declarations, 608769 with a `by`, 8545712 steps: 8497178 in a family, 48534 unclassified under 3412 words; 7 `sorry`
```

- **It took 226 seconds**, and gave the same bytes under `PYTHONHASHSEED` 0 and 1. The output is 182 MB per
  declaration and 62 kB with `--no-declarations`.
- **Trust: 7 `sorry` steps, none in the proof.** Five are in `src/Challenge.lean` and two in
  `comparator/FormalConjecturesChallenge.lean`, the files that state the theorems for the comparator. A search
  of the source for the word finds the same 7. `native_decide` and `admit` were never seen.
- **Left-in: none.** No `exact?`, `apply?`, `simp?`, `rw?` or `hint` step.
- **Unclassified, from the top:** `with_unfolding_all` 5,632, `haveI` 5,098, `push` 3,717, `set_option` 2,703,
  `beta_reduce` 2,692, `ext1` 2,513, then `map_smul'` 2,032: tactics the families file lacks, and at the
  seventh place the misreading the example above shows.
- **Why the rule is rule 2.** Rule 1 took the first word of every line after a step as a head. On this tree it
  left 867,256 steps unclassified under 99,164 words, most of them the names of hypotheses (`h` 32,091), and
  it reported 890 `hint` steps in the left-in family. Every one looked at was a hypothesis named `hint` on a
  continued line. Rule 2 reads a line to the right of its block as a continuation. Declarations whose counts
  fell between the rules were opened for `conv`, `by_contra`, `calc`, `subst`, `split`, `match` and `lift`,
  three each: in each, the word dropped was a function, a hypothesis or a term, not a step.
- **Not checked on this run:** the `sorry` count against the axioms in the export; where each tactic comes
  from; a count by eye of any declaration with more than 6 steps.
