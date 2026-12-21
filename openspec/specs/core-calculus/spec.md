# core-calculus Specification

## Purpose
The core calculus that `qb-core` checks and evaluates: universes, Π and Σ, parameterised inductive types, the builtin data, conversion by normalisation by evaluation, and the invariants that keep the logic consistent. All checking happens on the core; the surface is elaborated into it. It is delivered in milestone M2 and extended by later milestones. It realizes ADR 0005 and ADR 0011 (two-level universes `Type u` and `Outer u`), ADR 0008 (the total evaluator), ADR 0015 (prenex levels), ADR 0016 (minimal builtin data), ADR 0024 (weak-head totality; conversion stops at delay steps), ADR 0026 (the code-point view of `String`) and the staging of ADR 0006. Its examples use the Lean-shaped ASCII syntax of ADR 0027, and the M2–M4 scenarios use only built-in syntax.

## Requirements

### Requirement: Two-level universes
The core SHALL have two universe hierarchies: fibrant `Type u`, whose types are Kan, and non-Kan `Outer u`, the outer level of two-level type theory. `Type u ⊆ Outer u` by implicit coercion, `Type u : Type (u+1)` and `Outer u : Outer (u+1)`. There SHALL be no `Outer : Outer` and no `Type : Type`. `(x : A) -> B` and `(x : A ** B)` SHALL have sort `Type (max u v)` when both `A : Type u` and `B : Type v` are fibrant, and `Outer (max u v)` when either part is in `Outer`. `Path`, `PathP`, `transp`, `hcomp` and `Glue` SHALL only be formed over fibrant types.

#### Scenario: Fibrant type used as outer
- **GIVEN** `def f (x : Nat) : Outer 0 := Nat`
- **WHEN** it is checked
- **THEN** it is accepted, because `Nat : Type 0 ⊆ Outer 0`

#### Scenario: Outer does not contain itself
- **GIVEN** a definition whose type requires `Outer 0 : Outer 0` (the first step of Girard's paradox)
- **WHEN** `qb check` runs
- **THEN** it reports a universe level error: `Outer 0 : Outer 1`, not `Outer 0`

#### Scenario: Outer holds the pre-types
- **WHEN** the sorts of `I`, `Partial phi A`, `Sub A phi u`, `(i : I) -> Nat` and `Unit -> Eff {IO} Unit` are computed
- **THEN** each is an `Outer` universe and none is a `Type` universe

#### Scenario: Function sort follows its parts
- **WHEN** the sort of `(x : A) -> B` is computed for `A : Type 0` and `B : Type 1`
- **THEN** it is `Type 1`
- **AND** with `A = I` (or `B = Eff {IO} Unit : Outer 0`) it is `Outer 1` (or `Outer 0` for `Nat -> Eff {IO} Unit`); the same rule holds for Σ

### Requirement: Prenex universe levels
Universe levels SHALL be prenex schema parameters of a definition, written as implicit binders like any other implicit (`{u : Level} {A : Type u}`). Level expressions SHALL consist of `0`, level variables `u`, successor `u + 1` and maximum `max u v`. The core SHALL have no `Level` type, no Π over levels and no `Typeω`. Each use of a level-polymorphic definition SHALL instantiate its levels; level constraints (`max`, `+1`) SHALL be solved by a dedicated level solver. There SHALL be no cumulativity: `Type 0` is not a subtype of `Type 1`; lifting is explicit with `std`'s `Lift` record (`inductive Lift {u v : Level} (A : Type u) : Type (max u v) where | up (lower : A)`).

#### Scenario: Univalence used at two levels
- **GIVEN** `def ua {u : Level} {A B : Type u} (e : Equiv A B) : A = B`
- **WHEN** it is used once with `A, B : Type 0` and once with `A, B : Type 1`
- **THEN** both uses check, each instantiating `u` separately

#### Scenario: No cumulativity
- **GIVEN** `def f (A : Type 1) : Type 1 := A`
- **WHEN** `f Nat` is checked with `Nat : Type 0`
- **THEN** it is rejected with a level mismatch that suggests `f (Lift Nat)`

### Requirement: Strict positivity
Every inductive type, fibrant or outer, and every effect signature SHALL pass a strict positivity check: the type being defined SHALL NOT occur to the left of an arrow in any constructor field or operation signature. No declaration is exempt.

#### Scenario: Negative occurrence is rejected
- **WHEN** `inductive Bad where | mk_bad (f : Bad -> Void)` is checked
- **THEN** it is rejected with "`Bad` occurs negatively in the field of `mk_bad`"

### Requirement: Parameterised inductive types
The core SHALL support inductive types with uniform parameters, optional explicit result sort annotations (`: Type u` or `: Outer u`, where `u` is at least the maximum level of every constructor field), positional or named fields, path constructors with boundaries (milestone M7) and recursive families defined by recursion on a value (for example `Vect A n` defined by matching on `n`). A **non-recursive** single-constructor `inductive` without path constructors (a record, including 0-field records such as `Unit`) SHALL get one projection per named field and η (`x ≡ C.mk x.a …`); recursive single-constructor inductive types and HITs SHALL NOT get η. Indexed inductive families (constructors whose result type has non-uniform indices) SHALL be rejected until milestone v1.1.

#### Scenario: Named field projection
- **GIVEN** `inductive Pair (A : Type) (B : Type) where | mk (fst : A) (snd : B)`
- **WHEN** `p.fst` is checked for `p : Pair Nat Bool`
- **THEN** it has type `Nat`
- **AND** `Pair.mk p.fst p.snd` is convertible with `p`

#### Scenario: Recursive single-constructor inductive has no eta
- **GIVEN** `inductive StreamBox (A : Type) where | mk (head : A) (tail : StreamBox A)`
- **WHEN** conversion compares two variables `x` and `y` of type `StreamBox Nat`
- **THEN** conversion terminates and reports them not convertible, without attempting η-expansion

#### Scenario: Indexed enum is rejected before v1.1
- **WHEN** `inductive Vect (A : Type) : Nat -> Type where | nil : Vect A 0 | cons {m : Nat} (x : A) (xs : Vect A m) : Vect A (m + 1)` is checked
- **THEN** it is rejected with "indexed families arrive in v1.1; define `Vect` by recursion on `n`" and the recursive definition is shown

### Requirement: Builtin data
`Nat`, `Int`, `Bool`, `List`, `Option`, `Void` and `Unit` SHALL be ordinary inductive types defined in `std`, with no bespoke kernel typing or Kan rules: `inductive Nat where | zero | succ (n : Nat)` and `inductive Int where | pos (n : Nat) | negsuc (n : Nat)`. The kernel SHALL recognize `Unit`, `Bool`, `Nat` and `List` only through canonical builtin bindings (as in Agda's `BUILTIN` bindings) so that `String` primitives, primitive effects (`IO`, `Div`) and decimal literals can construct and inspect their constructors. A natural-number literal `n` SHALL be sugar for `n` applications of `succ` to `zero` and be unary in memory. There SHALL be no fixed-width integer, float or character types in v1.

#### Scenario: Nat literal is a successor chain
- **WHEN** `qb norm` normalises `3`
- **THEN** the result is `succ (succ (succ zero))` and is convertible with `3`

#### Scenario: Int is an inductive type
- **WHEN** a function matches `pos n` and `negsuc n` on an `Int`
- **THEN** coverage accepts the match with those two clauses only

### Requirement: String primitive
`String` SHALL be the only primitive type: opaque, fibrant (`String : Type 0`), with no constructors to match, and an exact two-way view onto `List Nat`. The kernel primitives `to_codes : String -> List Nat` and `from_codes : List Nat -> String` SHALL compute on literals and closed lists, and SHALL satisfy `from_codes (to_codes s) ⟶ s` and `to_codes (from_codes xs) ⟶ xs` for every `s` and `xs`, neutral ones included. A string MAY hold any natural number as a code, not only Unicode scalar values. The kernel operations `concat`, `length` and `string_eq` SHALL compute on literals, be neutral otherwise, and agree with `append`, list length and list equality through the view; `std` proves each agreement as a lemma. `transp` at `String` along a constant line SHALL return its argument. `hcomp a0 [phi => fun j => u]` at `String` SHALL reduce to `from_codes (hcomp (to_codes a0) [phi => fun j => to_codes u])` at `List Nat`.

#### Scenario: Code-point view round trip
- **WHEN** `qb norm` normalises `to_codes "hi"`, and conversion compares `to_codes (from_codes xs)` with `xs` for a variable `xs : List Nat`
- **THEN** the first is `cons 104 (cons 105 nil)` and the two terms are convertible
- **AND** `parse_nat "42"`, defined in `std` over `to_codes`, normalises to `ok 42`

#### Scenario: String equality decides
- **WHEN** `qb norm` normalises `string_eq "ab" (concat "a" "b")`
- **THEN** the result is `true`

#### Scenario: String hcomp on equal literals
- **WHEN** `hcomp "x" [i => fun _ => "x"]` is normalised under a context with `i : I`
- **THEN** the result is `"x"`
- **AND** `hcomp s [i => fun j => p j]` with `p` a path variable reduces to `from_codes` of a neutral `hcomp` at `List Nat`, and is never stuck on a closed term

### Requirement: Conversion by normalisation
Definitional equality SHALL be decided by normalisation by evaluation (de Bruijn indices in terms, levels in values) with η for functions, Σ, non-recursive single-constructor records (which includes 0-field `Unit`) and paths. Conversion MAY unfold any definition, fibrant or outer, except those marked `@[opaque]`. Conversion and quotation SHALL NOT unfold top-level definitions inside the continuation of a `Div.later` node (see Evaluator totality).

#### Scenario: Eta for functions, pairs and paths
- **WHEN** conversion compares `f` with `fun x => f x`, `p` with `(p.1, p.2)`, and a path `q` with `fun i => q i`
- **THEN** each pair is convertible

### Requirement: Evaluator totality
Evaluation to weak-head normal form SHALL terminate on every well-typed term. Full normal forms of computations with `Div` in their row may be infinite and SHALL never be computed: conversion, quotation and `qb norm` SHALL NOT unfold any top-level definition inside the continuation of a `Div.later` node, and two `later` nodes SHALL be convertible exactly when their continuations, applied to a fresh variable, are convertible by this δ-free comparison (where β, η, Kan and core `bind`/`handle` reductions still apply, and the same δ-free rule applies to any `later` node reached inside). The result SHALL NOT depend on whether the node came from a fused `bind`. Every source of non-termination SHALL be an operation node of a primitive effect (`Div.later`, `IO`), which only the `qb-rt` driver (or the elaborator's tactic driver) interprets. The type checker SHALL therefore never diverge because of user code; only an explicit driver loop can.

#### Scenario: Divergent definition evaluates to a finite tree
- **GIVEN** `def spin (n : Nat) : Eff {Div} Nat := spin n`
- **WHEN** `qb norm` evaluates `spin 0`
- **THEN** evaluation stops at `op Div.later () k` with `k` an unevaluated continuation
- **AND** `qb check` of a file that mentions `spin 0` in a type terminates

#### Scenario: Distinct delay trees are not unfolded
- **GIVEN** `def spin (n : Nat) : Eff {Div} Nat := spin n` and `def spin2 (n : Nat) : Eff {Div} Nat := spin2 n`
- **WHEN** conversion compares `spin 0` with `spin2 0`
- **THEN** it terminates and reports them not convertible, because their continuations apply the different names `spin` and `spin2`, which are not unfolded
- **AND** `spin 0` compared with `spin 0` is convertible
- **AND** both verdicts are the same when the `later` node is built through a fused `bind` and when it is built directly
