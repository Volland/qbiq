# Qbiq Architecture Analysis: Build From Scratch vs. Lean 4 + Packages

> **Scope:** Evaluation of Qbiq (spec v0.3, ADRs 0002–0032) — its core architecture, engineering risks, what can and cannot be achieved by combining existing Lean 4 packages, and concrete blueprints for bringing cubical type theory and algebraic effects to Lean 4.

---

## Executive Summary

Qbiq is a clean, unusually disciplined language design combining **CCHM cubical type theory** (computational univalence and higher inductive types) with **Koka-style row-typed algebraic effects as data**, wrapped in a **Lean 4-shaped homoiconic surface**.

However, spec v0.3 (ADRs 0027–0032) introduces a major strategic tension: **~70% of Qbiq's v1–v2 engineering roadmap now rebuilds infrastructure that Lean 4 already ships natively** (extensible layout-sensitive parser with lossless `Syntax`, hygienic macros, `Macro`/`Elab`/`Tactic` tiers, typeclass/instance resolution, incremental LSP/tool server, and a Perceus reference-counting runtime with in-place reuse). Meanwhile, Qbiq's genuine differentiators are strictly two kernel-level ideas:

1. **CCHM Cubical Type Theory + 2LTT** (without Axiom K, no proof-irrelevant `Prop`, computing `ua` and HITs).
2. **Built-in commutative `Row` sort + `Eff` computing on rows** (unifying pure values, fibrant user effects, and outer `IO`/`Div` delay trees).

### Bottom-Line Verdict

| Goal | Recommendation |
|---|---|
| **Practical verified effectful programming, DSLs/macros, and AI-assisted proving** | **Do not build a new language.** Combine Lean 4 + existing packages (`batteries`, `linen`/`lean-effects`, `lean4-itree`, `aesop`, `Pantograph`) plus a small ~500-LOC `effect`/`handle` macro layer. |
| **Real computational univalence + row-typed algebraic effects with minimal wasted effort** | **Build a `SynthLean`-style embedded Cubical + Effects engine inside Lean 4** (Path 1 below). Reuse Lean 4's parser, macros, LSP, tactics, and native runtime; write only the 5–6 cubical/effects core modules. |
| **Standalone research language / minimal auditable kernel from scratch** | **Build Qbiq, but cut ADRs 0028–0031 from v1.** Keep a fixed minimal parser until M5–M7 (the actual novel cubical + effects core) are proven; do not rebuild Lean 4's macro/LSP frontend before testing the core thesis. |

---

## 1. Qbiq Architecture & Risk Analysis

### The Four Pillars of Qbiq v0.3

1. **CCHM Cubical Type Theory in a Two-Level Frame (2LTT)**
   - Two universe hierarchies: fibrant `Type u` (Kan) inside non-Kan `Outer u`, with no `Type : Type` or `Outer : Outer` ([ADR 0005](adr/0005-two-level-universes.md), [ADR 0011](adr/0011-single-outer-universe-for-pre-types.md)).
   - De Morgan interval `I` (`i0`, `i1`, `/\`, `\/`, `~`), faces as interval terms, `PathP`, `transp`/`hcomp`, `Glue` with computing univalence (`transport (ua e) x ⟶ e.to_fun x`), and HITs with formal `hcomp` ([cubical spec](../openspec/specs/cubical/spec.md)).
   - No Axiom K and no Lean-style proof-irrelevant `Prop`; propositions are h-propositions and theorems stay transparent by default so proofs compute ([ADR 0006](adr/0006-without-k-and-staged-indexed-families.md), [ADR 0007](adr/0007-propositions-without-lean-prop.md)).

2. **Row-Typed Algebraic Effects as Data**
   - Built-in `Row` sort with Koka scoped-label semantics (distinct labels commute definitionally; duplicate labels keep order; prenex row polymorphism only) ([ADR 0003](adr/0003-row-sort-with-scoped-labels.md)).
   - Row kinds split `Row u` (arbitrary effects, yields `Outer`) from `TypeRow u` (user effects only, yields fibrant `Type`), allowing theorems over effect-polymorphic code while keeping `IO`/`Div` out of paths ([ADR 0023](adr/0023-row-kinds-for-fibrancy.md)).
   - `Eff ε A` computes on its row: `Eff {} A ⟶ A`; closed non-empty rows reduce to `EffT ε A`, an ordinary parameterised inductive type indexed by `(label, depth)` addresses so it inherits standard data Kan rules with no bespoke computation Kan rules ([ADR 0004](adr/0004-comp-computes-on-the-row.md), [ADR 0025](adr/0025-comp-as-parameterised-inductive.md)).
   - Deep multi-shot handlers, direct-style ANF translation, value-only dependency (dCBPV⁻ to avoid the fire triangle), and `Div.later` delay steps keeping weak-head evaluation total ([ADR 0008](adr/0008-div-as-a-delay-operation.md), [ADR 0024](adr/0024-conversion-stops-at-delay-steps.md)).

3. **Lean 4-Shaped Homoiconic Frontend & Metaprogramming**
   - ASCII, layout-sensitive syntax with lossless `Syntax` trees carrying comments/trivia, extensible syntax categories, `syntax`/`macro_rules`/`elab_rules`, and macro-scope hygiene ([ADR 0027](adr/0027-lean-shaped-ascii-syntax.md), [ADR 0028](adr/0028-homoiconic-extensible-grammar.md)).
   - Three metaprogramming tiers composed as ordinary effect rows (`Macro` ⊆ `Elab` ⊆ `Tactic`), locally nameless `Term` reflection, kernel re-checking, and an incremental LSP + JSON tool server (`qb server`) ([ADR 0018](adr/0018-tactics-as-an-algebraic-effect.md), [ADR 0019](adr/0019-full-reflection-with-locally-nameless-terms.md), [ADR 0029](adr/0029-macro-and-elab-tiers.md), [ADR 0031](adr/0031-tool-access.md)).

4. **Total NbE Kernel + Reference-Counted Runtime**
   - Only NbE evaluation and conversion are trusted. `qb-rt` drives `IO.print`, `IO.read_line`, and `Div.later` over the same evaluator, using iterative-drop reference counting in v1 and Perceus-style in-place reuse in v2 ([ADR 0032](adr/0032-memory-belongs-to-the-runtime.md)).

### Architectural Strengths

- **Clean `EffT` Kan story:** Keeping `EffT` parameterised (not indexed) avoids needing formal `transpX` for effects and leaves a clear path to **effect laws as HIT quotients** (Kidney, Yang & Wu 2024).
- **Soundness discipline ("Port, do not invent"):** Copying proven reference rules (Cubical Agda, 2LTT, Koka, elaboration-zoo, Cockx–Devriese, Lean 4) minimizes the unproven metatheoretic surface to the glue between components.

### Key Engineering Risks

1. **v0.3 Frontend Scope Explosion:** Building a layout-sensitive extensible parser with lossless trivia, hygiene, three metaprogramming tiers, and an incremental LSP (`qb server`) easily triples v1 effort before the cubical layer is even reached.
2. **Metaprogram Performance Cliff:** Running `Macro`/`Elab`/`Tactic` code (manipulating `Syntax` trees, `String` via `List Nat`, and unary `Nat` de Bruijn indices) on a free-monad NbE interpreter will be severely slow in M4b–M9 unless host-accelerated early.
3. **Multi-Year Core Complexity:** CCHM `transp`/`hcomp`/`Glue`/HITs (M5–M7), Cockx–Devriese without-K pattern matching (M3), and Agda's `transpX` indexed families (v1.1) are each major compiler projects on their own.

---

## 2. Qbiq vs. Lean 4 + Packages: Feature-by-Feature

| Qbiq Feature | Lean 4 + Packages | Gap / Trade-off |
|---|---|---|
| **Lean-shaped syntax, lossless `Syntax`, extensible grammar, hygiene, `Macro`/`Elab`/`Tactic` tiers, `Term` reflection** | **Built into Lean 4** | 100% native (`Lean.Syntax`, `syntax`, `macro_rules`, `elab_rules`, `MacroM`/`TermElabM`/`TacticM`, `Lean.Expr`). Eliminates Qbiq M1, M4b, and most of M9. |
| **Instance arguments & records (`structure`, `{ s with ... }`)** | **Built into Lean 4** | Native typeclasses and structures (more expressive than Qbiq M8). |
| **RC memory management, in-place reuse, fast `Nat`, native codegen** | **Built into Lean 4** | Lean 4 already ships Perceus RC + FBIP in-place reuse, GMP `Nat`, and C/LLVM native compilation (eliminates Qbiq M10 & v2 runtime work). |
| **Incremental LSP + AI agent tooling (`qb/goals`, `qb/try`, ASTs)** | **Built-in + packages** | Lean 4 LSP + `Pantograph` / `repl` / `lean-lsp-mcp` provide this today. |
| **Algebraic effects, multi-shot deep handlers, pure-after-handling proofs (`T7`, `T8`)** | **Achievable via packages + thin DSL** | Freer-monad + open-union libraries (`linen`, `lean-effects`) support `Eff`, multi-shot handlers, and `rfl`/`simp` proofs over handled runs. **Trade-off:** rows are type-level lists with typeclass membership witnesses rather than a built-in commutative `Row` sort (`{A, B} ≡ {B, A}` is not definitional, and `Eff {} A ⟶ A` requires `run` or macros). |
| **Productive divergence (`Div.later`) inspectable in proofs** | **Achievable via packages** | Interaction Trees (`lean4-itree` / `lean-itrees`) model delay (`tau`) + effects coinductively. (Lean's built-in `partial` is opaque in proofs, so ITrees are needed when reasoning about divergence.) |
| **CCHM Cubical Type Theory: computing `ua` (`T4`), native HITs (`T5`, `T6`), without-K, no proof-irrelevant `Prop`, 2LTT `TypeRow` fibrancy (`T9`)** | **Impossible in Lean 4's native kernel** | **Hard foundational boundary.** Lean 4's kernel has impredicative, definitionally proof-irrelevant `Prop` (`Eq : Prop`) with subsingleton elimination into `Type`, which implies **UIP / Axiom K**—logically inconsistent with Univalence. Lean's kernel also has no interval `I`, `transp`, `hcomp`, or `Glue` reduction rules. |

---

## 3. Proposed Lean 4 Package Stack

To replicate the practical parts of Qbiq in Lean 4 today, combine the following packages:

### Core Baseline Stack

1. **Lean 4 Core (`Init` / `Std` / `Lean`)** *(built-in)*
   - Extensible parser, lossless `Syntax`, hygienic macros, `MacroM`/`TermElabM`/`TacticM`, typeclasses, native Perceus RC backend, and LSP.
2. **`batteries`** — [`leanprover-community/batteries`](https://github.com/leanprover-community/batteries)
   - Extended data structures, core lemmas, and utilities without the weight of full Mathlib.
3. **`aesop`** — [`leanprover-community/aesop`](https://github.com/leanprover-community/aesop)
   - White-box rule-based proof search automation.
4. **Algebraic Effects (pick one):**
   - **`linen`** — [`typednotes/linen`](https://github.com/typednotes/linen) (`Control.Monad.Effect` + `Data.OpenUnion`): `freer-simple`-style `Eff`, open-union rows, `State`, `Reader`, `Error`, `NonDet` (multi-shot), `Coroutine`, and capability-indexed effects.
   - **`lean-effects`** — [`paulcadman/lean-effects`](https://github.com/paulcadman/lean-effects): algebraic & scoped effects with `derive_effect` macro generation and fusion lemmas.
5. **Productive Divergence & Effect Verification (pick one):**
   - **`lean4-itree`** — [`mit-plv/lean4-itree`](https://github.com/mit-plv/lean4-itree): Coinductive Interaction Trees via QPFs (delay `tau` steps + extensible events).
   - **`lean-itrees`** — [`boogie-org/lean-itrees`](https://github.com/boogie-org/lean-itrees): Interaction Trees with `do`-notation support for non-terminating effectful programs.
6. **AI Agents & Programmatic Proof Interaction:**
   - **`Pantograph`** — [`leanprover/Pantograph`](https://github.com/leanprover/Pantograph): Machine-to-machine proof-state extraction and tactic execution (`qb/goals`, `qb/try`).
   - **`lean-lsp-mcp`** / **`repl`** ([`leanprover-community/repl`](https://github.com/leanprover-community/repl)): MCP/REPL bridges over Lean 4 for agents and scripts.
7. **Testing & Checked Docs:**
   - **`LSpec`** ([`argumentcomputer/LSpec`](https://github.com/argumentcomputer/LSpec)) + **`Plausible`** ([`leanprover-community/plausible`](https://github.com/leanprover-community/plausible)): spec tests + QuickCheck-style property testing (`by plausible`).
   - **`Verso`** ([`leanprover/verso`](https://github.com/leanprover/verso)) *(optional)*: type-checked documentation/websites.

### HoTT / Type-Theory Research Packages (Optional)

- **`HoTTLean`** (includes **`SynthLean`**) — [`sinhp/HoTTLean`](https://github.com/sinhp/HoTTLean) *(uses `mathlib4`)*: Deeply embedded MLTT/HoTT syntax, certifying NbE typechecker, and sorry-free groupoid model inside Lean 4.
- **`ground_zero`** — [`rzrn/ground_zero`](https://github.com/rzrn/ground_zero): Synthetic HoTT & quotient-encoded HITs (`Circle`, `Trunc`, pushouts) in Lean 4 (non-computing axiomatic univalence).
- **`2ltt`** — [`jthulhu/2ltt`](https://github.com/jthulhu/2ltt): Two-Level Type Theory formalization in Lean 4.
- **`veil`** — [`verse-lab/veil`](https://github.com/verse-lab/veil): Verification of stateful transition systems in Lean 4.

---

## 4. How to Achieve Cubical Type Theory in Lean 4: Three Architectural Paths

Because Lean 4's kernel cannot natively run cubical rules, there are three distinct ways to get cubical features in Lean.

### Path 1 (Recommended): `SynthLean`-Style Embedded Cubical + Effects Engine *Inside* Lean 4

Follow the architecture proven by **`HoTTLean` / `SynthLean`**: use Lean 4 as the **host compiler, extensible parser, IDE/LSP, tactic UI, and native RC runtime**, and build the **Qbiq cubical + row-effects core as a Lean 4 package**.

```mermaid
flowchart TD
    Host["Lean 4 Host (Parser, Lossless Syntax, Hygiene, LSP, Infoview, Native RC Runtime)"]
    Syn["Qbiq.Syntax (declare_syntax_cat, syntax, macro_rules, elab_rules)"]
    Elab["Qbiq.Elab (Bidirectional checking, Metas, Without-K matching, ANF + Row unification)"]
    Core["Qbiq.Core + Qbiq.Interval (2LTT AST, De Morgan DNF, Row sort, Eff/EffT, HITs)"]
    NbE["Qbiq.NbE (Total Cubical Evaluator, CCHM transp/hcomp/Glue, Conversion Checker)"]
    RT["Lean Native IO Driver (runs closed Eff {IO, Div} trees)"]
    Model["Optional: Qbiq.Model (Cubical-set presheaf semantics in Mathlib for soundness)"]

    Host --> Syn
    Syn --> Elab
    Elab --> Core
    Elab --> NbE
    Core --> NbE
    NbE --> RT
    Core -.-> Model
```

#### Concrete Modules to Build

1. **`Qbiq.Interval`** — De Morgan interval algebra (`i0`, `i1`, `/\`, `\/`, `~`) normalized to DNF, face entailment, and endpoint restriction (`i ↦ i0 | i1`).
2. **`Qbiq.Core`** — Deeply embedded core terms (de Bruijn / locally nameless): `Type u`, `Outer u`, `Π`, `Σ`, `PathP`, `Partial`, `Sub`, `transp`, `hcomp`, `Glue`/`glue`/`unglue`, parameterised inductives, HITs with boundary systems, built-in `Row` sort (`Row u` / `TypeRow u`), and `Eff`/`EffT`.
3. **`Qbiq.NbE`** — Total NbE evaluator, quotation, η, conversion checker, CCHM Kan reduction rules (ported from Cubical Agda for every type former including `EffT` and `String`), and δ-free conversion under `Div.later`.
   - *Key advantage:* Compiled by Lean 4 to native C/LLVM with Perceus RC and fast `Nat`/`String` automatically.
4. **`Qbiq.Elab`** — Bidirectional elaborator running inside Lean's `CommandElabM`/`TermElabM`: contextual metavariables, pattern unification, Cockx–Devriese without-K pattern matching, coverage (including HIT boundaries & formal `hcomp`), lexicographic termination + `Div.later` insertion, and ANF direct-style effect translation.
   - *Key advantage:* Emits native Lean diagnostics, hover info, and live Infoview goals at exact source spans.
5. **`Qbiq.Syntax`** — Lean 4 `declare_syntax_cat` + `syntax` + `elab_rules` frontend (`qb_def`, `qb_theorem`, `qb_inductive`, `qb_effect`, `handle ... with`) plus a thin `by` tactic bridge and a driver executing closed `Eff {IO, Div}` trees on Lean's `IO`.
6. **`Qbiq.Model`** *(optional)* — Bridge `Qbiq.Core` to presheaf / cubical-set models in `mathlib4` (following `HoTTLean.Model`) to mechanically verify soundness of the cubical + effects combination.

**Why Path 1 is the sweet spot:** It eliminates **M1, M4b, M8, M9 (LSP/server/macros), and v2 (backend/RC runtime)** from scratch while delivering **real computing univalence (`T4`), computing HITs (`T5`, `T6`), and native commutative row effects (`T7`–`T9`)** inside Lean 4's IDE and tooling ecosystem.

---

### Path 2 (Fastest, Non-Computing): Shallow HoTT + Effects DSL in Native Lean 4

If you want working verified effectful programs quickly and can accept **propositional (non-computing) univalence**:

- **Packages:** `batteries` + `linen` (or `lean-effects`) + `lean4-itree` + `ground_zero` + `2ltt` + `aesop` + `Pantograph`.
- **What you build (~500–1,500 LOC of Lean macros/elaborators):**
  1. **`effect` / `handle` macro DSL:** `syntax`/`elab_rules` desugaring `effect E where ...` and `handle ... with` into `linen`'s `Eff` (or `lean4-itree`) with typeclass row reordering.
  2. **2LTT / Fibrancy linter:** Elaborator guard ensuring HoTT proofs (`ground_zero`) stay in `Type`-valued paths and never leak Lean's proof-irrelevant `Eq : Prop`.
  3. **`ua_beta` simp lemmas:** Propositional transport computation rules (`transport (ua e) x = e.toFun x`) discharged by `simp` rather than kernel conversion.
- **Hard ceiling:** `transport (ua e) x` remains stuck on axioms at runtime and during kernel reduction; canonical theorems `T4` (`transport (ua nat_to_bin) 5 ⟶ 101₂`) and `T5` (`winding (loop · loop) ⟶ pos 2`) will **not** compute by `rfl`.

---

### Path 3 (Not Recommended): Forking Lean 4's C++ Kernel

Modifying `src/kernel/` to remove `Prop` proof irrelevance and subsingleton elimination and add CCHM cubical primitives (`I`, `transp`, `hcomp`, `Glue`, HITs, `Row`) is **strongly discouraged**:

- Immediately breaks `Init`, `Std`, `Batteries`, `Mathlib`, and Lean's own metaprogramming stack (all rely on proof-irrelevant `Prop` and UIP).
- Forces permanent maintenance of a divergent C++ kernel fork.
- Costs more effort than Path 1 while forfeiting the entire Lean 4 ecosystem.

---

## 5. Alternative Baseline: Cubical Agda

If **computational univalence and HITs** are the primary goal and Lean-style macros/tactics/native runtime are secondary, the shortest path without building a new cubical kernel is **Cubical Agda** + [`agda/cubical`](https://github.com/agda/cubical) paired with a library-level free-monad / indexed-container effects layer (following Kidney, Yang & Wu 2024, where effect laws can already be expressed as HIT quotients). You trade away Lean 4's macro/tactic/LSP/native-RC ergonomics in exchange for a mature, battle-tested CCHM cubical kernel with indexed families (`--cubical-compatible`) already implemented.
