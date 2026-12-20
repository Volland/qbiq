---
status: superseded
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Laziness only for pure computations

## Context and Problem Statement

v0.1 §7.4 let `lazy` suspend an effectful computation `A / ε` that "performs ε at most once and memoises", and called the result fibrant whenever ε was algebraic. Under [ADR 0002](0002-computations-as-free-monad-data.md) that cannot hold.

First, **memoisation is hidden state.** In the free-monad semantics, `force(t); force(t)` binds the same tree twice, so the effects happen twice. "At most once" means a mutable cell that flips from *unforced* to *forced*: a `Heap` effect that a fold over the tree cannot express, so a type that depends on it cannot be fibrant.

Second, it **breaks multi-shot handlers.** The `OnceCell` lives in the closure environment, which every resumption shares:

```qb
handle body() {
    flip() => append(resume(True), resume(False)),
    return v => [v],
}
// branch 1 (resume(True)) forces the thunk and fills the cell;
// branch 2 (resume(False)) sees it filled and skips the effects it never performed
```

A handler that counts or logs operations gets a different answer depending on which branch ran first. For **pure** thunks the shared cache is invisible, because every branch would compute the same value, so `force(lazy t) ≡ t` is fine.

## Considered Options

<option id="pure-lazy-with-memo" outcome="chosen">

**`Lazy<A>` only for pure `A`, plus a library `Memo`.** `lazy` requires an empty row, `force(lazy t) ≡ t` holds judgementally, and `transp`/`hcomp` act pointwise under the thunk. An effectful *suspension* is just a closure `fn() -> A / ε`: not memoised, re-run on each call, and fibrant when ε is algebraic. At-most-once effectful evaluation is `std::Memo<A / ε>`: an outer type built from `Ref`, whose forcing adds `Heap` to the row and whose cache is shared across `resume`s, which is OCaml `Lazy.t` semantics, documented as such.

- motivated_by:: [[adr:0002]] {weight: primary}
- motivated_by:: [[concepts#Handler]] {note: "multi-shot resume shares closure environments"}
- motivated_by:: [[concepts#Fibrant type]]

</option>

<option id="effectful-memo" outcome="rejected">

**Keep v0.1 §7.4: fibrant memoised effectful thunks.** This is incoherent with fold semantics, because memoisation is state no fold expresses, and with multi-shot handlers, because later branches skip effects.

- motivated_by:: [[adr:0002]]

</option>

## Decision Outcome

Chosen option: "pure-lazy-with-memo". It was **superseded the same day**: [ADR 0012](0012-minimal-surface-language.md) cut `Lazy`, `lazy` and `force` from the language entirely (thunks are closures), and [ADR 0017](0017-cut-heap-and-references.md) cut `Heap`, and with it `Memo`. The analysis above is why neither cut lost anything the theory needed.

Rules this fixed, before supersession:

- `lazy e` required `e` to have an empty row.
- Effectful suspension meant a closure, without memoisation.
- At-most-once evaluation needed `Heap`, so it was outer.

### Consequences

<consequence kind="good">

Identified the memo/multi-shot conflict that justifies the later cuts of `Lazy` and `Memo`.

</consequence>

<consequence kind="good">

Established the idiom that survives in v1: a suspension is a closure `|| e`, which is re-run on every call (tg.md/idioms.md, "Thunks as closures").

</consequence>

<consequence kind="bad">

Superseded before implementation; it is kept as history.

</consequence>

<consequence kind="risk">

If memoisation returns with a v2 `Heap`, the multi-shot sharing semantics must be documented again, not rediscovered.

</consequence>

## More Information

Decided in the Qbiq design interview of 2026-12-20 (Q8). Superseded by [ADR 0012](0012-minimal-surface-language.md); `Memo` removed by [ADR 0017](0017-cut-heap-and-references.md).

- References: Leroy et al., *The OCaml system*, `Lazy` module (memoisation and exceptions); Plotkin and Pretnar, *Handlers of Algebraic Effects* (ESOP 2009); Kiselyov and Shan, *Embedded Probabilistic Programming* (DSL 2009) on multi-shot continuations sharing state.
- Milestone: none; superseded before M4.
