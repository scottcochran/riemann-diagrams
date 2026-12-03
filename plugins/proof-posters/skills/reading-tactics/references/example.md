# An example that was run

A 45-line Lean file written for this page, and what `count-tactics.py` (rule 1, with
`families.toml` as shipped) gave for it. The file is not from any project and was not compiled: the script
reads text, so it does not need to be.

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

def message : String := "by simp -- not a step"
```

## The run

```
$ python3 scripts/count-tactics.py --root sample --out out.json
count-tactics: 1 files, 10 declarations, 8 with a `by`, 22 steps: 20 in a family, 2 unclassified under 2 words; 1 `sorry`
```

| Declaration | Line | Steps |
|---|---|---|
| `Sample.two_mul'` | 8 | `ring` 1 |
| `Sample.sq_nonneg'` | 11 | `have` 1, `nlinarith` 1, `positivity` 1 |
| `Sample.cast_le` | 15 | `exact_mod_cast` 1 |
| `Sample.split` | 18 | `<;>` 1, `constructor` 1, `exact` 2, `first` 1 |
| `Sample.cases_demo` | 21 | `exact` 1, `k` 1, `left` 1, `rcases` 1, `rfl` 1, `right` 1 |
| `Sample.by_search` | 28 | `exact?` 1, `my_project_tactic` 1 |
| `Sample.unfinished` | 35 | `simp` 1, `sorry` 1, `try` 1 |
| `instance@41` | 41 | `exact` 1 |

By family: structure 9, combinators 3, order 2, algebra 1, casts 1, left-in 1, search 1, simp 1, trust 1. Attributes: `simp` 1. Of the families file's words, 130 were never seen.
The directory was not a git tree, so `about.commit` was `null`: for a real reading that is a stop.

## What to see in it

- **Ten declarations, eight with a `by`.** `term_mode` is proved by a term and has no steps. `message` holds
  `by simp` inside a string, which rule 1 blanks, as it blanks the docstring that names `simp` and `ring`.
- **Nested blocks are followed.** `positivity` after `have … := by` is a step of `sq_nonneg'`.
- **Combinators count, and so does what they run.** In `split`: `constructor`, `<;>`, `first` and both
  `exact`s after its `|`. In `unfinished`: `try` and the `simp` it runs.
- **The names carry the namespace**, and the instance with no name is `instance@41`.
- **One misreading.** In `cases_demo` the term `Nat.succ_pos k` is broken over two lines, and the `k` that
  opens the second is counted as a step. It lands in `unclassified`, beside `my_project_tactic`, which is a
  real step that no family holds. Reading `unclassified` is how the two are told apart: the first is left
  there, the second goes into the project's copy of the families file.
- **Two findings.** `exact?` in `by_search` (left-in) and `sorry` in `unfinished` (trust). The `sorry` is
  counted twice over, as a step and in `sorry_tokens`, which also counts a `sorry` written as a term.
- **What the counts do not say.** `two_mul'` has one step and `cases_demo` six; nothing follows about which
  is harder. `nlinarith [sq_nonneg a, h2]` is one step whatever it searches.
