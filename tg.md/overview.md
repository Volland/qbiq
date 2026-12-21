---
type: Concept
openspec: [surface-syntax, macros, core-calculus, elaboration, effects, cubical, runtime, tactics, cli]
specs: ["adr:0002", "adr:0003", "adr:0004", "adr:0005", "adr:0006", "adr:0007", "adr:0008", "adr:0010", "adr:0011", "adr:0012", "adr:0013", "adr:0014", "adr:0015", "adr:0016", "adr:0017", "adr:0018", "adr:0019", "adr:0020", "adr:0021", "adr:0022", "adr:0023", "adr:0024", "adr:0025", "adr:0026", "adr:0027", "adr:0028", "adr:0029", "adr:0030", "adr:0031", "adr:0032"]
---
# Qbiq Language Overview

Qbiq (files `.qb`, CLI `qb`) is a minimal, strict language with full dependent types, cubical type theory with univalence and HITs, and algebraic effects with row types. This is spec v0.3.

Its surface is Lean 4-shaped, ASCII and homoiconic: code parses into `Syntax` trees that are ordinary data, and the grammar is extensible by macros.

v0.2 replaces the "Kubik" v0.1 handover. It was settled in a design review on 2026-12-20, whose 23 decisions are ADRs 0002–0022. A second review the same day proposed ADRs 0023–0026, which close soundness and spec gaps. A syntax brainstorm then made v0.3: ADRs 0027–0031 replace the Rust-shaped surface with Lean 4-shaped ASCII syntax, make the language homoiconic with an extensible grammar, and move surface sugar into `std` as macros, and ADR 0032 assigns memory reclamation to the runtime. Code in ADRs 0002–0022 still uses the old surface. Normative rules live in the OpenSpec capabilities; this file is the map that connects them. Where they differ, the capability wins.

## Goals

A consistent cubical proof language and an effectful programming language in one minimal core, where univalence and HITs compute at run time and proofs are written in the same language, with tactics.

1. **One consistent pure fragment** usable as a proof assistant: the cubical theory of Cubical Agda, without K.
2. **Effectful programs** with Lean-shaped syntax and strict evaluation, where effects are typed by rows and handled by deep, multi-shot handlers.
3. **Univalence and HITs that compute**, also at run time: `transport (ua e) x` evaluates to `e.to_fun x`.
4. **Proofs in the same language**: term-mode proofs, `?holes` and Lean-style tactics written in Qbiq itself.
5. **A small trusted kernel**: an NbE evaluator that cannot diverge, plus a conversion checker.
6. **Minimalism**: a minimal core and built-in grammar, one spelling per concept in the core and in `std`, sugar as `std` macros, and an idiom for every cut feature.
7. **Homoiconic code**: `Syntax` is data, so `std` sugar, tactics, and tools and AI agents all work on the same trees.

- defines:: [[principles#Minimal language]]
- defines:: [[principles#Small trusted kernel]]
- cites:: [[adr:0022]] {intent: documents}

## Non-goals

What v1 deliberately leaves out. Each is deferred to v1.1 or v2 rather than designed out, and the ADR that defers it says how it will come back.

- Native code generation, closure conversion, and erasure of interval data (v2, [[milestones#v2 Backend and extensions]]).
- `Heap`/`Ref` mutability ([[adr:0017]]), codata and copatterns, `Lazy` ([[adr:0012]]).
- Bigint representation of `Nat`/`Int`, machine integers and floats ([[adr:0016]]).
- User-declared indexed families (v1.1, [[adr:0006]]).
- Size-change termination ([[adr:0020]]), higher-rank rows ([[adr:0003]]), cumulativity and `Typeω` ([[adr:0015]]).
- Lean's impredicative proof-irrelevant `Prop` ([[adr:0007]]), and a REPL (the interactive server replaces it, [[adr:0031]]).
- Scoped (higher-order) operations such as `catch` as effect operations; they are handler functions ([[idioms#Scoped operations as handler functions]]).
- Traits, `impl` blocks, method calls and visibility; instances replace traits ([[adr:0013]]).

- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0017]] {intent: documents}

## Two levels

Types are sorted into a fibrant inner level `Type u` and a non-Kan outer level `Outer u`, as in two-level type theory. Paths and Kan operations exist only over `Type`.

`Type u ⊆ Outer u`, `Type u : Type (u+1)` and `Outer u : Outer (u+1)`, with no `Outer : Outer` (Girard) and no cumulativity: `Lift A` moves a type up. `Outer` holds `I`, `Partial`, `Sub`, functions out of `I`, and computations whose row contains a primitive effect.

Every inductive type, inner or outer, must be strictly positive. Because the evaluator is total ([[adr:0008]]), conversion may unfold every definition; opacity is only a performance choice (`@[opaque]`). Universe levels are prenex parameters, shared with rows ([[concepts#Prenex parameter]]).

- defines:: [[concepts#Fibrant type]]
- defines:: [[concepts#Outer type]]
- defines:: [[openspec:core-calculus#Two-level universes]]
- defines:: [[openspec:core-calculus#Prenex universe levels]]
- cites:: [[adr:0005]] {intent: documents}
- cites:: [[adr:0011]] {intent: documents}
- cites:: [[adr:0015]] {intent: documents}

## Effects as data

A computation is data: `Eff ε A` is a free-monad family that computes on its row. Handlers are folds, so a fully handled computation is a pure value usable in proofs.

**Rows.** `Row` is a built-in sort whose normal form is a map from effect label to an ordered stack of instances, plus an optional tail. Different labels commute and duplicates keep their order (Koka's scoped labels). Operations are addressed by (label, depth). Row polymorphism is prenex only.

**The computation family.** `Eff {} A ⟶ A`. A closed non-empty row gives `EffT ε A`, an ordinary parameterised inductive of `ret a` and `op a x k` trees whose address, argument and result fields are typed by the row families `Addr`, `Arg` and `Res`, so its Kan rules are the ported data rules ([[adr:0025]]). A row with a variable tail gives a stuck neutral, so the unifier postpones `Eff ?e X =?= T` until `?e` is solved, and `Eff e` is injective in `A`.

**Row kinds.** A row parameter is `{e : Row u}` (any row of level at most `u`, so `Eff e A` is outer; bare `Row` = `Row 0`) or `{e : TypeRow u}` (user effects only, so `Eff e A` is fibrant when `A` is fibrant and may appear in paths; bare `TypeRow` = `TypeRow 0`). The level of `Eff ε A` is `max` of `A`'s level and `ε`'s level, preserving predicativity. Programs write `Row`; theorems about effect-polymorphic code write `TypeRow` ([[adr:0023]]).

**Surface.** An effectful type is written `Eff {ε} A`, the core type under its own name, and a type without `Eff` is pure and total. Bodies are written in direct style and translated to ANF: every call is sequenced by `bind`, strictly left to right, and binds at a known empty row are reduced away before a definition is stored. Rows are unified at `match` joins, never subtyped.

**Dependency.** Types depend on values only: after `let x := c` with a non-empty row, the result type may not mention `x` (dCBPV⁻, the fire triangle). In pure code `let` is fully dependent.

**Effects.** One kind of operation, declared as a signature inside `effect … where`. Handlers are deep, and `resume` is first-class and multi-shot. The primitive effects are exactly `IO` (`print`, `read_line`) and `Div` (`later`).

```qb
effect State (S : Type) where
  get : Unit -> S
  put : S -> Unit

def run_state {S A : Type} {e : Row} (s : S) (body : Unit -> Eff {State S | e} A) : Eff {e} (A, S) :=
  let step := handle body () with
    | State.get () => fun s => resume s s
    | State.put t  => fun _ => resume () t
    | return v     => fun s => (v, s)
  step s
```

- defines:: [[concepts#Computation type]]
- defines:: [[concepts#Effect row]]
- defines:: [[concepts#Handler]]
- defines:: [[openspec:effects#Computation type]]
- defines:: [[openspec:elaboration#Effect translation]]
- cites:: [[adr:0002]] {intent: documents}
- cites:: [[adr:0003]] {intent: documents}
- cites:: [[adr:0004]] {intent: documents}
- cites:: [[adr:0010]] {intent: documents}
- cites:: [[adr:0023]] {intent: documents}
- cites:: [[adr:0025]] {intent: documents}

## Cubical layer

Qbiq implements the CCHM theory exactly as Cubical Agda does: a De Morgan interval, `PathP`, `transp` plus `hcomp`, Glue with computing univalence, and HITs with `hcomp` as a formal constructor.

**Interval and faces.** `I` has `i0`, `i1`, `/\`, `\/` and `~`, normalised to DNF over `i` and `~i`. A face *is* an interval term (`i` for `i = 1`, `~i` for `i = 0`), so systems, boundaries and Glue share one normaliser.

**Paths.** `a = b` is the path type `Path A a b`; `==` is Boolean equality from `std`. Abstraction is `fun i => e` and application is `p r`.

**Kan operations.** `transp (fun i => A i) phi a` and `hcomp a0 [phi => fun j => u]` reduce by the head of the type, with one ported rule per type former. Regularity is not assumed. `transport`, `comp`, `trans` and `sym` are library functions.

**Univalence.** `Glue A [phi => (T, e)]`, `glue` and `unglue` are primitives; `ua` and `ua_beta` are `std` definitions; `transport (ua e) x ⟶ e.to_fun x` (T4).

**HITs.** Constructors take interval arguments with boundary arms. Matches must cover point and path constructors and agree with every boundary, and generated clauses handle the formal `hcomp`.

```qb
inductive Circle where
  | base
  | loop (i : I) [~i => base, i => base]

def sym {A : Type} {a b : A} (p : a = b) : b = a := fun i => p (~i)
```

**Indexed families.** Without K from day one. User-declared indexed `inductive` families wait for v1.1, which brings formal `transpX` constructors; until then indexed data such as `Vect` and `Fin` are recursive type families.

- defines:: [[concepts#Interval]]
- defines:: [[concepts#Face]]
- defines:: [[concepts#Kan operation]]
- defines:: [[concepts#Higher inductive type]]
- defines:: [[openspec:cubical#Kan operations]]
- defines:: [[openspec:cubical#Glue and univalence]]
- cites:: [[adr:0006]] {intent: documents}
- cites:: [[adr:0014]] {intent: documents}

## Surface language

Lean 4-shaped, ASCII and layout-sensitive. The built-in grammar holds only what the core needs; everything else is `std` syntax written with the macro system, so the kernel never sees it.

One spelling per concept holds in the built-in grammar and in `std`; user libraries may add any syntax.

| Built-in grammar | `std` sugar (macros) | Cut (see [[idioms]]) |
|---|---|---|
| `def`, `theorem`, `mutual`, `inductive`, `effect`, `instance`, `import`, `open`, `@[opaque]` | `structure` (`Macro`); `{ f := v }`, `{ s with f := v }` (`Elab`) | `Heap`/`Ref`, `mut`, assignment |
| application `f a b`, binders `(x : A)`, `{A : Type}`, `[Add A]`, `f (A := Nat)` | `if c then a else b`, `&&`, `\|\|`, `!` | `while`, `loop` (write recursion) |
| `fun x => e`, `let x := e`, `match … with`, `handle … with`, `resume` | `==`, `!=`, `<`, `<=`, `>`, `>=`, `-`, `/`, `%` | `lazy`, `force`, `Lazy`, codata |
| `=` (path type), `+`, `*` (by name), `/\ \/ ~` | `e?`, `for x in xs do …`, list literals `[a, b]` | machine integers, floats, `Char` |
| `Eff {row} A`, `Type u`, `Outer u`, pairs `(a, b)`, `(x : A ** B x)` | tactic syntax (`induction n`, `exact e`, …) | Rust and Unicode spellings |
| `_` and `?name` holes, quotations `` `(…) `` with `$x` | user `syntax` and `macro_rules` | |

The parser answers Rust and Unicode spellings with teaching errors; `std` macros answer the kernel cuts (`while`, `mut`, `lazy`, …).

**Homoiconicity.** Every parse produces a `Syntax` tree, an ordinary `std` type that keeps comments and spacing, so unchanged code prints back exactly. `syntax` declarations extend the grammar's categories (`term`, `command`, `tactic`, …), and `macro_rules` give them meaning by rewriting `Syntax` under hygiene. Metaprograms run in three row-composed effect tiers handled by the elaborator: `{Macro, Div, Exn MacroError}` (syntax only, so `qb expand` and tools can expand without types), `{Elab, Macro, Div, Exn ElabError}` (types, environment lookup and metas), and `{Tactic, Elab, Macro, Div, Exn TacticError}` (goals). Tools and AI agents reach syntax trees, goals and terms through `qb server`.

```qb
syntax "if " term " then " term " else " term : term
macro_rules
  | `(if $c then $a else $b) => `(match $c with | true => $a | false => $b)

def max (a b : Nat) : Nat := if a < b then b else a
```

- defines:: [[openspec:macros#Syntax trees]]
- defines:: [[openspec:macros#Std sugar]]
- cites:: [[adr:0027]] {intent: documents}
- cites:: [[adr:0028]] {intent: documents}
- cites:: [[adr:0029]] {intent: documents}
- cites:: [[adr:0030]] {intent: documents}
- cites:: [[adr:0031]] {intent: documents}
- defines:: [[concepts#Teaching error]]
- defines:: [[openspec:surface-syntax#Control flow is recursion and match]]
- defines:: [[openspec:surface-syntax#Teaching errors for cut features]]
- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0016]] {intent: documents}
- cites:: [[adr:0014]] {intent: documents}

## Elaboration

`qb-elab` turns surface syntax into the core, following elaboration-zoo: bidirectional checking, metas with pattern unification, implicit insertion, and the effect translation. All checking happens on the core.

Interval constraints are solved only syntactically after normalisation; anything else is reported, never guessed. Pattern matching uses proof-relevant (Cockx–Devriese) unification with no deletion rule. Termination is lexicographic structural recursion, with path-constructor arguments as subterms and `mutual` blocks through a tag; a function that fails it needs immediate `Eff {Div}` in its result type, with its body entry wrapped in `Div.later ()`. Top-level definitions must be annotated.

Instance arguments `[Add A]` (M8) are solved by the unique fitting candidate in scope (local `[C A]` binders or top-level `instance` declarations). They exist only in elaboration: the kernel sees explicit arguments.

- defines:: [[concepts#Instance argument]]
- defines:: [[openspec:elaboration#Without-K pattern matching]]
- defines:: [[openspec:elaboration#Instance arguments]]
- cites:: [[adr:0013]] {intent: documents}
- cites:: [[adr:0020]] {intent: documents}

## Proofs and tactics

Proofs are ordinary pure, total functions; `theorem` declares a `def` that must be pure and total. Propositions are h-propositions, with `Trunc` for existence; there is no Lean-style `Prop`.

Proofs stay transparent by default, because cubical proofs must compute (`ua` unfolds). `@[opaque]` is an opt-in for performance.

**Tactics** are Qbiq programs. `by` opens a layout block of tactic syntax; each step is `std` syntax that expands to a function with row `{Tactic, Elab, Macro, Div, Exn TacticError}`, which the elaborator handles during elaboration. Failure is `Exn`, backtracking is multi-shot `resume`, and repetition is recursion. Tactics see full reflection: a locally nameless `Term` (`bvar`, `fvar`, `meta`) that mirrors the core, and homoiconic `Syntax` built with quotations and `$x` splicing. The handlers offer `elab`, `lookup_decl`, `new_meta_in`, `assign`, `instantiate_metas`, `set_goals`, `open_binder` and `close_binder`, and enforce a shared fuel limit. Every term a tactic produces is re-checked by the kernel.

```qb
theorem plus_zero (n : Nat) : n + 0 = n := by
  induction n
  refl
  intro k ih
  exact fun i => succ (ih i)
```

- defines:: [[concepts#Reflected term]]
- defines:: [[openspec:tactics#Tactic effect]]
- defines:: [[openspec:tactics#Kernel re-check]]
- cites:: [[adr:0007]] {intent: documents}
- cites:: [[adr:0018]] {intent: documents}
- cites:: [[adr:0019]] {intent: documents}
- cites:: [[adr:0029]] {intent: documents}

## Runtime

v1 runs programs on the same NbE evaluator that checks them, plus `qb-rt`: a driver loop that interprets the three primitive operations `print`, `read_line` and `later`. User effects are already folded away by handlers.

`def main () : Eff {IO, Div} Unit` (or any sub-row). Because every divergence goes through a `later` step, weak-head evaluation is total, and only the driver loop can run forever. Conversion and `qb norm` never unfold a top-level definition inside a `later` continuation, so a `Div` computation's infinite normal form is never computed ([[adr:0024]]). `String` is an exact view of `List Nat` through `to_codes` and `from_codes`, so text can be parsed and printed in `std` ([[adr:0026]]). `Nat` is unary in v1; [[milestones#M10 Benchmarks]] measures the cost before the v2 backend.

Memory belongs to the runtime, not the language: no surface form, effect or kernel rule mentions it. v1 shares acyclic values by reference counting and the driver frees each node as it steps, so a loop with bounded live data runs in bounded memory. The v2 backend adds in-place reuse of uniquely held values, so `State` updates run in place without `Ref` ([[adr:0032]]).

- defines:: [[concepts#Delay step]]
- defines:: [[concepts#Primitive effect]]
- defines:: [[openspec:runtime#Driver loop]]
- cites:: [[adr:0008]] {intent: documents}
- cites:: [[adr:0017]] {intent: documents}
- cites:: [[adr:0024]] {intent: documents}
- cites:: [[adr:0026]] {intent: documents}
- cites:: [[adr:0032]] {intent: documents}

## Soundness position

Designed to be sound, not formally verified. The static layer is CCHM/Cubical Agda in a two-level frame. Effects add only inductive types and folds, and primitive effects are opaque `Outer` computations.

The argument rests on the constraints: no self-containing universe, strict positivity everywhere, no K, value-only dependency on effectful terms, the sort of a computation fixed by its row kind, and the reference Kan rules unchanged, `Eff` included. Evaluator totality plus kernel re-checking means elaboration, instance search, macros and tactics are outside the trusted base.

Ranked risks: (1) the HIT and Kan rules, mitigated by one golden test per ported rule; (2) unification with interval variables, mitigated by never guessing; (3) free-monad runtime performance, measured in M10; (4) row and implicit inference, mitigated by annotated top-level functions; (5) the size of the extensible parser and macro system, mitigated by porting Lean 4's design (Ullrich and de Moura) rather than inventing one.

- defines:: [[constraints#Fire triangle]]
- defines:: [[constraints#Girard's paradox]]
- defines:: [[constraints#Univalence refutes axiom K]]
- defines:: [[principles#Port, do not invent]]

## Prior art

Nothing existing combines cubical HITs, dependent types, row-typed algebraic effects and a homoiconic Lean-shaped surface. Qbiq borrows each part from the system that worked it out.

| Part | Borrowed from |
|---|---|
| Cubical core, HIT schema, `transp`/`hcomp`, `transpX` (v1.1) | Cubical Agda; CCHM; Coquand–Huber–Mörtberg |
| Two levels | 2LTT (Annenkov, Capriotti, Kraus, Sattler) |
| Rows with scoped labels, evidence indexing, ANF | Koka (Leijen) |
| Effects with dependent types, value-only dependency | dCBPV (Vákár); Pédrot–Tabareau; Ahman–Ghani–Plotkin |
| Divergence as a delay operation | Capretta's delay monad |
| Elaboration, metas, pattern unification | elaboration-zoo and smalltt (Kovács) |
| Without-K unification | Cockx–Devriese |
| Instance arguments | Agda |
| Prenex universe parameters, reflected `Expr` tactics | Lean 4 |
| Surface syntax, `Syntax` trees, syntax categories, hygienic macros, `MacroM`/`TermElabM` tiers | Lean 4 (Ullrich and de Moura, *Beyond Notations*, IJCAR 2020) |
| Pair and dependent-pair notation | Idris |
| Effect laws as HIT quotients (future) | Kidney, Yang, Wu 2024 |

- defines:: [[constraints#Cubical Agda reference rules]]
