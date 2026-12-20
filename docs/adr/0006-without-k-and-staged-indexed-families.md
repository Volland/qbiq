---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Without-K matching and staged indexed families

## Context and Problem Statement

v0.1 treats indexed families such as `Vect<A>[n]` the way plain Martin-Löf type theory does: `transp` on inductive types is "structural", and indices are unified "by first-order constructor unification". In a cubical, univalent setting both are wrong as written.

First, standard index unification includes the **deletion** rule (`x == x` ⇒ drop it). With a user-defined identity family it proves axiom K, and K contradicts `ua`:

```qb
enum Id<A: Type>[a: A, b: A] { Refl: Id<A>[a, a] }
fn k<A: Type, a: A>(p: Id<A>[a, a]) -> p == Refl {
    match p { Refl => refl }      // accepted only with the deletion rule: this is axiom K
}
```

Second, `transp` on an indexed family is **not structural**. Transporting `Cons(x, xs) : Vect<A>[m + 1]` along `p : m + 1 == k` cannot be pushed into the constructor, because `k` need not be a successor *definitionally*. For years Cubical Agda left this stuck. Agda 2.6.3 (`--cubical-compatible`) solved it with **formal `transpX` constructors** for every indexed family and generated clauses for them in every pattern-matching definition. Porting that is the largest single item in the elaborator.

## Considered Options

<option id="staged-transpx" outcome="chosen">

**Port Agda's approach, in stages.** Proof-relevant (Cockx–Devriese) unification is used from day one: every step is an equivalence, there is no deletion, and injectivity and no-confusion become transports. In v1 there are **no user-declared indexed `enum`s**: `Vect` and `Fin` are recursive type families defined by matching on a value (`Vect<A>[0] = ()`, `Vect<A>[n + 1] = (A, Vect<A>[n])`; `Fin[0] = Void`, `Fin[n + 1] = Option<Fin[n]>`), and T1 is stated against them. Primitive indexed families with formal `hcomp`/`transpX` constructors and generated clauses arrive in v1.1 with their own ADR. `Comp` is unaffected: with (label, depth) addressing ([ADR 0003](0003-row-sort-with-scoped-labels.md)) it is parameterised, not indexed, and it stays that way deliberately.

- motivated_by:: [[constraints#Univalence refutes axiom K]] {weight: primary}
- motivated_by:: [[constraints#Proof-relevant unification]]
- motivated_by:: [[constraints#Transport on indexed families]]
- motivated_by:: [[principles#Port, do not invent]]
- motivated_by:: [[concepts#Formal constructor]]
- shapes:: [[openspec:elaboration#Without-K pattern matching]]
- shapes:: [[openspec:core-calculus#Parameterised inductive types]]
- shapes:: [[openspec:cubical#Indexed families with formal transport]]
- shapes:: [[openspec:elaboration#Without-K pattern matching#Axiom K via deletion is rejected]]
- shapes:: [[openspec:elaboration#Without-K pattern matching#Append on recursive vectors]]
- shapes:: [[openspec:core-calculus#Parameterised inductive types#Indexed enum is rejected before v1.1]]

</option>

<option id="fording" outcome="rejected">

**Encode indices away ("Fording").** `Cons<m>(A, Vect[m]) : Vect[m + 1]` becomes `Cons<m>(A, Vect[m], p: n == m + 1)` in a parameterised family, so the core has only parameterised inductive types. The core is smaller, but definitional behaviour suffers. Without regularity, which the reference theory does not have, transport along `refl` at a neutral `A` is **not** the identity, so `append(Nil, ys)` gives `transport(…, ys)`, not `ys`, whenever `A` is a variable. T1 still type-checks, but every proof about `Vect` fills with stuck transports.

- motivated_by:: [[constraints#Cubical Agda reference rules]] {note: "no regularity"}

</option>

<option id="no-indexed-families" outcome="rejected">

**No user indexed families, ever.** Only parameterised families plus `Comp`. It is cheap and computes well, but it guts the inductive-families goal of the language. It survives only as the v1 *stage* of the chosen option.

</option>

## Decision Outcome

Chosen option: "staged-transpx", because v1 gets a sound, computing T1 now and the faithful port later, without designing anything away.

Rules this fixes:

- Index unification is proof-relevant: no deletion rule, K is unprovable.
- v1 rejects user-declared indexed `enum`s with a message pointing to recursive families.
- `Vect`, `Fin` and similar are recursive type families in `std`.
- v1.1 adds formal `transpX` constructors and generated clauses, ported from Agda's `--cubical-compatible`, under a new ADR.
- `Comp` stays a parameterised family.

### Consequences

<consequence kind="good">

K is unprovable from day one, so univalence stays consistent.

</consequence>

<consequence kind="good">

`append` on recursive `Vect` reduces definitionally (`append(Nil, ys) ⟶ ys`), so T1 proofs are clean.

</consequence>

<consequence kind="bad">

v1 users write `Vect<A>[n]` as a recursive family instead of an indexed `enum`, and operation types such as `fn choose(n: Nat) -> Fin[n]` use the recursive `Fin`.

</consequence>

<consequence kind="risk">

The v1.1 port adds constructors to the reflected `Term` ([ADR 0019](0019-full-reflection-with-locally-nameless-terms.md)), which is a breaking change for the `std` tactic library.

</consequence>

<consequence kind="risk">

Without regularity, any later "simplification" that encodes indices as paths reintroduces stuck transports; such a change must go through a new ADR.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q5). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/` explains the design and links back here.

- Related: [ADR 0003](0003-row-sort-with-scoped-labels.md), [ADR 0007](0007-propositions-without-lean-prop.md) (the other place K could sneak in), [ADR 0019](0019-full-reflection-with-locally-nameless-terms.md), [ADR 0020](0020-lexicographic-structural-termination.md) (mutual inductives also wait for v1.1).
- References: Cockx and Devriese, *Proof-relevant unification: Dependent pattern matching with only the axioms of your type theory* (JFP 2018); Cockx, Devriese and Piessens, *Pattern matching without K* (ICFP 2014); Agda 2.6.3 release notes (`--cubical-compatible`, transport for indexed families); Vezzosi, Mörtberg and Abel, *Cubical Agda* (JFP 2021); Univalent Foundations Program, *Homotopy Type Theory* (2013).
- Milestones: without-K matching in M3 Elaboration; indexed families in v1.1 Indexed families (tg.md/milestones.md).
