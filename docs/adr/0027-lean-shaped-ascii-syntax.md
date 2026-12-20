---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Lean-shaped ASCII surface syntax

## Context and Problem Statement

v0.2 gave Qbiq a Rust look (`fn`, `<generics>`, `|closures|`, turbofish). The second design review found that the look fought the language:

- Types are values in a dependent language, but Rust separates type arguments `<…>` from value arguments `(…)`. The spec ended up with three spellings of application (`Vect<A>(n)`, `Vect<A>[n]`, `Fin(n)`) and turbofish (`f::<e = {IO}>`).
- `<` was taken by generics, which was part of why comparison operators were cut.
- `==` meant the path type, a trap for every Rust programmer.
- After the cuts, only `fn`, `let`, `enum`, `match`, `<>` and `|x|` were left of Rust. The semantics are Agda's and Koka's.

Qbiq already takes `theorem`, `by` tactic blocks, prenex universe levels, reflected-term tactics and instance arguments from Lean 4. Lean is the most used language that is both a proof assistant and a programming language.

## Considered Options

<option id="lean-ascii" outcome="chosen">

**Lean 4 syntax, in ASCII, with one spelling per concept in the core grammar and in `std`.**

- Declarations: `def`, `theorem`, `inductive`, `structure` (a `std` macro), `effect`, `instance`, `import`, `open`, attributes `@[opaque]`.
- Application is juxtaposition, `Vect A n`, for types and values alike. Implicit binders are `{A : Type}`, instance binders `[Add A]`, and an implicit is given by name, `f (e := {IO})`. There is no turbofish.
- Lambdas are `fun x => e`, also for path abstraction; the arrow is `->`; dependent functions are `(x : A) -> B x`.
- Blocks are layout-sensitive, as in Lean: `where`, `with`, `by` and `:=` bodies are delimited by indentation.
- **ASCII only** outside string literals and comments: `->`, `fun`, `/\`, `\/`, `~`. Editors may *display* Unicode by ligatures; files stay ASCII.
- `a = b` is the path type, `a == b` is Boolean equality (a `std` operator), and `:=` defines. Comments are `--` and nested `/- -/`.
- Pairs follow Idris: `(a, b)` is a pair and `(A, B)` the product type, told apart by the expected type; a dependent pair type is `(x : A ** B x)` with values `(a ** b)`; projections are `p.1` and `p.2`.
- Effectful types are written `Eff {row} A`, the core type under one name. `Comp` is renamed `Eff` in the core as well, and `CompT` becomes `EffT`. A missing `Eff` means pure and total.
- Constructors are lower-case (`zero`, `succ`, `true`, `none`). A bare name that is a constructor of the expected type is that constructor, in patterns and terms. A pattern variable may not share a name with a constructor of the scrutinee's type; that is an error, not a silent binding.
- Built in: the operators `=`, `+`, `*` (resolved by name to `add` and `mul`) and `/\ \/ ~`. Every other operator lives in `std` ([ADR 0030](0030-sugar-lives-in-std.md)).
- "One spelling" now binds the built-in grammar and `std`. User libraries may add any syntax ([ADR 0028](0028-homoiconic-extensible-grammar.md)).

- motivated_by:: [[principles#Minimal language]] {note: "one spelling, now scoped to the core grammar and std"}
- motivated_by:: [[principles#Port, do not invent]] {weight: primary, note: "Lean 4's surface, Idris's pairs"}
- motivated_by:: [[concepts#Computation type]]
- shapes:: [[openspec:surface-syntax#Lexical structure]]
- shapes:: [[openspec:surface-syntax#Layout]]
- shapes:: [[openspec:surface-syntax#Declarations]]
- shapes:: [[openspec:surface-syntax#Application and binders]]
- shapes:: [[openspec:surface-syntax#Operators]]
- shapes:: [[openspec:surface-syntax#Cubical syntax]]
- shapes:: [[openspec:surface-syntax#Teaching errors for cut features]]

</option>

<option id="rust-honest" outcome="rejected">

**Keep the Rust flavour and fix the collisions** (`()` for all application, `≡` for paths, no claim to be Rust-shaped). It is the cheapest change, but most of the awkwardness stays, and nothing about the proof side gets easier to read.

</option>

<option id="agda-unicode" outcome="rejected">

**Agda-style syntax** with mixfix operators and Unicode. Familiar to cubical users, but it has the heaviest parser and is the least approachable for programmers, and it conflicts with the ASCII decision.

</option>

<option id="unicode-source" outcome="rejected">

**Lean syntax with Unicode source** (`→`, `λ`, `∧`, `≡`). Reads like the papers, but it is hard to type, grep and generate reliably, which matters for the tools-and-AI goal of [ADR 0031](0031-tool-access.md).

</option>

## Decision Outcome

Chosen option: "lean-ascii", because it matches what the core already is (a dependent type theory with Lean-style proofs), removes every collision the Rust surface had, and keeps sources easy for tools and AI to read and write.

### Consequences

<consequence kind="good">

One application form; no turbofish; `=`/`==` stop colliding; `<` is free for comparison.

</consequence>

<consequence kind="good">

The core type has one name, `Eff`, so diagnostics print it as written and need no re-sugaring.

</consequence>

<consequence kind="bad">

Every code example in the specs, idioms and overview had to be rewritten. Accepted ADRs 0002–0022 keep their v0.2 code as history; where their code and the specs differ, the specs win.

</consequence>

<consequence kind="risk">

Layout-sensitive parsing needs position checks in the parser (Lean's `colGt`/`colEq`). Golden tests cover nested `match`, `handle` and `by` blocks.

</consequence>

## More Information

Supersedes the syntax parts of [0012. Minimal surface: recursion and match only](0012-minimal-surface-language.md) and [0014. Operators and faces as interval terms](0014-operators-and-faces-as-interval-terms.md). Amends [0013. Instance arguments](0013-instance-arguments.md) (written `[Add A]` and `instance`).

Decided in the syntax brainstorm of 2026-12-20: Lean 4 syntax, ASCII source, one spelling in core and `std`, and `Eff {row} A` were the owner's answers. `=`/`==`, the core rename to `Eff`, lower-case constructors, Idris-style pairs and layout were proposed during the brainstorm and not objected to. Milestone: M1 Syntax.
