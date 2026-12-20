# cubical Specification

## Purpose
The cubical layer of Qbiq: the De Morgan interval and faces, path types, the Kan operations `transp` and `hcomp` at every type former (including `Comp`), Glue and computing univalence, higher inductive types, the fibrancy restrictions, and (from v1.1) indexed families with formal transport. It ports Cubical Agda's rules case by case and invents none. It is delivered across milestones M5 (paths and Kan operations), M6 (Glue and univalence), M7 (higher inductive types) and v1.1 (indexed families). It realizes ADR 0006 (staged indexed families), ADR 0011 (pre-types in `Outer`) and ADR 0014 (faces are interval terms).

## Requirements

### Requirement: Interval and faces
The interval `I : Outer<0>` SHALL have endpoints `i0`, `i1` and operations `/\`, `\/` and `~` forming a De Morgan algebra, kept in a normal form (a disjunction of conjunctions of `i` and `~i`) so that equality is decided syntactically. A face SHALL be an interval term read as "equals `i1`", using the same normaliser. The core SHALL provide face entailment and endpoint restriction `restrict(v, i ↦ i0 | i1)`.

#### Scenario: De Morgan normal form
- **WHEN** the normaliser is applied to `~(i /\ ~j) \/ (i /\ i)`
- **THEN** the result is the normal form of `~i \/ j \/ i`, convertible with `i \/ ~i \/ j`

#### Scenario: Faces are interval terms
- **WHEN** a system `{ ~i => a, i => b }` is checked
- **THEN** `~i` is the face `i = 0` and `i` is the face `i = 1`
- **AND** under the face `~i` the restriction `i ↦ i0` is applied to the arm `a`

### Requirement: Path types
`PathP<|i| A(i)>(a, b)` SHALL be a fibrant type for a line of fibrant types, with `Path<A>(a, b)` (surface `a == b`) the constant-line case. Path abstraction `|i| t` SHALL check that `t[i0] ≡ a` and `t[i1] ≡ b`; application `p(r)` SHALL compute `p(i0) ≡ a` and `p(i1) ≡ b` for any `p`, also when `p` is neutral. Paths SHALL have η.

#### Scenario: Function extensionality
- **GIVEN** canonical theorem T2:
  ```qb
  theorem funext<A: Type, B: Type, f: fn(A) -> B, g: fn(A) -> B>(h: fn(x: A) -> f(x) == g(x)) -> f == g {
      |i| |x| h(x)(i)
  }
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted

### Requirement: Kan operations
The core SHALL provide `transp(|i| A(i), φ, a)` and `hcomp(a0) { φ => |j| u }` with reduction rules ported from Cubical Agda for Π, Σ, `PathP`, universes (via Glue), Glue, parameterised inductive types, higher inductive types and `String`. On a neutral type head the result SHALL be neutral. Regularity SHALL NOT be assumed; any deviation from the reference rules SHALL require an ADR. `comp` and `transport` are library functions.

#### Scenario: Transport along refl is a path
- **GIVEN** canonical theorem T3:
  ```qb
  theorem transport_refl<A: Type, x: A>() -> transport(refl::<Type, A>(), x) == x {
      |i| transp(|_j| A, i, x)
  }
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted (the equation holds as a path, not definitionally)

#### Scenario: One golden test per ported rule
- **WHEN** the golden test suite runs
- **THEN** every reduction rule of `transp` and `hcomp` listed in the reference has a golden file whose name contains the rule's former, and each passes

### Requirement: Kan operations on computations
`transp` and `hcomp` at `Comp ε A` SHALL follow `Comp`'s normal form: at the empty row they are the rules of `A`; at a non-empty row they are the structural rules of the free-monad inductive type, transporting operation arguments along the signature's `P` and results along `R`; at a neutral row they are neutral. Rows SHALL have no paths, so the set of labels along a line is constant while their type arguments may vary.

#### Scenario: Transport along a state line
- **GIVEN** a path `p : S0 == S1` of types and `c : Comp {State<S0>} Nat`
- **WHEN** `transp(|i| Comp {State<p(i)>} Nat, i0, c)` is normalised for `c = op(State::put, s, k)`
- **THEN** the result is an `op(State::put, …)` node whose argument is `s` transported along `p` and whose continuation transports back along the line
- **AND** for `c = ret(3)` the result is `ret(3)`

### Requirement: Glue and univalence
The core SHALL provide `Glue<A> { φ => (T, e) }` with `glue` and `unglue`, and their Kan rules ported from Cubical Agda, so that the universe is Kan. The standard library SHALL define `ua<u: Level, A: Type<u>, B: Type<u>>(e: Equiv<A, B>) -> A == B` and `ua_beta`, and `transport(ua(e), x)` SHALL evaluate to `e.fun(x)` (up to the transport of `x` along a constant line) both during checking and at runtime.

#### Scenario: Transport along ua computes
- **GIVEN** canonical theorem T4: `enum Bin { BZero, B0(Bin), B1(Bin) }`, an equivalence `nat_to_bin : Equiv<Nat, Bin>`
- **WHEN** `qb norm` evaluates `transport(ua(nat_to_bin), 5)`
- **THEN** the result is `B1(B0(B1(BZero)))` (binary 101)

### Requirement: Higher inductive types
An enum constructor MAY take interval arguments with a boundary system and recursive arguments, following the Coquand–Huber–Mörtberg schema as Cubical Agda implements it. For each path-constructor clause of a match, the elaborator SHALL check under every boundary face that the clause agrees with the point clauses. `hcomp` at a HIT SHALL be a formal constructor; `transp` along a constant line is the identity for unparameterised HITs and structural otherwise.

#### Scenario: Wrong boundary is rejected
- **WHEN** `fn f(c: Circle) -> Bool { match c { Base => True, Loop(i) => False } }` is checked
- **THEN** it is rejected because `Loop(i)` restricted to `~i` gives `False`, but the clause for `Base` gives `True`

#### Scenario: Winding number computes
- **GIVEN** canonical theorem T5: `winding : (Base == Base) -> Int` defined through the universal cover with `ua(suc_equiv)`
- **WHEN** `qb norm` evaluates `winding(trans(loop_path, loop_path))` where `loop_path = |i| Loop(i)`
- **THEN** the result is `Pos(2)`

#### Scenario: Truncation is a proposition
- **GIVEN** canonical theorem T6:
  ```qb
  enum Trunc<A: Type> {
      Inc(A),
      Squash(x: Trunc<A>, y: Trunc<A>, i: I) { ~i => x, i => y },
  }
  theorem trunc_is_prop<A: Type>(x: Trunc<A>, y: Trunc<A>) -> x == y { |i| Squash(x, y, i) }
  ```
- **WHEN** `qb check` runs
- **THEN** the declaration and theorem are accepted

### Requirement: Fibrancy restrictions
The checker SHALL reject a path type, `transp`, `hcomp` or `Glue` over a type that is not fibrant, with an error that names the outer type and suggests the fibrant alternative. The interval `I` SHALL NOT appear in an effect operation signature or as data the runtime stores.

#### Scenario: IO computation in a path is rejected
- **GIVEN** canonical theorem T9: `fn hello() -> () / {IO} { IO::print("hi") }`
- **WHEN** `theorem t() -> hello == hello { |_i| hello }` is checked
- **THEN** it is rejected with "`fn() -> () / {IO}` is an outer type and cannot appear in a path; effects with a model (user effects) are fibrant"

#### Scenario: Interval in an operation signature is rejected
- **WHEN** `effect Bad { fn at(i: I) -> Nat; }` is checked
- **THEN** it is rejected with "the interval cannot appear in an operation signature"

### Requirement: Indexed families with formal transport
In milestone v1.1 the core SHALL support indexed inductive families declared with `[…]` index brackets, following Agda's `--cubical-compatible` design: each indexed family gets formal `hcomp` and `transpX` constructors for transport along its indices, and the pattern-match compiler generates the clauses for them. This requirement is not part of v1 and needs its own ADR before work starts.

#### Scenario: Append on indexed vectors
- **GIVEN** canonical theorem T1′ (v1.1):
  ```qb
  enum Vect<A: Type>[n: Nat] {
      Nil: Vect<A>[0],
      Cons<m: Nat>(A, Vect<A>[m]): Vect<A>[m + 1],
  }
  fn append<A: Type, n: Nat, m: Nat>(xs: Vect<A>[n], ys: Vect<A>[m]) -> Vect<A>[n + m] {
      match xs { Nil => ys, Cons(x, rest) => Cons(x, append(rest, ys)) }
  }
  ```
- **WHEN** `qb check` runs in v1.1
- **THEN** it is accepted, and `transp` along a path between indices reduces on the generated `transpX` clauses
