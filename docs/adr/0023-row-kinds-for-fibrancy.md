---
status: proposed
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Row kinds decide the sort of a computation

## Context and Problem Statement

(`Comp` is named `Eff` since [ADR 0027](0027-lean-shaped-ascii-syntax.md).)

`Eff ε A` is fibrant when every label in `ε` is a user effect, and outer when `ε` contains `IO` or `Div` ([ADR 0004](0004-comp-computes-on-the-row.md), [ADR 0005](0005-two-level-universes.md)). Neither ADR says what the sort is when `ε` is a **row variable**. A row-polymorphic definition such as `run_state {S A : Type} {e : Row}` returns `Eff e (A, S)`, and `e` may later become `{IO}`.

```qb
-- is this statable? Eff {State Nat | e} Nat must be fibrant for = to form
theorem run_state_get {e : Row} (s : Nat) :
    run_state (S := Nat) (A := Nat) (e := e) s (fun () => State.get ()) = (s, s) := ?proof
```

If a neutral `Eff e A` is fibrant, instantiating `e := {IO}` puts an `IO` computation inside a path, which T9 forbids. If it is outer, no path can ever be stated about effect-polymorphic code, which rules out the effect laws the language is designed to prove.

## Considered Options

<option id="two-row-kinds" outcome="chosen">

**Two level-indexed row kinds.** `e : Row v` (bare `Row` = `Row 0`) ranges over every row of universe level at most `v`, primitive effects included. `e : TypeRow v` (bare `TypeRow` = `TypeRow 0`) ranges only over rows of level at most `v` whose labels are user effects. The level of a row `ε` is the maximum of its labels' operation signature levels and its tail's level. The sort of `Eff ε A` (for `A : Type u` or `Outer u` and `ε` of level `v`) follows both `A` and the kind of `ε`: for fibrant `A` and `TypeRow v` it is `Type (max u v)`; otherwise it is `Outer (max u v)`. `TypeRow v ⊆ Row v`: a `Row v` parameter accepts any row of level at most `v`, and a `TypeRow v` parameter rejects a row containing `IO` or `Div`. Programming code keeps writing `{e : Row}`. Theorems about effect-polymorphic code write `{e : TypeRow}` and instantiate `Row`-generic definitions at it. The rule is monotone and predicative: instantiating a `Row v` parameter can only move a sort from `Outer` down to `Type` without lowering its universe level, so a schema checked at `Outer (max u v)` stays well-typed at every instance, by `Type w ⊆ Outer w`.

- motivated_by:: [[constraints#Fibrancy of cubical formers]] {weight: primary}
- motivated_by:: [[adr:0004]]
- motivated_by:: [[adr:0005]]
- motivated_by:: [[concepts#Effect row]]
- motivated_by:: [[concepts#Primitive effect]]
- shapes:: [[openspec:effects#Row kinds]]
- shapes:: [[openspec:effects#Row kinds#Generic row is outer]]
- shapes:: [[openspec:effects#Row kinds#Type row is fibrant]]
- shapes:: [[openspec:effects#Row kinds#Large effect raises the computation universe level]]
- shapes:: [[openspec:effects#Row kinds#Primitive effect rejected at a type row]]
- shapes:: [[openspec:effects#Prenex row polymorphism]]

</option>

<option id="neutral-fibrant" outcome="rejected">

**A neutral `Eff e A` is fibrant.** Effect-polymorphic theorems become statable, but instantiation at `{IO}` produces a path over an outer type. Unsound.

- motivated_by:: [[constraints#Fibrancy of cubical formers]]

</option>

<option id="neutral-outer" outcome="rejected">

**A neutral `Eff e A` is outer, with one row kind.** Sound and simple, but every effect law (`run_state` laws, handler fusion, the Kidney–Yang–Wu quotients of v2) can only be stated per concrete row, never once for all rows.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="sort-polymorphism" outcome="rejected">

**Sort-polymorphic definitions** (a definition generic over whether it lives in `Type` or `Outer`). More general, but it adds a third prenex parameter kind and a sort solver for a problem two row kinds solve.

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "two-row-kinds", because it is the smallest rule that is sound under instantiation and still lets effect-polymorphic theorems be stated.

Rules this fixes:

- Prenex row parameters are declared `{e : Row v}` or `{e : TypeRow v}` (bare `Row` = `Row 0`, bare `TypeRow` = `TypeRow 0`); `TypeRow v ⊆ Row v`.
- A `TypeRow v` contains only user-effect labels of level at most `v` and `TypeRow` tails of level at most `v`.
- The sort of `Eff ε A` (with `A` at level `u` and `ε` at level `v`) is computed from `A`, the normal form of `ε`, and the kind of its tail: fibrant `A`, no primitive label and no `Row` tail gives `Type (max u v)`, anything else gives `Outer (max u v)`.
- Kan operations at `Eff e A` with a neutral `e : TypeRow v` are neutral. Canonicity is unaffected, because closed terms contain no row variables.

### Consequences

<consequence kind="good">

Effect laws can be stated once for every `TypeRow`, and T9 still holds at every instance.

</consequence>

<consequence kind="bad">

Users meet a second row kind. Diagnostics must say why a theorem needs `TypeRow` ("a path needs a fibrant type; `e : Row` may contain `IO`").

</consequence>

<consequence kind="risk">

Effect-polymorphic statements become *statable*, but proofs over a neutral tail do not compute while `Eff {L | e} A` is neutral (see [ADR 0025](0025-comp-as-parameterised-inductive.md), option "open-row-inductive", deferred). Until then such laws are proved per instance or by induction principles in `std`.

</consequence>

## More Information

Amends [0004. Comp computes on the row's normal form](0004-comp-computes-on-the-row.md)

Proposed in the second design review of 2026-12-20 (finding 1). Related: [ADR 0003](0003-row-sort-with-scoped-labels.md) (the `Row` sort), [ADR 0005](0005-two-level-universes.md), [ADR 0015](0015-prenex-universe-levels.md) (prenex parameters). Milestone: M4 Effects.
