---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Sugar lives in std as macros

## Context and Problem Statement

[ADR 0012](0012-minimal-surface-language.md) cut `if`, loops, `?`, Boolean and comparison operators, `struct` and more, and taught an idiom for each. Three reviews found that two kinds of cut had been mixed together:

- **Kernel cuts** remove real machinery: `Heap`/`Ref` (an arena, Landin's knot, sharing under multi-shot `resume`), `Lazy` (Kan rules, breaks multi-shot), codata (a productivity checker), floats (non-reflexive equality), mutable locals (escape analysis).
- **Surface cuts** remove nothing from the kernel: `if`, `&&`, `<`, `!=`, `?`, `struct`, `for` each rewrite into `match` and calls. The parser had to recognise each anyway to give its teaching error, and users paid on every line (`and(lt(a, b), not(eq(c, d)))`). `and(a, b)` also evaluates both arguments, so it is not even a correct replacement for `&&`.

With macros ([ADR 0028](0028-homoiconic-extensible-grammar.md)), the surface cuts can come back as library code without touching the core.

## Considered Options

<option id="std-macros" outcome="chosen">

**Every surface convenience is a `Macro`-tier `std` macro; the kernel cuts stay.** `std` ships four groups in v1, each with one spelling:

| Group | Syntax | Expands to |
|---|---|---|
| Branching and logic | `if c then a else b`, `a && b`, `a \|\| b`, `!b` | `match` on `Bool`; `&&` and `\|\|` short-circuit |
| Comparison and arithmetic | `==`, `!=`, `<`, `<=`, `>`, `>=`, `-`, `/`, `%` | calls by name (`beq`, `lt`, `sub`, `div`, `mod`, …) through instances |
| Records | `structure S where f : A …`, `{ f := v }`, `{ s with f := v }` | a one-constructor `inductive` with named fields, its constructor, and a rebuild |
| Errors and iteration | `e?`, `for x in xs do body` | a `match` that raises through `Exn`; a call of the `std` fold `for_each` |

`+` and `*` stay built in (resolved by name to `add` and `mul`), because the M1–M4 gate examples need them before macros arrive in M4b. The kernel cuts keep their teaching errors, now given by `std` macros (for `while`, `loop`, `mut`, `lazy`, `force`, `codata`) or by the parser (Rust and Unicode spellings). The idioms page keeps an idiom for each kernel cut and documents the sugar as `std` code.

- motivated_by:: [[principles#Minimal language]] {weight: primary, note: "the core stays minimal; sugar is library code"}
- motivated_by:: [[principles#Teach every cut]]
- motivated_by:: [[adr:0028]]
- motivated_by:: [[adr:0029]]
- shapes:: [[openspec:macros#Std sugar]]
- shapes:: [[openspec:macros#Std sugar#If expands to match]]
- shapes:: [[openspec:macros#Std sugar#And short-circuits]]
- shapes:: [[openspec:surface-syntax#Control flow is recursion and match]]
- shapes:: [[openspec:surface-syntax#Teaching errors for cut features]]

</option>

<option id="keep-cuts" outcome="rejected">

**Keep the surface cuts of ADR 0012.** Purest, but it costs users on every line and saves no kernel work. With macros available, it also leaves the parser recognising constructs only to reject them.

</option>

<option id="builtin-sugar" outcome="rejected">

**Build the sugar into the parser and elaborator.** It works, but it puts the sugar back in the language, against the minimal-language principle, when `std` can carry it.

</option>

## Decision Outcome

Chosen option: "std-macros". The kernel and the built-in grammar stay as small as ADR 0012 wanted; the sugar the reviews asked for comes back as library code.

### Consequences

<consequence kind="good">

`&&` short-circuits, comparisons read normally, and records can be updated. None of this touches the kernel or its Kan rules.

</consequence>

<consequence kind="bad">

Gate examples for M1–M4 must use only built-in syntax (`match`, `+`, `*`), because `std` sugar arrives in M4b.

</consequence>

<consequence kind="risk">

Diagnostics inside expanded sugar must point at the user's source. Every `std` sugar macro registers an unexpander, and golden tests check that errors in `if` arms point at the arm.

</consequence>

## More Information

Amends [0012. Minimal surface: recursion and match only](0012-minimal-surface-language.md): its kernel cuts stand; its surface cuts move to `std`.

Decided in the syntax brainstorm of 2026-12-20 (all four groups). Keeping `+` and `*` built in, and giving kernel cuts their teaching errors through `std` macros, were proposed during the brainstorm and not objected to. Milestone: M4b Macros and std sugar.
