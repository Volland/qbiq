---
type: Concept
openspec: [surface-syntax, core-calculus, elaboration, effects, cubical, runtime, tactics, cli]
specs: ["adr:0002", "adr:0003", "adr:0004", "adr:0005", "adr:0006", "adr:0007", "adr:0008", "adr:0010", "adr:0011", "adr:0012", "adr:0013", "adr:0014", "adr:0015", "adr:0016", "adr:0017", "adr:0018", "adr:0019", "adr:0020", "adr:0021", "adr:0022"]
---
# Qbiq Language Overview

Qbiq (files `.qb`, CLI `qb`) is a minimal, strict language with full dependent types, cubical type theory with univalence and HITs, and algebraic effects with row types. This is spec v0.2.

v0.2 replaces the "Kubik" v0.1 handover. It was settled in a design review on 2026-12-20, whose 23 decisions are ADRs 0002–0022. Normative rules live in the OpenSpec capabilities; this file is the map that connects them. Where they differ, the capability wins.

## Goals

A consistent cubical proof language and an effectful programming language in one minimal core, where univalence and HITs compute at run time and proofs are written in the same language, with tactics.

1. **One consistent pure fragment** usable as a proof assistant: the cubical theory of Cubical Agda, without K.
2. **Effectful programs** with Rust-shaped syntax and strict evaluation, where effects are typed by rows and handled by deep, multi-shot handlers.
3. **Univalence and HITs that compute**, also at run time: `transport(ua(e), x)` evaluates to `e.fun(x)`.
4. **Proofs in the same language**: term-mode proofs, `?holes` and Lean-style tactics written in Qbiq itself.
5. **A small trusted kernel**: an NbE evaluator that cannot diverge, plus a conversion checker.
6. **Minimalism**: one spelling per concept, and an idiom for every cut feature.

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
- Lean's impredicative proof-irrelevant `Prop` ([[adr:0007]]), and a REPL.
- Traits, `impl` blocks, method calls and visibility (`pub`).

- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0017]] {intent: documents}

## Two levels

Types are sorted into a fibrant inner level `Type<u>` and a non-Kan outer level `Outer<u>`, as in two-level type theory. Paths and Kan operations exist only over `Type`.

`Type<u> ⊆ Outer<u>`, `Type<u> : Type<u+1>` and `Outer<u> : Outer<u+1>`, with no `Outer : Outer` (Girard) and no cumulativity: `Lift<A>` moves a type up. `Outer` holds `I`, `Partial`, `Sub`, functions out of `I`, and computations whose row contains a primitive effect.

Every inductive type, inner or outer, must be strictly positive. Because the evaluator is total ([[adr:0008]]), conversion may unfold every definition; opacity is only a performance choice (`#[opaque]`). Universe levels are prenex parameters, shared with rows ([[concepts#Prenex parameter]]).

- defines:: [[concepts#Fibrant type]]
- defines:: [[concepts#Outer type]]
- defines:: [[openspec:core-calculus#Two-level universes]]
- defines:: [[openspec:core-calculus#Prenex universe levels]]
- cites:: [[adr:0005]] {intent: documents}
- cites:: [[adr:0011]] {intent: documents}
- cites:: [[adr:0015]] {intent: documents}

## Effects as data

A computation is data: `Comp ε A` is a free-monad family that computes on its row. Handlers are folds, so a fully handled computation is a pure value usable in proofs.

**Rows.** `Row` is a built-in sort whose normal form is a map from effect label to an ordered stack of instances, plus an optional tail. Different labels commute and duplicates keep their order (Koka's scoped labels). Operations are addressed by (label, depth). Row polymorphism is prenex only.

**The computation family.** `Comp {} A ⟶ A`. A non-empty row gives the inductive type of `Ret(a)` and `Op(label, depth, args, k)` trees. A row variable gives a stuck neutral, so the unifier postpones `Comp ?e X =?= T` until `?e` is solved, and `Comp e` is injective in `A`.

**Surface.** `fn(x: A) -> B / ε` means `fn(x: A) -> Comp ε B`, and a missing row means empty: pure and total. Bodies are written in direct style and translated to ANF: every call is sequenced by `bind`, strictly left to right, and binds at a known empty row are reduced away before a definition is stored. Rows are unified at `match` joins, never subtyped.

**Dependency.** Types depend on values only: after `let x = c;` with a non-empty row, the result type may not mention `x` (dCBPV⁻, the fire triangle). In pure code `let` is fully dependent.

**Effects.** One kind of operation, declared with `fn` inside `effect`. Handlers are deep, and `resume` is first-class and multi-shot. The primitive effects are exactly `IO` (`print`, `read_line`) and `Div` (`later`).

```qb
effect State<S: Type> { fn get() -> S; fn put(s: S) -> (); }

fn run_state<S: Type, A: Type, e: Row>(s: S, body: fn() -> A / {State<S> | e}) -> (A, S) / e {
    let step = handle body() {
        get()   => |s| resume(s)(s),
        put(x)  => |_| resume(())(x),
        return v => |s| (v, s),
    };
    step(s)
}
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

## Cubical layer

Qbiq implements the CCHM theory exactly as Cubical Agda does: a De Morgan interval, `PathP`, `transp` plus `hcomp`, Glue with computing univalence, and HITs with `hcomp` as a formal constructor.

**Interval and faces.** `I` has `i0`, `i1`, `/\`, `\/` and `~`, normalised to DNF over `i` and `~i`. A face *is* an interval term (`i` for `i = 1`, `~i` for `i = 0`), so systems, boundaries and Glue share one normaliser.

**Paths.** `a == b` is `Path<A>(a, b)` and is the only meaning of `==`. Abstraction is `|i| e` and application is `p(r)`.

**Kan operations.** `transp(|i| A(i), φ, a)` and `hcomp(a0) { φ => |j| u }` reduce by the head of the type, with one ported rule per type former. Regularity is not assumed. `transport`, `comp`, `trans` and `sym` are library functions.

**Univalence.** `Glue<A> { φ => (T, e) }`, `glue` and `unglue` are primitives; `ua` and `ua_beta` are `std` definitions; `transport(ua(e), x) ⟶ e.fun(x)` (T4).

**HITs.** Constructors take interval arguments with boundary arms. Matches must cover point and path constructors and agree with every boundary, and generated clauses handle the formal `hcomp`.

```qb
enum Circle { Base, Loop(i: I) { ~i => Base, i => Base } }
fn sym<A: Type, a: A, b: A>(p: a == b) -> b == a { |i| p(~i) }
```

**Indexed families.** Without K from day one. User-declared indexed `enum`s wait for v1.1, which brings formal `transpX` constructors; until then indexed data such as `Vect` and `Fin` are recursive type families.

- defines:: [[concepts#Interval]]
- defines:: [[concepts#Face]]
- defines:: [[concepts#Kan operation]]
- defines:: [[concepts#Higher inductive type]]
- defines:: [[openspec:cubical#Kan operations]]
- defines:: [[openspec:cubical#Glue and univalence]]
- cites:: [[adr:0006]] {intent: documents}
- cites:: [[adr:0014]] {intent: documents}

## Surface language

Rust-shaped and minimal: `fn`, `enum`, `effect`, `use`, `let`, `match`, `handle`, closures, implicits in `<…>`, and indices in `[…]`. Control flow is recursion and `match`; nothing else.

| Kept | Cut (see [[idioms]]) |
|---|---|
| `fn f<implicits>(args) -> R / ε { … }` | `if`/`else`, `while`, `loop`, `for` |
| `enum` with positional or named fields, HIT boundaries | `struct`, `impl`, methods, `trait`, `pub`, `where` |
| `effect E<…> { fn op(x: P) -> R; }` | `ctl`/`fn` split, `?`, `!` |
| `let x = e;` blocks | `let mut`, assignment, `+=`, `mut` fields |
| `match`, `handle … { op(x) => …, return v => … }`, `resume` | `lazy`, `force`, `Lazy`, `codata` |
| `==` (path type), `+`, `*` (by name), `/\ \/ ~` | `<`, `&&`, `!=`, `·`, `@`, unary `-` |
| `Nat`, `Int` (std enums), `String` | machine integers, floats, `Char` |
| `_` and `?name` holes, turbofish `f::<…>` | string interpolation, `///` doc comments |
| `theorem`, `#[instance]`, `<[m: C<A>]>`, `#[opaque]`, `by { … }` | `#[partial]` (write `/ {Div}`) |

Every cut keyword is still lexed, only to produce a teaching error that names its idiom.

- defines:: [[concepts#Teaching error]]
- defines:: [[openspec:surface-syntax#Control flow is recursion and match]]
- defines:: [[openspec:surface-syntax#Teaching errors for cut features]]
- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0016]] {intent: documents}
- cites:: [[adr:0014]] {intent: documents}

## Elaboration

`qb-elab` turns surface syntax into the core, following elaboration-zoo: bidirectional checking, metas with pattern unification, implicit insertion, and the effect translation. All checking happens on the core.

Interval constraints are solved only syntactically after normalisation; anything else is reported, never guessed. Pattern matching uses proof-relevant (Cockx–Devriese) unification with no deletion rule. Termination is lexicographic structural recursion, with path-constructor arguments as subterms and mutual groups through a tag; a function that fails it needs `/ {Div}`. Top-level functions must be annotated.

Instance arguments (M8) are solved by the unique fitting `#[instance]` in scope. They exist only in elaboration: the kernel sees explicit arguments.

- defines:: [[concepts#Instance argument]]
- defines:: [[openspec:elaboration#Without-K pattern matching]]
- defines:: [[openspec:elaboration#Instance arguments]]
- cites:: [[adr:0013]] {intent: documents}
- cites:: [[adr:0020]] {intent: documents}

## Proofs and tactics

Proofs are ordinary pure, total functions; `theorem` declares a `fn` that must be pure and total. Propositions are h-propositions, with `Trunc` for existence; there is no Lean-style `Prop`.

Proofs stay transparent by default, because cubical proofs must compute (`ua` unfolds). `#[opaque]` is an opt-in for performance.

**Tactics** are Qbiq programs. `by { … }` is a computation with row `{Tactic, Div}` that the elaborator handles during elaboration. Sequencing is `;`, failure is `Exn`, backtracking is multi-shot `resume`, and repetition is recursion. Tactics see full reflection: a locally nameless `Term` (`BVar`, `FVar(Local)`, `Meta(MetaId)`) that mirrors the core, and `Syntax` captured wherever a `Syntax` argument is expected, with `$x` splicing. The handler offers `elab`, `assign`, `instantiate_metas`, `open_binder` and `close_binder`, and enforces a fuel limit. Every term a tactic produces is re-checked by the kernel.

```qb
theorem add_zero(n: Nat) -> n + 0 == n by {
    induction(n);
    refl();
    rewrite_cong(Succ, ih);
}
```

- defines:: [[concepts#Reflected term]]
- defines:: [[openspec:tactics#Tactic effect]]
- defines:: [[openspec:tactics#Kernel re-check]]
- cites:: [[adr:0007]] {intent: documents}
- cites:: [[adr:0018]] {intent: documents}
- cites:: [[adr:0019]] {intent: documents}

## Runtime

v1 runs programs on the same NbE evaluator that checks them, plus `qb-rt`: a driver loop that interprets the three primitive operations `print`, `read_line` and `later`. User effects are already folded away by handlers.

`main : fn() -> () / {IO, Div}` (or any sub-row). Because every divergence goes through a `later` step, the evaluator is total, and only the driver loop can run forever. `Nat` is unary in v1; [[milestones#M10 Benchmarks]] measures the cost before the v2 backend.

- defines:: [[concepts#Delay step]]
- defines:: [[concepts#Primitive effect]]
- defines:: [[openspec:runtime#Driver loop]]
- cites:: [[adr:0008]] {intent: documents}
- cites:: [[adr:0017]] {intent: documents}

## Soundness position

Designed to be sound, not formally verified. The static layer is CCHM/Cubical Agda in a two-level frame. Effects add only inductive types and folds, and primitive effects are opaque `Outer` computations.

The argument rests on the constraints: no self-containing universe, strict positivity everywhere, no K, value-only dependency on effectful terms, and the reference Kan rules unchanged. Evaluator totality plus kernel re-checking means elaboration, instance search and tactics are outside the trusted base.

Ranked risks: (1) the HIT and Kan rules, mitigated by one golden test per ported rule; (2) unification with interval variables, mitigated by never guessing; (3) free-monad runtime performance, measured in M10; (4) row and implicit inference, mitigated by annotated top-level functions; (5) friction from the cuts, mitigated by teaching errors.

- defines:: [[constraints#Fire triangle]]
- defines:: [[constraints#Girard's paradox]]
- defines:: [[constraints#Univalence refutes axiom K]]
- defines:: [[principles#Port, do not invent]]

## Prior art

Nothing existing combines cubical HITs, dependent types, row-typed algebraic effects and Rust-shaped syntax. Qbiq borrows each part from the system that worked it out.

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
| Effect laws as HIT quotients (future) | Kidney, Yang, Wu 2024 |

- defines:: [[constraints#Cubical Agda reference rules]]
