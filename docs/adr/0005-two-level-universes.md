---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Two-level universes Type and Outer

## Context and Problem Statement

v0.1 drew the consistency line by **type**: "conversion only unfolds definitions whose type is fibrant." It never said where the runtime universe `Rt` lives. Because `Type<ℓ> ⊆ Rt` for every ℓ and `Type<ℓ> : Type<ℓ+1>`, every universe is an element of `Rt`, and the natural reading of a single unlevelled `Rt` is `Rt : Rt`. That gives Girard's paradox *with no effects at all*: a closed term `absurd : Void`, whose type is fibrant, so by v0.1's own rule conversion may unfold it. The bad part is in the body, not the type, so a type-based boundary does not catch it.

Non-positive runtime data opens the same hole, if `Rt` enums are allowed to be non-positive "because it's runtime, like OCaml":

```qb
enum Bad { MkBad(fn(Bad) -> Void) }               // negative occurrence
fn self_apply(b: Bad) -> Void { match b { MkBad(f) => f(b) } }
fn absurd() -> Void { self_apply(MkBad(self_apply)) }   // empty row, fibrant type Void
```

The question is how to restore a consistent boundary without asking users to learn a second axis next to `Type`/`Rt`.

## Considered Options

<option id="levelled-outer" outcome="chosen">

**Level the outer universe, and require positivity everywhere.** `Outer<u>` (named `Rt<u>` at decision time, renamed in [ADR 0011](0011-single-outer-universe-for-pre-types.md)), with `Type<u> ⊆ Outer<u>` and `Outer<u> : Outer<u+1>`. There is no `Outer : Outer`. Strict positivity applies to **every** inductive type, outer ones included; a mutable field was fine at decision time because `Ref`/`Heap` was opaque, and `Heap` has since been cut ([ADR 0017](0017-cut-heap-and-references.md)). The only exemption from termination checking is a primitive row (`IO`, `Div`), and such a row always makes the type `Outer`. This is two-level type theory: `Outer` is the outer, non-Kan level and `Type` the inner, fibrant one, a known-consistent frame that §9 can cite instead of "designed to be sound".

- motivated_by:: [[constraints#Girard's paradox]] {weight: primary}
- motivated_by:: [[constraints#Strict positivity]]
- motivated_by:: [[constraints#Fibrancy of cubical formers]]
- motivated_by:: [[concepts#Outer type]]
- motivated_by:: [[concepts#Fibrant type]]
- motivated_by:: [[principles#Small trusted kernel]] {note: "one boundary, checked by the kernel's universe rules"}
- shapes:: [[openspec:core-calculus#Two-level universes]]
- shapes:: [[openspec:core-calculus#Strict positivity]]
- shapes:: [[openspec:core-calculus#Two-level universes#Outer does not contain itself]]
- shapes:: [[openspec:core-calculus#Strict positivity#Negative occurrence is rejected]]
- shapes:: [[openspec:cubical#Fibrancy restrictions]]

</option>

<option id="mode-boundary" outcome="rejected">

**A mode boundary.** Definitions are tagged *logical* or *program*, as with Lean's `partial`/`unsafe` and F\*'s `Tot`/`ML`. Logical definitions are fully checked and may not reference program definitions, whatever the types say, so `Rt` can stay loose (`Rt : Rt`, non-positive types). It works, but it adds a second axis next to `Type`/`Rt` that users must understand, and it makes the "Rt/Type friction" risk of §9 worse.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="unlevelled-rt" outcome="rejected">

**Keep a single unlevelled `Rt`, as written in v0.1.** Unsound by Girard's paradox, and by non-positive data if that is allowed.

- motivated_by:: [[constraints#Girard's paradox]]
- motivated_by:: [[constraints#Strict positivity]]

</option>

## Decision Outcome

Chosen option: "levelled-outer", because it closes the hole with rules users already know (universe levels, positivity) and gives a known-consistent framing (2LTT) instead of an unproved combination.

Rules this fixes:

- `Type<u> ⊆ Outer<u>`, `Type<u> : Type<u+1>`, `Outer<u> : Outer<u+1>`; neither universe contains itself.
- Every inductive type, inner or outer, is strictly positive.
- Only a function whose row contains a primitive effect may skip the termination check, and its type is `Outer`.
- Path types, `transp`, `hcomp` and Glue are formed only over `Type` (see [ADR 0011](0011-single-outer-universe-for-pre-types.md) for what else is outer).

### Consequences

<consequence kind="good">

The soundness story in `tg.md/overview.md` is two-level type theory, not an unproved combination.

</consequence>

<consequence kind="good">

Girard-style and Curry-style paradoxes are rejected by ordinary universe and positivity checks, with no extra mode for users to learn.

</consequence>

<consequence kind="bad">

`Outer` needs its own level hierarchy, mirroring `Type`'s.

</consequence>

<consequence kind="risk">

"No `Div` in the row" is not a termination promise for outer code. At decision time `Heap` alone already diverged through Landin's knot (a `Ref` holding a closure that calls itself through the `Ref`). Only a row entirely free of primitive effects means "terminates"; this is harmless for soundness, because every primitive row is already outer.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q4). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Amended by [ADR 0011](0011-single-outer-universe-for-pre-types.md) (rename to `Outer`, cubical pre-types live there). Related: [ADR 0008](0008-div-as-a-delay-operation.md) (outer definitions may be unfolded once the evaluator is total), [ADR 0015](0015-prenex-universe-levels.md), [ADR 0017](0017-cut-heap-and-references.md).
- References: Annenkov, Capriotti, Kraus and Sattler, *Two-Level Type Theory and Applications* (MSCS 2023, arXiv 2017); Voevodsky, *A simple type system with two identity types* (HTS, 2013); Hurkens, *A Simplification of Girard's Paradox* (TLCA 1995); Coquand and Paulin, *Inductively defined types* (COLOG 1988).
- Milestone: M2 Core (tg.md/milestones.md).
