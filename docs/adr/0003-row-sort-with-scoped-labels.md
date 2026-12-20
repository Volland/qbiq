---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Row sort with scoped labels and prenex row polymorphism

## Context and Problem Statement

Under [ADR 0002](0002-computations-as-free-monad-data.md), `Comp` takes a row as a parameter, so a row has to be a term of something. The v0.1 spec asks for Koka's scoped-label semantics:

- swapping two different labels is invisible;
- duplicate labels are kept and ordered;
- a row may end in a tail variable.

```qb
// all three must hold
{State<Nat>, Exn<E>}  ≡  {Exn<E>, State<Nat>}      // different labels commute
{Exn<E>, Exn<E>}      ≢  {Exn<E>}                   // duplicates are kept
fn catch<A: Type, E: Type, e: Row>(body: fn() -> A / {Exn<E> | e}) -> Result<A, E> / e
```

The swap rule is an *equation*, not a constructor, so the obvious encoding as an inductive list does not give it judgementally. Rows also contain types (the `S` in `State<S>`), so a row is a large object. Quantifying over rows with a core Π would put every row-polymorphic function in a universe above all its arguments.

## Considered Options

<option id="builtin-row-sort" outcome="chosen">

**A built-in `Row` sort with a normal form.** A row's normal form is a finite map from label to an ordered stack of instances, plus an optional tail variable or meta, and conversion compares normal forms. `op` nodes in `Comp` address an operation by **(label, depth)** rather than by position. That is exactly Koka's evidence-passing index, and it makes swapping different labels invisible in the core. Labels carry fibrant type arguments, so `transp` along `|i| Comp {State<S(i)>} A` stays structural: the label set cannot vary along `i` because `Row` has no paths, but the label's type arguments can. Row polymorphism is **prenex**: row variables are schema parameters of a definition, instantiated at each use, and never a core Π. This is the same mechanism levels use ([ADR 0015](0015-prenex-universe-levels.md)). Users cannot match on rows.

- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[concepts#Effect row]] {weight: primary}
- motivated_by:: [[concepts#Prenex parameter]]
- motivated_by:: [[concepts#Effect label]]
- motivated_by:: [[constraints#Transport on indexed families]] {note: "label-and-depth addressing keeps Comp parameterised, not indexed"}
- motivated_by:: [[adr:0002]]
- shapes:: [[openspec:effects#Row sort]]
- shapes:: [[openspec:effects#Prenex row polymorphism]]
- shapes:: [[openspec:effects#Computation type]]

</option>

<option id="row-as-list" outcome="rejected">

**Rows as an ordinary inductive, `List<Sig>`.** This is simple and needs nothing new in the core. But order becomes significant: `Comp {A, B} X` and `Comp {B, A} X` are different types. The elaborator would have to insert reordering folds wherever two rows differ only in order, those coercions show up in every proof about effectful code (a `refl` proof can fail because of an inserted fold), and they cannot be written at all for row variables.

- motivated_by:: [[principles#Minimal language]] {note: "coercions in proofs are hidden complexity"}

</option>

<option id="row-as-hit" outcome="rejected">

**Rows as a HIT that quotients lists by swaps.** This is elegant, but the equality it provides is only propositional. `Comp {A, B} X` and `Comp {B, A} X` would be related by a path, so every call site would need a `transport` along it, which is worse than the list encoding's coercions.

</option>

<option id="higher-rank-rows" outcome="rejected">

**A core Π over `Row`** (higher-rank rows, `fn(f: forall e. fn() -> A / e)`). Rows contain types, so `Row` is large and a Π over it lands in `Typeω` or one universe up. `run_state` and every handler would then live one universe above their argument types. The one thing it buys, callbacks that are polymorphic in their own row, is rare in v1 programs.

- motivated_by:: [[concepts#Prenex parameter]]

</option>

## Decision Outcome

Chosen option: "builtin-row-sort", because it gives judgemental swap invariance with Koka's evidence-style addressing and keeps the core free of a large quantifier.

Rules this fixes:

- `Row` is a built-in sort, not a type in any `Type<u>`, and cannot be eliminated by user code.
- Normal form: label ↦ ordered instance stack, plus an optional tail; conversion compares normal forms.
- An operation in `Comp` is addressed by (label, depth).
- Row variables appear only in a definition's `<…>` list (`e: Row`) and are instantiated at each use.
- `forall e` inside an argument type is rejected.

### Consequences

<consequence kind="good">

`Comp {A, B} X` and `Comp {B, A} X` are the same type with no coercion, so proofs never see reordering.

</consequence>

<consequence kind="good">

Levels and rows share one prenex-schema mechanism in the elaborator.

</consequence>

<consequence kind="bad">

Higher-rank rows (`forall e` inside an argument type) cannot be expressed in v1.

</consequence>

<consequence kind="risk">

The row normaliser is part of conversion and must be tested like the interval normaliser.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q2). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0002](0002-computations-as-free-monad-data.md), [ADR 0004](0004-comp-computes-on-the-row.md), [ADR 0015](0015-prenex-universe-levels.md).
- References: Leijen, *Extensible records with scoped labels* (TFP 2005); Leijen, *Koka: Programming with Row-polymorphic Effect Types* (MSFP 2014); Xie, Brachthäuser, Hillerström, Schuster and Leijen, *Effect Handlers, Evidently* (ICFP 2020).
- Milestone: M4 Effects (tg.md/milestones.md).
