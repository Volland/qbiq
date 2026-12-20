---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Propositions as h-propositions, transparent theorems

## Context and Problem Statement

The owner wants proofs written in the same language, "like Lean". Lean brings three separate things: an impredicative `Prop` with definitional proof irrelevance, `theorem` declarations that are irreducible, and tactics. Tactics are decided in [ADR 0018](0018-tactics-as-an-algebraic-effect.md). This record decides the other two, both of which interact with univalence.

Lean's `Prop` cannot be copied. In Lean, `Eq : Prop`, and definitional proof irrelevance makes any two proofs of `a = b` definitionally equal. That is UIP, axiom K. K contradicts `ua`: two different equivalences `Bool ≃ Bool` (the identity and negation) would give two equal paths `Bool == Bool`, so `transport` along them would agree, yet one maps `True` to `True` and the other to `False`.

```qb
// with a Lean-style Prop this would typecheck, and it is false under univalence
theorem all_paths_equal(p: Bool == Bool, q: Bool == Bool) -> p == q { proof_irrel(p, q) }
```

Lean's irreducible theorems are also wrong for a cubical language. Proofs are computational content: `transport(ua(e), x)` reduces to `e.fun(x)` only because the proofs inside `ua` and `ua_beta` unfold.

## Considered Options

<option id="hprop" outcome="chosen">

**HoTT-style propositions and transparent theorems.** A proposition is a type with a proof of `is_prop(P)`; "there exists" is `Trunc<(x: A, P(x))>`, propositional truncation as a HIT; impredicativity, if it is ever needed, comes from an explicit propositional-resizing axiom. `theorem name<…>(…) -> P { … }` declares a `fn` that must be pure and total, and it is **transparent by default**. `#[opaque]` is an opt-in for performance when a proof's computational content is never needed. A strict `SProp` à la Agda is a v2 question, because its interaction with cubical needs care.

- motivated_by:: [[constraints#Univalence refutes axiom K]] {weight: primary}
- motivated_by:: [[constraints#Canonicity of the reference theory]]
- motivated_by:: [[principles#Minimal language]] {note: "no second universe of propositions"}
- motivated_by:: [[concepts#Higher inductive type]] {note: "Trunc gives existence"}
- shapes:: [[openspec:surface-syntax#Declarations]]
- shapes:: [[openspec:cubical#Higher inductive types]]
- shapes:: [[openspec:cubical#Higher inductive types#Truncation is a proposition]]
- shapes:: [[openspec:cubical#Glue and univalence#Transport along ua computes]]

</option>

<option id="lean-prop" outcome="rejected">

**An impredicative `Prop` with definitional proof irrelevance, as in Lean.** It is convenient for classical-style mathematics and makes proofs cheap to compare. It is inconsistent with `ua`, because it proves UIP.

- motivated_by:: [[constraints#Univalence refutes axiom K]]

</option>

<option id="opaque-theorems" outcome="rejected">

**Irreducible theorems by default, as in Lean.** It speeds up conversion on large developments. But `transport(ua(e), x)` and similar terms would stop reducing, so T4 and T5 would fail, and canonicity would hold only for programs that avoid theorems.

- motivated_by:: [[constraints#Canonicity of the reference theory]]

</option>

## Decision Outcome

Chosen option: "hprop", because it keeps univalence consistent and lets proofs compute.

Rules this fixes:

- There is no `Prop` universe; propositions are types `P` with `is_prop(P)`.
- Existence is `Trunc<(x: A, P(x))>`, a HIT from `std`.
- `theorem` declares a `fn` that the checker requires to be pure (empty row) and total.
- Theorems are transparent; `#[opaque]` is the only way to stop conversion from unfolding a definition.

### Consequences

<consequence kind="good">

`transport(ua(e), x)` computes (T4) because the proofs inside `ua` unfold.

</consequence>

<consequence kind="good">

Univalence and HITs stay consistent with every proof a user can write.

</consequence>

<consequence kind="bad">

There is no proof irrelevance by conversion: two proofs of a proposition are equal only by a path built from `is_prop`. A strict `SProp` is a v2 question.

</consequence>

<consequence kind="risk">

Transparent theorems can make conversion slow on large proofs; `#[opaque]` is the escape hatch and M10 measures it.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q6). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0006](0006-without-k-and-staged-indexed-families.md) (the other route to K), [ADR 0018](0018-tactics-as-an-algebraic-effect.md) (tactics, the third Lean ingredient).
- References: Univalent Foundations Program, *Homotopy Type Theory: Univalent Foundations of Mathematics* (2013), chapters 3 and 7; de Moura and Ullrich, *The Lean 4 Theorem Prover and Programming Language* (CADE 2021); Gilbert, Cockx, Sozeau and Tabareau, *Definitional Proof-Irrelevance without K* (POPL 2019).
- Milestones: `theorem` in M3 Elaboration; `Trunc` in M7 Higher inductive types (tg.md/milestones.md).
