---
status: proposed
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Totality is weak-head; conversion stops at delay steps

## Context and Problem Statement

(`Comp` is named `Eff` since [ADR 0027](0027-lean-shaped-ascii-syntax.md).)

[ADR 0008](0008-div-as-a-delay-operation.md) promises that "NbE evaluation is total on every well-typed term". That holds for **weak-head** evaluation: `collatz 27` evaluates to `op Div.later () k` and stops, because `k` is a closure. It does not hold for **full normalisation**. Quotation goes under binders, so normalising `k` evaluates the next step, which yields another `later` node, and so on forever. Conversion does the same when it compares two different delay trees: it applies both continuations to a fresh variable and compares again.

```qb
def spin (n : Nat) : Eff {Div} Nat := spin n
def spin2 (n : Nat) : Eff {Div} Nat := spin2 n
-- spin 0 =?= spin2 0: op later k1 vs op later k2; compare k1 () with k2 (); ... forever
```

A related misstatement: `Eff {Div | ε} A` is called an inductive type, but `spin 0` is an infinite tree. It is Capretta's delay monad, a coinductive type, made safe only because it is outer and has no user eliminator.

## Considered Options

<option id="opaque-later" outcome="chosen">

**Stop at delay steps.** The totality invariant is stated as weak-head totality: evaluation to weak-head normal form terminates on every well-typed term. Conversion, quotation and `qb norm` never enter the continuation of a `Div.later` node. Two `later` nodes are convertible exactly when their continuations are convertible by a **δ-free check**: both are applied to a fresh variable and compared *without unfolding any top-level definition*, and any `later` node reached inside is compared by the same rule. Every recursive call goes through a top-level name, so with δ switched off only β, η and the terminating Kan and builtin reductions remain, and the check terminates. It also does not depend on how the `later` node was built: through the ANF translation the continuation is `bind`'s internal closure, and the check sees through it to the captured `fun _ => spin n`, where `spin` stays an unexpanded name. Conversion becomes incomplete on `Div` computations, which is sound: it may only reject, never accept wrongly, and only in outer types. `Eff ε A` with `Div` in `ε` still unfolds to the inductive *definition* `EffT ε A` of [ADR 0025](0025-comp-as-parameterised-inductive.md), but its values, built lazily through continuations, may unfold forever, so it is coinductive in its denotation and is never recursed on structurally. Its only eliminator is the driver, and a handler of another label that forwards a `later` node builds a new `later` node whose continuation is the fold of the old one, without forcing it.

- motivated_by:: [[principles#Small trusted kernel]] {weight: primary}
- motivated_by:: [[adr:0008]]
- motivated_by:: [[concepts#Delay step]]
- shapes:: [[openspec:core-calculus#Evaluator totality]]
- shapes:: [[openspec:core-calculus#Evaluator totality#Distinct delay trees are not unfolded]]
- shapes:: [[openspec:core-calculus#Conversion by normalisation]]
- shapes:: [[openspec:runtime#Divergence only in the driver]]

</option>

<option id="fuelled-conversion" outcome="rejected">

**Unfold delay steps up to a fuel limit.** More programs convert, but whether a file type-checks then depends on a number, and a larger limit can change the verdict. Checking stops being a function of the program.

- motivated_by:: [[principles#Small trusted kernel]]

</option>

<option id="keep-as-written" outcome="rejected">

**Keep ADR 0008's wording.** The type checker can hang on two distinct `Div` computations, which is exactly what ADR 0008 set out to prevent.

</option>

## Decision Outcome

Chosen option: "opaque-later", because it keeps `qb check` terminating with one evaluator and no modes, at the price of incompleteness only where nothing fibrant can observe it.

Rules this fixes:

- Weak-head evaluation is total; full normal forms of `Div` computations may be infinite and are never computed.
- Conversion, quotation and `qb norm` do not unfold top-level definitions inside a `later` continuation; continuations are compared δ-free.
- `Eff ε A` with `Div ∈ ε` is outer; its values may unfold forever, and nothing but the driver recurses on them.
- Forwarding a `later` node through a handler is lazy in the continuation.

### Consequences

<consequence kind="good">

`qb check` and `qb norm` terminate on every file, including files that mention two different divergent computations.

</consequence>

<consequence kind="bad">

Two `Div` programs that compute the same steps through different top-level names are not convertible. No proof can need this, because `Div` computations are outer.

</consequence>

<consequence kind="risk">

The δ-free check is only as terminating as the δ-free fragment. A future feature that allows local recursion without a top-level name (a `let rec`) must route it through a name or extend this rule. Golden tests cover a `later` node built directly, one built through a fused `bind`, recursion through a closure and recursion through a mutual group.

</consequence>

## More Information

Amends [0008. Div as a delay operation; the evaluator is total](0008-div-as-a-delay-operation.md)

Proposed in the second design review of 2026-12-20 (finding 2). References: Capretta, *General Recursion via Coinductive Types* (LMCS 2005); Agda's treatment of `NON_TERMINATING` definitions, which are never unfolded. Milestone: M4 Effects.
