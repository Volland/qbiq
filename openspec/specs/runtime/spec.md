# runtime Specification

## Purpose
The `qb-rt` runtime driver that runs Qbiq programs: a loop over a computation tree produced by the core evaluator, which performs the only three primitive operations (`IO.print`, `IO.read_line`, `Div.later`) and continues. User effects are already eliminated by handlers in the evaluator, so the driver is small and the only place where a program can diverge. It is delivered in milestone M4 and benchmarked in M10. It realizes ADR 0008 (`Div` as a delay operation; the evaluator is total), ADR 0017 (no `Heap` and no `Ref`) and ADR 0032 (memory belongs to the runtime: reference counting, freed as the driver steps), and shares one evaluator with the checker so that runtime transport is correct by construction. Its examples use the Lean-shaped ASCII syntax of ADR 0027, built-in forms only.

## Requirements

### Requirement: Driver loop
The driver SHALL evaluate `main` with the core evaluator to an `Eff` tree and loop: on `ret v` it stops with `v`; on `op prim args k` it performs the primitive operation and continues with `k result`. The evaluator used by the driver SHALL be the same evaluator used by conversion checking. Any operation node of a non-primitive effect reaching the driver SHALL be impossible for a well-typed `main`.

#### Scenario: Hello world runs
- **GIVEN** `hello.qb`:
  ```qb
  import std.io

  def main () : Eff {IO} Unit := IO.print "hello, world\n"
  ```
- **WHEN** `qb run hello.qb` is executed
- **THEN** it prints `hello, world` and exits with status 0

### Requirement: Primitive operations
The driver SHALL implement exactly: `IO.print s` writes `s` to standard output as UTF-8 without adding a newline, writing U+FFFD for any code that is not a Unicode scalar value; `IO.read_line ()` reads one line from standard input without its terminating newline (empty string at end of input) and decodes invalid UTF-8 to U+FFFD; `Div.later ()` does nothing and returns `()`. There SHALL be no file, network, time, randomness or heap operations in v1.

#### Scenario: Read line echoes
- **GIVEN**
  ```qb
  def main () : Eff {IO} Unit :=
    let s := IO.read_line ()
    IO.print (concat s "\n")
  ```
- **WHEN** `qb run` is executed with standard input `abc\n`
- **THEN** it prints `abc` followed by a newline

### Requirement: Main entry point
A runnable file SHALL define `def main () : Eff ε Unit` where `ε` is a sub-row of `{IO, Div}`. User effects in `main`'s row are an error: they must be handled inside `main`. Uncaught user exceptions are the program's own `Exn` handler.

#### Scenario: Main with a wider row is rejected
- **WHEN** `qb run` is given `def main () : Eff {IO, State Nat} Unit := …`
- **THEN** it is rejected with "`main` may only use `IO` and `Div`; handle `State Nat` inside `main`"

### Requirement: Divergence only in the driver
Every function in a non-structurally-terminating group SHALL have immediate return type `Eff ε R` with `Div` in `ε` and its body entry wrapped in a `Div.later ()` node, so every call (direct, mutual or higher-order) reaches a node in weak-head normal form in finitely many steps and only the driver loop can run forever. The driver SHALL handle `later` inline without allocating beyond the node itself. The driver is the only consumer that forces `later` continuations; the evaluator and conversion never do.

#### Scenario: Collatz runs as delay steps
- **GIVEN**
  ```qb
  def collatz (n : Nat) (steps : Nat) : Eff {Div} Nat :=
    match n with
    | 1 => steps
    | _ => collatz (next n) (steps + 1)

  def main () : Eff {IO, Div} Unit := IO.print (show (collatz 27 0))
  ```
- **WHEN** `qb run` is executed
- **THEN** it prints `111`
- **AND** `qb check` of the same file terminates, with each recursive call visible as a `later` node in `qb norm` output

### Requirement: Memory reclamation
No surface form, effect or kernel rule SHALL mention memory, and running out of memory SHALL be reported as resource exhaustion, never as a value or an effect. `qb-core` SHALL allocate values through one internal interface, implemented in v1 by reference counting, and SHALL free a value when its last reference is dropped. Values SHALL be acyclic. Dropping a value SHALL be iterative, so its depth never overflows the native stack. The driver SHALL keep no reference to a node after it has stepped past it, so a program whose live data is bounded SHALL run in bounded memory however many steps it takes.

#### Scenario: Unbounded loop runs in bounded memory
- **GIVEN** `echo.qb`:
  ```qb
  def echo () : Eff {IO, Div} Unit :=
    let s := IO.read_line ()
    match string_eq s "" with
    | true => ()
    | false =>
      IO.print (concat s "\n")
      echo ()

  def main () : Eff {IO, Div} Unit := echo ()
  ```
- **WHEN** `qb run echo.qb` is executed on 1,000,000 lines of `abc` followed by end of input, with its resident memory capped at 64 MiB
- **THEN** it prints the 1,000,000 lines and exits with status 0
- **AND** the same run on 10,000 lines reaches a peak resident memory within 10% of the 1,000,000-line run

#### Scenario: Deep values are freed without stack overflow
- **GIVEN** `def main () : Eff {IO} Unit := IO.print (show 1000000)`, whose literal is a unary `Nat` of 1,000,000 `succ` nodes
- **WHEN** `qb run` is executed with the default native stack size
- **THEN** it prints `1000000` and exits with status 0, having freed the value without overflowing the stack
