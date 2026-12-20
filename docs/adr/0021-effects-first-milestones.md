---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Milestones: effects before cubical

## Context and Problem Statement

v0.1 §10 referred to milestones M3–M10 but never defined them, and the decisions since then invalidated parts of the test table: codata (old M9, T10) is gone (ADR 0012), `Ref` (old T9) is gone (ADR 0017), and tactics (ADR 0018), instance arguments (ADR 0013) and staged indexed families (ADR 0006) are new. The order of effects and cubical work was open.

The recommended plan was risk-first: cubical (M4–M6) before effects, because the Kan rules are the top correctness risk. The owner chose effects first ("oki do effect first"). Moving effects earlier splits T7, because "`run_state` is usable in a proof by `refl`" needs path types.

## Considered Options

<option id="effects-first" outcome="chosen">

Effects come at M4, directly after elaboration, and the cubical layer at M5–M7. T7 splits into T7a (`run_state(0, counter)` normalises to `(3, 3)`, M4) and T7b (the same equation by `refl`, M5). The Kan rules for `Comp ε A` are tested when paths arrive in M5, including a golden test for `transp` along `|i| Comp {State<S(i)>} A`, the one place where row labels that carry types (ADR 0003) meet the cubical layer. Until M4 nothing runs, and golden tests compare `qb norm` output.

| M | Scope | Gate tests |
|---|---|---|
| M1 | `qb-syntax`: lexer, parser, pretty-printer, teaching errors | round-trip goldens; one teaching-error golden per cut keyword |
| M2 | `qb-core`: NbE, `Type`/`Outer`, enums with named fields, `String` | `qb norm` goldens; `Outer : Outer` rejected; non-positive enum rejected |
| M3 | `qb-elab`: metas, implicits, prenex levels, without-K matching, coverage, lexicographic termination | **T1** `append` on recursive `Vect`; K via deletion rejected |
| M4 | **Effects:** `Row`, `Comp`, handlers, ANF translation, `qb-rt` | **T7a** `run_state(0, counter)` ⟶ `(3, 3)`; **T8** two `flip`s give 4 results; hello world runs |
| M5 | Interval, faces, `PathP`, `transp`/`hcomp` incl. `Comp` | **T2** funext; **T3** `transport(refl, x) == x`; **T7b** `run_state(…) == (3, 3)` by `refl`; **T9** an `IO` computation in a path is rejected; transport along a state line |
| M6 | `Glue`, `ua`, universe Kan rules, `String` Kan rules | **T4** `transport(ua(nat_to_bin), 5) ⟶ 101` |
| M7 | HITs: boundaries, formal `hcomp`, generated clauses | **T5** winding `⟶ 2`; **T6** `Trunc` is a proposition; wrong boundary rejected |
| M8 | Instance arguments | **T10** `a + b` resolves at `Nat` and `Int`; ambiguity is an error |
| M9 | Tactics: `Tactic` effect, reflection, `std` tactics | **T11** `by { induction(n); … }` proves `n + 0 == n`; wrong tactic output rejected by the kernel |
| M10 | Benchmarks of the free-monad runtime and unary `Nat` | baseline numbers, no pass/fail |
| v1.1 | `transpX` indexed families (ADR 0006) | **T1′** `append` on an indexed `Vect` |
| v2 | Backend, bigint, `Heap`/`Ref`, codata, SProp, effect laws, `simp`/`ring` | none |

- motivated_by:: [[adr:0002]]
- motivated_by:: [[principles#Port, do not invent]]
- motivated_by:: [[adr:0003]] {note: "labels with type arguments meet Kan rules in M5"}
- motivated_by:: [[adr:0017]] {note: "T9 rewritten after Ref was cut"}
- motivated_by:: [[adr:0012]] {note: "codata milestone removed"}
- shapes:: [[openspec:effects#Deep handlers]]
- shapes:: [[openspec:cubical#Kan operations on computations]]
- shapes:: [[openspec:runtime#Driver loop]]
- shapes:: [[openspec:effects#Deep handlers#Run state normalises]]
- shapes:: [[openspec:effects#Deep handlers#Run state equals by refl]]
- shapes:: [[openspec:cubical#Kan operations on computations#Transport along a state line]]
- shapes:: [[openspec:cli#Golden tests]]
- shapes:: [[openspec:cubical#Kan operations#One golden test per ported rule]]

</option>

<option id="risk-first" outcome="rejected">

Cubical (M4–M6) before effects (M7), because the Kan rules are the top correctness risk in v0.1 §9 and should be tested first. "Nothing runs before M7" costs little, because golden tests can use `qb norm`. The owner preferred programs that run early.

- motivated_by:: [[constraints#Cubical Agda reference rules]] {note: "the main correctness risk"}

</option>

## Decision Outcome

Chosen option: "effects-first", the owner's call. Programs run from M4, and the cubical rules for `Comp` are tested when paths arrive in M5. The v1 line is drawn after M10; `transpX` is v1.1, because T1 already passes on the recursive `Vect`. Every ported reduction rule gets its own golden test, named after the Cubical Agda rule it ports (`transp-Pi.qb`, `hcomp-Glue.qb`).

### Consequences

<consequence kind="good">

Hello world runs at M4, and effect handlers get exercised by real programs early.

</consequence>

<consequence kind="good">

`Comp`'s Kan rules are tested in the same milestone as the Kan rules for every other type former, with no separate retrofit.

</consequence>

<consequence kind="risk">

The main correctness risk (the Kan rules) is tested from M5 on, not first.

</consequence>

<consequence kind="bad">

T7 is split in two, and its `refl` half waits for M5.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q22). `tg.md/milestones.md` holds one `Change` section per milestone, with `delivers` edges to the requirements and gate scenarios above and `follows` edges for the order. Related: [0006](0006-without-k-and-staged-indexed-families.md), [0013](0013-instance-arguments.md), [0017](0017-cut-heap-and-references.md), [0018](0018-tactics-as-an-algebraic-effect.md). The normative text lives in the OpenSpec capabilities linked from the chosen option.
