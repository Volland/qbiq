# tactics Specification

## Purpose
Tactics let users write Lean-style proofs in Qbiq itself: a `by { … }` block is a computation in the algebraic `Tactic` effect that the elaborator handles at elaboration time, inspecting and building fully reflected core terms. Its output is always re-checked by the kernel, so a wrong tactic can fail but never prove something false. Failure, backtracking and repetition are the ordinary effect machinery (`Exn`, multi-shot `resume`, recursion with `Div`). It is delivered in milestone M9. It realizes ADR 0018 (tactics as an algebraic effect), ADR 0019 (full reflection with locally nameless terms) and ADR 0007 (proofs are ordinary terms; no Lean `Prop`).

## Requirements

### Requirement: Tactic effect
`by { body }` SHALL be accepted wherever a term is expected. `body` SHALL be a computation of type `() / {Tactic, Div, Exn<TacticError>}` that the elaborator runs, with its own handler for `Tactic`, against a goal whose type is the expected type. The `by` block SHALL elaborate to the term the handler has assigned to the goal once the body returns with no goals left. `IO` SHALL NOT be allowed in a tactic's row.

#### Scenario: By block runs during elaboration
- **GIVEN** `theorem t() -> Unit { by { exact(Unit::unit) } }`
- **WHEN** `qb check` runs
- **THEN** the tactic runs during elaboration and the stored definition of `t` is `Unit::unit`

### Requirement: Reflected terms
The standard library SHALL define `Term` as an enum mirroring every core former, with locally nameless binders: `BVar(Nat)` bound inside the term, `FVar(Local)` an opaque handle issued by the handler, `Const(Name, levels, rows)` for instantiated definitions and `Meta(MetaId)` for holes. `Tactic` SHALL provide `open_binder` and `close_binder` so tactics never shift indices. Levels and rows SHALL NOT be binders. Every core change SHALL update `Term` with it.

#### Scenario: Opening a binder yields a free variable
- **GIVEN** the goal `fn(n: Nat) -> n + 0 == n`
- **WHEN** a tactic calls `open_binder` on the goal's type
- **THEN** it receives a fresh `Local` `x` and the body `add(FVar(x), 0) == FVar(x)` with no `BVar(0)` left

#### Scenario: Term covers every core former
- **WHEN** the reflection round-trip test quotes and unquotes one term of each core former (application, Π, λ, Σ, pairs, projections, universes, inductive types and constructors, case trees, interval terms, `PathP`, path abstraction and application, systems, `transp`, `hcomp`, `Glue`, `glue`, `unglue`, `Comp`, `ret`, `op`, `handle`, `String` literals)
- **THEN** every term is convertible with its round-tripped copy

### Requirement: Syntax capture and splicing
`Syntax` SHALL be an opaque type of unelaborated surface syntax. Where the elaborator expects an argument of type `Syntax`, it SHALL capture the argument unelaborated (type-directed quotation). Inside a captured argument, `$x` SHALL splice the value of tactic variable `x` (of type `Term` or `Syntax`). The `Tactic` effect SHALL provide `elab(s: Syntax, expected: Option<Term>) -> Term`, which elaborates `s` in the current goal's context.

#### Scenario: Splice builds a term
- **GIVEN** a tactic with `a : Term` bound to `FVar(n)`
- **WHEN** it calls `exact(add($a, 0))`
- **THEN** the handler elaborates the syntax `add(_, 0)` with the hole filled by `FVar(n)` in the goal's context

### Requirement: Metavariable access
The `Tactic` effect SHALL provide `goals() -> List<MetaId>`, `goal_type(m) -> Term`, `goal_context(m) -> List<(Local, Term)>`, `new_meta(ty: Term) -> Term`, `assign(m: MetaId, t: Term)`, `instantiate_metas(t: Term) -> Term`, `whnf(t: Term) -> Term` and `unify(a: Term, b: Term) -> Bool`. `assign` SHALL type-check `t` against the goal's type before recording it, and fail with `Exn<TacticError>` otherwise.

#### Scenario: Apply assigns a metavariable
- **GIVEN** the goal `?g : P(a)` and a lemma `l : fn(x: A) -> Q(x) -> P(x)`
- **WHEN** the `std` tactic `apply(l)` runs
- **THEN** it creates metas `?x : A` and `?q : Q(?x)`, unifies `P(?x)` with `P(a)` (solving `?x := a`), assigns `?g := l(a, ?q)` and leaves the single goal `?q : Q(a)`

### Requirement: Kernel re-check
The term a `by` block produces SHALL be checked again by the kernel (the core type checker), independent of the checks the handler made. A tactic whose output fails this check SHALL be reported as a tactic error at the `by` span; it SHALL NOT be accepted.

#### Scenario: Wrong tactic output is rejected
- **GIVEN** canonical theorem T11 (negative part): a test-only tactic that bypasses `assign`'s check and records `Zero` as the proof of `1 == 1`
- **WHEN** `qb check` runs
- **THEN** the kernel rejects the produced term and the error is reported at the `by` block

### Requirement: Tactic fuel
The elaborator's tactic driver SHALL count `Div::later` steps and stop a tactic after a configurable fuel limit (default 10 000 000 steps, set by `qb check --tactic-fuel N`), reporting "tactic ran out of fuel" at the `by` span.

#### Scenario: Looping tactic is stopped
- **GIVEN** `fn spin() -> () / {Tactic, Div} { spin() }` used as `by { spin() }`
- **WHEN** `qb check --tactic-fuel 1000` runs
- **THEN** it reports "tactic ran out of fuel" at the `by` block and checks the rest of the file

### Requirement: Standard tactics
`std` SHALL provide, written in Qbiq on top of the `Tactic` effect: `intro`, `exact`, `apply`, `refl`, `cases`, `induction`, `rewrite`, `first`, `try`, `repeat` and `show_goal`. Combinators SHALL use effects: sequencing is `;`, `first` and `try` handle `Exn<TacticError>`, and backtracking search uses multi-shot `resume`.

#### Scenario: Induction proves right identity of addition
- **GIVEN** canonical theorem T11:
  ```qb
  theorem plus_zero(n: Nat) -> n + 0 == n {
      by {
          induction(n);
          refl();
          intro(k); intro(ih); exact(|i| Succ($ih(i)));
      }
  }
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted and its stored proof is a term that the kernel re-checked
