# tactics Specification

## Purpose
Tactics let users write Lean-style proofs in Qbiq itself: a `by` block is tactic syntax that expands to a computation in the row-composed `{Tactic, Elab, Macro, Div, Exn TacticError}` effects, which the elaborator handles at elaboration time, inspecting and building fully reflected core terms. Because the three metaprogramming effects compose via Qbiq's ordinary row system (see the `macros` capability), tactics, custom elaborators and macros share one effect machinery and one fuel. Its output is always re-checked by the kernel, so a wrong tactic can fail but never prove something false. Failure, backtracking and repetition are the ordinary effect machinery (`Exn`, multi-shot `resume`, recursion with `Div`). It is delivered in milestone M9. It realizes ADR 0018 (tactics as an algebraic effect), ADR 0019 (full reflection with locally nameless terms), ADR 0028 (homoiconic extensible grammar: tactic syntax and quotation), ADR 0029 (Macro and Elab tiers) and ADR 0007 (proofs are ordinary terms; no Lean `Prop`).

## Requirements

### Requirement: Tactic effect
`by` followed by a layout block of tactic syntax (the `tactic` syntax category) SHALL be accepted wherever a term is expected. Each tactic step SHALL be `std` syntax that expands, at the `Macro` tier, to a call of a `std` function whose row is `{Tactic, Elab, Macro, Div, Exn TacticError}` (or polymorphic `{Tactic, Elab, Macro, Div, Exn TacticError | e}`). The steps of the block SHALL run in order, and the block's whole computation, of type `Eff {Tactic, Elab, Macro, Div, Exn TacticError} Unit`, SHALL be run by the elaborator, with its own handlers for `Tactic`, `Elab` and `Macro`, against a goal whose type is the expected type. The `by` block SHALL elaborate to the term the handler has assigned to the goal once the computation returns with no goals left. `IO` SHALL NOT be allowed in a tactic's row.

#### Scenario: By block runs during elaboration
- **GIVEN** `theorem t : Unit := by exact ()`
- **WHEN** `qb check` runs
- **THEN** the tactic runs during elaboration and the stored definition of `t` is `()`

### Requirement: Reflected terms
The standard library SHALL define `Term` as an inductive type mirroring every core former, with locally nameless binders: `bvar (i : Nat)` bound inside the term, `fvar (x : Local)` with `Local` an opaque handle issued by the handler, `const` applied to a `Name` and its level and row instantiations for instantiated definitions, and `meta (m : MetaId)` for holes. `Tactic` SHALL provide `open_binder` and `close_binder` so tactics never shift indices. Levels and rows SHALL NOT be binders. Every core change SHALL update `Term` with it.

#### Scenario: Opening a binder yields a free variable
- **GIVEN** the goal `(n : Nat) -> n + 0 = n`
- **WHEN** a tactic calls `open_binder` on the goal's type
- **THEN** it receives a fresh `Local` `x` and the body `add (fvar x) 0 = fvar x` with no `bvar 0` left

#### Scenario: Term covers every core former
- **WHEN** the reflection round-trip test quotes and unquotes one term of each core former (application, Π, λ, Σ, pairs, projections, universes, inductive types and constructors, case trees, interval terms, `Partial`, `Sub`, `inS`, `outS`, `PathP`, path abstraction and application, systems, `transp`, `hcomp`, `Glue`, `glue`, `unglue`, `Eff`, `EffT`, `Addr`, `Arg`, `Res`, `ret`, `op`, `bind`, `handle`, `String` literals and `String` primitives)
- **THEN** every term is convertible with its round-tripped copy

### Requirement: Syntax capture and splicing
`Syntax` SHALL be the homoiconic `std` type of the `macros` capability (see macros, Syntax trees), not an opaque type. A term argument of a tactic step written in tactic syntax SHALL be captured unelaborated, as `Syntax` of the `term` category, and passed to the tactic's `std` function. Inside tactic programs, quotations such as `` `(add $a 0) `` SHALL build `Syntax`, and `$x` SHALL splice the value of `x`, of type `Syntax` or `Term` (see macros, Quotation and splicing). The `Elab` effect (in the tactic row `{Tactic, Elab, Macro, Div, Exn TacticError}`) SHALL provide `elab (s : Syntax) (expected : Option Term) : Eff {Elab} Term`, which elaborates `s` in the current goal's context.

#### Scenario: Splice builds a term
- **GIVEN** a tactic program with `a : Term` bound to `fvar n`
- **WHEN** it calls `` Tactic.exact `(add $a 0) ``
- **THEN** the handler elaborates the syntax `add _ 0` with the hole filled by `fvar n` in the goal's context

### Requirement: Metavariable access
The `Elab` effect SHALL provide `lookup_decl : Name -> Option DeclInfo`, `new_meta_in : List (Local, Term) -> Term -> Term`, `assign : MetaId -> Term -> Unit`, `instantiate_metas : Term -> Term`, `whnf : Term -> Term`, `infer : Term -> Term` and `unify : Term -> Term -> Bool`. The `Tactic` effect SHALL provide `goals : Unit -> List MetaId`, `set_goals : List MetaId -> Unit`, `goal_type : MetaId -> Term`, `goal_context : MetaId -> List (Local, Term)`, `open_binder` and `close_binder`. `assign` SHALL type-check `t` against the goal's type in its local context before recording it, and fail otherwise, with `Exn TacticError` in a tactic.

#### Scenario: Apply assigns a metavariable
- **GIVEN** the goal `?g : P a` and a lemma `l : (x : A) -> Q x -> P x`
- **WHEN** the `std` tactic `apply l` runs
- **THEN** it creates metas `?x : A` and `?q : Q ?x`, unifies `P ?x` with `P a` (solving `?x := a`), assigns `?g := l a ?q` and leaves the single goal `?q : Q a`

### Requirement: Kernel re-check
The term a `by` block produces SHALL be checked again by the kernel (the core type checker), independent of the checks the handler made. A tactic whose output fails this check SHALL be reported as a tactic error at the `by` span; it SHALL NOT be accepted.

#### Scenario: Wrong tactic output is rejected
- **GIVEN** canonical theorem T11 (negative part): a test-only tactic that bypasses `assign`'s check and records `zero` as the proof of `1 = 1`
- **WHEN** `qb check` runs
- **THEN** the kernel rejects the produced term and the error is reported at the `by` block

### Requirement: Tactic fuel
The elaborator's tactic driver SHALL count the `Div.later` steps of a tactic against the metaprogram fuel it shares with macro expansion and `elab_rules` (default 10 000 000 steps, set by `qb check --meta-fuel N`; see macros, Metaprogram fuel), and stop a tactic that runs out, reporting "tactic ran out of fuel" at the `by` span.

#### Scenario: Looping tactic is stopped
- **GIVEN** the tactic function `def spin {e : Row} () : Eff {Tactic, Div | e} Unit := spin ()`, used as `by run spin`
- **WHEN** `qb check --meta-fuel 1000` runs
- **THEN** it reports "tactic ran out of fuel" at the `by` block and checks the rest of the file

### Requirement: Standard tactics
`std` SHALL provide, written in Qbiq on top of the `Tactic` and `Elab` effects, the tactic syntax `intro x`, `exact e`, `apply e`, `refl`, `cases x`, `induction x`, `rewrite e`, `first | t1 | t2`, `try t`, `repeat t`, `show_goal` and `run t`, each expanding to a `std` function in `Eff {Tactic, Elab, Macro, Div, Exn TacticError} Unit`. `run t` SHALL invoke a tactic function `t`, a `def` whose result is a tactic computation, by calling `t ()`. Combinators SHALL use effects: the steps of a block are sequenced (one per line, or separated by `;`), `first` and `try` handle `Exn TacticError`, `repeat` is recursion, and backtracking search uses multi-shot `resume`.

#### Scenario: Induction proves right identity of addition
- **GIVEN** canonical theorem T11:
  ```qb
  theorem plus_zero (n : Nat) : n + 0 = n := by
    induction n
    refl
    intro k ih
    exact fun i => succ (ih i)
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted and its stored proof is a term that the kernel re-checked
