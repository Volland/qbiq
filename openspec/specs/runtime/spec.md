# runtime Specification

## Purpose
The `qb-rt` runtime driver that runs Qbiq programs: a loop over a computation tree produced by the core evaluator, which performs the only three primitive operations (`IO::print`, `IO::read_line`, `Div::later`) and continues. User effects are already eliminated by handlers in the evaluator, so the driver is small and the only place where a program can diverge. It is delivered in milestone M4 and benchmarked in M10. It realizes ADR 0008 (`Div` as a delay operation; the evaluator is total) and ADR 0017 (no `Heap` and no `Ref`), and shares one evaluator with the checker so that runtime transport is correct by construction.

## Requirements

### Requirement: Driver loop
The driver SHALL evaluate `main` with the core evaluator to a `Comp` tree and loop: on `ret(v)` it stops with `v`; on `op(prim, args, k)` it performs the primitive operation and continues with `k(result)`. The evaluator used by the driver SHALL be the same evaluator used by conversion checking. Any operation node of a non-primitive effect reaching the driver SHALL be impossible for a well-typed `main`.

#### Scenario: Hello world runs
- **GIVEN** `hello.qb`:
  ```qb
  use std::io;
  fn main() -> () / {IO} { IO::print("hello, world\n") }
  ```
- **WHEN** `qb run hello.qb` is executed
- **THEN** it prints `hello, world` and exits with status 0

### Requirement: Primitive operations
The driver SHALL implement exactly: `IO::print(s)` writes `s` to standard output without adding a newline; `IO::read_line()` reads one line from standard input without its terminating newline (empty string at end of input); `Div::later()` does nothing and returns `()`. There SHALL be no file, network, time, randomness or heap operations in v1.

#### Scenario: Read line echoes
- **GIVEN** `fn main() -> () / {IO} { let s = IO::read_line(); IO::print(concat(s, "\n")) }`
- **WHEN** `qb run` is executed with standard input `abc\n`
- **THEN** it prints `abc` followed by a newline

### Requirement: Main entry point
A runnable file SHALL define `fn main() -> () / ε` where `ε` is a sub-row of `{IO, Div}`. User effects in `main`'s row are an error: they must be handled inside `main`. Uncaught user exceptions are the program's own `Exn` handler.

#### Scenario: Main with a wider row is rejected
- **WHEN** `qb run` is given `fn main() -> () / {IO, State<Nat>} { … }`
- **THEN** it is rejected with "`main` may only use `IO` and `Div`; handle `State<Nat>` inside `main`"

### Requirement: Divergence only in the driver
Every non-structural recursive call (in a function with `Div` in its row) SHALL be preceded by a `Div::later()` node, so the evaluator always reaches a node in finitely many steps and only the driver loop can run forever. The driver SHALL handle `later` inline without allocating beyond the node itself.

#### Scenario: Collatz runs as delay steps
- **GIVEN**
  ```qb
  fn collatz(n: Nat, steps: Nat) -> Nat / {Div} {
      match n {
          1 => steps,
          _ => collatz(next(n), steps + 1),
      }
  }
  fn main() -> () / {IO, Div} { IO::print(show(collatz(27, 0))) }
  ```
- **WHEN** `qb run` is executed
- **THEN** it prints `111`
- **AND** `qb check` of the same file terminates, with each recursive call visible as a `later` node in `qb norm` output
