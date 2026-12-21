---
type: Constraint
openspec: [core-calculus, elaboration, effects, cubical]
---
# Constraints

Rules Qbiq did not choose and cannot change: results from type theory and from the reference implementations. Every design decision must fit inside them.

## Cubical Agda reference rules

Qbiq's cubical layer implements the CCHM theory exactly as Cubical Agda does: `transp` plus `hcomp`, the De Morgan interval, Glue and its HIT schema. Any deviation needs an ADR.

**Source:** Vezzosi, Mörtberg, Abel, *Cubical Agda: a dependently typed programming language with univalence and higher inductive types*, ICFP 2019 / JFP 2021; Cohen, Coquand, Huber, Mörtberg, *Cubical Type Theory*, 2018; Coquand, Huber, Mörtberg, *On Higher Inductive Types in Cubical Type Theory*, LICS 2018.

The reduction rules for `transp` and `hcomp` at each type former are subtle, and inventing new ones is the top risk to correctness. Regularity (`transp` along a constant line is definitionally the identity at every type) is **not** a rule of this theory, and several decisions depend on its absence.

- constrains:: [[openspec:cubical#Kan operations]] {strength: must}
- constrains:: [[openspec:cubical#Glue and univalence]] {strength: must}
- constrains:: [[openspec:cubical#Higher inductive types]] {strength: must}
- constrains:: [[openspec:cubical#Interval and faces]] {strength: must}
- constrains:: [[openspec:cubical#Kan operations on computations]] {strength: must}
- constrains:: [[adr:0014]] {strength: must, note: "faces as interval terms is Cubical Agda's own representation"}
- constrains:: [[adr:0006]] {strength: must, note: "no regularity, so Fording leaves stuck transports"}

## Fire triangle

A dependent type theory cannot have unrestricted substitution, dependent elimination and observable effects together. Qbiq gives up dependency on effectful terms.

**Source:** Pédrot, Tabareau, *The Fire Triangle: How to Mix Substitution, Dependent Elimination, and Effects*, POPL 2020; Vákár, *A Framework for Dependent Types and Effects* (dCBPV⁻).

The consequence is the value-only dependency rule: in `let x := c` followed by `k` with a non-empty row, the type of `k` must not mention `x`. A computation returns dependent data by packing it into a Σ.

- constrains:: [[openspec:effects#Value-only dependency]] {strength: must}
- constrains:: [[adr:0002]] {strength: must}
- constrains:: [[adr:0004]] {strength: should, note: "the restriction lifts exactly when the row reduces to empty"}

## Univalence refutes axiom K

Axiom K (uniqueness of identity proofs) is inconsistent with univalence, so nothing in Qbiq may prove K, neither pattern matching nor a proof-irrelevant `Prop`.

**Source:** Univalent Foundations Program, *Homotopy Type Theory*, 2013, §7.2 and Example 3.1.9 (the universe is not a set).

Two places can sneak K in: the deletion rule of index unification in dependent pattern matching, and definitional proof irrelevance for an impredicative `Prop` that contains equality, as in Lean.

- constrains:: [[openspec:elaboration#Without-K pattern matching]] {strength: must}
- constrains:: [[adr:0006]] {strength: must}
- constrains:: [[adr:0007]] {strength: must}

## Girard's paradox

A universe that contains itself makes every type inhabited, effects or not. Neither `Type` nor `Outer` may contain itself.

**Source:** Girard, 1972; Hurkens, *A Simplification of Girard's Paradox*, TLCA 1995.

An unlevelled `Rt : Rt` would let a closed term of the fibrant type `Void` be built with no effects at all. Conversion would then unfold it, so the consistency boundary cannot be drawn by type alone.

- constrains:: [[openspec:core-calculus#Two-level universes]] {strength: must}
- constrains:: [[adr:0005]] {strength: must}
- constrains:: [[adr:0015]] {strength: must}

## Strict positivity

An inductive type whose constructors take the type being defined in a negative position allows non-termination without any effect, so every inductive type must be strictly positive, `Outer` ones included.

**Source:** Coquand, Paulin, *Inductively defined types*, COLOG 1988; Dybjer, *Inductive families*, 1994.

This also binds the free-monad computation type: the continuation `R x -> Eff ε A` is strictly positive only because operation signatures cannot mention `Eff ε A` negatively.

- constrains:: [[openspec:core-calculus#Strict positivity]] {strength: must}
- constrains:: [[openspec:effects#Effect declarations]] {strength: must}
- constrains:: [[adr:0005]] {strength: must}
- constrains:: [[adr:0002]] {strength: must}

## Fibrancy of cubical formers

Path types, `transp`, `hcomp` and Glue are formed only over fibrant (Kan) types. Non-Kan types such as `I`, `Partial` and `Sub` must live outside the fibrant universe.

**Source:** Cohen, Coquand, Huber, Mörtberg 2018; Annenkov, Capriotti, Kraus, Sattler, *Two-Level Type Theory and Applications*, 2019 (MSCS 2023).

Two-level type theory gives Qbiq a known-consistent frame: an inner fibrant layer `Type u` inside an outer layer `Outer u` that has no Kan structure.

- constrains:: [[openspec:cubical#Fibrancy restrictions]] {strength: must}
- constrains:: [[openspec:core-calculus#Two-level universes]] {strength: must}
- constrains:: [[adr:0005]] {strength: must}
- constrains:: [[adr:0011]] {strength: must}

## Canonicity of the reference theory

Cubical type theory with HITs has canonicity: every closed term of a data type reduces to a constructor. Qbiq keeps this by adding effects only as inductive types and folds.

**Source:** Huber, *Canonicity for Cubical Type Theory*, JAR 2019; Coquand, Huber, Sattler, *Homotopy canonicity for cubical type theory*, FSCD 2019.

Canonicity is what makes `transport (ua e) x` and T5's winding number compute. It would be lost by any rule that leaves a closed term stuck, such as a primitive with no Kan reduction.

- constrains:: [[adr:0002]] {strength: must}
- constrains:: [[adr:0016]] {strength: must, note: "amended by ADR 0026: String's hcomp reduces through List Nat so closed terms never get stuck"}
- constrains:: [[openspec:core-calculus#String primitive]] {strength: must}

## Proof-relevant unification

Without K, every step of index unification in dependent pattern matching must be an equivalence. The deletion rule is out, and injectivity and no-confusion become transports.

**Source:** Cockx, Devriese, *Proof-relevant unification: Dependent pattern matching with only the axioms of your type theory*, JFP 2018.

- constrains:: [[openspec:elaboration#Without-K pattern matching]] {strength: must}
- constrains:: [[openspec:elaboration#Coverage]] {strength: must}
- constrains:: [[adr:0006]] {strength: must}

## Transport on indexed families

Transport along a path between indices of an inductive family cannot be pushed into constructors. Cubical Agda needs formal `transpX` constructors and generated clauses for it.

**Source:** Agda 2.6.3 release notes (`--cubical-compatible`, transport for indexed inductive families); Cavallo, Harper, *Higher inductive types in cubical computational type theory*, POPL 2019.

This is why user-declared indexed `inductive` families wait for v1.1, and why `Eff` is kept parameterised rather than indexed.

- constrains:: [[openspec:cubical#Indexed families with formal transport]] {strength: must}
- constrains:: [[openspec:core-calculus#Parameterised inductive types]] {strength: must}
- constrains:: [[adr:0006]] {strength: must}
- constrains:: [[adr:0003]] {strength: should, note: "label-and-depth addressing keeps Eff parameterised"}

## IEEE float equality

IEEE 754 equality is not reflexive (`NaN ≠ NaN`), so a float type cannot use the platform's equality as its path structure or its decidable equality.

**Source:** IEEE 754-2019, §5.11 (comparison predicates).

Qbiq v1 therefore has no floating-point type at all, rather than a bitwise-equality float that would surprise every user.

- constrains:: [[adr:0016]] {strength: must}
- constrains:: [[openspec:core-calculus#Builtin data]] {strength: should}
