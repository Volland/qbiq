---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Agda-style instance arguments

## Context and Problem Statement

After the cuts in ADR 0012, Qbiq still needs type-directed overloading: `a + b` must mean `nat_add` at `Nat` and `int_add` at `Int`, and libraries need dictionaries such as `Monoid<A>` or `DecEq<A>` without threading them by hand. v0.1 reserved `trait` for v2. The owner asked: "do we need traits, or could we go with Lean 4-like typeclasses?"

There are three families of answer. Rust traits add declaration forms (`trait`, `impl Trait for T`), associated types, and global coherence and orphan rules. Lean 4 and Agda resolve an implicit argument by searching for instances, with classes as ordinary records. The third answer is no overloading at all. In a univalent language the coherence problem that drives Rust's orphan rule is weaker: a structure on `A` transports along any equivalence `A ≃ B` (the structure identity principle), so `transport(ua(e), monoid_nat)` is a legitimate instance. What resolution must be is **predictable**.

```qb
enum Add<A: Type> { Add { add: fn(A, A) -> A } }

#[instance] fn add_nat() -> Add<Nat> { Add { add: nat_add } }
#[instance] fn add_int() -> Add<Int> { Add { add: int_add } }

fn double<A: Type, [d: Add<A>]>(x: A) -> A { x + x }   // + desugars to add (ADR 0014)
```

## Considered Options

<option id="agda-instances" outcome="chosen">

A class is an ordinary record: a single-constructor enum with named fields, so it needs no declaration form of its own. An instance is a definition marked `#[instance]`. An instance-implicit binder `<[m: C<A>]>` is solved only when **exactly one** candidate in scope fits, possibly by recursively resolving that candidate's own instance arguments. Zero candidates, or more than one, is an error that lists them. There are no priorities, no backtracking, no `outParam`s and no default instances. Resolution happens only in the elaborator and inserts an explicit argument, so the kernel never sees an instance. This is milestone M8; until then numeric literals pick `Nat` or `Int` from the expected type, and `+` resolves to whatever `add` is in scope (ADR 0014).

- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[principles#Small trusted kernel]] {weight: primary}
- motivated_by:: [[concepts#Instance argument]]
- motivated_by:: [[adr:0012]] {note: "named fields on single-constructor enums make classes records"}
- motivated_by:: [[adr:0014]] {note: "+ resolves by name, so instances change no syntax"}
- motivated_by:: [[idioms#Instances instead of traits]]
- shapes:: [[openspec:elaboration#Instance arguments]]
- shapes:: [[openspec:surface-syntax#Operators]]
- shapes:: [[openspec:elaboration#Instance arguments#Plus resolves at Nat and Int]]
- shapes:: [[openspec:elaboration#Instance arguments#Ambiguous instances are an error]]

</option>

<option id="rust-traits" outcome="rejected">

`trait` and `impl Trait for T` with coherence and orphan rules. This brings two new declaration forms, associated types, method syntax (cut by ADR 0012) and a global "one impl per type" law. The law exists to prevent two `Ord` instances from mixing. Under univalence, structures transport along equivalences, so a global law is not what the language needs, and the extra machinery buys nothing the record-plus-instance design lacks.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="lean-search" outcome="rejected">

Lean 4's tabled backtracking resolution with priorities, `outParam`s, default instances and `extends` hierarchies. It is powerful, but users cannot predict which instance wins, failures are hard to explain, and the search is a second, larger algorithm inside the elaborator.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="explicit-dictionaries" outcome="rejected">

No overloading at all: `nat_add(a, b)` and `int_add(a, b)` everywhere, with dictionaries passed by hand. It is the smallest option and is effectively what v1 has before M8, but `std` lemmas over algebraic structures become unreadable.

</option>

## Decision Outcome

Chosen option: "agda-instances". It adds no kernel concept and no keyword (only the `#[instance]` attribute and the `[…]` binder form), resolution stays predictable, and univalence removes the reason for coherence rules.

### Consequences

<consequence kind="good">

`a + b` works at `Nat` and `Int` once M8 lands, with no syntax change from M3: `+` already desugars to `add` by name.

</consequence>

<consequence kind="good">

The kernel is untouched; an instance bug can only produce a term the kernel rejects.

</consequence>

<consequence kind="bad">

Ambiguity is an error users must resolve by hand, by narrowing imports or passing the argument explicitly; there are no priorities.

</consequence>

<consequence kind="risk">

Recursive resolution through instances that take instance arguments can loop. Resolution depth is bounded, and hitting the bound is reported as an error, not a guess.

</consequence>

## More Information

Amended by [0027. Lean-shaped ASCII syntax](0027-lean-shaped-ascii-syntax.md): the binder is `[m : C A]` and declarations are `instance name : C A := …`, replacing `<[m: C<A>]>` and `#[instance]`.

Decided in the Qbiq design interview of 2026-12-20 (Q13). References: Devriese and Piessens, *On the Bright Side of Type Classes: Instance Arguments in Agda*, ICFP 2011; Selsam, Ullrich, de Moura, *Tabled Typeclass Resolution*, 2020 (the rejected Lean design). Related: [0012](0012-minimal-surface-language.md), [0014](0014-operators-and-faces-as-interval-terms.md), [0021](0021-effects-first-milestones.md) (M8). The normative text lives in the OpenSpec capabilities linked from the chosen option.
