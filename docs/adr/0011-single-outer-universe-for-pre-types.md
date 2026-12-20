---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# One Outer universe for cubical pre-types

## Context and Problem Statement

v0.1 had three kinds of type that are neither fibrant nor clearly placed:

- **`I`**: §3.3 called it "a pre-type, not in `Type`, like Agda's `IUniv`".
- **`Partial φ A`, `PartialP`, `Sub A φ u`**: in the core (§4.1), with no universe given. They are the types of systems and of `hcomp`'s arguments.
- **Functions out of the interval, `fn(i: I) -> A`**: HIT constructors have such types (`Loop(i: I)`), and cubical helper lemmas take them as arguments.

```qb
// a typical helper: its parameter types are all non-Kan
fn double_comp<A: Type, w: A, x: A, y: A, z: A>(p: w == x, q: x == y, r: y == z) -> w == z {
    |i| hcomp(q(i)) { ~i => |j| p(~j), i => |j| r(j) }
}
fn filler<A: Type>(φ: I, u: fn(I) -> Partial<φ, A>, a0: Sub<A, φ, u(i0)>) -> A { … }
```

Cubical Agda puts these in two extra universes, `IUniv` and `SSet`. [ADR 0005](0005-two-level-universes.md) already gave Qbiq an outer, non-Kan level, so the question is whether to reuse it or add more sorts.

## Considered Options

<option id="single-outer" outcome="chosen">

**A single outer layer, renamed `Outer`.** `I : Outer<0>`. `Partial`, `PartialP` and `Sub` live in `Outer<u>`. `fn(i: I) -> A : Outer<u>` follows from the existing Π rule, because its domain is non-fibrant. `Path`/`PathP` stay fibrant primitives: they are not "functions from `I`", because they carry boundaries. After [ADR 0008](0008-div-as-a-delay-operation.md), conversion may unfold outer definitions safely, so cubical helper lemmas compute and can be used in proofs, which they must be. The universe is **renamed from `Rt` to `Outer`**: after the cuts it no longer means "runtime" but "not Kan", and effectfulness is already carried by the row (`Comp {IO} A` is outer because `IO` has no model). One guard is stated explicitly: **`I` may not appear in an operation signature or as stored runtime data**. That is not for soundness; it keeps interval values out of the driver so the v2 backend can erase them.

- motivated_by:: [[adr:0005]] {weight: primary}
- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[constraints#Fibrancy of cubical formers]]
- motivated_by:: [[concepts#Interval]]
- motivated_by:: [[concepts#Outer type]]
- motivated_by:: [[concepts#System]]
- motivated_by:: [[adr:0008]] {note: "unfolding outer helper lemmas is safe because the evaluator is total"}
- shapes:: [[openspec:core-calculus#Two-level universes]]
- shapes:: [[openspec:cubical#Fibrancy restrictions]]
- shapes:: [[openspec:cubical#Interval and faces]]
- shapes:: [[openspec:cubical#Fibrancy restrictions#Interval in an operation signature is rejected]]
- shapes:: [[openspec:core-calculus#Two-level universes#Fibrant type used as outer]]

</option>

<option id="agda-sorts" outcome="rejected">

**Agda's split: `IUniv` and `SSet` beside `Rt`.** It is faithful to Agda, but it gives three sorts for one idea ("not Kan") that users must tell apart, and it adds no soundness beyond the outer level of ADR 0005. Porting does not require copying Agda's *sort names*, only its rules.

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "single-outer", because one outer universe is enough both for effects with no static model and for cubical pre-types, and the rename makes error messages honest.

Rules this fixes:

- `I : Outer<0>`; `Partial`, `PartialP`, `Sub` and `fn(I) -> A` are outer.
- `Path`/`PathP` are fibrant primitives over fibrant types.
- `I` may not occur in an effect operation's signature.
- The name `Rt` is retired everywhere (spec, diagnostics, docs) in favour of `Outer`.

### Consequences

<consequence kind="good">

Cubical helper lemmas with `Partial`/`Sub` arguments compute and are usable in proofs.

</consequence>

<consequence kind="good">

Users learn exactly two universes, `Type` and `Outer`, instead of four sorts.

</consequence>

<consequence kind="bad">

Diagnostics must explain "outer" without saying "runtime"; the v0.1 wording ("`Ref<Nat>` is a runtime type") is gone.

</consequence>

<consequence kind="risk">

Interval values could still leak into the driver through closures that capture `i`; the "no `I` in operation signatures" guard must be paired with golden tests that try to smuggle one out.

</consequence>

## More Information

Amends [0005. Two-level universes Type and Outer](0005-two-level-universes.md)

Decided in the Qbiq design interview of 2026-12-20 (Q10). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0005](0005-two-level-universes.md), [ADR 0008](0008-div-as-a-delay-operation.md), [ADR 0014](0014-operators-and-faces-as-interval-terms.md) (faces are interval terms), [ADR 0017](0017-cut-heap-and-references.md) (after which `Outer` holds no runtime data types at all).
- References: Vezzosi, Mörtberg and Abel, *Cubical Agda* (JFP 2021), on `IUniv`, `SSet` and `Partial`; Annenkov, Capriotti, Kraus and Sattler, *Two-Level Type Theory and Applications* (MSCS 2023).
- Milestones: M2 Core (universes) and M5 Paths and Kan operations (pre-types) in tg.md/milestones.md.
