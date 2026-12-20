---
status: proposed
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Memory belongs to the runtime: reference counting, with reuse in v2

## Context and Problem Statement

After [ADR 0017](0017-cut-heap-and-references.md), nothing in Qbiq allocates or frees memory that a program can see. Values, closures, `Eff` trees and `resume` continuations are all immutable, and the only mutable-looking thing, `State`, is a handler over pure data. Memory is still real, though, and no spec says who reclaims it. The implementation is a Rust workspace with no garbage collector ([ADR 0022](0022-name-qbiq.md)). Two consumers share one evaluator and use memory differently: `qb check` builds short-lived values for one definition at a time, and `qb run` may step through a `Div` loop forever ([ADR 0024](0024-conversion-stops-at-delay-steps.md)). The question raised was whether different allocation strategies should be pluggable, and where.

```qb
-- runs forever; must also run in bounded memory
def echo () : Eff {IO, Div} Unit :=
  let s := IO.read_line ()
  IO.print (concat s "\n")
  echo ()
```

## Considered Options

<option id="runtime-rc" outcome="chosen">

**Memory is a runtime concern; reference counting now, reference counting with reuse in the backend.** No surface form, kernel rule or effect mentions memory. Running out of memory is resource exhaustion, not a semantic outcome, so conversion and proofs never depend on it. In v1, `qb-core` shares values through reference counting (`Rc`) and frees each one the moment its last reference goes. Every allocation of a value goes through one internal constructor interface in `qb-core`, not `Rc::new` calls scattered through the evaluator, so another strategy can replace it later without touching evaluation rules. Values are acyclic: recursion goes through top-level names, which are looked up in the global table and never captured as a value, so reference counting needs no cycle collector. Dropping a value is iterative, so freeing a long unary `Nat` or a long chain of `later` nodes cannot overflow the Rust stack. The driver keeps no reference to a node once it has stepped past it, so a `Div` loop whose live data is bounded runs in bounded memory. In the v2 native backend, which follows type, proof and interval erasure, reference counting becomes Perceus-style precise counting with reuse: a constructor whose last reference is being dropped is updated in place. A `run_state` loop over a uniquely held map then mutates it in place, which recovers the O(1) mutation ADR 0017 gave up without bringing back `Ref`. Under a multi-shot `resume` the state has two references and is copied instead, which is exactly the "every call resumes from the same state" rule of the effects capability.

- motivated_by:: [[principles#Minimal language]] {weight: primary, note: "no memory feature in the language"}
- motivated_by:: [[principles#Small trusted kernel]] {note: "memory strategy stays outside the kernel rules"}
- motivated_by:: [[principles#Port, do not invent]] {note: "Perceus and reuse from Koka and Lean 4"}
- motivated_by:: [[adr:0017]] {note: "nothing user-visible to allocate; reuse recovers O(1) state updates"}
- motivated_by:: [[adr:0024]] {note: "the driver may run forever, so it must free as it goes"}
- motivated_by:: [[adr:0022]] {note: "Rust host has no garbage collector"}
- motivated_by:: [[concepts#Delay step]]
- shapes:: [[openspec:runtime#Memory reclamation]]
- shapes:: [[openspec:runtime#Memory reclamation#Unbounded loop runs in bounded memory]]
- shapes:: [[openspec:runtime#Memory reclamation#Deep values are freed without stack overflow]]

</option>

<option id="language-allocators" outcome="rejected">

**Pluggable allocators in the language**: allocator values, regions, or an `Alloc` effect a program installs with a handler. Rejected. It adds a third primitive effect and its rules about what may appear in paths, which reopens ADR 0017. It also lets memory behaviour reach proofs: a fully handled `State` stops being pure if an allocator is in scope. Regions break under multi-shot handlers, where a stored `resume` can outlive the region its data lives in. No reference language (Cubical Agda, Koka, Lean 4) exposes one.

- motivated_by:: [[principles#Minimal language]]
- motivated_by:: [[principles#Port, do not invent]]

</option>

<option id="arena-per-run" outcome="rejected">

**One arena per run, freed at exit.** The simplest allocator, and ideal for checking one definition, but `qb run` on a `Div` loop such as `echo` grows without bound, because nothing is freed until the loop ends.

</option>

<option id="tracing-gc" outcome="rejected">

**A tracing garbage collector**, conservative (Boehm) or our own. It handles cycles, but Qbiq has none to handle. It adds pauses and, in Rust, unsafe root tracking around every value, and it cannot tell when a value is uniquely held, so it gives up the in-place reuse that is the main reason to prefer reference counting for a language whose only state is `State` over immutable data.

</option>

<option id="pluggable-runtime" outcome="deferred">

**Several strategies selectable inside the runtime**, for example an arena per checked definition and reference counting for `qb run`, chosen by `qb run --mem=…`. Deferred to M10. The single constructor interface of the chosen option makes it possible without a design change, but a second strategy is only worth its code once benchmarks show that checking spends real time in reference-count traffic. Whatever is chosen stays an implementation flag, never a language or spec feature.

</option>

## Decision Outcome

Chosen option: "runtime-rc", because it keeps memory out of the language and the kernel, frees memory deterministically in a Rust host without a collector, and leads to the backend scheme (reuse) that pays back the performance ADR 0017 gave up.

Rules this fixes:

- No language construct, effect or kernel rule names memory, and running out of memory is not a semantic outcome.
- `qb-core` allocates values through one internal interface; the v1 implementation is reference counting.
- Values are acyclic; any future feature that could create a cycle (a local `let rec`, codata, `Heap`) must keep them acyclic or come with an ADR for cycle collection.
- Dropping a value is iterative.
- The driver releases each node after stepping past it, so a loop with bounded live data runs in bounded memory.
- The v2 backend uses precise reference counting with reuse, after erasure.

### Consequences

<consequence kind="good">

Users never write or read anything about memory, and no proof depends on it; the kernel and the Kan rules are unchanged.

</consequence>

<consequence kind="good">

Memory is freed as soon as it is dead, so long-running `Div` programs work in v1 and peak memory is predictable enough to benchmark in M10.

</consequence>

<consequence kind="good">

In v2, `State` over uniquely held data runs in place, so the main performance cost of cutting `Ref` goes away without a mutable reference in the language.

</consequence>

<consequence kind="bad">

Reference-count traffic slows the v1 evaluator compared with an arena, most visibly in `qb check`. M10 measures it before any second strategy is built.

</consequence>

<consequence kind="risk">

Acyclicity rests on recursion going through top-level names, the same assumption as the δ-free check of ADR 0024. A feature that captures a recursive closure as a value would leak memory silently. Golden tests run a `Div` loop under a memory cap, and any ADR that adds local recursion, codata or `Heap` must say how values stay acyclic.

</consequence>

## More Information

Proposed after the design question "can we plug in different memory allocation strategies?" on 2026-12-20. References: Reinking, Xie, de Moura and Leijen, *Perceus: Garbage Free Reference Counting with Reuse* (PLDI 2021); Lorenzen and Leijen, *Reference Counting with Frame Limited Reuse* (ICFP 2022); Ullrich and de Moura, *Counting Immutable Beans* (IFL 2019), the scheme Lean 4 uses. Related: [0017](0017-cut-heap-and-references.md) says `Heap` may return with the backend under its own ADR, which must keep values acyclic or add cycle collection; [0016](0016-minimal-builtin-data.md) defers a bigint representation of `Nat`, which reuse does not replace. Milestones: M4 (the driver frees as it steps) and M10 (peak memory is measured). The normative text lives in the OpenSpec runtime capability.
