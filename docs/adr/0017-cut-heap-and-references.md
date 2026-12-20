---
status: accepted
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Cut Heap and Ref from v1

## Context and Problem Statement

After the surface cuts of ADR 0012 and the laziness decision of ADR 0009, `Ref<A>` was the **only** mutable thing left in the language. What it cost:

- a primitive effect `Heap` with its own operations (`Ref::new`, get, set);
- a heap arena in `qb-rt` (v0.1 §8.2);
- the `Outer` rules for `Ref`, and the guard that `I` may not appear inside `Ref<_>` (ADR 0011);
- `std::Memo` (ADR 0009), which was built on it;
- the Landin's-knot caveat (ADR 0005): `Heap` alone gives divergence without `Div`;
- the multi-shot caveat: a `Ref` is shared across `resume`s, so state is not rolled back between branches;
- T9 as written in v0.1 ("a `Ref` in a path is rejected").

What it buys that algebraic `State<S>` plus a handler does not: (1) aliasing, meaning two closures that share one cell outside any handler's scope; (2) dynamically allocated cells, an unbounded number of them, as in a mutable graph; (3) O(1) mutation without a free-monad node per access. Everything else in the v0.1 goal "OCaml semantics with *optional* mutability" is covered by `State` and `handle`, which is also pure, fibrant and usable in proofs (T7). The owner's instruction was "cut as much as possible and teach how to replace them".

```qb
// v0.1                         // Qbiq
let r = Ref::new(0);            fn tick() -> () / {State<Nat>} { put(get() + 1) }
*r = *r + 1;                    run_state(0, || { tick(); tick(); get() })   // (2, 2)
```

## Considered Options

<option id="cut-heap" outcome="chosen">

Cut `Heap`, `Ref` and `Memo` from v1. The primitive effects are exactly `IO` and `Div`, and `IO` shrinks to two operations: `print(s: String)` and `read_line() -> String`. Files are cut. `Div` has the one operation `later` (ADR 0008). Mutability means algebraic `State<S>`: several cells become one state of a map or record, and sharing means placing one handler around every user. `Outer` now contains only the cubical pre-types and computations with `IO` or `Div`, and `qb-rt` becomes a loop over exactly three operations. `Heap` may return with the v2 backend, where O(1) mutation matters, under its own ADR.

- motivated_by:: [[principles#Minimal language]] {weight: primary}
- motivated_by:: [[principles#Teach every cut]]
- motivated_by:: [[concepts#Primitive effect]]
- motivated_by:: [[adr:0012]]
- motivated_by:: [[adr:0008]] {note: "Div stays as the only source of divergence the driver must run"}
- motivated_by:: [[idioms#State instead of references]]
- shapes:: [[openspec:effects#Primitive effects]]
- shapes:: [[openspec:runtime#Primitive operations]]
- shapes:: [[openspec:runtime#Main entry point]]
- shapes:: [[openspec:runtime#Driver loop]]
- shapes:: [[openspec:cubical#Fibrancy restrictions#IO computation in a path is rejected]]

</option>

<option id="minimal-ref" outcome="rejected">

Keep `Heap` with a minimal API (`Ref::new`, get, set, nothing else). Rejected because without a native backend the performance argument is weak: the v1 interpreter allocates tree nodes for every operation anyway. Dynamic cells are also rare in the proof-oriented programs v1 targets, and the cost listed above (an arena, outer rules, Landin's knot, the multi-shot caveat) would stay.

- motivated_by:: [[principles#Minimal language]]

</option>

## Decision Outcome

Chosen option: "cut-heap". The runtime becomes a loop over three operations (`print`, `read_line`, `later`). Every remaining form of state is an algebraic effect that can be reasoned about. Goal #2 of the language changes from "OCaml semantics with optional mutability" to "strict, with algebraic state". T9 is rewritten as "an `IO` computation in a path is rejected".

### Consequences

<consequence kind="good">

`qb-rt` interprets only `print`, `read_line` and `later`; there is no arena and no garbage across resumptions.

</consequence>

<consequence kind="good">

All state is pure from outside its handler, so it may appear in proofs, and multi-shot semantics follow the handler order with no hidden sharing.

</consequence>

<consequence kind="bad">

Goal "OCaml semantics with optional mutability" becomes "strict, with algebraic state"; mutable graphs need a map in `State`.

</consequence>

<consequence kind="bad">

Every state access is a free-monad node, so state-heavy programs are slower in v1; M10 measures it.

</consequence>

## More Information

Amends [0012. Minimal surface: recursion and match only](0012-minimal-surface-language.md)

Decided in the Qbiq design interview of 2026-12-20 (Q17). It also removes `std::Memo` from [0009](0009-laziness-only-for-pure-computations.md), which is already superseded, and narrows the contents of `Outer` in [0011](0011-single-outer-universe-for-pre-types.md). The normative text lives in the OpenSpec capabilities linked from the chosen option.
