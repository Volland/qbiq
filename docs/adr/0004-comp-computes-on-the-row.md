---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Comp computes on the row's normal form

## Context and Problem Statement

Rows are prenex ([ADR 0003](0003-row-sort-with-scoped-labels.md)), so a row-polymorphic function is instantiated at each use, including at the empty row. Instantiating `map<e>(f: fn(A) -> B / e, xs: List<A>) -> List<B> / e` at `e := {}` must produce a plain `List<B>` and accept a plain `fn(A) -> B`; otherwise "pure code is ordinary code" fails. The v0.1 spec asked for this with a judgemental equation, `Comp ∅ A ≡ A` and `ret t ≡ t` (§4.3 rule 3).

As an extra conversion equation, that rule makes `Comp` non-injective, so unification becomes ambiguous:

```qb
// two solutions; the elaborator would have to guess
Comp ?e ?X  =?=  Comp {State<S>} Nat
//   ?e := {State<S>}, ?X := Nat
//   ?e := {},         ?X := Comp {State<S>} Nat
```

`Comp ∅ (Comp ∅ A) ≡ A` collapses as well. Guessing contradicts the elaboration stance of §5.2: report, never guess.

## Considered Options

<option id="computing-family" outcome="chosen">

**`Comp` computes on the row's normal form.** `Comp` is a built-in family that *reduces*: `Comp {} A ⟶ A`, a non-empty row gives the free-monad inductive type, and a row variable or meta gives a stuck neutral. `ret`, `bind` and `handle` compute the same way, so at `{}` we get `ret ⟶ id` and `bind(c, k) ⟶ k(c)`. The unifier **postpones** `Comp ?e X =?= T` until `?e` is solved, which is the elaboration-zoo "blocked on a meta" mechanism, and top-level functions are annotated anyway. `Comp e A =?= Comp e B` with `e` rigid decomposes to `A =?= B`, because `Comp e` is injective in `A` under every instantiation (the identity or a free monad). `transp` and `hcomp` dispatch on the normal form: at `{}` they use `A`'s rules, for a non-empty row the inductive rules, and at a neutral row they are stuck. That is harmless, because prenex instantiation removes row variables before anything runs.

- motivated_by:: [[adr:0002]] {weight: primary}
- motivated_by:: [[adr:0003]]
- motivated_by:: [[concepts#Computation type]]
- motivated_by:: [[constraints#Fire triangle]] {note: "dependency is allowed exactly when the row reduces to empty"}
- motivated_by:: [[principles#Port, do not invent]] {note: "postponement is elaboration-zoo's own mechanism"}
- shapes:: [[openspec:effects#Computation type]]
- shapes:: [[openspec:elaboration#Row unification at joins]]
- shapes:: [[openspec:effects#Value-only dependency]]
- shapes:: [[openspec:effects#Computation type#Empty row reduces to the value type]]
- shapes:: [[openspec:effects#Computation type#Unknown row postpones unification]]

</option>

<option id="conversion-equation" outcome="rejected">

**`Comp ∅ A ≡ A` as an extra conversion equation, as written in v0.1.** `Comp ?e ?X =?= Comp {S} Nat` gets two solutions, and `Comp` stops being injective, so the elaborator would have to guess or reject programs as "ambiguous row".

- motivated_by:: [[concepts#Computation type]]

</option>

<option id="no-collapse" outcome="rejected">

**No collapse.** Pure functions elaborate to plain `A`, instantiating a row variable at `{}` inserts a `run_pure : Comp {} A -> A` coercion, and pure arguments are wrapped as `ret ∘ g`. This is sound and simple, but the coercions appear in proofs: exactly the cost rejected for rows-as-lists in [ADR 0003](0003-row-sort-with-scoped-labels.md).

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "computing-family", because pure instantiations become literally the same code without a non-injective type former in conversion.

Rules this fixes:

- `Comp {} A ⟶ A`; `ret` and `bind` at `{}` reduce to the identity and to application.
- A non-empty row gives the free-monad inductive type; a row variable or meta is neutral.
- `Comp ?e X =?= T` is postponed while `?e` is unsolved; `Comp e` is injective in its type argument.
- The value-only dependency restriction applies only when the row is non-empty or unknown; at `{}`, `let` is fully dependent.
- `Comp` is a built-in, not a user-visible `enum`.

### Consequences

<consequence kind="good">

Pure code stays pure code: `map` at `{}` is the plain list map, and T7 holds by `refl`.

</consequence>

<consequence kind="good">

Dependent `let` is ordinary in pure code because `bind` reduces at `{}`.

</consequence>

<consequence kind="bad">

`Comp` is a built-in family with three reduction cases rather than a plain `enum`, and its non-empty case must stay a real inductive type so that the effect laws of §7.6 can add path constructors later.

</consequence>

<consequence kind="risk">

Programs whose rows are never pinned down keep postponed constraints until the end of elaboration; they must fail with a clear "unsolved row" error, not silently.

</consequence>

## More Information

Amended by [0023. Row kinds decide the sort of a computation](0023-row-kinds-for-fibrancy.md)

Decided in the Qbiq design interview of 2026-12-20 (Q3). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0002](0002-computations-as-free-monad-data.md), [ADR 0003](0003-row-sort-with-scoped-labels.md), [ADR 0010](0010-uniform-anf-effect-translation.md) (its ∅-bind simplification is exactly this reduction).
- References: Kovács, *elaboration-zoo* (postponement and pattern unification); Pédrot and Tabareau, *The Fire Triangle* (POPL 2020).
- Milestone: M4 Effects (tg.md/milestones.md).
