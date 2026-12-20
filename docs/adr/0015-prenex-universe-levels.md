---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Prenex universe levels

## Context and Problem Statement

v0.1 wrote `Type<ℓ>` with "`ℓ: Level` may be an implicit", which is Agda's design: `Level` is a real type, and `Π(ℓ: Level). …` is a core Π that lives in `Setω`, a universe above every finite level. That needs `Typeω`, level expressions (`⊔`, `suc`) inside conversion, level metas in the unifier, and Kan rules that accept level-polymorphic lines.

ADR 0003 already declined that shape for rows: rows are prenex schema variables, instantiated at each use. Rows contain types, so they are large, and quantifying over them inside the core would have pushed handlers up a universe. Levels raise the same question.

```qb
fn ua<u: Level, A: Type<u>, B: Type<u>>(e: Equiv<A, B>) -> A == B { … }
// used at Type<0> and Type<1> in the same file; each use instantiates u
```

## Considered Options

<option id="prenex-levels" outcome="chosen">

Levels are prenex schema parameters, as in Lean 4. They share the `<…>` list with every other implicit (`<u: Level, A: Type<u>>`), and the elaborator separates them out. The core has no `Level` type, no Π over levels and no `Typeω`. A small level solver handles `max(u, v)` and `u + 1` constraints. There is no cumulativity: `Type<0>` is not automatically in `Type<1>`, and `Lift<A>` moves a type up explicitly.

- motivated_by:: [[adr:0003]]
- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[constraints#Cubical Agda reference rules]] {note: "Glue and ua only need a fixed but unknown level"}
- motivated_by:: [[concepts#Prenex parameter]] {weight: primary}
- motivated_by:: [[constraints#Girard's paradox]] {note: "levels stay stratified; no Type : Type"}
- shapes:: [[openspec:core-calculus#Prenex universe levels]]
- shapes:: [[openspec:core-calculus#Prenex universe levels#Univalence used at two levels]]
- shapes:: [[openspec:core-calculus#Prenex universe levels#No cumulativity]]
- shapes:: [[openspec:core-calculus#Two-level universes]]

</option>

<option id="level-type" outcome="rejected">

Agda-style `Level` as a first-class type. It is the most expressive (a function can take a level as data) and it is what the Cubical Agda library assumes. It needs `Typeω`, level expressions in conversion, level metas in the unifier, and level-polymorphic Kan lines: a fifth sort and its rules for flexibility that cubical rules never use, since transport along `ua` at `Type<u>` and Glue at `Type<u>` need only a fixed but unknown level.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="no-level-polymorphism" outcome="rejected">

Fixed numbered universes `Type<0> : Type<1> : Type<2>` with no generic definitions. It is the smallest, but `ua`, `Equiv`, `is_prop` and every path lemma would have to be written once per level, which a minimal language still can't live with.

</option>

## Decision Outcome

Chosen option: "prenex-levels". It reuses the prenex mechanism built for rows, so there is one schema facility for both, and the cubical rules only ever need a fixed but unknown level. Cumulativity is left out because cumulativity together with Glue and univalence is subtle, and the reference theory doesn't have it.

### Consequences

<consequence kind="good">

One schema facility for levels and rows, and no `Typeω` anywhere.

</consequence>

<consequence kind="good">

Conversion never compares level expressions under binders; levels are solved before definitions reach the kernel.

</consequence>

<consequence kind="bad">

No cumulativity means explicit `Lift` in some library code.

</consequence>

<consequence kind="bad">

A function cannot take a level as a runtime argument (no `fn(u: Level) -> …` values).

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q15). References: de Moura and Ullrich, *The Lean 4 Theorem Prover and Programming Language*, CADE 2021 (universe parameters); the Agda manual, "Universe levels" (the rejected design). Related: [0003](0003-row-sort-with-scoped-labels.md), [0005](0005-two-level-universes.md). The normative text lives in the OpenSpec capabilities linked from the chosen option.
