# surface-syntax Specification

## Purpose
The surface syntax of Qbiq: the tokens, declarations, expressions, operators and cubical notation that `qb-syntax` parses from `.qb` files. Qbiq keeps a Rust look (`fn`, `let`, `enum`, `match`, `<generics>`, `|closures|`) but cuts every construct that has a smaller replacement: control flow is recursion and `match` only, and each cut feature is answered by a teaching error that names its idiom. It is delivered in milestone M1. It realizes ADR 0012 (minimal surface), ADR 0014 (operators and faces as interval terms), ADR 0017 (no `Heap`/`Ref` syntax) and ADR 0022 (the name Qbiq and the `.qb` extension).

## Requirements

### Requirement: Lexical structure
The lexer SHALL read UTF-8 `.qb` files into Rust-style tokens: Unicode XID identifiers, decimal natural-number literals, string literals with `\n`, `\t`, `\\` and `\"` escapes and no interpolation, `//` comments and nested `/* */` comments. There SHALL be no doc-comment, character, float or width-suffixed literal tokens. Cut keywords SHALL still be lexed as keywords so that the parser can answer them with a teaching error.

#### Scenario: Cut keywords are recognised
- **GIVEN** a file containing `fn f(x: Nat) -> Nat { while x { x } }`
- **WHEN** `qb check` lexes it
- **THEN** `while` is produced as the cut keyword token `while`, not as an identifier
- **AND** the parser reports the teaching error for loops, not "unknown identifier `while`"

#### Scenario: Comments
- **GIVEN** a file with `// line`, `/* block /* nested */ still block */` and `/// not a doc comment`
- **WHEN** the file is lexed
- **THEN** all three are skipped as comments (`///` is an ordinary line comment) and no token is produced for them

#### Scenario: Active and cut keyword sets
- **WHEN** the lexer reads each of `fn let enum effect handle return resume match use Type Outer I i0 i1 transp hcomp Glue glue unglue by theorem`
- **THEN** each is an active keyword
- **AND** each of `if else while loop for in mut struct impl trait pub where as lazy force codata ctl` is a cut keyword token, never an identifier

### Requirement: Declarations
A `.qb` file SHALL consist of `use` declarations followed by top-level `fn`, `theorem`, `enum` and `effect` declarations, all public, one namespace per file. A function SHALL be written `fn name<params>(args) -> R / ε { body }`, where `<params>` holds implicits, levels and rows and an omitted row means pure and total. `theorem` SHALL be a pure, total `fn` without a row. The only attributes SHALL be `#[opaque]` and `#[instance]`.

#### Scenario: Single-constructor enum with named fields
- **GIVEN**
  ```qb
  enum Equiv<u: Level, A: Type<u>, B: Type<u>> {
      Equiv { fun: fn(A) -> B, is_equiv: IsEquiv<A, B>(fun) },
  }
  ```
- **WHEN** the file is parsed and checked
- **THEN** the declaration is accepted with projections `fun` and `is_equiv`
- **AND** the same named-field syntax on an enum with two constructors is rejected with the teaching error for records

#### Scenario: Effect declaration
- **GIVEN**
  ```qb
  effect State<S: Type> {
      fn get() -> S;
      fn put(s: S) -> ();
  }
  ```
- **WHEN** the file is parsed
- **THEN** an effect `State` with parameter `S` and operations `get` and `put` is produced
- **AND** a declaration using `ctl flip() -> Bool;` is rejected with the teaching error that says every operation is written with `fn`

#### Scenario: Enum constructor forms
- **WHEN** an enum declares positional constructors `C(A, B)`, a single named-field constructor `C { a: A, b: B(a) }`, or a path constructor `C(i: I) { φ => u, … }`
- **THEN** each form is accepted
- **AND** index brackets `enum V<A: Type>[n: Nat]` are rejected until milestone v1.1

#### Scenario: Theorems are transparent by default
- **GIVEN** `theorem t() -> Nat { 3 }` and `#[opaque] theorem u() -> Nat { 3 }`
- **WHEN** conversion compares `t()` with `3` and `u()` with `3`
- **THEN** `t()` is convertible with `3` and `u()` is not

#### Scenario: Unknown attribute is rejected
- **WHEN** `#[inline] fn f() -> Nat { 0 }` is checked
- **THEN** it is rejected with "unknown attribute; Qbiq has only `#[opaque]` and `#[instance]`"

### Requirement: Control flow is recursion and match
Expressions SHALL be limited to variables, application with optional turbofish, closures `|x| e`, blocks of `let` bindings ending in an expression, `match`, `handle` with `resume`, tuples and dependent pairs, path abstraction and application, the cubical primitives, holes and the operators. There SHALL be no `if`, loops, `break`, early `return`, assignment, `?` or method calls; `x.field` on a named-field constructor is the only use of `.`.

#### Scenario: Match replaces if
- **GIVEN**
  ```qb
  fn max(a: Nat, b: Nat) -> Nat {
      match le(a, b) { True => b, False => a }
  }
  ```
- **WHEN** `qb check` runs
- **THEN** the function is accepted
- **AND** the same function written with `if le(a, b) { b } else { a }` is rejected with the teaching error of idiom "Branching without if"

#### Scenario: Recursion replaces a loop
- **GIVEN**
  ```qb
  fn sum(xs: List<Nat>) -> Nat {
      match xs { Nil => 0, Cons(x, rest) => x + sum(rest) }
  }
  ```
- **WHEN** `qb check` runs
- **THEN** the function is accepted as pure and total
- **AND** the equivalent `let mut acc = 0; for x in xs { acc += x }; acc` is rejected with a teaching error

#### Scenario: Semicolon only after let or unit
- **WHEN** a block contains `{ let x = 1; f(x); x }` where `f(x) : Nat`
- **THEN** it is rejected with "only a `let` or an expression of type `()` may be followed by `;`"

### Requirement: Teaching errors for cut features
For every construct cut from the language the checker SHALL report one teaching error at its span that names the construct, gives the Qbiq replacement with a code fragment and names the idiom that explains it, then recover and keep checking. Covered: `if`, `while`, `loop`, `for`, `let mut`, assignment, `struct`, `impl`, method calls, `trait`, `?`, `lazy`, `force`, `codata`, `ctl`, `!`, `·`, boolean operators, `Ref`, fixed-width and float types.

#### Scenario: If is rejected with its idiom
- **WHEN** `qb check` reads `fn f(b: Bool) -> Nat { if b { 1 } else { 0 } }`
- **THEN** it reports at the `if` span: "Qbiq has no `if`. Use `match b { True => 1, False => 0 }`." and names the idiom "Branching without if"
- **AND** exits with a non-zero status

#### Scenario: Mutable binding is rejected with its idiom
- **WHEN** `qb check` reads `fn f() -> Nat { let mut x = 0; x = 1; x }`
- **THEN** it reports at the `mut` span that Qbiq has no mutable locals, suggests shadowing `let x = 0; let x = 1;` or an accumulator parameter, and names the idiom "Accumulators instead of mutable locals"

#### Scenario: Checking continues after a teaching error
- **GIVEN** a file whose first function uses `while` and whose second function has a type error
- **WHEN** `qb check` runs
- **THEN** both the teaching error and the type error are reported

### Requirement: Operators
The operator set SHALL be exactly `==` (path type), `+`, `*`, `/\`, `\/` and `~`, plus `->`, `:`, `/` before a row, `=>` in arms and `$` (splice, only inside tactic arguments). `a + b` SHALL desugar to `add(a, b)` and `a * b` to `mul(a, b)` by ordinary name lookup. Precedence from tightest: `~`, `/\`, `\/`, `*`, `+`, `==`; binary operators associate left. There SHALL be no boolean equality operator.

#### Scenario: Plus resolves by name
- **GIVEN** a file with `fn add(a: Nat, b: Nat) -> Nat { … }` in scope
- **WHEN** `fn f(n: Nat) -> Nat { n + 1 }` is checked
- **THEN** the elaborated core term is `add(n, 1)`
- **AND** with no `add` in scope the error is "no `add` in scope for `+`"

#### Scenario: Interval operators next to closures
- **WHEN** the expression `|i| p(~i /\ j)` is parsed
- **THEN** it is a path abstraction over `i` whose body applies `p` to `(~i) /\ j`

#### Scenario: Double equals is a path type
- **WHEN** `fn sym<A: Type, a: A, b: A>(p: a == b) -> b == a { |i| p(~i) }` is elaborated
- **THEN** the parameter type is `Path<A>(a, b)` and the result type is `Path<A>(b, a)`
- **AND** `match eq(x, y) { True => …, False => … }` is the only way to branch on equality of values

### Requirement: Cubical syntax
The surface SHALL provide the interval `I` with `i0`, `i1`, `/\`, `\/` and `~`; path abstraction `|i| e` and application `p(r)`; `PathP<|i| A(i)>(a, b)`; systems `{ φ => u, … }` whose faces are interval terms; `transp(|i| A(i), φ, a)`; `hcomp(a0) { φ => |j| u }`; and `Glue<A> { φ => (T, e) }`, `glue` and `unglue`. `transport` and `comp` SHALL be library functions.

#### Scenario: Symmetry reverses with tilde
- **WHEN** `fn sym<A: Type, a: A, b: A>(p: a == b) -> b == a { |i| p(~i) }` is checked
- **THEN** it is accepted
- **AND** `|i| p(!i)` is rejected with a teaching error pointing to `~`

#### Scenario: Boundary arms are interval terms
- **GIVEN**
  ```qb
  enum Circle { Base, Loop(i: I) { ~i => Base, i => Base } }
  ```
- **WHEN** the file is checked
- **THEN** `Loop` is a path constructor with boundary `Base` at `i0` and `i1`
- **AND** the old face syntax `i == i0 => Base` is rejected with an error that shows the interval-term form

### Requirement: Holes
The surface SHALL provide two kinds of hole: `_`, which the elaborator must solve by unification (an unsolved `_` is an error), and `?name`, a named goal that is never an error by itself: the checker reports its expected type and local context and keeps checking the rest of the file.

#### Scenario: Named hole reports its goal
- **GIVEN** `theorem plus_zero(n: Nat) -> n + 0 == n { ?goal }`
- **WHEN** `qb check` runs
- **THEN** it reports goal `?goal : n + 0 == n` with context `n : Nat`
- **AND** continues to check later declarations in the file
- **AND** exits with a status that marks the file as incomplete, not as ill-typed
