# cli Specification

## Purpose
The `qb` command-line tool (crate `qb-cli`) and the user-facing output of the checker: the commands `qb check`, `qb run`, `qb norm`, `qb expand` and `qb server`, how named holes report their goals, how diagnostics print core types back in surface syntax, and how golden tests drive the test suite. There is no REPL in v1; the interactive server replaces interactive use, for editors and for tools and AI agents alike. Commands arrive with the milestones that need them (M1 for `check`, M2 for `norm`, M4 for `run`, M4b for `expand`, M9 for `server`). It realizes ADR 0022 (the `qb` name), ADR 0031 (tool access: `qb expand` and an interactive server) and the minimal-surface principle of ADR 0012, whose teaching errors it prints.

## Requirements

### Requirement: Commands
`qb` SHALL provide exactly five commands: `qb check [--meta-fuel N] <file.qb>…` type-checks files and reports diagnostics and goals; `qb run [--meta-fuel N] <file.qb>` checks the file and then runs its `main` with the runtime driver; `qb norm [--meta-fuel N] <file.qb> <expr>` checks the file and prints the normal form of `<expr>` in its scope; `qb expand [--meta-fuel N] <file.qb> [<decl>]` runs only `Macro`-tier expansion, with no type checking, and prints the result in built-in syntax (see Macro expansion); `qb server` runs the interactive server, speaking the Language Server Protocol over standard input and output plus Qbiq requests (see Interactive server). Exit status SHALL be 0 on success, 1 on errors, and 2 when the only problems are unsolved `?name` holes.

#### Scenario: Check reports success
- **GIVEN** a well-typed file `ok.qb` with no holes
- **WHEN** `qb check ok.qb` runs
- **THEN** it prints nothing on standard output, reports the number of checked declarations on standard error, and exits with status 0

### Requirement: Goal reporting
For every `?name` hole, `qb check` SHALL print the hole's name, its span, its expected type and its local context (each variable with its type), in source order, after the file's other diagnostics. Unsolved holes SHALL NOT stop checking of later declarations.

#### Scenario: Holes are listed with context
- **GIVEN** `theorem t (n : Nat) (p : n = 0) : 0 = n := ?sym`
- **WHEN** `qb check` runs
- **THEN** it prints `?sym : 0 = n` with context `n : Nat` and `p : n = 0`, and exits with status 2

### Requirement: Re-sugared diagnostics
Every diagnostic SHALL show labelled source spans and print core types and terms back in surface syntax, through the built-in notation and the unexpanders that `std` syntax registers: `Path A a b` as `a = b`, `Eff ε A` exactly as `Eff ε A` (the core type has the surface name, so no re-sugaring is needed), rows as `{State Nat, Exn String | e}`, `bind` chains as `let` blocks, `add a b` as `a + b`, interval terms with `/\ \/ ~`, natural-number successor chains as decimal literals, and a `match` on `Bool` produced by `if` as `if … then … else …`. Type errors SHALL print the expected and actual types and the local context.

#### Scenario: Computation types print with a row
- **WHEN** a type error involves the core type `Eff {State Nat} (Path Nat (add n 0) n)`
- **THEN** the diagnostic prints it as `Eff {State Nat} (n + 0 = n)`

### Requirement: Golden tests
The repository SHALL keep golden tests as `tests/golden/<name>.qb` with an expected `tests/golden/<name>.out` holding the standard output of `qb run`, `qb norm` or `qb expand`, or the diagnostic and goal text written to standard error by `qb check`, selected by a header comment `-- golden: run | norm <expr> | check | expand`. The test runner SHALL compare output byte for byte and print a diff on mismatch.

#### Scenario: Golden output matches
- **GIVEN** `tests/golden/hello.qb` with header `-- golden: run` and `tests/golden/hello.out` containing `hello, world`
- **WHEN** the golden test runner runs
- **THEN** the test passes, and it fails with a diff if the program prints anything else

### Requirement: Macro expansion
`qb expand <file.qb> [<decl>]` SHALL parse the file, processing its imports for their syntax and macros, run only `Macro`-tier expansion on every declaration of the file (or only on `<decl>`), and print the result in built-in syntax with no unexpanders applied. It SHALL NOT elaborate or type-check anything, so it SHALL work on files with type errors. Syntax that only `elab_rules` give meaning to SHALL be printed unexpanded. Parse errors and macro errors SHALL be reported as by `qb check`, with exit status 1.

#### Scenario: Expand shows std sugar expanded
- **GIVEN** a file that imports `std` and contains `def pick (a b : Bool) (x : Nat) : Nat := if a && b then x else 0` followed by the ill-typed `def bad : Nat := true`
- **WHEN** `qb expand` runs on the file
- **THEN** it prints `def pick (a b : Bool) (x : Nat) : Nat := match (match a with | true => b | false => false) with | true => x | false => 0`
- **AND** it prints `def bad : Nat := true` unchanged, reports no type error and exits with status 0

### Requirement: Interactive server
`qb server` SHALL be a long-running process that speaks the Language Server Protocol over standard input and output and, on the same connection, the Qbiq requests `qb/syntax` (the `Syntax` tree of a file or declaration), `qb/expand` (the same tree after `Macro`-tier expansion), `qb/goals` (the goals and local contexts at a position), `qb/elab` (the elaborated core term of a declaration, as a reflected `Term`) and `qb/try` (run a tactic or a term at a goal without changing the file). Results SHALL be JSON, and every response SHALL carry the protocol version, because the JSON forms of `Syntax` and `Term` are a public contract. The server SHALL re-check incrementally, declaration by declaration, re-checking a declaration only when its text or a declaration it depends on has changed.

#### Scenario: Goals at a position
- **GIVEN** an open file containing `theorem t (n : Nat) : n + 0 = n := ?g`
- **WHEN** a client sends a `qb/goals` request at the position of `?g`
- **THEN** the response is JSON with the protocol version and one goal, `?g` of type `n + 0 = n`, with context `n : Nat`
