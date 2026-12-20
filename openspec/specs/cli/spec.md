# cli Specification

## Purpose
The `qb` command-line tool (crate `qb-cli`) and the user-facing output of the checker: the commands `qb check`, `qb run` and `qb norm`, how named holes report their goals, how diagnostics print core types back in surface syntax, and how golden tests drive the test suite. There is no REPL in v1. Commands arrive with the milestones that need them (M1 for `check`, M2 for `norm`, M4 for `run`). It realizes ADR 0022 (the `qb` name) and the minimal-surface principle of ADR 0012, whose teaching errors it prints.

## Requirements

### Requirement: Commands
`qb` SHALL provide exactly three commands: `qb check <file.qb>…` type-checks files and reports diagnostics and goals; `qb run <file.qb>` checks the file and then runs its `main` with the runtime driver; `qb norm <file.qb> <expr>` checks the file and prints the normal form of `<expr>` in its scope. Exit status SHALL be 0 on success, 1 on errors, and 2 when the only problems are unsolved `?name` holes.

#### Scenario: Check reports success
- **GIVEN** a well-typed file `ok.qb` with no holes
- **WHEN** `qb check ok.qb` runs
- **THEN** it prints nothing on standard output, reports the number of checked declarations on standard error, and exits with status 0

### Requirement: Goal reporting
For every `?name` hole, `qb check` SHALL print the hole's name, its span, its expected type and its local context (each variable with its type), in source order, after the file's other diagnostics. Unsolved holes SHALL NOT stop checking of later declarations.

#### Scenario: Holes are listed with context
- **GIVEN** `theorem t(n: Nat, p: n == 0) -> 0 == n { ?sym }`
- **WHEN** `qb check` runs
- **THEN** it prints `?sym : 0 == n` with context `n : Nat` and `p : n == 0`, and exits with status 2

### Requirement: Re-sugared diagnostics
Every diagnostic SHALL show labelled source spans and print core types and terms back in surface syntax: `Path<A>(a, b)` as `a == b`, `Comp ε A` as `A / ε`, rows as `{State<Nat>, Exn<String> | e}`, `bind` chains as `let` blocks, `add(a, b)` as `a + b`, interval terms with `/\ \/ ~`, and natural-number successor chains as decimal literals. Type errors SHALL print the expected and actual types and the local context.

#### Scenario: Computation types print with a row
- **WHEN** a type error involves the core type `Comp {State<Nat>} (Path<Nat>(add(n, 0), n))`
- **THEN** the diagnostic prints it as `n + 0 == n / {State<Nat>}`

### Requirement: Golden tests
The repository SHALL keep golden tests as `tests/golden/<name>.qb` with an expected `tests/golden/<name>.out` holding the standard output of `qb run`, the normal form from `qb norm`, or the diagnostic text of `qb check`, selected by a header comment `// golden: run | norm <expr> | check`. The test runner SHALL compare output byte for byte and print a diff on mismatch.

#### Scenario: Golden output matches
- **GIVEN** `tests/golden/hello.qb` with header `// golden: run` and `tests/golden/hello.out` containing `hello, world`
- **WHEN** the golden test runner runs
- **THEN** the test passes, and it fails with a diff if the program prints anything else
