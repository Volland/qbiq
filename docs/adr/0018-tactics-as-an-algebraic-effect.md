---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Tactics as an algebraic effect

## Context and Problem Statement

The owner asked for proofs "like Lean", written in the same language. Lean contributes three separate things: an impredicative proof-irrelevant `Prop`, `theorem` declarations, and tactics. ADR 0007 rejects the first and keeps the second, transparent by default. This record decides the third, which the owner chose explicitly ("3").

Tactics need failure (`first`, `try`), backtracking search, repetition, and access to goals. Lean 4 builds this as a monad stack (`TacticM` over `TermElabM` over `MetaM`). Qbiq already has typed algebraic effects with deep, multi-shot handlers (ADR 0002). Later, measured against "cut as much as possible", tactics became the largest remaining subsystem, and deferring them to v2 was offered; the owner chose to keep them in v1 (Q18).

```qb
theorem add_zero(n: Nat) -> n + 0 == n by {
    induction(n);
    refl();
    rewrite_cong(Succ, ih);
}
```

## Considered Options

<option id="tactic-effect" outcome="chosen">

A `by { … }` block is a computation with row `{Tactic, Div, Exn<TacticError>}`. The elaborator handles it during elaboration: `Tactic` is an effect whose handler lives in `qb-elab` and answers operations such as `goal`, `exact`, `intro`, `assign`, `whnf` and `elab`. Combinators come from the effect system: sequencing is `;`, `first(t1, t2)` and `try` are `Exn` plus a handler, backtracking search is multi-shot `resume`, and `repeat` is recursion with `Div`. The handler drives `{Tactic, Div}` the way `qb-rt` drives `{IO, Div}`, with fuel counted in `later` steps and a timeout. A tactic only *produces* a core term, and the kernel re-checks that term (the de Bruijn criterion), so a buggy tactic can fail but cannot prove something false. v0.1's "Div never runs during type checking" is restated as "Div never runs during *conversion*". `IO` is forbidden in tactics so elaboration stays reproducible. `?name` holes remain the term-mode companion: they report goal and context and never fail the file. Milestone M9.

- motivated_by:: [[principles#Small trusted kernel]] {weight: primary}
- motivated_by:: [[adr:0008]]
- motivated_by:: [[concepts#Handler]]
- motivated_by:: [[adr:0002]] {note: "multi-shot handlers give backtracking for free"}
- motivated_by:: [[adr:0007]] {note: "theorem stays transparent"}
- motivated_by:: [[concepts#Delay step]]
- shapes:: [[openspec:tactics#Tactic effect]]
- shapes:: [[openspec:tactics#Kernel re-check]]
- shapes:: [[openspec:tactics#Tactic fuel]]
- shapes:: [[openspec:tactics#Standard tactics]]
- shapes:: [[openspec:surface-syntax#Holes]] {note: "?holes stay the term-mode companion to tactics"}
- shapes:: [[openspec:cli#Goal reporting]]
- shapes:: [[openspec:tactics#Standard tactics#Induction proves right identity of addition]]
- shapes:: [[openspec:tactics#Kernel re-check#Wrong tactic output is rejected]]

</option>

<option id="defer-tactics" outcome="rejected">

Defer tactics to v2. v1 would ship term-mode proofs and `?holes`, the `Tactic`-as-effect design would be recorded for later, and only the `by` keyword would be reserved. This shrinks v1 by an entire subsystem and costs nothing architecturally, since tactics are additive and elaborator-only. The owner rejected it because it is not the proof experience they asked for.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="tactic-monad" outcome="rejected">

A Lean-style tactic monad stack built in `std` or in Rust. Rejected because it duplicates what the effect system already gives (failure, state, backtracking), and a second control abstraction contradicts the minimal-language principle.

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "tactic-effect". The effect system becomes the tactic combinator language, and the de Bruijn criterion keeps tactics out of the trusted path. What tactics may see is decided in ADR 0019 (full reflection).

### Consequences

<consequence kind="good">

A buggy tactic can fail but never prove something false: every output is re-checked by the kernel.

</consequence>

<consequence kind="good">

Backtracking, failure and repetition need no new machinery; tactic authors use the same handlers as every other Qbiq program.

</consequence>

<consequence kind="bad">

The largest subsystem in v1: a handler inside the elaborator, reflection (ADR 0019) and a `std` tactic library.

</consequence>

<consequence kind="risk">

Tactic divergence is bounded only by fuel, so a tactic that runs out of fuel is reported as a failure, not as an unprovable goal.

</consequence>

## More Information

Amended by [0029. Macro and Elab tiers](0029-macro-and-elab-tiers.md): `Tactic` extends `Elab`, which extends `Macro`, and all three share one fuel.

Decided in the Qbiq design interview of 2026-12-20 (Q6, Q18). References: de Bruijn's criterion as discussed in Barendregt and Wiedijk, *The challenge of computer mathematics*, 2005; Ullrich and de Moura, *Beyond Notations: Hygienic Macro Expansion for Theorem Proving Languages*, IJCAR 2020 (Lean 4 elaboration); Plotkin and Pretnar, *Handlers of Algebraic Effects*, ESOP 2009. Related: [0007](0007-propositions-without-lean-prop.md), [0008](0008-div-as-a-delay-operation.md), [0019](0019-full-reflection-with-locally-nameless-terms.md), [0021](0021-effects-first-milestones.md) (M9). The normative text lives in the OpenSpec capabilities linked from the chosen option.
