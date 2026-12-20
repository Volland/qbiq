---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Lexicographic structural termination

## Context and Problem Statement

v0.1 §5.4 asked for size-change termination (call matrices, transitive closure, idempotent matrices with a strictly decreasing diagonal), plus structural recursion through path constructors, plus guarded corecursion. Corecursion went with codata (ADR 0012). ADR 0008 changed the stakes: a function that fails the check is not rejected. It needs `/ {Div}`, which makes it `Outer`, unusable in proofs, and costs one `later` step per non-structural call. So the checker only decides **which functions can be reasoned about**, and its size is pure cost in the elaborator.

```qb
fn ack(m: Nat, n: Nat) -> Nat {          // (m, n) decreases lexicographically
    match (m, n) {
        (Zero, _)          => Succ(n),
        (Succ(k), Zero)    => ack(k, 1),
        (Succ(k), Succ(j)) => ack(k, ack(Succ(k), j)),
    }
}
```

## Considered Options

<option id="lexicographic" outcome="chosen">

Each recursive call must make a tuple of arguments smaller in lexicographic order, where "smaller" means a strict subterm obtained by pattern matching. Path-constructor arguments count as subterms: for `Squash(x, y, i)`, both `x` and `y` are smaller. This follows Cubical Agda, where the `hcomp` and `transp` clauses generated for HIT matches recurse on the subterms in their tubes and base, and those recursions count as structural. A **mutual function group** (`even`/`odd`) is checked as one function with a tag argument, which costs one extra lexicographic component. **Mutual inductive types** are cut from v1; their encoding is an indexed family over a tag type, which arrives with `transpX` in v1.1 (ADR 0006). Every rejected function gets a teaching error: "cannot show termination; add `/ {Div}` or recurse on a structurally smaller argument (idiom: Termination without Div)".

- motivated_by:: [[adr:0008]] {weight: primary}
- motivated_by:: [[principles#Small trusted kernel]]
- motivated_by:: [[concepts#Delay step]]
- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[concepts#Higher inductive type]] {note: "path-constructor arguments are subterms"}
- motivated_by:: [[idioms#Termination without Div]]
- motivated_by:: [[adr:0006]] {note: "mutual inductives wait for indexed families"}
- shapes:: [[openspec:elaboration#Lexicographic structural termination]]
- shapes:: [[openspec:elaboration#Mutual function groups]]
- shapes:: [[openspec:elaboration#Lexicographic structural termination#Ackermann is accepted]]
- shapes:: [[openspec:elaboration#Lexicographic structural termination#Non-structural recursion needs Div]]
- shapes:: [[openspec:elaboration#Mutual function groups#Even and odd are accepted]]

</option>

<option id="size-change" outcome="rejected">

Size-change termination as in Agda and Idris. It accepts Ackermann, mutual recursion and argument permutations. Rejected because it is the largest checker, with the most subtle code inside the checking path, and after ADR 0008 the only extra functions it accepts are a few permutation-style recursions that can be restructured or marked `Div`.

- motivated_by:: [[principles#Minimal language]]

</option>

<option id="single-argument" outcome="rejected">

Structural recursion on a single designated argument, as in Coq's `fix {struct n}`. It is the smallest checker, but it rejects Ackermann, `gcd`-style and two-argument recursion, pushing ordinary library functions into `Div` or fuel.

</option>

## Decision Outcome

Chosen option: "lexicographic". It accepts nearly every function in a typical cubical library, Ackermann included, at about a tenth of the size of size-change termination.

### Consequences

<consequence kind="good">

Ackermann and even/odd are accepted; HIT functions recurse through path constructors as Cubical Agda allows.

</consequence>

<consequence kind="good">

The checker is small enough to audit, and every rejection names a concrete fix.

</consequence>

<consequence kind="bad">

Some non-structural recursions, such as ones that permute arguments or recurse on computed values, need fuel, restructuring or `Div`.

</consequence>

<consequence kind="bad">

No mutual inductive types in v1.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q21). References: Abel and Altenkirch, *A predicative analysis of structural recursion*, JFP 2002 (lexicographic structural orders); Lee, Jones, Ben-Amram, *The size-change principle for program termination*, POPL 2001 (the rejected option). Related: [0008](0008-div-as-a-delay-operation.md), [0006](0006-without-k-and-staged-indexed-families.md), [0012](0012-minimal-surface-language.md). The normative text lives in the OpenSpec capabilities linked from the chosen option.
