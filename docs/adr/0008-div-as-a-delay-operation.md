---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Div as a delay operation; the evaluator is total

## Context and Problem Statement

Under [ADR 0002](0002-computations-as-free-monad-data.md), calling `f()` where `f : fn() -> A / ε` does not *perform* anything: it **evaluates to a tree**. That works for `IO`, whose operations become `Op` nodes. General recursion is different. If a `Div` function is an ordinary general-recursive core term (a primitive `fix`), then building its tree runs the recursion:

```qb
fn collatz(n: Nat) -> Nat / {Div} {
    match eq(n, 1) { True => 0, False => 1 + collatz(collatz_next(n)) }
}
// evaluating collatz(27) to a tree must not loop: where does the recursion stop?
```

v0.1 answered with rule 6: the NbE evaluator treats `Outer` definitions as neutral during conversion, and unfolds them during execution. That makes the trusted evaluator partial and modal. Conversion, `qb norm`, tactic execution and the runtime each have to pick the right mode, and one mistake makes the type checker hang.

## Considered Options

<option id="delay-op" outcome="chosen">

**`Div` is a delay operation, Capretta's delay monad as an algebraic op.** Every recursive call that the termination checker does not accept, and every step of a `Div` loop, elaborates as `Div::later(); <call>`. The self-reference sits inside the continuation closure, so the tree is **productive**: one `later` node per step. Structurally recursive calls get no `later`, even inside a `Div` function, so total helper code stays fast. This gives the core invariant: *NbE evaluation is total on every well-typed term, and the only things that can diverge are driver loops that interpret primitive operations*, meaning the `qb-rt` driver for `{IO, Div}` and the elaborator's tactic driver for `{Tactic, Div}`. Rule 6 stops being a safety mechanism and becomes at most a performance choice (`#[opaque]`).

- motivated_by:: [[principles#Small trusted kernel]] {weight: primary}
- motivated_by:: [[adr:0002]]
- motivated_by:: [[concepts#Delay step]]
- motivated_by:: [[concepts#Primitive effect]]
- motivated_by:: [[adr:0005]] {note: "outer definitions may then be unfolded safely"}
- shapes:: [[openspec:core-calculus#Evaluator totality]]
- shapes:: [[openspec:runtime#Divergence only in the driver]]
- shapes:: [[openspec:elaboration#Lexicographic structural termination]]
- shapes:: [[openspec:tactics#Tactic fuel]]
- shapes:: [[openspec:runtime#Primitive operations]]
- shapes:: [[openspec:core-calculus#Evaluator totality#Divergent definition evaluates to a finite tree]]
- shapes:: [[openspec:runtime#Divergence only in the driver#Collatz runs as delay steps]]

</option>

<option id="fix-with-modes" outcome="rejected">

**A primitive `fix` plus mode-dependent unfolding.** A `Div` function is an ordinary general-recursive term; the evaluator has a *conversion* mode, where `Outer` definitions are neutral, and an *execution* mode, where they unfold. It is fast, with no node per recursive call. But the trusted evaluator is no longer total, every component that evaluates (conversion, `qb norm`, tactics, the runtime) must pick the right mode, and a single mistake hangs the type checker.

- motivated_by:: [[principles#Small trusted kernel]]

</option>

## Decision Outcome

Chosen option: "delay-op", because a trusted core whose evaluator provably cannot diverge is worth one allocation per non-structural recursive call. It keeps v1 to *one* evaluator with no modes, as §5.1 wants.

Rules this fixes:

- Every recursive call the termination checker does not accept must be in a function whose row contains `Div`, and the elaborator inserts `Div::later()` before it.
- Structurally recursive calls never get `later`.
- `while`-style loops do not exist in v1 ([ADR 0012](0012-minimal-surface-language.md)); a loop is recursion and follows the same rule.
- The evaluator is total; `qb-rt` runs `later` steps one at a time and is the only place a program can run forever.
- Tactic fuel counts `later` steps ([ADR 0018](0018-tactics-as-an-algebraic-effect.md)).

### Consequences

<consequence kind="good">

One evaluator, no modes: conversion may unfold any definition, and `qb check` can never hang on an evaluation.

</consequence>

<consequence kind="good">

Tactic fuel and runtime timeouts are both just a count of `later` steps in a driver.

</consequence>

<consequence kind="good">

`Heap`-style divergence (Landin's knot) also goes through operation nodes, so the invariant would survive a v2 `Heap`.

</consequence>

<consequence kind="bad">

One allocation and one driver step per non-structural call. The driver handles `later` inline in a tight loop; the cost is measured in M10.

</consequence>

<consequence kind="risk">

The elaborator must insert `later` at *every* rejected call, including calls in mutual groups and closures; a missed insertion would put divergence back into the evaluator. Golden tests per call shape are required.

</consequence>

## More Information

Amended by [0024. Totality is weak-head; conversion stops at delay steps](0024-conversion-stops-at-delay-steps.md)

Decided in the Qbiq design interview of 2026-12-20 (Q7). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0002](0002-computations-as-free-monad-data.md), [ADR 0005](0005-two-level-universes.md), [ADR 0018](0018-tactics-as-an-algebraic-effect.md), [ADR 0020](0020-lexicographic-structural-termination.md) (which calls count as structural).
- References: Capretta, *General Recursion via Coinductive Types* (LMCS 2005); Danielsson, *Operational Semantics Using the Partiality Monad* (ICFP 2012); Altenkirch, Danielsson and Kraus, *Partiality, Revisited* (FoSSaCS 2017).
- Milestone: M4 Effects (tg.md/milestones.md), where `qb-rt` gains `later`.
