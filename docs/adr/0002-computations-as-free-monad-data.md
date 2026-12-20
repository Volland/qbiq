---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Computations as free-monad data

## Context and Problem Statement

The v0.1 handover described two different cores at once. §4.1 and rule 1 of §4.3 put an effect row on every Π (`Π(x:A).B ε`), in the style of Koka or F\*, so an effectful term is an ordinary term and the row is only a typing annotation. §2.1 and rules 2–5 instead made `Comp ε A` a real free-monad inductive type, with `ret`, `op` and `handle` as its constructors and its fold. The two designs need different evaluators, different Kan rules and a different runtime, so the core has to commit to one.

The choice matters most for the cubical layer. If effects sit on arrows, `transp` and `hcomp` need reduction rules at an *effectful* Π type, and no reference theory provides them; they would have to be invented, which [[principles#Port, do not invent]] forbids. If computations are data, an effectful computation is just a parameterised inductive type, and the existing rules already cover it.

```qb
effect State<S: Type> { fn get() -> S; fn put(s: S) -> (); }

fn counter() -> Nat / {State<Nat>} {      // surface: direct style
    put(get() + 1); put(get() + 1); put(get() + 1);
    get()
}
// core: counter : Comp {State<Nat>} Nat, a tree of Op(get, …) / Op(put, …) / Ret nodes
```

## Considered Options

<option id="free-monad-data" outcome="chosen">

**Computations are free-monad data.** `Comp ε A` is free-monad data with `ret` and `op` nodes, `handle` is a fold, and the core has no rows on Π. Surface direct style elaborates to `bind` (see [ADR 0010](0010-uniform-anf-effect-translation.md)), and `fn(A) -> B / ε` is sugar for `fn(A) -> Comp ε B`. Kan operations on computations come for free from the rules for parameterised inductive types, "handlers are pure folds" is literally true, and effect laws can later add path constructors, following the Kidney–Yang–Wu quotient construction. Because a fully handled computation with an empty row is a plain value, effectful code that uses only user effects can appear in proofs. The price is performance: one allocated tree node per operation in the v1 interpreter.

- motivated_by:: [[principles#Port, do not invent]] {weight: primary}
- motivated_by:: [[constraints#Cubical Agda reference rules]]
- motivated_by:: [[constraints#Fire triangle]]
- motivated_by:: [[concepts#Computation type]]
- motivated_by:: [[constraints#Canonicity of the reference theory]] {note: "effects add only inductive types and folds"}
- motivated_by:: [[constraints#Strict positivity]] {note: "the continuation R(x) -> Comp ε A must be strictly positive"}
- motivated_by:: [[concepts#Handler]]
- shapes:: [[openspec:effects#Computation type]]
- shapes:: [[openspec:effects#Deep handlers]]
- shapes:: [[openspec:cubical#Kan operations on computations]]
- shapes:: [[openspec:effects#Effect declarations]]
- shapes:: [[openspec:effects#Multi-shot resume]]
- shapes:: [[openspec:runtime#Driver loop]]

</option>

<option id="effect-annotated-arrows" outcome="rejected">

**Effect rows on arrows.** Effectful terms are ordinary terms, evaluated strictly as in OCaml, and handlers are delimited control in the evaluator. This is faster at run time and closer to Koka's implementation. But `transp` and `hcomp` at an effectful Π need new reduction rules that no reference theory supplies, "handlers are folds" becomes true only semantically, and adding effect laws later would mean inventing a quotient over evaluator states. It loses on every axis except speed.

- motivated_by:: [[constraints#Cubical Agda reference rules]]
- motivated_by:: [[principles#Port, do not invent]]

</option>

## Decision Outcome

Chosen option: "free-monad-data", because it keeps the trusted core to known constructions (inductive types plus folds) and makes fully handled effectful code an ordinary pure value usable in proofs. The runtime cost is accepted and measured in M10.

Rules this fixes:

- The core Π type carries no effect row; `fn(A) -> B / ε` means `fn(A) -> Comp ε B`.
- `Comp ε A` with a non-empty row is a parameterised inductive type with `Ret(a)` and `Op(label, depth, args, k)` nodes ([ADR 0003](0003-row-sort-with-scoped-labels.md)).
- A deep handler is a fold over that tree; `resume` is a closure over the continuation and is therefore multi-shot for free.
- `transp`/`hcomp` at `Comp ε A` use the structural rules for parameterised data.
- The non-empty case stays a real inductive type, so effect laws can later become path constructors.

### Consequences

<consequence kind="good">

Fully handled user effects are pure and fibrant: `run_state(0, counter) == (3, 3)` holds by `refl` (T7).

</consequence>

<consequence kind="good">

The Kan structure of computations needs no new rules; one golden test (transport along a `State` line) covers the interaction.

</consequence>

<consequence kind="good">

Multi-shot `resume` needs no runtime support: continuations are immutable closures.

</consequence>

<consequence kind="bad">

One tree node per operation in the v1 interpreter. This is an accepted risk, benchmarked in M10 and addressed by evidence passing in the v2 backend.

</consequence>

<consequence kind="risk">

Divergent recursion would make building a tree diverge; this forced [ADR 0008](0008-div-as-a-delay-operation.md).

</consequence>

## More Information

Amended by [0025. Comp is an ordinary parameterised inductive type over row families](0025-comp-as-parameterised-inductive.md)

Decided in the Qbiq design interview of 2026-12-20 (Q1). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Follow-up decisions: [ADR 0003](0003-row-sort-with-scoped-labels.md) (what a row is), [ADR 0004](0004-comp-computes-on-the-row.md) (the empty row), [ADR 0008](0008-div-as-a-delay-operation.md) (divergence), [ADR 0010](0010-uniform-anf-effect-translation.md) (the surface translation).
- References: Plotkin and Pretnar, *Handlers of Algebraic Effects* (ESOP 2009); Leijen, *Koka: Programming with Row-polymorphic Effect Types* (MSFP 2014); Vákár, *A Framework for Dependent Types and Effects* (2017); Ahman, Ghani and Plotkin, *Dependent Types and Fibred Computational Effects* (FoSSaCS 2016); Kidney, Yang and Wu, *Algebraic Effects Meet Hoare Logic in Cubical Agda* (POPL 2024).
- Milestone: delivered in M4 Effects (tg.md/milestones.md); its Kan cases are tested in M5 Paths and Kan operations.
