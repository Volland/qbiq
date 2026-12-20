---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Homoiconic Syntax and a fully extensible grammar

## Context and Problem Statement

The owner asked whether Qbiq could be homoiconic, for three purposes: sugar that lives in `std` instead of the language, tactics and proof automation, and code as data for tools and AI agents. Full Lisp-style homoiconicity (S-expressions) would give up the Lean-shaped surface of [ADR 0027](0027-lean-shaped-ascii-syntax.md).

Lean 4 shows the other way: a rich surface that parses into one uniform `Syntax` tree, which is ordinary data in the language, with quotation, splicing and user macros. Qbiq already had half of this: [ADR 0019](0019-full-reflection-with-locally-nameless-terms.md) gives tactics a captured `Syntax` type and `$x` splicing.

## Considered Options

<option id="lean-extensible" outcome="chosen">

**Lean 4's design, ported in full and shipped in v1.**

- **`Syntax` is the homoiconic core.** Every parse produces a `Syntax` tree: a `std` inductive type of atoms, identifiers and nodes tagged by kind, each carrying its source position and its surrounding comments and spacing (Lean's trivia). Printing a `Syntax` tree that no macro has changed gives back the source byte for byte.
- **Syntax categories:** `term`, `command`, `tactic`, `pattern`, `row` and any category a library declares.
- **Grammar extension:** `syntax` declarations add productions with precedence to a category; `macro_rules` (and the shorthand `macro`) give them meaning by rewriting `Syntax`. A declaration is usable from the next command on, in the same file.
- **Quotation:** `` `(e) `` builds `term` syntax and `` `(cat| e) `` syntax of another category; `$x` splices, `$xs,*` splices a sequence.
- **Hygiene:** macro scopes, as in Ullrich and de Moura, so names a macro introduces never capture or are captured by the user's names.
- **Unexpanders:** a `syntax` declaration may register one, so diagnostics print expanded code back in its sugar.
- The built-in grammar shrinks to the forms the core needs. Everything else, `if` included, is `std` syntax ([ADR 0030](0030-sugar-lives-in-std.md)).

- motivated_by:: [[principles#Port, do not invent]] {weight: primary, note: "Ullrich and de Moura, Beyond Notations, IJCAR 2020"}
- motivated_by:: [[principles#Minimal language]] {note: "sugar leaves the language and goes to std"}
- motivated_by:: [[adr:0019]]
- shapes:: [[openspec:macros#Syntax trees]]
- shapes:: [[openspec:macros#Syntax trees#Unchanged syntax prints back identically]]
- shapes:: [[openspec:macros#Syntax categories and declarations]]
- shapes:: [[openspec:macros#Quotation and splicing]]
- shapes:: [[openspec:macros#Hygiene]]
- shapes:: [[openspec:macros#Hygiene#Macro names do not capture]]

</option>

<option id="fixed-grammar" outcome="rejected">

**A fixed grammar with open meaning:** the parser knows a fixed catalogue of forms, and only their meaning is a `std` macro. Any tool could parse any file without its imports. The owner chose full extensibility instead, accepting that parsing a file now needs its imports.

</option>

<option id="user-notation" outcome="rejected">

**Fixed grammar plus user infix and mixfix notation.** A middle ground with most of the parsing cost of full extensibility and less of its power.

</option>

<option id="s-expressions" outcome="rejected">

**S-expression surface (Lisp-style).** The purest homoiconicity, but it gives up the Lean-shaped surface.

</option>

## Decision Outcome

Chosen option: "lean-extensible", with everything in v1, because one mechanism serves all three purposes: `std` sugar, tactic syntax and code as data.

### Consequences

<consequence kind="good">

The language core stays minimal while users get the sugar: `if`, `&&` and records are library code that the kernel never sees.

</consequence>

<consequence kind="good">

Tactic notation, proof DSLs and user notations need no compiler change.

</consequence>

<consequence kind="bad">

The parser becomes a framework: syntax categories, a precedence parser over declared productions, backtracking, and layout checks. This is the largest addition to v1 since tactics.

</consequence>

<consequence kind="risk">

No tool can parse a Qbiq file without processing its imports. Tools get syntax trees from Qbiq itself, through the interactive server of [ADR 0031](0031-tool-access.md).

</consequence>

## More Information

Amends [0019. Full reflection with locally nameless terms](0019-full-reflection-with-locally-nameless-terms.md): `Syntax` is no longer opaque but the `std` inductive type above, and quotation joins `$x` splicing.

Decided in the syntax brainstorm of 2026-12-20 (purposes, full extensibility, everything in v1). Lossless trivia and same-file use were proposed during the brainstorm and not objected to. References: Ullrich and de Moura, *Beyond Notations: Hygienic Macro Expansion for Theorem Proving Languages* (IJCAR 2020); the Lean 4 sources (`Lean.Syntax`, `Lean.Parser`). Milestones: M1 Syntax (parser framework and built-in grammar), M4b Macros and std sugar (user syntax, macros and hygiene).
