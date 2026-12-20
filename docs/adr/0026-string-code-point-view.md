---
status: proposed
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# String is a primitive view of a list of code points

## Context and Problem Statement

[ADR 0016](0016-minimal-builtin-data.md) gives `String` exactly three operations: `concat`, `length` and `string_eq`. None of them takes a string apart, which has three consequences:

1. A line from `IO.read_line ()` can only be compared against literals. `parse_nat`, which the idiom "Explicit error propagation" uses, cannot be written.
2. A proof of `string_eq a b = true` gives no path `a = b`, so nothing can be proved about strings beyond `refl` on literals.
3. `hcomp` at `String` is stuck whenever a tube is not a literal, which is a canonicity gap in the only primitive type.

## Considered Options

<option id="code-point-view" outcome="chosen">

**`String` is an opaque, fast representation of `List Nat`, with an exact two-way view.** Two kernel primitives, `to_codes : String -> List Nat` and `from_codes : List Nat -> String`, compute on literals and closed lists. They satisfy, definitionally and also on neutral arguments, `from_codes (to_codes s) ⟶ s` and `to_codes (from_codes xs) ⟶ xs`. A string holds any natural numbers, not only Unicode scalar values, so the view is an exact equivalence; the runtime driver prints a non-scalar code as U+FFFD and decodes invalid UTF-8 input to U+FFFD. `concat`, `length` and `string_eq` stay kernel primitives for speed. On literals they compute directly, and each SHALL agree with its `std` definition through the view (`append`, list length, list equality), which `std` proves as a lemma. `transp` at `String` along a constant line returns its argument, as before. `hcomp` at `String` is defined *through the view*: `hcomp a0 [phi => fun j => u]` at `String` ⟶ `from_codes (hcomp (to_codes a0) [phi => fun j => to_codes u])` at `List Nat`, so it is never stuck on a closed term.

- motivated_by:: [[constraints#Canonicity of the reference theory]] {weight: primary}
- motivated_by:: [[principles#Port, do not invent]] {note: "hcomp at String becomes the ported List rule"}
- motivated_by:: [[adr:0016]]
- shapes:: [[openspec:core-calculus#String primitive]]
- shapes:: [[openspec:core-calculus#String primitive#Code-point view round trip]]
- shapes:: [[openspec:core-calculus#String primitive#String hcomp on equal literals]]
- shapes:: [[openspec:runtime#Primitive operations]]

</option>

<option id="string-as-list" outcome="rejected">

**`String` is `List Nat`**, with no primitive at all. It is the most minimal option, but literals become lists of unary numbers, so printing "hello" walks about 500 `succ` nodes, and every program pays for it. ADR 0016 already rejected this.

</option>

<option id="uncons-only" outcome="rejected">

**Add only `uncons : String -> Option (Nat, String)`.** Parsing becomes possible, but there is still no path from `string_eq` to `=`, and `hcomp` stays stuck on non-literal tubes.

</option>

## Decision Outcome

Chosen option: "code-point-view", because two primitives with round-trip rules make strings parseable, make `String ≃ List Nat` a definitional equivalence, and remove the stuck `hcomp` case. The kernel still has exactly one primitive type.

### Consequences

<consequence kind="good">

`parse_nat`, `show` and every other text function are ordinary `std` code over `List Nat`.

</consequence>

<consequence kind="good">

`String` is a set by Hedberg's theorem through the view, and a proof of `string_eq a b = true` yields `a = b` as a `std` lemma.

</consequence>

<consequence kind="bad">

Two more kernel primitives and two round-trip rules on neutral terms.

</consequence>

<consequence kind="risk">

The round-trip rules are reductions on neutral arguments. They are confluent with β and the Kan reductions by the same argument as Glue's `unglue (glue x) ⟶ x`, since neither primitive is the head of another rule's left-hand side except through these two. Conversion must apply them before comparing, and a golden test must check that `to_codes (from_codes xs)` and `xs` convert for a variable `xs`.

</consequence>

## More Information

Amends [0016. Unary Nat, inductive Int, String the only primitive](0016-minimal-builtin-data.md)

Proposed in the second design review of 2026-12-20 (finding 4). References: Hedberg, *A coherence theorem for Martin-Löf's type theory* (JFP 1998). Milestones: M2 Core (primitives and round trip) and M6 Glue and univalence (the `hcomp` rule).
