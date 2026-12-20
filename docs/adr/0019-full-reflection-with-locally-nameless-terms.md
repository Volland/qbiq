---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Full reflection with locally nameless terms

## Context and Problem Statement

ADR 0018 makes tactics Qbiq programs that use a `Tactic` effect. What remains is what a tactic can *see*. The options range from LCF-style primitives over opaque goals, through an opaque `Term` with a one-level view, to full reflection of the core as a Qbiq `enum`, as Lean 4's `Expr` does. The smallest option (LCF-style, eight primitive tactics, no term inspection, type-directed quotation) was recommended; the owner chose full reflection ("a"), so that `simp`- and `ring`-style tactics are writable in Qbiq.

Full reflection then forces three further choices (Q20):
- how bound variables are represented, since raw de Bruijn indices make every tactic that goes under a binder shift indices by hand;
- how unelaborated user input (`rewrite(foo_lemma)`), which must be elaborated in the goal's context, relates to elaborated core terms;
- how tactics *build* terms without writing `App(App(Const("add"), a), b)`.

```qb
fn rewrite_add_comm() -> () / {Tactic, Exn<TacticError>} {
    let g = goal();
    match g.target {
        PathP(_, App(App(Const("add", _, _), a), b), _) => exact(add_comm($a, $b)),
        _ => Exn::raise(NotApplicable),
    }
}
```

## Considered Options

<option id="full-reflection" outcome="chosen">

`Term` is a `std` enum that mirrors the core. **Locally nameless:** `BVar(Nat)` for variables bound inside a term, and `FVar(Local)` for free variables, where `Local` is an opaque handle the `Tactic` handler issues. The handler provides `open_binder(t) -> (Local, Term)` (Lean's `instantiate`, wrapped in a telescope) and `close_binder(x, t)` (`abstract`), so tactics work on open terms and never shift indices. Interval variables are ordinary binders, so `open_binder` works under path abstractions. Row and level parameters are prenex (ADRs 0003, 0015) and are not reflected as binders; they appear only as instantiations in `Const(name, levels, rows)`. Holes are `Meta(MetaId)`, exposed through `assign` and `instantiate_metas`, which is the minimum needed to write `apply`. **Two types:** `Syntax` is unelaborated source, captured whenever an argument's expected type is `Syntax`; `Term` is elaborated core. They are joined by the handler operation `elab(s: Syntax, expected: Option<Term>) -> Term`, which elaborates in the goal's context. **Quotation:** `$x` is the only quotation token; inside a captured `Syntax` it splices a `Term` or `Syntax` value, so `exact(add($a, $b))` captures `add(_, _)` with two holes filled from tactic variables.

- motivated_by:: [[adr:0018]] {weight: primary}
- motivated_by:: [[concepts#Reflected term]]
- motivated_by:: [[principles#Small trusted kernel]] {note: "reflected terms are re-checked like any other"}
- motivated_by:: [[adr:0003]] {note: "rows are prenex, so not reflected as binders"}
- motivated_by:: [[adr:0015]] {note: "levels are prenex, so not reflected as binders"}
- shapes:: [[openspec:tactics#Reflected terms]]
- shapes:: [[openspec:tactics#Syntax capture and splicing]]
- shapes:: [[openspec:tactics#Metavariable access]]
- shapes:: [[openspec:tactics#Reflected terms#Opening a binder yields a free variable]]
- shapes:: [[openspec:tactics#Syntax capture and splicing#Splice builds a term]]
- shapes:: [[openspec:tactics#Metavariable access#Apply assigns a metavariable]]

</option>

<option id="view-only" outcome="rejected">

`Term` is an opaque `Outer` handle with `view(t) -> TermView`, which peels one layer and issues fresh locals. It is medium-sized and hides de Bruijn indices, but it is still coupled to the core through `TermView`, and `simp`/`ring`-style traversal becomes awkward one layer at a time.

</option>

<option id="lcf-primitives" outcome="rejected">

Opaque `Goal` and `Syntax`, with eight primitive operations (`intro`, `exact`, `apply`, `refl`, `cases`, `induction`, `rewrite`, `show_goal`) and no term inspection in v1. User tactics would combine primitives with effects, and term arguments would use type-directed quotation. It is the smallest design, with a reflection surface of eight primitives rather than a copy of the core, so the kernel could change freely. The owner rejected it in favour of writable `simp`-style tactics.

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "full-reflection", with locally nameless binders, the `Syntax`/`Term` split joined by `elab`, `$` as the only quotation token, and metas exposed through `Meta(MetaId)` and `assign`. This is the one place in the design where expressiveness won over the minimal-language principle, and the cost is recorded here on purpose.

### Consequences

<consequence kind="good">

Users can write `simp`- and `ring`-style tactics in Qbiq, with pattern matching on goals.

</consequence>

<consequence kind="good">

Tactics never shift de Bruijn indices; `open_binder` and `close_binder` are the only binder operations.

</consequence>

<consequence kind="bad">

Every core change is a breaking change for `Term` and the `std` tactic library. The cubical core has about 30 forms, so the mirror is large.

</consequence>

<consequence kind="risk">

v1.1 `transpX` (ADR 0006) adds `Term` constructors, so tactics that match exhaustively on `Term` will break then.

</consequence>

## More Information

Amended by [0028. Homoiconic extensible grammar](0028-homoiconic-extensible-grammar.md): `Syntax` is the lossless `std` tree, built with quotations as well as `$x` splicing.

Decided in the Qbiq design interview of 2026-12-20 (Q19, Q20). References: Charguéraud, *The Locally Nameless Representation*, JAR 2012; de Moura and Ullrich, *The Lean 4 Theorem Prover and Programming Language*, CADE 2021 (`Expr`, `MetaM`); Christiansen and Brady, *Elaborator Reflection: Extending Idris in Idris*, ICFP 2016. Related: [0018](0018-tactics-as-an-algebraic-effect.md), [0006](0006-without-k-and-staged-indexed-families.md). The normative text lives in the OpenSpec capabilities linked from the chosen option.
