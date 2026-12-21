---
type: Concept
openspec: [core-calculus, effects, cubical, elaboration, tactics, surface-syntax, macros]
---
# Concepts

Terms with one exact meaning in Qbiq. Use these words in code, docs, errors and reviews; never a synonym.

## Fibrant type

A type in `Type u`: it has Kan structure, so `transp`, `hcomp` and path types work over it, and it may appear in proofs. Data, pure functions, paths, Glue and HITs are fibrant.

A function type is fibrant exactly when its domain and codomain are fibrant and its effect row contains only user-declared effects whose signatures are fibrant, with no tail of kind `Row`. `Eff ε A` at such a row is an ordinary parameterised inductive type, so it is fibrant too.

<example>

`Nat`, `Nat -> Nat`, `a = b`, `Circle`, `Unit -> Eff {State Nat} Nat`.

</example>

<counterexample>

`I`, `I -> Nat`, `Unit -> Eff {IO} Unit`: all are `Outer`, not fibrant.

</counterexample>

- defines:: [[openspec:core-calculus#Two-level universes]]
- defines:: [[adr:0005]]

## Outer type

A type in `Outer u`, the outer, non-Kan level of two-level type theory. It holds the interval, partial elements, functions out of `I` and computations with primitive effects.

`Type u ⊆ Outer u` and `Outer u : Outer (u+1)`; there is no `Outer : Outer`. Outer definitions may still unfold in conversion, because the evaluator is total, but no path type, `transp`, `hcomp` or Glue is formed over an outer type. v0.1 called this universe `Rt`; it was renamed because it means "not Kan", not "runtime".

<example>

`I`, `Partial phi A`, `Sub A phi u`, `I -> A`, `Unit -> Eff {IO} String`.

</example>

<counterexample>

`Ref A` was the v0.1 example of a runtime type; it no longer exists in v1.

</counterexample>

- defines:: [[openspec:core-calculus#Two-level universes]]
- defines:: [[openspec:cubical#Fibrancy restrictions]]
- defines:: [[adr:0011]]

## Effect row

The set of effects a computation may perform, written `Eff {State Nat, Exn String | e} A`. Rows are terms of the built-in sort `Row`, compared by normal form with Koka's scoped-label semantics.

Swapping two different labels gives the same row; duplicate labels keep their order; an optional tail is a row variable or meta. Rows are quantified only in prenex position, at the definition level, never by a core Π. An omitted `Eff` means the empty row: pure and total.

A row variable has a level-indexed kind: `Row u` (bare `Row` = `Row 0`) ranges over every row of level at most `u`, and `TypeRow u` (bare `TypeRow` = `TypeRow 0`) only over rows of user effects. The kind and level decide the sort of `Eff e A` ([[adr:0023]]).

<example>

`{State Nat, Exn E}` ≡ `{Exn E, State Nat}`, but `{Exn E, Exn E}` ≠ `{Exn E}`.

</example>

- defines:: [[openspec:effects#Row sort]]
- defines:: [[openspec:effects#Prenex row polymorphism]]
- defines:: [[openspec:effects#Row kinds]]
- defines:: [[adr:0003]]
- defines:: [[adr:0023]]

## Effect label

One entry of a row: an effect name applied to fibrant type arguments, such as `State Nat`. An operation in a computation is addressed by its label and its depth among same-named labels.

Addressing by (label, depth) rather than by position is what makes swapping different labels invisible in the core, and it is exactly Koka's evidence-passing index. Because labels carry types, a line `fun i => Eff {State (S i)} A` can vary along `i`; the set of labels cannot.

- defines:: [[openspec:effects#Row sort#Duplicate labels keep their order]]
- defines:: [[adr:0003]]

## Primitive effect

An effect with no free-monad model in the static layer, handled only by the runtime driver. In v1 there are exactly two: `IO` (`print`, `read_line`) and `Div` (`later`).

A function whose row contains a primitive effect is an `Outer` type. Primitive effects are never handled by user code; `main` is where they meet the driver. `Heap` was cut from v1.

- defines:: [[openspec:effects#Primitive effects]]
- defines:: [[openspec:runtime#Primitive operations]]
- defines:: [[adr:0017]]

## Computation type

`Eff ε A`, the core type of a computation with row `ε` returning `A`. It is a built-in family that computes on the row: empty gives `A`, closed non-empty gives the ordinary inductive `EffT ε A`, and a variable tail gives a stuck neutral.

The surface writes the core type directly, `A -> Eff {ε} B`; v0.2 called it `Comp` and wrote `B / ε`. The non-empty case stays a real inductive type so that effect laws can later add path constructors, the quotient construction of Kidney, Yang and Wu.

<example>

`Eff {} Nat ⟶ Nat`; `Eff {State Nat} Nat ⟶ EffT {State Nat} Nat`, a tree of `ret` and `op` nodes.

</example>

<counterexample>

`Eff {Div} Nat` is not ordinary data, even though it unfolds to the definition `EffT`: its values may unfold forever, so it is an outer delay type whose only eliminator is the driver.

</counterexample>

- defines:: [[openspec:effects#Computation type]]
- defines:: [[adr:0002]]
- defines:: [[adr:0004]]
- defines:: [[adr:0025]]

## Handler

A `handle c with | E.op x => …, | return v => …` expression: a deep fold over a computation tree that removes one label from the row. `resume` is the first-class, multi-shot continuation.

Because computations are data, a fully handled computation with an empty residual row is a pure value and may appear in proofs (T7). There is one kind of operation; tail-resumptive handling is an optimisation the compiler finds, not a keyword.

- defines:: [[openspec:effects#Deep handlers]]
- defines:: [[openspec:effects#Multi-shot resume]]

## Delay step

The `Div.later ()` operation that the elaborator wraps around the body entry of every non-structurally-terminating `Div` function.

Because each such step is an operation node, the tree of a divergent function is productive, and weak-head evaluation stays total. Conversion and quotation never unfold a top-level definition inside a `later` continuation, so only the runtime driver, which runs the steps one by one, can diverge.

- defines:: [[openspec:core-calculus#Evaluator totality]]
- defines:: [[openspec:runtime#Divergence only in the driver]]
- defines:: [[adr:0008]]
- defines:: [[adr:0024]]

## Interval

The pre-type `I` with endpoints `i0`, `i1` and the De Morgan operations `/\`, `\/`, `~`. Interval terms are kept in disjunctive normal form over the literals `i` and `~i`.

`I : Outer 0`. It may not appear inside an operation signature, so interval values never become runtime data and can be erased later.

- defines:: [[openspec:cubical#Interval and faces]]
- defines:: [[adr:0014]]

## Face

A condition on interval variables, written as an interval term: `i` means `i = 1`, `~i` means `i = 0`, and `\/`, `/\` combine them. Qbiq has no separate face syntax.

This follows Cubical Agda, where `Partial φ A` takes `φ : I`. One normaliser serves both interval terms and faces.

<example>

The boundary arms of `| loop (i : I) [~i => base, i => base]`.

</example>

<counterexample>

The v0.1 syntax `i == i0` is gone; `=` is the path type and `==` is Boolean equality.

</counterexample>

- defines:: [[openspec:cubical#Interval and faces#Faces are interval terms]]
- defines:: [[adr:0014]]

## System

A partial element given as face-indexed arms, `[phi1 => u1, phi2 => u2]`, that must agree where faces overlap. Systems appear in `hcomp`, in Glue and in HIT boundaries.

- defines:: [[openspec:surface-syntax#Cubical syntax]]
- defines:: [[openspec:cubical#Kan operations]]

## Kan operation

`transp (fun i => A i) phi a` and `hcomp a0 [phi => fun j => u]`, the two primitives that make a fibrant type behave like a space. Their reductions dispatch on the head of the type.

Qbiq ports Cubical Agda's rule for every type former: Π, Σ, PathP, the universe through Glue, Glue, data, HITs and `Eff` (through its ordinary inductive `EffT`). `comp` and `transport` are library functions over these two.

- defines:: [[openspec:cubical#Kan operations]]
- defines:: [[openspec:cubical#Kan operations on computations]]

## Higher inductive type

An `inductive` whose constructors may take interval arguments with a boundary, such as `Circle`, `Trunc` or `Quot`. A match must cover every point and path constructor and agree with the boundaries.

- defines:: [[openspec:cubical#Higher inductive types]]
- defines:: [[openspec:elaboration#Coverage]]

## Formal constructor

A constructor the user never writes but that values can have: `hcomp` on a HIT, and in v1.1 `transpX` on an indexed family. Matches get generated clauses for them.

- defines:: [[openspec:cubical#Higher inductive types]]
- defines:: [[openspec:cubical#Indexed families with formal transport]]
- defines:: [[adr:0006]]

## Prenex parameter

A level or row parameter that a definition is generic over and every use instantiates. It is a schema variable, not a core Π binder. Levels and rows share this mechanism.

It is written as an implicit binder like any other (`{u : Level} {e : Row} {A : Type u}`); the elaborator separates it out. Because there is no core Π over rows or levels, there is no `Typeω` and no higher-rank row.

- defines:: [[openspec:core-calculus#Prenex universe levels]]
- defines:: [[openspec:effects#Prenex row polymorphism]]
- defines:: [[adr:0015]]
- defines:: [[adr:0003]]

## Instance argument

An implicit argument written `[m : Monoid A]` or `[Monoid A]`, solved by finding exactly one fitting local `[C A]` binder or top-level `instance` declaration in scope. A class is an ordinary record type.

Resolution is elaboration only; the kernel sees an explicit argument. Zero or several candidates is an error that lists them. There are no priorities and no backtracking.

- defines:: [[openspec:elaboration#Instance arguments]]
- defines:: [[adr:0013]]

## Reflected term

A value of the `std` type `Term`, a locally nameless mirror of the core used by tactics: `bvar` for bound and `fvar` for free variables, plus `meta` for holes.

`Syntax` is the other reflected type: unelaborated source as a homoiconic tree (see [[concepts#Syntax tree]]), built with quotations and `$x` splicing. The `Elab` operation `elab` turns `Syntax` into `Term` in the goal's context.

- defines:: [[openspec:tactics#Reflected terms]]
- defines:: [[openspec:tactics#Syntax capture and splicing]]
- defines:: [[adr:0019]]

## Teaching error

A diagnostic for a feature Qbiq deliberately lacks: it names the cut feature and shows its idiom from [[idioms]], instead of a bare parse or scope error.

<example>

`while` → "Qbiq has no loops. Write a recursive `def`; add `Eff {Div}` if it may not terminate." (idiom: Loops as recursion), given by `std`'s `while` macro. `fn f(x: A)` → "Qbiq is Lean-shaped. Write `def f (x : A)`.", given by the parser.

</example>

- defines:: [[openspec:surface-syntax#Teaching errors for cut features]]
- defines:: [[adr:0012]]

## Syntax tree

A value of the `std` type `Syntax`: atoms, identifiers with macro scopes, and nodes tagged by kind, each with its position and its comments and spacing. Every parse produces one; it is ordinary, fibrant data.

This is what makes Qbiq homoiconic: macros, tactics and outside tools all read and write the same trees. Printing a tree that no macro has changed gives back the source byte for byte.

<example>

`` `(f a b) `` is a `Syntax` value: an application node with the identifiers `f`, `a` and `b`.

</example>

<counterexample>

A reflected `Term` is not a syntax tree: it is elaborated core, after implicits, macros and the effect translation.

</counterexample>

- defines:: [[openspec:macros#Syntax trees]]
- defines:: [[adr:0028]]

## Syntax category

A named part of the grammar that `syntax` declarations extend: `term`, `command`, `tactic`, `pattern`, `row`, or one a library declares with `declare_syntax_cat`.

- defines:: [[openspec:macros#Syntax categories and declarations]]
- defines:: [[adr:0028]]

## Macro

A rule that rewrites one `Syntax` tree into another before elaboration, declared with `macro_rules` or `macro`. It runs in the `Macro` tier, is hygienic, and never sees types.

`std` sugar (`if`, `&&`, comparisons, `structure`, `?`, `for`) is made of macros, so the kernel never sees it. `qb expand` shows code with every macro expanded.

<counterexample>

An `elab_rules` elaborator is not a macro: it runs in the `Elab` tier, may read types and metas, and returns a reflected `Term`.

</counterexample>

- defines:: [[openspec:macros#Hygiene]]
- defines:: [[openspec:macros#Std sugar]]
- defines:: [[adr:0030]]

## Metaprogram tier

One of the three row-composed effects in which the elaborator runs Qbiq code at check time: `Macro` (syntax and fresh names), `Elab` (types, environment lookup and metas) and `Tactic` (goals).

The tiers compose via ordinary rows (`{Macro, Div, Exn MacroError}`, `{Elab, Macro, Div, Exn ElabError}`, `{Tactic, Elab, Macro, Div, Exn TacticError}`), share one fuel counted in `Div.later` steps, and forbid `IO`. Every core term they produce is re-checked by the kernel.

- defines:: [[openspec:macros#Macro and Elab tiers]]
- defines:: [[openspec:macros#Metaprogram fuel]]
- defines:: [[adr:0029]]
