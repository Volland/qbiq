---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Uniform ANF effect translation

## Context and Problem Statement

[ADR 0002](0002-computations-as-free-monad-data.md) puts a monadic core under a Rust-shaped surface, so `qb-elab` needs an **effect translation** from direct-style bodies to `bind` chains. v0.1 did not describe one, and three things were open.

**Where binds go.** Inserting a bind only where the callee's row is *known* to be non-empty blocks whenever the row is still a meta, and [ADR 0004](0004-comp-computes-on-the-row.md) postpones those. The elaborator would then have to come back and rewrite terms once the row is solved.

**Evaluation order.** OCaml leaves argument order unspecified, and in practice it is right-to-left. Rust is strictly left to right. With effects the order is observable:

```qb
fn f(a: Nat, b: ()) -> Nat { a }
f(get(), put(1))     // with state 0: left-to-right gives 0, right-to-left gives 1
```

**What proofs show.** If a pure `fn` elaborates to `bind(ret(x), |y| …)` chains, goals, `qb norm` output and error messages show noise the user never wrote.

## Considered Options

<option id="uniform-anf" outcome="chosen">

**Uniform ANF, simplified at `{}`, strictly left to right.** Every call and every operation in a body is sequenced with `bind`, in evaluation order. Evaluation is **strictly left to right everywhere**: arguments, operands, the fields of a constructor, the scrutinee before the arms. Once a definition's rows are solved, a post-elaboration pass reduces binds at a known `{}` before the term is stored. This is semantics-preserving, because it is exactly the `bind(c, k) ⟶ k(c)` reduction of ADR 0004. Pure definitions are therefore stored as the plain terms the user wrote, and binds survive only where the row really is non-empty or a variable. Rows are **unified at control-flow joins, never subtyped**: the arms of a `match` are elaborated at the join row, and a pure arm is lifted with `ret`. A pure `f: fn(A) -> B` passed where `fn(A) -> B / ε` is expected is eta-expanded to `|x| ret(f(x))`, a coercion rather than subtyping. Diagnostics re-sugar `bind` chains as `let x = …;` blocks and print `Comp ε A` as `A / ε`.

- motivated_by:: [[adr:0004]] {weight: primary}
- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[adr:0002]]
- motivated_by:: [[concepts#Computation type]]
- motivated_by:: [[concepts#Effect row]]
- motivated_by:: [[principles#Port, do not invent]] {note: "joins follow Koka's unification rule"}
- shapes:: [[openspec:elaboration#Effect translation]]
- shapes:: [[openspec:elaboration#Row unification at joins]]
- shapes:: [[openspec:cli#Re-sugared diagnostics]]
- shapes:: [[openspec:elaboration#Effect translation#Arguments run left to right]]
- shapes:: [[openspec:elaboration#Effect translation#Pure definitions store no binds]]
- shapes:: [[openspec:elaboration#Row unification at joins#Match arms with different rows]]

</option>

<option id="selective-binds" outcome="rejected">

**Type-directed bind insertion.** Insert a bind only where the callee's row is known to be non-empty. Core terms are smaller from the start, but the translation blocks on row metas, and terms must be rewritten after a meta is solved. That is fragile, and it interacts badly with postponed constraints.

- motivated_by:: [[adr:0004]]

</option>

<option id="row-subtyping" outcome="rejected">

**Row subtyping at joins.** Let a pure branch have row `{}` and an effectful branch `{State<S>}`, with `{} ≤ {State<S>}`. It is convenient, but it adds a subtyping relation to the core and to conversion, which Koka itself avoids by unification with open rows.

- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[principles#Small trusted kernel]]

</option>

## Decision Outcome

Chosen option: "uniform-anf", because it never rewrites terms after solving, stores pure code exactly as written, and makes evaluation order normative.

Rules this fixes:

- Every call and operation is sequenced with `bind`, strictly left to right.
- Binds at a known `{}` are simplified away before a definition is stored.
- Rows are unified at joins; pure arms are lifted with `ret`; there is no row subtyping.
- Passing a pure function where an effectful one is expected inserts an eta-expansion with `ret`.
- Diagnostics print `bind` chains as `let` blocks and `Comp ε A` as `A / ε`.

### Consequences

<consequence kind="good">

Left-to-right order is specified, not an implementation accident.

</consequence>

<consequence kind="good">

Pure definitions stored after simplification are exactly what the user wrote, so proofs about them see no `bind`.

</consequence>

<consequence kind="bad">

A simplification pass and re-sugaring of `bind` chains in diagnostics are both required.

</consequence>

<consequence kind="risk">

Inserted eta-expansions (`|x| ret(f(x))`) are visible to conversion in row-polymorphic code; `f` and its expansion are convertible by η, but goals may show the expansion until re-sugared.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q9). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0002](0002-computations-as-free-monad-data.md), [ADR 0004](0004-comp-computes-on-the-row.md), [ADR 0012](0012-minimal-surface-language.md) (after the cuts, `match` is the only join).
- References: Flanagan, Sabry, Duba and Felleisen, *The Essence of Compiling with Continuations* (PLDI 1993, ANF); Leijen, *Type Directed Compilation of Row-typed Algebraic Effects* (POPL 2017); the Rust Reference, *Evaluation order of operands*.
- Milestone: M4 Effects (tg.md/milestones.md).
