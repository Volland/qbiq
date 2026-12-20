---
type: Decision
specs: ["adr:0012", "adr:0017", "adr:0018", "adr:0019"]
---
# Principles

Four project-wide choices that every ADR is measured against. Each was a choice with a rejected alternative, so each is a Decision.

## Minimal language

Qbiq keeps only what cannot be expressed otherwise: control flow is recursion and `match`, and each concept has one spelling. In the user's words: cut as much as possible.

Every feature costs parser, elaborator, kernel, documentation and Kan-rule work, and in a cubical language each new type former also brings `transp` and `hcomp` rules that must be ported and tested. A feature stays only if no idiom over the remaining language replaces it reasonably. Additive features (bigint, `Heap`, codata, a backend) are deferred, not designed out.

<option id="minimal" outcome="chosen">

Minimal core with taught idioms: smaller kernel, fewer Kan rules, one way to write each thing.

- motivated_by:: [[constraints#Cubical Agda reference rules]] {weight: primary, note: "every type former multiplies the ported Kan rules"}
- motivated_by:: [[constraints#Canonicity of the reference theory]] {weight: secondary}
- shapes:: [[openspec:surface-syntax#Control flow is recursion and match]]
- shapes:: [[openspec:surface-syntax#Operators]]
- shapes:: [[openspec:core-calculus#Builtin data]]
- shapes:: [[openspec:effects#Primitive effects]]
- shapes:: [[openspec:cli#Commands]] {note: "check, run, norm only; the REPL is cut"}

</option>

<option id="rust-flavoured" outcome="rejected">

The v0.1 "Rust surface with OCaml semantics" (`if`, loops, `let mut`, `struct`, `impl`, `?`, refs, machine integers, floats): familiar, but each item is a second way to say something the core already says.

</option>

Minimalism never overrides [[principles#Port, do not invent]]: a cut may remove a feature, but never replaces a reference rule with a simpler invented one.

## Port, do not invent

Wherever Cubical Agda, Koka or elaboration-zoo already has a worked-out rule, Qbiq copies it. A deviation needs an ADR that says why the reference does not apply.

The combination of cubical type theory, effects and Rust-like syntax has no mechanised soundness proof. Copying proven pieces keeps the unproven surface as small as possible: the glue between them.

<option id="port" outcome="chosen">

Port the reference rules case by case, with one golden test per rule named after its origin.

- motivated_by:: [[constraints#Cubical Agda reference rules]] {weight: primary}
- motivated_by:: [[constraints#Canonicity of the reference theory]]
- motivated_by:: [[constraints#Proof-relevant unification]]
- shapes:: [[openspec:cubical#Kan operations]]
- shapes:: [[openspec:cubical#Kan operations#One golden test per ported rule]]
- shapes:: [[openspec:elaboration#Without-K pattern matching]]
- shapes:: [[openspec:cubical#Path types]]
- shapes:: [[openspec:cubical#Glue and univalence]]
- shapes:: [[openspec:core-calculus#Conversion by normalisation]] {note: "NbE with eta, as in elaboration-zoo"}
- shapes:: [[openspec:elaboration#Bidirectional elaboration]] {note: "elaboration-zoo"}
- shapes:: [[openspec:elaboration#Implicit arguments]] {note: "elaboration-zoo implicit insertion"}
- shapes:: [[openspec:elaboration#Coverage]] {note: "Cubical Agda coverage, point and path constructors"}

</option>

<option id="invent" outcome="rejected">

Design simpler bespoke rules, for example assume regularity or a primitive `comp`. Faster to write, but every invented rule is an unproven soundness claim.

</option>

## Teach every cut

Every removed feature has an idiom in [[idioms]] and a teaching error: the parser still recognises the cut keyword only to reject it and name the replacement.

A minimal language is only learnable if a newcomer's Rust or OCaml reflex leads to the replacement instead of a bare parse error. Recognising a keyword in order to reject it costs a few lines of parser.

<option id="teach" outcome="chosen">

Cut keywords stay in the lexer and produce errors that name the idiom.

- motivated_by:: [[principles#Minimal language]] {weight: primary}
- motivated_by:: [[concepts#Teaching error]]
- shapes:: [[openspec:surface-syntax#Teaching errors for cut features]]
- shapes:: [[openspec:surface-syntax#Lexical structure#Cut keywords are recognised]]

</option>

<option id="silent-cut" outcome="rejected">

Drop the keywords entirely: `if` becomes an unknown identifier and the error says nothing useful.

</option>

## Small trusted kernel

Only the NbE evaluator and the conversion checker are trusted. Elaboration, instance search and tactics produce core terms that the kernel re-checks, following the de Bruijn criterion.

Tactics run user code during elaboration and instance resolution is a search, so neither may be trusted. The kernel also stays total: evaluation never diverges, and only the runtime driver can loop.

<option id="kernel-recheck" outcome="chosen">

Every core term is re-checked by the kernel, whoever produced it.

- motivated_by:: [[adr:0008]] {weight: primary, note: "a total evaluator is what makes re-checking cheap and safe"}
- motivated_by:: [[concepts#Reflected term]]
- shapes:: [[openspec:tactics#Kernel re-check]]
- shapes:: [[openspec:core-calculus#Evaluator totality]]
- shapes:: [[openspec:elaboration#Instance arguments]]

</option>

<option id="trusted-elaborator" outcome="rejected">

Trust the elaborator's output, as some systems trust their tactic engine. Smaller cost per check, but any elaborator or tactic bug becomes a soundness bug.

</option>
