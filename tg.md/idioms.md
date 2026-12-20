---
type: Concept
openspec: [surface-syntax]
specs: ["adr:0012", "adr:0016", "adr:0017"]
---
# Idioms

How to write in Qbiq what other languages give you as features. Every teaching error names one of these sections; each shows the replacement and the cut form.

## Branching without if

Branch by matching on a `Bool` (or any enum). `match` is the only branching construct, so there is one rule for arms, coverage and effect rows.

<example>

```qb
fn max(a: Nat, b: Nat) -> Nat {
    match lt(a, b) { True => b, False => a }
}
```

</example>

<counterexample>

`if a < b { b } else { a }`: `if`, `else` and `<` are cut.

</counterexample>

- defines:: [[openspec:surface-syntax#Teaching errors for cut features#If is rejected with its idiom]]
- defines:: [[openspec:surface-syntax#Control flow is recursion and match#Match replaces if]]
- cites:: [[adr:0012]] {intent: documents}

## Loops as recursion

A loop is a recursive function whose loop variables are parameters. Structural recursion is total; anything else adds `/ {Div}` and runs as delay steps.

<example>

```qb
fn sum(xs: List<Nat>) -> Nat {
    match xs { Nil => 0, Cons(x, rest) => x + sum(rest) }
}

fn collatz_steps(n: Nat, acc: Nat) -> Nat / {Div} {
    match eq(n, 1) {
        True  => acc,
        False => collatz_steps(collatz_next(n), acc + 1),
    }
}
```

</example>

<counterexample>

`while`, `loop` and `for x in xs { … }` are cut.

</counterexample>

- defines:: [[openspec:surface-syntax#Control flow is recursion and match#Recursion replaces a loop]]
- defines:: [[openspec:elaboration#Lexicographic structural termination]]
- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0008]] {intent: documents}

## Accumulators instead of mutable locals

Thread changing values through parameters, or shadow with a new `let`. When a value really is shared state across a computation, use the `State<S>` effect and a handler.

<example>

```qb
fn sum_acc(xs: List<Nat>, acc: Nat) -> Nat {
    match xs { Nil => acc, Cons(x, rest) => sum_acc(rest, acc + x) }
}

let total = 0;
let total = total + 1;   // shadowing, not mutation
```

</example>

<counterexample>

`let mut acc = 0; acc += x;`: `mut`, assignment and `+=` are cut.

</counterexample>

- defines:: [[openspec:surface-syntax#Teaching errors for cut features#Mutable binding is rejected with its idiom]]
- cites:: [[adr:0012]] {intent: documents}

## State instead of references

Mutable cells are the `State<S>` effect: one handler around every code path that shares the cell. Several cells become one state of a map or record.

A handled `State` computation is pure from outside and may be proved about by `refl` (T7). The handler's position decides semantics under multi-shot `resume`: a state handler outside a `Choose` handler threads state through both branches, one inside gives each branch its own copy.

<example>

```qb
fn counter() -> Nat / {State<Nat>} {
    put(get() + 1); put(get() + 1); put(get() + 1);
    get()
}

run_state(0, counter)   // (3, 3)
```

</example>

<counterexample>

`Ref::new(0)`, `*r`, `*r = v` and `mut` struct fields: `Heap` and `Ref` are cut from v1.

</counterexample>

- defines:: [[openspec:effects#Deep handlers]]
- cites:: [[adr:0017]] {intent: documents}

## Explicit error propagation

Propagate an error with an explicit `match` that raises through the `Exn<E>` effect, and catch it with a handler.

<example>

```qb
fn parse_two(a: String, b: String) -> (Nat, Nat) / {Exn<ParseError>} {
    let x = match parse_nat(a) { Ok(n) => n, Err(e) => Exn::raise(e) };
    let y = match parse_nat(b) { Ok(n) => n, Err(e) => Exn::raise(e) };
    (x, y)
}
```

</example>

<counterexample>

`parse_nat(a)?`: the `?` operator is cut.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}

## Thunks as closures

Delay a computation by wrapping it in a closure `|| e` and run it by calling it. It is not memoised: calling twice runs twice, which is what multi-shot handlers need.

<example>

```qb
let expensive = || fib(30);
match wanted { True => expensive(), False => 0 }
```

</example>

<counterexample>

`lazy e`, `force(t)`, `Lazy<A>` and `fn f(x: lazy A)` are cut; `Memo` went with `Heap`.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0009]] {intent: discusses}

## Records as single-constructor enums

A record is an `enum` with one constructor that has named fields. Projections are generated, and Σ-style η holds, so dependent records work.

<example>

```qb
enum Equiv<A: Type, B: Type> {
    Equiv { fun: fn(A) -> B, is_equiv: IsEquiv<A, B>(fun) }
}

fn apply<A: Type, B: Type>(e: Equiv<A, B>, a: A) -> B { e.fun(a) }
```

</example>

<counterexample>

`struct Equiv<A, B> { fun: …, is_equiv: … }`: `struct` is cut.

</counterexample>

- defines:: [[openspec:surface-syntax#Declarations#Single-constructor enum with named fields]]
- defines:: [[openspec:core-calculus#Parameterised inductive types#Named field projection]]
- cites:: [[adr:0012]] {intent: documents}

## Functions instead of methods

Call every function by name, `f(x, a)`, namespaced by its file and imported with `use`. Field access `e.fun` stays; method calls do not.

<counterexample>

`x.len()` and `impl List { fn len(self) … }`: method syntax and `impl` blocks are cut.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}

## Instances instead of traits

Overloading is a record type plus `#[instance]` definitions, requested with an instance argument `<[m: Monoid<A>]>`. Exactly one instance in scope must fit.

<example>

```qb
enum Add<A: Type> { Add { add: fn(A, A) -> A } }

#[instance]
fn add_nat() -> Add<Nat> { Add { add: nat_add } }

fn double<A: Type, [d: Add<A>]>(x: A) -> A { x + x }
```

</example>

<counterexample>

`trait Add { … }` and `impl Add for Nat { … }`: traits and `impl` are cut.

</counterexample>

- defines:: [[openspec:elaboration#Instance arguments]]
- cites:: [[adr:0013]] {intent: documents}

## Numbers without machine integers

Use `Nat` and `Int`, plain inductive types in `std`, and `String` for text. A bounded number is `Fin[n]`. There are no floats in v1.

Literals are sugar for successor chains, so very large numbers are slow in v1; a bigint representation arrives with the backend without changing any program.

<counterexample>

`u8`…`u64`, `i8`…`i64`, `f64` and `Char` are cut.

</counterexample>

- defines:: [[openspec:core-calculus#Builtin data]]
- cites:: [[adr:0016]] {intent: documents}

## Boolean helpers instead of operators

Comparison and logic are ordinary functions returning `Bool`: `eq`, `lt`, `and`, `or`, `not`. Only `+` and `*` are infix, resolved by name to `add` and `mul`.

<example>

```qb
match and(lt(0, n), not(eq(n, 7))) { True => …, False => … }
```

</example>

<counterexample>

`0 < n && n != 7`: comparison and Boolean operators are cut, and `==` means a path type.

</counterexample>

- defines:: [[openspec:surface-syntax#Operators]]
- cites:: [[adr:0014]] {intent: documents}

## Void instead of never

A computation that never returns has result type `Void`, the empty `enum`, and `absurd(v)` turns it into any type.

<example>

```qb
effect Exn<E: Type> { fn raise(e: E) -> Void; }
```

</example>

<counterexample>

`-> !`: the never type is cut.

</counterexample>

- cites:: [[adr:0014]] {intent: documents}

## Path composition with trans

Compose paths with the library function `trans(p, q)`, reverse them with `sym(p)` or `|i| p(~i)`. Qbiq has no infix path operators.

<example>

```qb
fn double(c: Circle) -> Circle {
    match c { Base => Base, Loop(i) => trans(loop_, loop_)(i) }
}
```

</example>

<counterexample>

`(loop_ · loop_)(i)` and `p @ r` are cut; path application is `p(r)`.

</counterexample>

- cites:: [[adr:0014]] {intent: documents}

## Streams as functions

An infinite sequence is a function from its index, `fn(Nat) -> A`. Codata and copatterns are deferred past v1.

<example>

```qb
fn nats() -> fn(Nat) -> Nat { |n| n }
fn take<A: Type>(k: Nat, s: fn(Nat) -> A) -> List<A> { … }
// take(5, nats()) == [0, 1, 2, 3, 4] by refl
```

</example>

<counterexample>

`codata Stream<A> { head: A, tail: Stream<A> }` is cut from v1.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}

## Termination without Div

When a function is total but not structurally recursive, make it structural: add a lexicographic argument, recurse on a fuel `Nat`, or restructure. Otherwise mark it `/ {Div}`.

Only lexicographic structural recursion is checked; there is no size-change analysis. Mutual function groups are accepted with a tag component.

<example>

```qb
fn ack(m: Nat, n: Nat) -> Nat {          // lexicographic (m, n): accepted
    match (m, n) {
        (Zero, _)          => Succ(n),
        (Succ(k), Zero)    => ack(k, 1),
        (Succ(k), Succ(j)) => ack(k, ack(Succ(k), j)),
    }
}
```

</example>

- defines:: [[openspec:elaboration#Lexicographic structural termination]]
- cites:: [[adr:0020]] {intent: documents}
