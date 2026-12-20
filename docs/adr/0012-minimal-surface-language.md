---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Minimal surface: recursion and match only

## Context and Problem Statement

The v0.1 surface copied much of Rust and OCaml: `if`/`else`, `while`, `loop`, `for`, `let mut` with assignment and `+=`, `struct`, `impl` blocks and method calls, `?`, `Lazy`/`lazy`/`force` with lazy parameters, `codata` with copatterns, a `fn`/`ctl` split for operations, fixed-width integers, `f64` and `Char`. Each construct brings its own typing rule, elaboration, diagnostics and, for every new type former, `transp` and `hcomp` cases that must be ported and tested.

During the design review the owner set the direction twice: first "we don't have loops or ifs; we have recursion and pattern matching only and a super minimal amount of control flow", then "**cut as much as possible and teach how to replace them**". This record applies that principle to the surface language. ADR 0017 extends it to `Heap` and `Ref`.

Several cuts are also forced by earlier decisions. Under ADR 0002, an effectful memoised thunk is hidden heap state that breaks multi-shot `resume` (ADR 0009). Local mutable variables need an escape analysis for closures that outlive their handler. Codata needs a guardedness and productivity checker.

```qb
// v0.1                                   // Qbiq
if n == 1 { 0 } else { f(n) }             match eq(n, 1) { True => 0, False => f(n) }
let mut acc = 0; for x in xs { acc += x } fn sum(xs: List<Nat>, acc: Nat) -> Nat { … }
```

## Considered Options

<option id="recursion-and-match" outcome="chosen">

Control flow is recursion and `match` only, and each concept has one spelling. Cut: `if`, `while`, `loop`, `for`, `let mut`, assignment, `struct` (replaced by single-constructor enums with named fields), `impl`, methods, `?`, `Lazy`/`lazy`/`force`, codata, the `fn`/`ctl` split, `pub`, `where`, `trait`, `as`, `///`, fixed-width numerics, `f64` and `Char`. Every cut gets a teaching error and an idiom. The lexer still recognises each cut keyword, only so the parser can reject it with a message that names the replacement from `tg.md/idioms.md`. What remains: `fn`, `enum` (positional or named fields, HIT boundaries), `effect`, `use`, `let`, `match`, `handle` with `return`, `resume`, closures `|x| e`, implicits in `<…>` with turbofish, indices in `[…]` (reserved for v1.1), paths and `|i|`, `transp`/`hcomp`/`Glue`, blocks and `_`/`?name` holes.

- motivated_by:: [[principles#Minimal language]] {weight: primary}
- motivated_by:: [[principles#Teach every cut]]
- motivated_by:: [[constraints#IEEE float equality]]
- motivated_by:: [[concepts#Teaching error]]
- motivated_by:: [[adr:0009]] {note: "effectful memo thunks break multi-shot resume"}
- motivated_by:: [[adr:0008]] {note: "loops become Div recursion with delay steps"}
- motivated_by:: [[idioms#Branching without if]]
- motivated_by:: [[idioms#Loops as recursion]]
- motivated_by:: [[idioms#Accumulators instead of mutable locals]]
- motivated_by:: [[idioms#Records as single-constructor enums]]
- motivated_by:: [[idioms#Thunks as closures]]
- motivated_by:: [[idioms#Streams as functions]]
- shapes:: [[openspec:surface-syntax#Control flow is recursion and match]]
- shapes:: [[openspec:surface-syntax#Teaching errors for cut features]]
- shapes:: [[openspec:surface-syntax#Declarations]]
- shapes:: [[openspec:surface-syntax#Lexical structure]]
- shapes:: [[openspec:surface-syntax#Lexical structure#Cut keywords are recognised]]
- shapes:: [[openspec:core-calculus#Parameterised inductive types#Named field projection]]

</option>

<option id="rust-control-flow" outcome="rejected">

Keep the Rust/OCaml control flow from v0.1. It is familiar to the target audience and makes short programs look like Rust. It was rejected because every construct is a second way to say something `match` and recursion already say, each needs its own elaboration and diagnostics, and some conflict with the effect semantics: memoised laziness breaks multi-shot handlers, and mutable locals need an escape analysis. Keeping them would also keep the `Lazy` Kan rules and the codata productivity checker in v1.

- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[constraints#Cubical Agda reference rules]] {note: "each extra type former needs ported Kan rules"}

</option>

## Decision Outcome

Chosen option: "recursion-and-match". Every cut construct has a smaller replacement, and what remains is the part the theory needs. Learnability is carried by teaching errors and the idiom pages rather than by familiar syntax.

**Cut table**

| Cut feature | Replacement | What it deletes from the implementation |
|---|---|---|
| `if` / `else` | `match b { True => …, False => … }` | one expression form; joins happen only at `match` arms |
| `while`, `loop` | a recursive `fn` with `/ {Div}` | loop elaboration; `Div::later` goes only at non-structural calls |
| `for x in xs` | recursion or `fold` | the "for elaborates to a fold" rule |
| `let mut`, `=`, `+=` | parameters, shadowing `let`, or `State<S>` | local-state elaboration and the escape analysis |
| `mut` fields, `Ref` (ADR 0017) | `State<S>` with a handler | the `Heap` effect and arena |
| `struct` | single-constructor `enum` with named fields | a second declaration form; record η comes from Σ |
| `impl`, `x.f()` | `f(x)` namespaced by file and `use` | method resolution |
| `trait`, `where` | record type plus `#[instance]` (ADR 0013) | coherence and orphan rules |
| `?` | explicit `match` plus `Exn::raise` | hidden control flow |
| `Lazy`, `lazy`, `force`, lazy params | closures `\|\| e`; infinite data as `fn(Nat) -> A` | the `Lazy` core term, its Kan rules and `OnceCell` values |
| `codata`, copatterns | functions from an index | the guardedness and productivity checker |
| `fn`/`ctl` op split | one kind of operation; tail resumption is an optimisation | a keyword and a "resume once in tail position" check |
| `u8`…`u64`, `i8`…`i64`, `f64`, `Char` | `Nat`, `Int`, `String`, `Fin[n]` (ADR 0016) | overflow semantics and nine primitive types with Kan rules |
| `pub`, `as`, `///` | everything public; `//` comments | visibility checking and a lexer token |
| `#[partial]`, `p @ r`, `Loop: Base == Base` sugar | `/ {Div}`, `p(r)`, the general boundary form | second spellings |

**Idiom table** (each row is a section of `tg.md/idioms.md`, and the teaching error names it)

| You would write | Write instead | Idiom |
|---|---|---|
| `if c { a } else { b }` | `match c { True => a, False => b }` | Branching without if |
| `while`/`loop` | recursive `fn … / {Div}` with loop variables as parameters | Loops as recursion |
| `let mut acc; acc += x` | an accumulator parameter or `let x = f(x);` | Accumulators instead of mutable locals |
| `Ref<A>` | one `State<S>` handler around all users | State instead of references |
| `e?` | `match e { Ok(x) => x, Err(err) => Exn::raise(err) }` | Explicit error propagation |
| `lazy e` / `force(t)` | `\|\| e` / `t()` | Thunks as closures |
| `struct S { a: A }` | `enum S { S { a: A } }` | Records as single-constructor enums |
| `x.f(a)` | `f(x, a)` | Functions instead of methods |
| `trait` / `impl` | record type plus `#[instance]` | Instances instead of traits |
| `u64`, `f64` | `Nat`, `Int`, `Fin[n]` | Numbers without machine integers |
| `a < b && c != d` | `and(lt(a, b), not(eq(c, d)))` | Boolean helpers instead of operators |
| `-> !` | `-> Void` | Void instead of never |
| `p · q` | `trans(p, q)` | Path composition with trans |
| `codata Stream` | `fn(Nat) -> A` | Streams as functions |
| non-structural recursion | lexicographic argument, fuel, or `/ {Div}` | Termination without Div |

**Teaching errors.** The lexer keeps `if else while loop for in mut struct impl trait pub where as lazy force codata ctl` as reserved words. The parser recognises each in the position where a Rust or OCaml programmer would write it, and reports, for example: *"Qbiq has no `if`. Use `match c { True => a, False => b }` (idiom: Branching without if)."* A golden test per cut keyword checks the message (milestone M1).

### Consequences

<consequence kind="good">

Removes the `Lazy` Kan rules, codata productivity checking, the mutable-local escape analysis, method resolution and visibility checking from v1.

</consequence>

<consequence kind="good">

One branching construct means one rule for coverage, for row unification at joins (ADR 0010) and for HIT boundary checks.

</consequence>

<consequence kind="bad">

Programs look less like Rust, and the idiom pages and teaching errors must carry the learning curve.

</consequence>

<consequence kind="risk">

Boolean-heavy code (`and(lt(a, b), …)`) is verbose. Instance arguments (ADR 0013) can later give `eq` and `lt` named overloads, but there are still no infix comparison operators.

</consequence>

## More Information

Superseded in part by [0027. Lean-shaped ASCII syntax](0027-lean-shaped-ascii-syntax.md) (spellings) and amended by [0030. Surface sugar lives in std](0030-sugar-lives-in-std.md): `if`, `&&`, comparisons, records, `?` and `for` return as `std` macros; the kernel cuts stand.

Supersedes [0009. Laziness only for pure computations](0009-laziness-only-for-pure-computations.md)

Decided in the Qbiq design interview of 2026-12-20 (Q11, Q12). Related records: [0013](0013-instance-arguments.md) (traits replaced by instances), [0014](0014-operators-and-faces-as-interval-terms.md) (operators), [0016](0016-minimal-builtin-data.md) (numbers), [0017](0017-cut-heap-and-references.md) (references), [0020](0020-lexicographic-structural-termination.md) (what recursion is accepted as total). The normative text lives in the OpenSpec capabilities linked from the chosen option; `tg.md/principles.md` and `tg.md/idioms.md` explain the design and link back here.
