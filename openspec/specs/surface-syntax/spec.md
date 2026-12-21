# surface-syntax Specification

## Purpose
The built-in surface syntax of Qbiq: the tokens, layout, declarations, application and binder forms, built-in operators and cubical notation that `qb-syntax` parses from `.qb` files into `Syntax` trees. The surface is Lean 4-shaped and ASCII-only, with one spelling per concept in the built-in grammar and in `std`. The built-in grammar holds only what the core needs; every other convenience (`if`, `&&`, comparisons, records, `?`, `for`) is `std` syntax defined with the macro system of the `macros` capability. It is delivered in milestone M1 on the extensible parser framework. It realizes ADR 0027 (Lean-shaped ASCII syntax), ADR 0028 (homoiconic extensible grammar), ADR 0030 (sugar lives in std), ADR 0017 (no `Heap`/`Ref` syntax) and ADR 0022 (the name Qbiq and the `.qb` extension). Code examples in accepted ADRs 0002–0022 use the earlier Rust-shaped syntax; where they differ from this capability, this capability wins.

## Requirements

### Requirement: Lexical structure
The lexer SHALL read UTF-8 `.qb` files in which every character outside string literals and comments is ASCII. Tokens SHALL be ASCII identifiers (`[A-Za-z_][A-Za-z0-9_']*`, with `.` joining namespace parts), decimal natural-number literals, string literals with `\n`, `\t`, `\\` and `\"` escapes and no interpolation, `--` line comments and nested `/- -/` block comments. There SHALL be no character, float or width-suffixed literal tokens. Keywords of the built-in grammar SHALL be reserved; tokens that `std` syntax declarations add (such as `if` or `&&`) SHALL be reserved only where those declarations are imported. A non-ASCII character outside a string or comment SHALL be a lexical error that names its ASCII spelling when it has one.

#### Scenario: Cut keywords are recognised
- **GIVEN** a file that imports `std` and contains `def f (x : Nat) : Nat := while x do x`
- **WHEN** `qb check` reads it
- **THEN** `while` is read as the `std` token `while`, not as an identifier
- **AND** the `std` macro for `while` reports the teaching error for loops, not "unknown identifier `while`"

#### Scenario: Comments
- **GIVEN** a file with `-- line`, `/- block /- nested -/ still block -/` and `/-- not a doc comment -/`
- **WHEN** the file is lexed
- **THEN** all three are comments; no token is produced for them, and each is kept as trivia on the neighbouring token of the `Syntax` tree

#### Scenario: Active keyword set
- **WHEN** the lexer reads each of `def theorem inductive effect instance mutual import open where with fun match handle return resume let by Type Outer I i0 i1 PathP Partial Sub inS outS transp hcomp Glue glue unglue Eff Row TypeRow Level max declare_syntax_cat syntax macro macro_rules elab_rules`
- **THEN** each is a keyword of the built-in grammar, never an identifier

#### Scenario: Unicode operator is rejected with its ASCII spelling
- **WHEN** `qb check` reads `def id (A : Type) : A → A := λ x => x`
- **THEN** it reports at `→` "Qbiq source is ASCII; write `->`" and at `λ` "write `fun`"

### Requirement: Layout
Blocks SHALL be delimited by indentation as in Lean 4, with no braces or semicolons for blocks. The body after `:=`, and the blocks after `where`, `with` and `by`, SHALL consist of the following lines indented further than the line that opened them. Items of one block SHALL start at the same column; `;` MAY separate items on one line. Alternatives of `match`, `handle` and `inductive` SHALL each start with `|`.

#### Scenario: Nested match and handle blocks
- **GIVEN**
  ```qb
  def f (b : Bool) (c : Bool) : Nat :=
    match b with
    | true =>
      match c with
      | true => 1
      | false => 2
    | false => 3
  ```
- **WHEN** the file is parsed
- **THEN** the inner `match` has two alternatives and the outer `match` has two
- **AND** moving `| false => 3` to the inner column makes it an alternative of the inner `match`

### Requirement: Declarations
A `.qb` file SHALL consist of `import` and `open` commands followed by top-level commands, all public, one namespace per file named by its path. The module import graph SHALL be acyclic; ambiguous unqualified names from multiple `open` commands SHALL be reported as an error requiring qualification (`Module.name`). Commands SHALL be parsed and elaborated sequentially top-down so a `syntax` or `macro_rules` command takes effect on the next command. The built-in commands SHALL be `def`, `theorem`, `mutual` (a layout-delimited block of mutually recursive `def`s), `inductive`, `effect`, `instance` and the macro commands of the `macros` capability. A definition SHALL be written `def name binders : R := body`, where binders are explicit `(x : A)`, implicit `{A : Type}`, instance `[Add A]` and the unit parameter `()`; an omitted `Eff` in `R` means pure and total. A parameterised `inductive` MAY carry an optional result sort annotation (`: Type u` or `: Outer u`, without indices) before `where`. `theorem` SHALL be a pure, total `def`. The only attribute SHALL be `@[opaque]`. `structure` is `std` syntax (see the `macros` capability).

#### Scenario: Single-constructor enum with named fields
- **GIVEN**
  ```qb
  inductive Equiv {u : Level} (A : Type u) (B : Type u) where
    | mk (to_fun : A -> B) (is_equiv : IsEquiv to_fun)
  ```
- **WHEN** the file is parsed and checked
- **THEN** the declaration is accepted with projections `Equiv.to_fun` and `Equiv.is_equiv`, written `e.to_fun` and `e.is_equiv`
- **AND** `std`'s `structure Equiv … where to_fun : A -> B; is_equiv : IsEquiv to_fun` expands to the same declaration

#### Scenario: Effect declaration
- **GIVEN**
  ```qb
  effect State (S : Type) where
    get : Unit -> S
    put : S -> Unit
  ```
- **WHEN** the file is parsed
- **THEN** an effect `State` with parameter `S` and operations `State.get` and `State.put` is produced
- **AND** an operation written `ctl flip : Unit -> Bool` is rejected with the teaching error that says every operation is an ordinary signature

#### Scenario: Enum constructor forms
- **WHEN** an `inductive` declares a constructor with fields `| c (a : A) (b : B)`, with fields that depend on earlier ones `| c (a : A) (b : B a)`, with an unnamed field `| c (_ : A)`, or a path constructor `| c (i : I) [phi => u, …]`
- **THEN** each form is accepted
- **AND** on a single-constructor type every named field gives a projection (`x.a`), and every field, named or not, is reachable by `match`
- **AND** a constructor whose result type has indices, `| nil : Vect A 0`, is rejected until milestone v1.1

#### Scenario: Theorems are transparent by default
- **GIVEN** `theorem t : Nat := 3` and `@[opaque] theorem u : Nat := 3`
- **WHEN** conversion compares `t` with `3` and `u` with `3`
- **THEN** `t` is convertible with `3` and `u` is not

#### Scenario: Unknown attribute is rejected
- **WHEN** `@[inline] def f : Nat := 0` is checked
- **THEN** it is rejected with "unknown attribute; Qbiq has only `@[opaque]`"

### Requirement: Application and binders
Application SHALL be juxtaposition, `f a b`, for type and value arguments alike, associating left. An implicit or level or row parameter MAY be given by name, `f (A := Nat) (e := {IO})`; there SHALL be no turbofish and no positional explicit-implicit form. Function types SHALL be `A -> B` and `(x : A) -> B x`. Lambdas SHALL be `fun x => e`, `fun (x : A) => e` and `fun () => e`, and the same form abstracts over an interval variable. Pairs SHALL be `(a, b)`, product types `(A, B)` (told apart by the expected type), dependent pair types `(x : A ** B x)` with values `(a ** b)`, and projections `p.1` and `p.2`. Named fields SHALL be projected with `e.field`. Type ascription SHALL be written `(e : T)`. A bare constructor name SHALL resolve against the expected type, in terms and in patterns, so a name that is a constructor of the scrutinee's type is always that constructor. A variable pattern that makes a later alternative unreachable SHALL be an error. Universes SHALL be written `Type u` and `Outer u` (with level expressions `0`, `u`, `u + 1`, `max u v`), with bare `Type` meaning `Type 0` and bare `Outer` meaning `Outer 0`. Effectful types SHALL be written `Eff {row} A`, with rows `{L1 a, L2 b | e}` and row kinds `Row u` / `TypeRow u` (bare `Row` = `Row 0`, bare `TypeRow` = `TypeRow 0`).

#### Scenario: One application form for types and values
- **GIVEN** `def Vect (A : Type) (n : Nat) : Type := match n with | zero => Unit | succ m => (A, Vect A m)`
- **WHEN** `def v : Vect Bool 2 := (true, (false, ()))` is checked
- **THEN** it is accepted, `Vect Bool 2` being ordinary application

#### Scenario: Implicit given by name
- **GIVEN** `def replicate {A : Type} (n : Nat) (a : A) : List A`
- **WHEN** `replicate (A := Bool) 2 true` is checked
- **THEN** it elaborates to `replicate Bool 2 true` with no metavariables left
- **AND** `replicate::<Bool>(2, true)` is rejected with the teaching error for Rust spellings

#### Scenario: Bare constructor names resolve against the type
- **WHEN** `def f (b : Bool) : Nat := match b with | true => 0 | false => 1` is checked
- **THEN** `true` and `false` are the constructors of `Bool`, with no import or qualification
- **AND** `match b with | flase => 0 | true => 1` is rejected: "`flase` binds a variable, so the alternative for `true` is unreachable; did you mean `false`?"

### Requirement: Control flow is recursion and match
After macro expansion, control flow SHALL be only `match` and recursion. The built-in expression forms SHALL be variables, natural-number and string literals, `()`, application (including named implicits `f (A := T)`), type ascription `(e : T)`, `fun`, blocks of `let x := e` or `let x : T := e` items ending in an expression, `match … with`, `handle … with` with `resume`, `by` tactic blocks, pairs and projections (`e.1`, `e.2`, `e.field`), path abstraction and application, the cubical primitives, holes, quotations and the built-in operators. There SHALL be no built-in `if`, loops, `break`, early `return`, assignment or method calls. Inside a block, a non-final item that is not a `let` SHALL have type `Unit` (or `Eff ε Unit`, sequenced by the effect translation).

#### Scenario: Match replaces if
- **GIVEN**
  ```qb
  def max (a b : Nat) : Nat :=
    match le a b with
    | true => b
    | false => a
  ```
- **WHEN** `qb check` runs without importing `std`'s sugar
- **THEN** the function is accepted
- **AND** with `std` imported, `if le a b then b else a` expands to this `match` (see the `macros` capability)

#### Scenario: Recursion replaces a loop
- **GIVEN**
  ```qb
  def sum (xs : List Nat) : Nat :=
    match xs with
    | nil => 0
    | cons x rest => x + sum rest
  ```
- **WHEN** `qb check` runs
- **THEN** the function is accepted as pure and total
- **AND** `std`'s `for x in xs do …` expands to a call of the recursive `for_each`, never to a loop

#### Scenario: Sequenced items must be unit
- **WHEN** a block contains the items `let x := 1`, `f x` and `x`, where `f x : Nat`
- **THEN** it is rejected with "only a `let` or an expression of type `Unit` may be followed by another item"

### Requirement: Teaching errors for cut features
For every construct cut from the language the checker SHALL report one teaching error at its span that names the construct, gives the Qbiq replacement with a code fragment and names the idiom that explains it, then recover and keep checking. The parser SHALL give the teaching errors for Rust spellings (`fn`, `enum`, `struct` as a keyword, `impl`, `trait`, `|x|` closures, turbofish `::<`, `let mut`, `#[…]` attributes) and for non-ASCII operators. `std` macros SHALL give the teaching errors for the kernel cuts: `while`, `loop`, `mut` (outside `let mut`), `lazy`, `force`, `codata`, `Ref`, and fixed-width and float type names.

#### Scenario: While is rejected with its idiom
- **WHEN** `qb check` reads `def f (b : Bool) : Nat := while b do 0` with `std` imported
- **THEN** it reports at the `while` span: "Qbiq has no loops. Write a recursive `def`; add `Eff {Div}` if it may not terminate." and names the idiom "Loops as recursion"
- **AND** exits with a non-zero status

#### Scenario: Mutable binding is rejected with its idiom
- **WHEN** `qb check` reads `def f : Nat := let mut x := 0; x`
- **THEN** it reports at the `mut` span that Qbiq has no mutable locals, suggests shadowing `let x := 0` then `let x := 1`, or an accumulator parameter, and names the idiom "Accumulators instead of mutable locals"

#### Scenario: Rust spellings are taught
- **WHEN** `qb check` reads `fn id<A: Type>(x: A) -> A { x }`
- **THEN** it reports one teaching error at `fn`: "Qbiq is Lean-shaped. Write `def id {A : Type} (x : A) : A := x`." and keeps checking the rest of the file

#### Scenario: Checking continues after a teaching error
- **GIVEN** a file whose first definition uses `while` and whose second definition has a type error
- **WHEN** `qb check` runs
- **THEN** both the teaching error and the type error are reported

### Requirement: Operators
The built-in operators SHALL be exactly `=` (path type), `+` and `*` (resolved by name to `add` and `mul`), and the interval operators `/\`, `\/` and `~`, plus the punctuation `->`, `:`, `:=`, `=>`, `|`, `**`, `.` and `$` (splice, only inside quotations). Precedence on the Lean 4 numeric scale (used by `syntax` declarations) from tightest: application (1024, left), `~` (85, prefix), `/\` (80, left), `\/` (75, left), `*` (70, left), `+` (65, left), `=` (50, non-associative), `->` (25, right). Every other operator SHALL be `std` syntax (with `||` at 30, `&&` at 35, `== != < <= > >=` at 50, binary `-` at 65, `/` and `%` at 70, `!` at 85, and postfix `e?` attaching without preceding whitespace, distinct from `?name` holes). `==` SHALL be Boolean equality, defined in `std`, never the path type.

#### Scenario: Plus resolves by name
- **GIVEN** a file with `def add (a b : Nat) : Nat := …` in scope
- **WHEN** `def f (n : Nat) : Nat := n + 1` is checked
- **THEN** the elaborated core term is `add n 1`
- **AND** with no `add` in scope the error is "no `add` in scope for `+`"

#### Scenario: Interval operators next to closures
- **WHEN** the expression `fun i => p (~i /\ j)` is parsed
- **THEN** it is an abstraction over `i` whose body applies `p` to `(~i) /\ j`

#### Scenario: Single equals is a path type
- **WHEN** `def sym {A : Type} {a b : A} (p : a = b) : b = a := fun i => p (~i)` is elaborated
- **THEN** the parameter type is the path type `Path A a b` and the result type is `Path A b a`
- **AND** `a == b` with `std` imported is the Boolean `beq a b`, and `match a == b with | true => … | false => …` branches on it

### Requirement: Cubical syntax
The surface SHALL provide the interval `I` with `i0`, `i1`, `/\`, `\/` and `~`; `Partial phi A`, `Sub A phi u`, `inS e` and `outS e`; path abstraction `fun i => e` and application `p r`; `PathP (fun i => A i) a b`; systems `[phi => u, …]` (parsed by their `=>` arms; bare `[]` in `term` position is `std`'s empty list, while an empty system in `hcomp`/`Glue` uses `[i0 => …]` or system position) whose faces are interval terms; `transp (fun i => A i) phi a`; `hcomp a0 [phi => fun j => u]`; and `Glue A [phi => (T, e)]`, `glue` and `unglue`. `Path`, `transport`, `comp`, `trans`, `sym` and `refl` SHALL be `std` definitions.

#### Scenario: Symmetry reverses with tilde
- **WHEN** `def sym {A : Type} {a b : A} (p : a = b) : b = a := fun i => p (~i)` is checked
- **THEN** it is accepted
- **AND** `fun i => p (!i)` is rejected with an error pointing to `~` (`!` is `std` Boolean negation, which does not apply to `I`)

#### Scenario: Boundary arms are interval terms
- **GIVEN**
  ```qb
  inductive Circle where
    | base
    | loop (i : I) [~i => base, i => base]
  ```
- **WHEN** the file is checked
- **THEN** `loop` is a path constructor with boundary `base` at `i0` and `i1`
- **AND** the old face syntax `i == i0 => base` is rejected with an error that shows the interval-term form

### Requirement: Holes
The surface SHALL provide two kinds of hole: `_`, which the elaborator must solve by unification (an unsolved `_` is an error), and `?name`, a named goal that is never an error by itself: the checker reports its expected type and local context and keeps checking the rest of the file.

#### Scenario: Named hole reports its goal
- **GIVEN** `theorem plus_zero (n : Nat) : n + 0 = n := ?goal`
- **WHEN** `qb check` runs
- **THEN** it reports goal `?goal : n + 0 = n` with context `n : Nat`
- **AND** continues to check later declarations in the file
- **AND** exits with a status that marks the file as incomplete, not as ill-typed
