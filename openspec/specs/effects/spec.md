# effects Specification

## Purpose
Algebraic effects and handlers in Qbiq: effect declarations, the built-in `Row` sort with Koka-style scoped labels, prenex row polymorphism, the `Comp ε A` free-monad family that computes on its row, deep multi-shot handlers, the value-only dependency rule that avoids the fire triangle, and the two primitive effects. User effects that are fully handled are pure and usable in proofs. It is delivered in milestone M4. It realizes ADR 0002 (computations as free-monad data), ADR 0003 (row sort and prenex rows), ADR 0004 (`Comp` computes on the row), ADR 0008 (`Div` as a delay operation) and ADR 0017 (primitive effects are only `IO` and `Div`).

## Requirements

### Requirement: Effect declarations
An `effect E<params> { fn op(x: P) -> R(x); … }` SHALL declare a signature: for each operation an argument type `P` and a result family `R : P -> Type`. Operation types MAY depend on the argument value. Performing an operation SHALL be an ordinary call `E::op(v)` (or `op(v)` when unambiguous) whose type is `Comp ε (R(v))` for any row `ε` containing `E`. Signatures SHALL be strictly positive; the interval `I` SHALL NOT appear in a signature.

#### Scenario: Operation type depends on its argument
- **GIVEN**
  ```qb
  effect Choose { fn choose(n: Nat) -> Fin(n); }
  ```
  with `Fin` defined by recursion on `n` (`Fin(Zero) = Void`, `Fin(Succ(n)) = Option<Fin(n)>`)
- **WHEN** `Choose::choose(3)` is checked
- **THEN** it has type `Comp {Choose | e} (Fin(3))`

### Requirement: Row sort
`Row` SHALL be a built-in sort, not a type in any universe, whose values normalise to a finite map from effect label to an ordered stack of instances (each with its fibrant type arguments) plus an optional tail variable or metavariable. Conversion SHALL compare normal forms; users SHALL NOT match on rows. Swapping different labels SHALL be invisible, while occurrences of one label keep their order. `Comp` SHALL address an operation by (label, depth), never by position.

#### Scenario: Swapped labels are convertible
- **WHEN** conversion compares `Comp {State<Nat>, Exn<String>} A` with `Comp {Exn<String>, State<Nat>} A`
- **THEN** they are convertible with no coercion inserted

#### Scenario: Duplicate labels keep their order
- **WHEN** a handler for `Exn<String>` is applied to `Comp {Exn<String>, Exn<String>} A`
- **THEN** it handles the first (innermost) occurrence and the result has type `Comp {Exn<String>} B`

### Requirement: Prenex row polymorphism
Row variables SHALL be prenex schema parameters of a top-level definition (`<e: Row>` in the `<…>` list), instantiated at each use. The core SHALL have no Π over `Row`. A type that quantifies over a row inside an argument (a higher-rank row) SHALL be rejected.

#### Scenario: Higher-rank row is rejected
- **WHEN** `fn apply(f: forall<e: Row> fn() -> Nat / e) -> Nat` is checked
- **THEN** it is rejected with "row parameters must be declared on the definition, not inside a type"

### Requirement: Computation type
`Comp ε A` SHALL be a built-in family computing on the normal form of `ε`: `Comp ∅ A ⟶ A`; a non-empty row gives the free-monad inductive type with `ret(a)` and `op(label, depth, args, k)`; a row variable or metavariable gives a neutral. `ret`, `bind` and `handle` SHALL compute likewise. `Comp e` SHALL be injective in its type argument, and `A / ε` elaborates to `Comp ε A`. The non-empty case stays inductive so that effect laws can later add path constructors.

#### Scenario: Empty row reduces to the value type
- **WHEN** `map<e: Row, A: Type, B: Type>(f: fn(A) -> B / e, xs: List<A>) -> List<B> / e` is instantiated at `e := {}`
- **THEN** its type is convertible with `fn(fn(A) -> B, List<A>) -> List<B>`

#### Scenario: Unknown row postpones unification
- **WHEN** the elaborator meets `Comp ?e ?X =?= Comp {State<Nat>} Nat` with `?e` unsolved
- **THEN** it postpones the constraint instead of choosing between `?e := {State<Nat>}` and `?e := {}`
- **AND** solves it once `?e` is known

#### Scenario: Computation sort follows its row
- **WHEN** the sorts of `Comp {State<Nat>} Nat` and `Comp {State<Nat>, IO} Nat` are computed
- **THEN** the first is `Type<0>` (fibrant, usable in proofs) and the second is `Outer<0>`

### Requirement: Deep handlers
`handle c { E::op(x) => h, …, return v => r }` SHALL be a deep handler: a fold over the free-monad tree of `c : Comp {E | ε'} A` producing `Comp ε' B`. In each operation clause `resume : fn(R(x)) -> B / ε'` re-installs the handler. Operations of other labels SHALL be forwarded unchanged. Shallow handlers SHALL NOT exist in v1.

#### Scenario: Run state normalises
- **GIVEN** canonical theorem T7 (part a):
  ```qb
  fn run_state<S: Type, A: Type, e: Row>(s: S, body: fn() -> A / {State<S> | e}) -> (A, S) / e {
      let f = handle body() {
          State::get() => |s| resume(s)(s),
          State::put(t) => |_s| resume(())(t),
          return v => |s| ret((v, s)),
      };
      f(s)
  }
  fn counter() -> Nat / {State<Nat>} {
      State::put(State::get() + 1); State::put(State::get() + 1); State::put(State::get() + 1);
      State::get()
  }
  ```
- **WHEN** `qb norm` evaluates `run_state(0, counter)`
- **THEN** the result is `(3, 3)`

#### Scenario: Run state equals by refl
- **GIVEN** canonical theorem T7 (part b), milestone M5:
  ```qb
  theorem counter_three() -> run_state(0, counter) == (3, 3) { |_i| (3, 3) }
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted because both sides normalise to `(3, 3)`

### Requirement: Multi-shot resume
`resume` SHALL be a first-class value that MAY be called zero, one or many times, and MAY be stored or returned. Continuations SHALL be immutable closures, so every call resumes from the same state.

#### Scenario: Two flips give four results
- **GIVEN** canonical theorem T8:
  ```qb
  effect Flip { fn flip() -> Bool; }
  fn all_results<A: Type>(body: fn() -> A / {Flip}) -> List<A> {
      handle body() {
          Flip::flip() => append(resume(True), resume(False)),
          return v => [v],
      }
  }
  fn two() -> (Bool, Bool) / {Flip} { (Flip::flip(), Flip::flip()) }
  ```
- **WHEN** `qb norm` evaluates `all_results(two)`
- **THEN** the result is `[(True, True), (True, False), (False, True), (False, False)]`

### Requirement: Value-only dependency
In `let x = c; k` where `c` has a non-empty or unknown row, the type of `k` SHALL NOT mention `x`; a dependent result must be packed into a Σ. When the row of `c` is known to be empty, `let` SHALL be the ordinary dependent `let`. The check SHALL be postponed while the row is a metavariable.

#### Scenario: Effectful let cannot leak into a type
- **WHEN** `let n = State::get(); replicate_vect(n, 0)` is checked against a type that mentions `n`
- **THEN** it is rejected with "the type depends on `n`, which comes from an effectful computation; return `(n, v)` as a dependent pair"

#### Scenario: Pure dependent let
- **WHEN** `let n = 3; v` with `v : Vect<Nat>(n)` is checked in a pure function
- **THEN** it is accepted with type `Vect<Nat>(3)`

### Requirement: Primitive effects
The primitive effects SHALL be exactly `IO` with operations `print(s: String) -> ()` and `read_line() -> String`, and `Div` with operation `later() -> ()`. They have no free-monad interpretation in the static layer and no user handler; only the runtime driver interprets them. A computation type whose row contains a primitive effect SHALL be in `Outer`. There SHALL be no `Heap` effect and no `Ref` type in v1.

#### Scenario: IO computation is outer
- **WHEN** the sort of `fn() -> () / {IO}` is computed
- **THEN** it is `Outer<0>`, not `Type<0>`
- **AND** a `handle` clause for `IO::print` is rejected with "primitive effects are handled only by the runtime"
