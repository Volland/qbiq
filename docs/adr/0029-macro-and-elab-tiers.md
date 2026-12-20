---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Two metaprogramming tiers: Macro and Elab

## Context and Problem Statement

With a homoiconic, extensible grammar ([ADR 0028](0028-homoiconic-extensible-grammar.md)), macros and tactics are both Qbiq code that the elaborator runs. Tactics already do this as an algebraic effect, `{Tactic, Div}` ([ADR 0018](0018-tactics-as-an-algebraic-effect.md)). The question is how much a macro may see: only syntax, or types and metavariables as well. The answer decides whether tools can expand sugar without type checking, and whether type-directed notation is possible.

## Considered Options

<option id="two-tiers" outcome="chosen">

**Two effects, as Lean's `MacroM` and `TermElabM`, built on Qbiq's effect machinery.**

- **`Macro`** offers fresh hygienic scopes, errors and the current position, and nothing else. A macro is `fun (s : Syntax) => …` with row `{Macro, Div, Exn MacroError}`. It cannot see types, so `qb expand` and tools can expand every `Macro`-tier rule without elaborating anything.
- **`Elab`** offers everything the elaborator can do: `elab`, `infer`, `whnf`, `unify`, `new_meta`, `assign`, `instantiate_metas` and the `Macro` operations. `elab_rules` give a term-category syntax a custom elaborator with row `{Elab, Div, Exn ElabError}`, for type-directed notation such as anonymous constructors.
- **`Tactic`** is `Elab` plus goals (`goals`, `goal_type`, `goal_context`, `open_binder`, `close_binder`). Every operation of ADR 0018 and [ADR 0019](0019-full-reflection-with-locally-nameless-terms.md) stays; they are now grouped as `Macro ⊆ Elab ⊆ Tactic`, each handled by the elaborator.
- All three run under the same fuel, counted in `Div.later` steps. `IO` is forbidden in every tier, so elaboration stays reproducible. Every core term any tier produces is re-checked by the kernel.

- motivated_by:: [[principles#Small trusted kernel]] {weight: primary}
- motivated_by:: [[principles#Port, do not invent]] {note: "Lean's MacroM / TermElabM / TacticM split"}
- motivated_by:: [[adr:0018]]
- motivated_by:: [[adr:0008]] {note: "fuel is a count of later steps"}
- shapes:: [[openspec:macros#Macro and Elab tiers]]
- shapes:: [[openspec:macros#Macro and Elab tiers#Macro cannot see types]]
- shapes:: [[openspec:macros#Metaprogram fuel]]
- shapes:: [[openspec:tactics#Tactic effect]]

</option>

<option id="one-tier" outcome="rejected">

**One tier: every macro is `Elab`.** One concept and maximum power, but expansion would depend on types and on elaboration order, so no tool could expand even `if` without running the type checker.

</option>

<option id="macros-syntactic-only" outcome="rejected">

**Syntactic macros only; elaborator access only inside `by`.** Simplest, but no type-directed notation or custom term elaborators outside proofs.

</option>

## Decision Outcome

Chosen option: "two-tiers", because sugar stays expandable without types while proof automation and type-directed notation get full access, and all three are one mechanism.

### Consequences

<consequence kind="good">

`std` sugar is `Macro`-tier only, so `qb expand` and the server can show it expanded without type checking.

</consequence>

<consequence kind="good">

Tactics, custom elaborators and macros share one effect hierarchy, one fuel and one kernel re-check.

</consequence>

<consequence kind="risk">

`Elab`-tier code depends on elaboration order, as in Lean. Its rules must be deterministic given the order the spec fixes (left to right, postponing blocked constraints).

</consequence>

## More Information

Amends [0018. Tactics as an algebraic effect](0018-tactics-as-an-algebraic-effect.md): `Tactic` now extends `Elab`.

Decided in the syntax brainstorm of 2026-12-20. Running every tier under shared fuel was proposed during the brainstorm and not objected to. Milestones: `Macro` in M4b Macros and std sugar; `Elab` and `Tactic` in M9 Tactics.
