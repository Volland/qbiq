---
status: proposed
date: 2026-12-20
decision-makers: [pavlyshyn]
---
# Comp is an ordinary parameterised inductive type over row families

## Context and Problem Statement

(`Comp` is named `Eff` since [ADR 0027](0027-lean-shaped-ascii-syntax.md).)

The cubical spec says Kan operations at `Eff ε A` "are the structural rules of the free-monad inductive type". But `Eff` is a built-in whose parameter is a `Row`, a sort with no paths whose labels nevertheless carry types that vary along a line, and whose operations are addressed by (label, depth) ([ADR 0003](0003-row-sort-with-scoped-labels.md)). Cubical Agda has no such type former, so its `transp`/`hcomp` rules are not *ported*: they would be invented, against [[principles#Port, do not invent]].

```qb
-- what does transp do with the label address and with S i here?
transp (fun i => Eff {State (S i), Exn E} Nat) i0 c
```

## Considered Options

<option id="row-families" outcome="chosen">

**Define the non-empty case as an ordinary parameterised inductive type, with its fields typed by three row-indexed families.**

```qb
-- core, not user-visible; eps is a closed non-empty row in normal form
inductive EffT (eps : Row) (A : Type) where
  | ret (a : A)
  | op (a : Addr eps) (x : Arg eps a) (k : Res eps a x -> EffT eps A)
```

`Addr ε` is the finite, parameter-free enum of the (label, depth) addresses of `ε`. It depends only on the label *names* and their multiplicities, so it is the same closed enum at every point of a line. `Arg ε a` and `Res ε a x` compute, by the signature of the addressed operation, to its argument type `P` and result type `R x`, instantiated at the label's type arguments. `Eff {} A ⟶ A`, `Eff ε A ⟶ EffT ε A` for a closed non-empty row, and `Eff ε A` with a tail stays neutral ([ADR 0004](0004-comp-computes-on-the-row.md)). The Kan rules at `EffT` are then **literally** Cubical Agda's rules for a parameterised data type whose fields are fibrant: `transp` pushes into `ret` and into `op` field by field. On the `a` field it acts on a closed, parameter-free enum and so reduces on constructors. On `x` and `k` it transports along `Arg` and `Res` at the varying type arguments. `hcomp` at `EffT` is the rule for ordinary (non-higher) data: it pushes into the fields when the base and the tubes agree on a constructor. Nothing is invented: only the field families are new, and they are ordinary type-level computation.

- motivated_by:: [[principles#Port, do not invent]] {weight: primary}
- motivated_by:: [[constraints#Cubical Agda reference rules]]
- motivated_by:: [[constraints#Strict positivity]] {note: "EffT occurs only to the right of the arrow in k"}
- motivated_by:: [[adr:0002]]
- motivated_by:: [[adr:0003]]
- motivated_by:: [[concepts#Computation type]]
- shapes:: [[openspec:effects#Computation type]]
- shapes:: [[openspec:effects#Computation type#Non-empty row unfolds to an ordinary enum]]
- shapes:: [[openspec:cubical#Kan operations on computations]]

</option>

<option id="bespoke-comp-rules" outcome="rejected">

**Keep `Eff` primitive with its own Kan rules** (the v0.2 text). It saves the three families, but the rules are written for this type former alone, and nothing checks them against a reference.

- motivated_by:: [[principles#Port, do not invent]]

</option>

<option id="open-row-inductive" outcome="deferred">

**Make `Eff {L | e} A` with a neutral tail an inductive type too**, with `Addr {L | e}` containing `L`'s addresses plus `lift (a : Addr e)`, and a computation rule `lift (addr M d) ⟶ addr M (d + [M = L])` that keeps addresses stable when `e` is instantiated (Koka's evidence shifting). This would let generic handlers compute in proofs over `e : TypeRow` ([ADR 0023](0023-row-kinds-for-fibrancy.md)). It is deferred: it adds a computation rule on a neutral row, and its interaction with Kan operations needs its own argument.

</option>

## Decision Outcome

Chosen option: "row-families", because it turns the one invented Kan rule of v0.2 into ported rules plus type-level computation.

Rules this fixes:

- For a closed non-empty row, `Eff ε A ⟶ EffT ε A`, an ordinary parameterised inductive type with `ret` and `op`.
- `Addr`, `Arg` and `Res` are built-in type families that compute on the normal form of a closed row.
- `transp` and `hcomp` at `EffT` are the parameterised-data rules; the golden test is named after the data rule it exercises (`transp-data-EffT.qb`).
- A row with a tail stays neutral in v1.

### Consequences

<consequence kind="good">

The "ported, not invented" claim becomes true for computations, and the state-line golden test exercises an existing rule.

</consequence>

<consequence kind="good">

`ret`, `bind` and `handle` are ordinary folds over `EffT`, and the termination checker accepts them structurally.

</consequence>

<consequence kind="bad">

Three built-in type families on rows, where v0.2 had one built-in type former.

</consequence>

<consequence kind="risk">

Effect-polymorphic proofs over an open tail do not compute until the deferred option lands.

</consequence>

## More Information

Amends [0002. Computations as free-monad data](0002-computations-as-free-monad-data.md)

Proposed in the second design review of 2026-12-20 (finding 3). References: Vezzosi, Mörtberg, Abel, *Cubical Agda* (transport and hcomp for parameterised data); Leijen, *Type Directed Compilation of Row-typed Algebraic Effects* (evidence indices). Milestones: M4 Effects (definition) and M5 Paths and Kan operations (rules).
