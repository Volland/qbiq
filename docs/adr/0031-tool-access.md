---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Tool access: qb expand and an interactive server

## Context and Problem Statement

One reason for homoiconicity ([ADR 0028](0028-homoiconic-extensible-grammar.md)) is code as data for tools and AI agents: programs that generate, analyse and transform Qbiq code and proofs. Because the grammar is extensible, no outside tool can parse a Qbiq file without processing its imports, so tools need Qbiq itself to give them syntax trees, goals and terms. v0.2's CLI had only `check`, `run` and `norm`, and no REPL.

## Considered Options

<option id="expand-and-server" outcome="chosen">

**`qb expand` and `qb server` in v1.**

- `qb expand <file> [<decl>]` runs only `Macro`-tier expansion ([ADR 0029](0029-macro-and-elab-tiers.md)), with no type checking, and prints the result in built-in syntax.
- `qb server` is a long-running process that speaks the Language Server Protocol over standard input and output, plus Qbiq requests on the same connection:
  - `qb/syntax`: the `Syntax` tree of a file or declaration, as JSON;
  - `qb/expand`: the same, expanded;
  - `qb/goals`: the goals and local contexts at a position;
  - `qb/elab`: the elaborated core term of a declaration, as a reflected `Term`;
  - `qb/try`: run a tactic or a term at a goal without changing the file.

  It re-checks incrementally, declaration by declaration.
- There are no separate `qb parse` or `qb elab` commands; tools that need trees or terms use the server.

- motivated_by:: [[adr:0028]] {weight: primary, note: "parsing needs imports, so tools need Qbiq's own parser"}
- motivated_by:: [[adr:0029]]
- shapes:: [[openspec:cli#Commands]]
- shapes:: [[openspec:cli#Macro expansion]]
- shapes:: [[openspec:cli#Interactive server]]
- shapes:: [[openspec:cli#Interactive server#Goals at a position]]

</option>

<option id="parse-print-elab" outcome="rejected">

**One-shot `qb parse`, `qb print` and `qb elab --json` commands.** Simple to script, but each call re-processes all imports, and an agent working in a loop needs the incremental state a server keeps anyway.

</option>

## Decision Outcome

Chosen option: "expand-and-server", the owner's selection. `qb expand` covers type-free sugar inspection; the server covers everything that needs imports, types or goals.

### Consequences

<consequence kind="good">

Editors and AI agents get goals, terms and syntax trees from the same elaborator that checks the file, incrementally.

</consequence>

<consequence kind="bad">

The server is a large component: incremental re-checking, position mapping through macro expansion, and a protocol to maintain.

</consequence>

<consequence kind="risk">

The JSON form of `Syntax` and `Term` becomes a public contract; it carries a version number from the first release.

</consequence>

## More Information

Amends the CLI scope of [0022. The name Qbiq](0022-name-qbiq.md), which listed three commands.

Decided in the syntax brainstorm of 2026-12-20 (`qb expand` and the server). Serving syntax trees and terms through the server, instead of separate commands, was proposed during the brainstorm and not objected to. Milestones: `qb expand` in M4b Macros and std sugar; `qb server` in M9 Tactics, where goals and `qb/try` become meaningful.
