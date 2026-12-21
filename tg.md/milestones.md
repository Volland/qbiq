---
type: Change
specs: ["adr:0021", "adr:0027", "adr:0028", "adr:0029", "adr:0030", "adr:0031", "adr:0032"]
---
# Milestones

The v1 build plan, effects first: syntax, core, elaboration, effects, macros, then the cubical layer, instances, tactics and benchmarks. Each milestone lists what it delivers and the scenarios that gate it.

Gate scenarios marked `gate: "yes"` must pass before the milestone is done. The canonical theorems T1–T11 are scenarios in the OpenSpec capabilities. Until M4 nothing runs: golden tests compare `qb norm` output. Until M4b there are no macros, so M1–M4 scenarios use only the built-in grammar; `std` data such as `List` and `append` are ordinary definitions in that grammar.

## M1 Syntax

`qb-syntax`: the extensible, layout-sensitive parser loaded with the built-in grammar, lossless `Syntax` trees, the printer, and teaching errors for Rust and Unicode spellings.

- delivers:: [[openspec:surface-syntax#Lexical structure]]
- delivers:: [[openspec:surface-syntax#Layout]]
- delivers:: [[openspec:surface-syntax#Declarations]]
- delivers:: [[openspec:surface-syntax#Application and binders]]
- delivers:: [[openspec:surface-syntax#Control flow is recursion and match]]
- delivers:: [[openspec:surface-syntax#Operators]]
- delivers:: [[openspec:surface-syntax#Cubical syntax]]
- delivers:: [[openspec:surface-syntax#Teaching errors for cut features]]
- delivers:: [[openspec:surface-syntax#Lexical structure#Cut keywords are recognised]] {gate: "yes"}
- delivers:: [[openspec:surface-syntax#Lexical structure#Unicode operator is rejected with its ASCII spelling]] {gate: "yes"}
- delivers:: [[openspec:surface-syntax#Teaching errors for cut features#Rust spellings are taught]] {gate: "yes"}
- delivers:: [[openspec:macros#Syntax trees]]
- delivers:: [[openspec:macros#Syntax trees#Unchanged syntax prints back identically]] {gate: "yes", note: "ADR 0028"}
- delivers:: [[openspec:cli#Golden tests]]

## M2 Core

`qb-core`: values, NbE evaluation and quotation, conversion, `Type u` and `Outer u`, parameterised inductive types with named fields, case trees and the `String` primitive.

- follows:: [[milestones#M1 Syntax]] {strength: hard}
- delivers:: [[openspec:core-calculus#Two-level universes]]
- delivers:: [[openspec:core-calculus#Strict positivity]]
- delivers:: [[openspec:core-calculus#Parameterised inductive types]]
- delivers:: [[openspec:core-calculus#Builtin data]]
- delivers:: [[openspec:core-calculus#String primitive]]
- delivers:: [[openspec:core-calculus#Conversion by normalisation]]
- delivers:: [[openspec:core-calculus#Two-level universes#Outer does not contain itself]] {gate: "yes"}
- delivers:: [[openspec:core-calculus#Strict positivity#Negative occurrence is rejected]] {gate: "yes"}
- delivers:: [[openspec:core-calculus#Parameterised inductive types#Recursive single-constructor inductive has no eta]] {gate: "yes"}
- delivers:: [[openspec:core-calculus#String primitive#Code-point view round trip]] {gate: "yes", note: "ADR 0026; parse_nat lands with std"}
- delivers:: [[openspec:cli#Commands]]

## M3 Elaboration

`qb-elab`: bidirectional checking, metas and pattern unification, implicits, prenex levels, without-K matching, coverage and lexicographic termination. Gate: T1 on recursive `Vect`.

- follows:: [[milestones#M2 Core]] {strength: hard}
- delivers:: [[openspec:elaboration#Bidirectional elaboration]]
- delivers:: [[openspec:elaboration#Implicit arguments]]
- delivers:: [[openspec:elaboration#Without-K pattern matching]]
- delivers:: [[openspec:elaboration#Coverage]]
- delivers:: [[openspec:elaboration#Lexicographic structural termination]]
- delivers:: [[openspec:elaboration#Mutual function groups]]
- delivers:: [[openspec:core-calculus#Prenex universe levels]]
- delivers:: [[openspec:surface-syntax#Holes]]
- delivers:: [[openspec:cli#Goal reporting]]
- delivers:: [[openspec:elaboration#Without-K pattern matching#Append on recursive vectors]] {gate: "yes", note: "canonical theorem T1"}
- delivers:: [[openspec:elaboration#Without-K pattern matching#Axiom K via deletion is rejected]] {gate: "yes"}

## M4 Effects

The `Row` sort, the `Eff` family, effect declarations, deep multi-shot handlers, the ANF effect translation, and `qb-rt` with `print`, `read_line` and `later`. Hello world runs.

- follows:: [[milestones#M3 Elaboration]] {strength: hard}
- delivers:: [[openspec:effects#Effect declarations]]
- delivers:: [[openspec:effects#Row sort]]
- delivers:: [[openspec:effects#Prenex row polymorphism]]
- delivers:: [[openspec:effects#Row kinds]]
- delivers:: [[openspec:elaboration#Lexicographic structural termination#Higher-order Div recursion terminates in WHNF]] {gate: "yes"}
- delivers:: [[openspec:effects#Row kinds#Large effect raises the computation universe level]] {gate: "yes"}
- delivers:: [[openspec:effects#Row kinds#Primitive effect rejected at a type row]] {gate: "yes", note: "ADR 0023"}
- delivers:: [[openspec:effects#Computation type#Non-empty row unfolds to an ordinary enum]] {gate: "yes", note: "ADR 0025"}
- delivers:: [[openspec:core-calculus#Evaluator totality#Distinct delay trees are not unfolded]] {gate: "yes", note: "ADR 0024"}
- delivers:: [[openspec:effects#Effect declarations#Scoped catch is a handler function]]
- delivers:: [[openspec:effects#Effect declarations#Outer type in a signature is rejected]] {gate: "yes", note: "found in review round 2"}
- delivers:: [[openspec:effects#Computation type]]
- delivers:: [[openspec:effects#Deep handlers]]
- delivers:: [[openspec:effects#Multi-shot resume]]
- delivers:: [[openspec:effects#Value-only dependency]]
- delivers:: [[openspec:effects#Primitive effects]]
- delivers:: [[openspec:elaboration#Effect translation]]
- delivers:: [[openspec:elaboration#Row unification at joins]]
- delivers:: [[openspec:core-calculus#Evaluator totality]]
- delivers:: [[openspec:runtime#Driver loop]]
- delivers:: [[openspec:runtime#Primitive operations]]
- delivers:: [[openspec:runtime#Main entry point]]
- delivers:: [[openspec:runtime#Divergence only in the driver]]
- delivers:: [[openspec:runtime#Memory reclamation]] {note: "ADR 0032"}
- delivers:: [[openspec:cli#Re-sugared diagnostics]]
- delivers:: [[openspec:effects#Deep handlers#Run state normalises]] {gate: "yes", note: "canonical theorem T7a"}
- delivers:: [[openspec:effects#Multi-shot resume#Two flips give four results]] {gate: "yes", note: "canonical theorem T8"}
- delivers:: [[openspec:runtime#Driver loop#Hello world runs]] {gate: "yes"}
- delivers:: [[openspec:runtime#Memory reclamation#Unbounded loop runs in bounded memory]] {gate: "yes"}
- delivers:: [[openspec:runtime#Memory reclamation#Deep values are freed without stack overflow]] {gate: "yes"}

## M4b Macros and std sugar

`syntax`, `macro_rules` and `macro` in the `Macro` tier, quotation and hygiene, shared fuel, the `std` sugar library, the teaching macros for kernel cuts, and `qb expand`. Users can now write `if`, `&&`, `structure` and `for`.

- follows:: [[milestones#M4 Effects]] {strength: hard, note: "the Macro tier is an effect handled by the elaborator"}
- delivers:: [[openspec:macros#Syntax categories and declarations]]
- delivers:: [[openspec:macros#Quotation and splicing]]
- delivers:: [[openspec:macros#Hygiene]]
- delivers:: [[openspec:macros#Metaprogram fuel]]
- delivers:: [[openspec:macros#Std sugar]]
- delivers:: [[openspec:cli#Macro expansion]]
- delivers:: [[openspec:macros#Syntax categories and declarations#User syntax is usable on the next command]] {gate: "yes"}
- delivers:: [[openspec:macros#Hygiene#Macro names do not capture]] {gate: "yes"}
- delivers:: [[openspec:macros#Metaprogram fuel#Looping macro is stopped]] {gate: "yes"}
- delivers:: [[openspec:macros#Std sugar#If expands to match]] {gate: "yes"}
- delivers:: [[openspec:macros#Std sugar#And short-circuits]] {gate: "yes"}
- delivers:: [[openspec:surface-syntax#Teaching errors for cut features#While is rejected with its idiom]] {gate: "yes", note: "a std teaching macro"}

## M5 Paths and Kan operations

The interval and face normaliser, `PathP`, and `transp` and `hcomp` at Π, Σ, PathP, data and `Eff`. Gates: T2, T3, T7b and T9.

- follows:: [[milestones#M4b Macros and std sugar]] {strength: soft, note: "effects-first was a choice; cubical could have gone first"}
- delivers:: [[openspec:cubical#Interval and faces]]
- delivers:: [[openspec:cubical#Path types]]
- delivers:: [[openspec:cubical#Kan operations]]
- delivers:: [[openspec:cubical#Kan operations on computations]]
- delivers:: [[openspec:cubical#Fibrancy restrictions]]
- delivers:: [[openspec:cubical#Path types#Function extensionality]] {gate: "yes", note: "canonical theorem T2"}
- delivers:: [[openspec:cubical#Kan operations#Transport along refl is a path]] {gate: "yes", note: "canonical theorem T3"}
- delivers:: [[openspec:effects#Deep handlers#Run state equals by refl]] {gate: "yes", note: "canonical theorem T7b"}
- delivers:: [[openspec:cubical#Fibrancy restrictions#IO computation in a path is rejected]] {gate: "yes", note: "canonical theorem T9"}
- delivers:: [[openspec:cubical#Kan operations on computations#Transport along a state line]] {gate: "yes"}
- delivers:: [[openspec:effects#Row kinds#Type row is fibrant]] {gate: "yes", note: "needs path types"}
- delivers:: [[openspec:effects#Row kinds#Generic row is outer]] {gate: "yes"}

## M6 Glue and univalence

Glue types, `glue` and `unglue`, Kan operations at the universe through Glue, `ua` and `ua_beta` in `std`, and the `String` Kan rules. Gate: T4.

- follows:: [[milestones#M5 Paths and Kan operations]] {strength: hard}
- delivers:: [[openspec:cubical#Glue and univalence]]
- delivers:: [[openspec:cubical#Glue and univalence#Transport along ua computes]] {gate: "yes", note: "canonical theorem T4"}
- delivers:: [[openspec:core-calculus#String primitive#String hcomp on equal literals]] {gate: "yes"}

## M7 Higher inductive types

HIT declarations with boundaries, boundary checks on matches, `hcomp` as a formal constructor with generated clauses, and termination through path constructors. Gates: T5 and T6.

- follows:: [[milestones#M6 Glue and univalence]] {strength: hard, note: "T5 needs ua for the universal cover"}
- delivers:: [[openspec:cubical#Higher inductive types]]
- delivers:: [[openspec:cubical#Higher inductive types#Winding number computes]] {gate: "yes", note: "canonical theorem T5"}
- delivers:: [[openspec:cubical#Higher inductive types#Truncation is a proposition]] {gate: "yes", note: "canonical theorem T6"}
- delivers:: [[openspec:cubical#Higher inductive types#Wrong boundary is rejected]] {gate: "yes"}

## M8 Instance arguments

Agda-style instance arguments: the `[m : C A]` binder, `instance` declarations, and unique-candidate resolution. Elaborator only; the kernel does not change. Gate: T10.

- follows:: [[milestones#M4b Macros and std sugar]] {strength: hard, note: "T10 uses std's structure"}
- delivers:: [[openspec:elaboration#Instance arguments]]
- delivers:: [[openspec:elaboration#Instance arguments#Plus resolves at Nat and Int]] {gate: "yes", note: "canonical theorem T10"}
- delivers:: [[openspec:elaboration#Instance arguments#Ambiguous instances are an error]] {gate: "yes"}

## M9 Elab tier, tactics and server

The `Elab` tier with `elab_rules`, the `Tactic` effect on top of it, reflected `Term`, `elab`, `assign`, quotation in tactics, the `std` tactic syntax, and `qb server`. Gate: T11.

- follows:: [[milestones#M8 Instance arguments]] {strength: soft}
- follows:: [[milestones#M7 Higher inductive types]] {strength: soft, note: "Term must mirror the full core, HITs included"}
- delivers:: [[openspec:macros#Macro and Elab tiers]]
- delivers:: [[openspec:macros#Macro and Elab tiers#Macro cannot see types]] {gate: "yes"}
- delivers:: [[openspec:macros#Std sugar#Record update rebuilds the record]] {gate: "yes", note: "Elab-tier record syntax"}
- delivers:: [[openspec:macros#Macro and Elab tiers#Elab rule is type-directed]] {gate: "yes"}
- delivers:: [[openspec:cli#Interactive server]]
- delivers:: [[openspec:cli#Interactive server#Goals at a position]] {gate: "yes", note: "ADR 0031"}
- delivers:: [[openspec:tactics#Tactic effect]]
- delivers:: [[openspec:tactics#Reflected terms]]
- delivers:: [[openspec:tactics#Syntax capture and splicing]]
- delivers:: [[openspec:tactics#Metavariable access]]
- delivers:: [[openspec:tactics#Kernel re-check]]
- delivers:: [[openspec:tactics#Tactic fuel]]
- delivers:: [[openspec:tactics#Standard tactics]]
- delivers:: [[openspec:tactics#Standard tactics#Induction proves right identity of addition]] {gate: "yes", note: "canonical theorem T11"}
- delivers:: [[openspec:tactics#Kernel re-check#Wrong tactic output is rejected]] {gate: "yes"}

## M10 Benchmarks

Baseline numbers for the free-monad runtime, unary `Nat` and NbE-as-interpreter, so the v2 backend work has a reference. No pass or fail gate.

Each benchmark records peak memory as well as time, for both `qb check` and `qb run`. Those numbers decide whether a second allocation strategy inside the runtime, such as an arena per checked definition, is worth building ([[adr:0032]]).

- follows:: [[milestones#M9 Elab tier, tactics and server]] {strength: soft}

## v1.1 Indexed families

User-declared indexed `inductive` families with formal `transpX` constructors and generated clauses, ported from Agda's `--cubical-compatible`. Gate: T1 on an indexed `Vect`.

- follows:: [[milestones#M10 Benchmarks]] {strength: soft}
- delivers:: [[openspec:cubical#Indexed families with formal transport]]
- delivers:: [[openspec:cubical#Indexed families with formal transport#Append on indexed vectors]] {gate: "yes", note: "canonical theorem T1 prime"}

## v2 Backend and extensions

Everything deferred, not designed out: native backend, bigint `Nat` and `Int`, `Heap` and `Ref`, codata, strict `SProp`, effect laws as HIT quotients, `simp` and `ring` tactics.

- follows:: [[milestones#v1.1 Indexed families]] {strength: soft}
