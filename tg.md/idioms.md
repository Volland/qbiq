---
type: Concept
openspec: [surface-syntax, macros]
specs: ["adr:0012", "adr:0016", "adr:0017", "adr:0027", "adr:0030"]
---
# Idioms

How to write in Qbiq what other languages give you as features. Every teaching error names one of these sections.

Since v0.3, surface conveniences are `std` macros (ADR 0030), so several sections show the sugar and what it expands to; the rest teach the replacement for a kernel cut.

## Branching without if

Branch with `std`'s `if c then a else b`, or with `match` on any enum. `if` is a macro that expands to a `match` on `Bool`, so there is still one rule for arms, coverage and effect rows.

<example>

```qb
def max (a b : Nat) : Nat := if a < b then b else a

-- what std's `if` and `<` expand to:
def max' (a b : Nat) : Nat :=
  match lt a b with
  | true => b
  | false => a
```

</example>

<counterexample>

`if a < b { b } else { a }`: braces and Rust spellings are rejected with a teaching error that shows the `then`/`else` form.

</counterexample>

- defines:: [[openspec:macros#Std sugar#If expands to match]]
- defines:: [[openspec:surface-syntax#Control flow is recursion and match#Match replaces if]]
- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0030]] {intent: documents}

## Loops as recursion

A loop is a recursive function whose loop variables are parameters. Structural recursion is total; anything else adds `Eff {Div}` and runs as delay steps. `std`'s `for x in xs do body` iterates a list through the recursive `for_each`.

<example>

```qb
def sum (xs : List Nat) : Nat :=
  match xs with
  | nil => 0
  | cons x rest => x + sum rest

def collatz_steps (n acc : Nat) : Eff {Div} Nat :=
  if n == 1 then acc else collatz_steps (collatz_next n) (acc + 1)

def print_all (xs : List String) : Eff {IO} Unit :=
  for x in xs do IO.print x
```

</example>

<counterexample>

`while` and `loop` are cut: their `std` macros report this idiom.

</counterexample>

- defines:: [[openspec:surface-syntax#Control flow is recursion and match#Recursion replaces a loop]]
- defines:: [[openspec:surface-syntax#Teaching errors for cut features#While is rejected with its idiom]]
- defines:: [[openspec:elaboration#Lexicographic structural termination]]
- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0008]] {intent: documents}

## Accumulators instead of mutable locals

Thread changing values through parameters, or shadow with a new `let`. When a value really is shared state across a computation, use the `State S` effect and a handler.

<example>

```qb
def sum_acc (xs : List Nat) (acc : Nat) : Nat :=
  match xs with
  | nil => acc
  | cons x rest => sum_acc rest (acc + x)

def shadowing : Nat :=
  let total := 0
  let total := total + 1   -- shadowing, not mutation
  total
```

</example>

<counterexample>

`let mut acc := 0` and `acc := acc + x`: `mut` and assignment are cut.

</counterexample>

- defines:: [[openspec:surface-syntax#Teaching errors for cut features#Mutable binding is rejected with its idiom]]
- cites:: [[adr:0012]] {intent: documents}

## State instead of references

Mutable cells are the `State S` effect: one handler around every code path that shares the cell. Several cells become one `structure`, updated with `{ s with f := v }`.

A handled `State` computation is pure from outside and may be proved about by `refl` (T7). The handler's position decides semantics under multi-shot `resume`: a state handler outside a `Choose` handler threads state through both branches, one inside gives each branch its own copy.

<example>

```qb
def counter () : Eff {State Nat} Nat :=
  State.put (State.get () + 1)
  State.put (State.get () + 1)
  State.put (State.get () + 1)
  State.get ()

-- run_state 0 counter normalises to (3, 3)
```

</example>

<counterexample>

`Ref.new 0`, reading and writing through a reference, and mutable fields: `Heap` and `Ref` are cut from v1.

</counterexample>

- defines:: [[openspec:effects#Deep handlers]]
- cites:: [[adr:0017]] {intent: documents}

## Explicit error propagation

Raise through the `Exn E` effect and catch with a handler. `std`'s `e?` propagates the error of a `Result`; it expands to an explicit `match` that raises. `parse_nat` is ordinary `std` code over the code-point view `to_codes`.

<example>

```qb
def parse_two (a b : String) : Eff {Exn ParseError} (Nat, Nat) :=
  let x := (parse_nat a)?
  let y := (parse_nat b)?
  (x, y)

-- what `(parse_nat a)?` expands to:
--   match parse_nat a with
--   | ok n => n
--   | err e => absurd (Exn.raise e)
```

</example>

- defines:: [[openspec:macros#Std sugar]]
- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0030]] {intent: documents}

## Scoped operations as handler functions

An operation that takes a computation of its own row, such as `catch`, `local` or a resource bracket, is not an effect operation. Write it as a function that runs its body under a handler.

<example>

```qb
def catch {A E : Type} {e : Row} (body : Unit -> Eff {Exn E | e} A) (h : E -> Eff {e} A) : Eff {e} A :=
  handle body () with
  | Exn.raise x => h x
  | return v => v
```

</example>

<counterexample>

`effect Catch where catch : (Unit -> Eff {Catch} Nat) -> Nat`: an effect may not occur in its own signature.

</counterexample>

- defines:: [[openspec:effects#Effect declarations#Scoped catch is a handler function]]
- cites:: [[adr:0002]] {intent: documents}

## Thunks as closures

Delay a computation by wrapping it in a closure `fun () => e` and run it by calling it. It is not memoised: calling twice runs twice, which is what multi-shot handlers need.

<example>

```qb
def pick (wanted : Bool) : Nat :=
  let expensive := fun () => fib 30
  if wanted then expensive () else 0
```

</example>

<counterexample>

`lazy e`, `force t`, `Lazy A` and lazy parameters are cut; their `std` macros report this idiom. `Memo` went with `Heap`.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}
- cites:: [[adr:0009]] {intent: discusses}

## Records as single-constructor enums

A record is a non-recursive one-constructor `inductive` with named fields. `std`'s `structure` writes it for you, and `Elab` syntax adds `{ f := v }` and `{ s with f := v }`. Projections and η hold, so dependent records work.

<example>

```qb
structure Equiv {u : Level} (A : Type u) (B : Type u) where
  to_fun : A -> B
  is_equiv : IsEquiv to_fun

-- expands to:
--   inductive Equiv {u : Level} (A : Type u) (B : Type u) where
--     | mk (to_fun : A -> B) (is_equiv : IsEquiv to_fun)

def apply {A B : Type} (e : Equiv A B) (a : A) : B := e.to_fun a
```

</example>

<counterexample>

`struct Equiv { … }` and mutable fields: `struct` is a Rust spelling, answered with a teaching error that shows `structure`.

</counterexample>

- defines:: [[openspec:surface-syntax#Declarations#Single-constructor enum with named fields]]
- defines:: [[openspec:core-calculus#Parameterised inductive types#Named field projection]]
- defines:: [[openspec:macros#Std sugar#Record update rebuilds the record]]
- cites:: [[adr:0012]] {intent: documents}

## Functions instead of methods

Call every function by name, `f x a`, namespaced by its file or type and brought in with `open`. Field projection `e.to_fun` stays; method calls on arbitrary functions do not.

<counterexample>

`impl List { fn len(self) … }` and `xs.len()`: `impl` blocks and method calls are cut; write `List.length xs`.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}

## Instances instead of traits

Overloading is a record type plus `instance` declarations, requested with an instance binder `[Add A]`. Exactly one instance in scope must fit. `std`'s operators `+`, `-`, `<`, `==` and the rest resolve through such instances by name.

<example>

```qb
structure Add (A : Type) where
  add : A -> A -> A

instance add_nat : Add Nat := Add.mk nat_add   -- or `{ add := nat_add }` in M9+

def double {A : Type} [Add A] (x : A) : A := x + x
```

</example>

<counterexample>

`trait Add { … }` and `impl Add for Nat { … }`: traits and `impl` are cut.

</counterexample>

- defines:: [[openspec:elaboration#Instance arguments]]
- cites:: [[adr:0013]] {intent: documents}

## Numbers without machine integers

Use `Nat` and `Int`, plain inductive types in `std`, and `String` for text, taken apart with `to_codes` and built with `from_codes`. A bounded number is `Fin n`. There are no floats in v1.

Literals are sugar for successor chains, so very large numbers are slow in v1; a bigint representation arrives with the backend without changing any program.

<counterexample>

`u8`…`u64`, `i8`…`i64`, `f64` and `Char` are cut; using one of these names gives a teaching error.

</counterexample>

- defines:: [[openspec:core-calculus#Builtin data]]
- cites:: [[adr:0016]] {intent: documents}

## Boolean helpers instead of operators

Comparison and logic are `std` operators: `==`, `!=`, `<`, `<=`, `>`, `>=`, `&&`, `||` and `!` are macros over the Boolean helpers `beq`, `bne`, `lt`, `le`, `gt`, `ge`, `and`, `or` and `not`.

`&&` and `||` short-circuit, because they expand to `match`; the helper `and a b` evaluates both arguments.

<example>

```qb
def ok (n : Nat) : Bool := 0 < n && n != 7

-- expands to:
--   match lt 0 n with
--   | true => bne n 7
--   | false => false
```

</example>

<counterexample>

`a = b` is the path type, never a Boolean test: `if a = b then …` is rejected with "`a = b` is a path type; for a Boolean test write `a == b`".

</counterexample>

- defines:: [[openspec:surface-syntax#Operators]]
- defines:: [[openspec:macros#Std sugar#And short-circuits]]
- cites:: [[adr:0014]] {intent: documents}
- cites:: [[adr:0030]] {intent: documents}

## Void instead of never

A computation that never returns has result type `Void`, the empty `inductive`, and `absurd v` turns it into any type.

<example>

```qb
effect Exn (E : Type) where
  raise : E -> Void
```

</example>

<counterexample>

`-> !`: the never type is cut.

</counterexample>

- cites:: [[adr:0014]] {intent: documents}

## Path composition with trans

Compose paths with the library function `trans p q` and reverse them with `sym p` or `fun i => p (~i)`. Qbiq has no infix path operators in `std`.

<example>

```qb
def double (c : Circle) : Circle :=
  match c with
  | base => base
  | loop i => trans loop_ loop_ i
```

</example>

<counterexample>

`(loop_ · loop_) i` and `p @ r`: non-ASCII and infix path operators are not in `std`; path application is `p r`.

</counterexample>

- cites:: [[adr:0014]] {intent: documents}

## Streams as functions

An infinite sequence is a function from its index, `Nat -> A`. Codata and copatterns are deferred past v1.

<example>

```qb
def nats : Nat -> Nat := fun n => n
def take {A : Type} (k : Nat) (s : Nat -> A) : List A := …
-- take 5 nats = [0, 1, 2, 3, 4] holds by refl
```

</example>

<counterexample>

`codata Stream A where head : A; tail : Stream A` is cut from v1; its `std` macro reports this idiom.

</counterexample>

- cites:: [[adr:0012]] {intent: documents}

## Termination without Div

When a function is total but not structurally recursive, make it structural: add a lexicographic argument, recurse on a fuel `Nat`, or restructure. Otherwise give it `Eff {Div}` in its result type.

Only lexicographic structural recursion is checked; there is no size-change analysis. Mutual function groups are declared in a `mutual` block and checked with a tag component.

<example>

```qb
def ack (m n : Nat) : Nat :=          -- lexicographic (m, n): accepted
  match (m, n) with
  | (zero, _) => succ n
  | (succ k, zero) => ack k 1
  | (succ k, succ j) => ack k (ack m j)
```

</example>

- defines:: [[openspec:elaboration#Lexicographic structural termination]]
- cites:: [[adr:0020]] {intent: documents}
