---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Unary Nat, inductive Int, String the only primitive

## Context and Problem Statement

v0.1 §8.3 gave `Nat` and `Int` big-integer representations with `Zero`/`Succ` views, and listed `String`, `Char`, `u8`…`u64`, `i8`…`i64` and `f64` as primitive fibrant types. That puts complexity into the **trusted core**:

- Conversion must treat `Succ(Succ(Zero)) ≡ 2`, and `Succ(n) ≡ 5` with `n ⟶ 4`, across two representations.
- Pattern matching against literals has to decrement.
- Kan rules need literal cases: structural `hcomp` at `Succ` recurses once per unit, so `hcomp` at `1000000` is unary anyway unless a literal shortcut is added.
- T5 (winding, ΩS¹ ≃ ℤ) needs `Int` as an **inductive** type `Pos(Nat) | NegSuc(Nat)`, with `suc_int` as an equivalence.
- Every primitive type needs its own `transp` and `hcomp` rules, and IEEE `f64` equality is not reflexive.

## Considered Options

<option id="unary-std-data" outcome="chosen">

`Nat` (`Zero | Succ(Nat)`) and `Int` (`Pos(Nat) | NegSuc(Nat)`) are plain enums in `std`, unary in memory; a literal `5` is sugar for five `Succ`s. `String` is the only primitive type: opaque and fibrant, with no constructors to match on, and its operations are kernel primitives `concat`, `length` and `string_eq : fn(String, String) -> Bool`. **String's Kan rules:** `transp` along a line of `String` is the identity (`String` has no parameters, so every line is constant); `hcomp(a0) { φ => |j| u }` at `String` reduces to `a0` when the base and every tube are the **same literal**, and is stuck otherwise, never guessing. Paths between strings are only useful via `refl`, and "these strings differ" is proved through `string_eq`. There are no fixed-width integers, floats or `Char`; a bounded number is `Fin[n]`.

- motivated_by:: [[principles#Minimal language]] {weight: primary}
- motivated_by:: [[principles#Small trusted kernel]]
- motivated_by:: [[constraints#IEEE float equality]]
- motivated_by:: [[constraints#Canonicity of the reference theory]] {note: "String hcomp is stuck only on non-literal tubes"}
- motivated_by:: [[idioms#Numbers without machine integers]]
- shapes:: [[openspec:core-calculus#Builtin data]]
- shapes:: [[openspec:core-calculus#String primitive]]
- shapes:: [[openspec:core-calculus#Builtin data#Nat literal is a successor chain]]
- shapes:: [[openspec:core-calculus#Builtin data#Int is an inductive type]]
- shapes:: [[openspec:core-calculus#String primitive#String hcomp on equal literals]]

</option>

<option id="bigint-views" outcome="deferred">

A big-integer representation with `Zero`/`Succ` views. Deferred to the backend milestone (v2): it is a *representation* change, conversion must see the same normal forms either way, and doing it before the core is stable would put optimisation code into the trusted core. No program changes when it lands.

- motivated_by:: [[principles#Small trusted kernel]]

</option>

<option id="string-as-list" outcome="rejected">

`String` as `List<Nat>` of code points, which leaves the kernel with no primitive types at all. Rejected because printing "hello" and matching on text become painful, and the one primitive costs only three operations and two Kan rules.

</option>

## Decision Outcome

Chosen option: "unary-std-data". The kernel then has no numeric primitives at all, T5 gets the inductive `Int` it needs, and `String` is the single primitive, with Kan rules that preserve canonicity on closed literals.

### Consequences

<consequence kind="good">

No numeric code in the trusted core; `Nat` and `Int` reuse the ordinary inductive Kan rules.

</consequence>

<consequence kind="good">

T4's `transport(ua(nat_to_bin), 5)` and T5's winding number run on plain data, with nothing special-cased.

</consequence>

<consequence kind="bad">

Large numbers are slow in v1; M10 measures how slow.

</consequence>

<consequence kind="risk">

`hcomp` at `String` with a neutral tube stays stuck. This is correct, but a term whose path into `String` is a hypothesis does not reduce.

</consequence>

## More Information

Amended by [0026. String is a primitive view of a list of code points](0026-string-code-point-view.md)

Decided in the Qbiq design interview of 2026-12-20 (Q16). References: IEEE 754-2019 §5.11; Cubical Agda's treatment of `Int` in `Cubical.Data.Int`. Related: [0012](0012-minimal-surface-language.md) (the cut table), [0021](0021-effects-first-milestones.md) (M6 gates the String rules). The normative text lives in the OpenSpec capabilities linked from the chosen option.
