---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Minimal operators; faces are interval terms

## Context and Problem Statement

After the cuts in ADR 0012, the v0.1 operator surface had collisions:

- `==` meant the path type (`a == b`), a face condition (`i == i0`) and Rust's Boolean equality.
- `|` meant a closure delimiter (`|i| e`), interval max (`i | j`) and, doubled, face disjunction (`φ || ψ`). `|i| i | j` is a real parse ambiguity.
- `!` meant interval reversal (`!i`) and the never type (`-> !`).
- `+` is needed at M3 for T1 (`Vect<A>[n + m]`), but instance arguments (ADR 0013) arrive only at M8.
- `·` (path composition) was a non-ASCII operator.

Cubical Agda already shows that faces need no syntax of their own: `Partial φ A` takes `φ : I`, where the interval term `i` stands for `i = 1` and `~ i` for `i = 0`.

## Considered Options

<option id="minimal-operators" outcome="chosen">

Six decisions. (1) `==` is the path type only; there is no Boolean `==`, and decidable equality is a function `eq`. (2) Faces are interval terms (`i` for `i = 1`, `~i` for `i = 0`, combined with `\/` and `/\`), so one normaliser serves both and the separate face grammar is deleted. (3) The interval operators are `/\`, `\/` and `~`, which frees `|` for closures and `!` entirely. (4) `!` is cut; a computation that never returns has type `Void`. (5) `+` and `*` desugar to `add` and `mul`, resolved **by name** to whatever is in scope: a plain function at M3, a class method from M8, with no syntax change between them. (6) `·` is cut; composition is `trans(p, q)`.

| Before (v0.1) | After (Qbiq) |
|---|---|
| `fn sym(p) -> b == a { \|i\| p(!i) }` | `fn sym(p) -> b == a { \|i\| p(~i) }` |
| `Loop(i: I) { i == i0 => Base, i == i1 => Base }` | `Loop(i: I) { ~i => Base, i => Base }` |
| `hcomp(a) { i == i0 \|\| j == i1 => u }` | `hcomp(a) { ~i \/ j => u }` |
| `i & j`, `i \| j` | `i /\ j`, `i \/ j` |
| `ctl raise(e: E) -> !` | `fn raise(e: E) -> Void` |
| `if n == 1 { … }` | `match eq(n, 1) { True => …, False => … }` |
| `(loop_ · loop_)(i)` | `trans(loop_, loop_)(i)` |

- motivated_by:: [[principles#Minimal language]] {weight: primary}
- motivated_by:: [[constraints#Cubical Agda reference rules]]
- motivated_by:: [[concepts#Face]]
- motivated_by:: [[concepts#Interval]]
- motivated_by:: [[adr:0013]] {note: "name-resolved + becomes a class method at M8"}
- motivated_by:: [[idioms#Boolean helpers instead of operators]]
- motivated_by:: [[idioms#Void instead of never]]
- motivated_by:: [[idioms#Path composition with trans]]
- shapes:: [[openspec:surface-syntax#Operators]]
- shapes:: [[openspec:surface-syntax#Cubical syntax]]
- shapes:: [[openspec:cubical#Interval and faces]]
- shapes:: [[openspec:cubical#Interval and faces#Faces are interval terms]]
- shapes:: [[openspec:surface-syntax#Operators#Single equals is a path type]]
- shapes:: [[openspec:surface-syntax#Operators#Interval operators next to closures]]
- shapes:: [[openspec:surface-syntax#Operators#Plus resolves by name]]

</option>

<option id="spec-operators" outcome="rejected">

Keep the v0.1 operators and resolve the ambiguities with precedence rules and context-dependent parsing. Rejected because of the real parse ambiguity (`|i| i | j`), three meanings of `==` that error messages would have to tell apart, a separate face grammar with its own DNF next to the interval DNF, and a built-in `+` that would later have to become overloadable anyway.

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "minimal-operators". It removes every collision and deletes the separate face grammar, matching Cubical Agda's own representation. What's left: `==` (path type), `+` and `*` (by name), `/\ \/ ~` (interval), `|x|` (closure), `:`, `->` and `/` for the row. There are no comparison operators, no Boolean operators and no unary minus (`neg(x)`).

### Consequences

<consequence kind="good">

One interval and face normaliser instead of two, and the lexer has no context-dependent tokens.

</consequence>

<consequence kind="good">

`+` needs no change in user code when instance arguments land at M8.

</consequence>

<consequence kind="bad">

No comparison or Boolean operators: users call `eq`, `lt`, `and`, `or` and `not`.

</consequence>

<consequence kind="risk">

Name-resolved `+` means a local function called `add` shadows arithmetic; diagnostics must say which `add` was chosen.

</consequence>

## More Information

Superseded in part by [0027. Lean-shaped ASCII syntax](0027-lean-shaped-ascii-syntax.md): the path type is written `a = b`, and `==` is Boolean equality from `std`. The interval operators and faces-as-interval-terms stand.

Decided in the Qbiq design interview of 2026-12-20 (Q14). Reference: Vezzosi, Mörtberg, Abel, *Cubical Agda*, JFP 2021, §2 (the interval and `Partial`). Related: [0012](0012-minimal-surface-language.md), [0013](0013-instance-arguments.md). The normative text lives in the OpenSpec capabilities linked from the chosen option.
