# cubical Specification

## Purpose
The cubical layer of Qbiq: the De Morgan interval and faces, path types, the Kan operations `transp` and `hcomp` at every type former (including `Eff`), Glue and computing univalence, higher inductive types, the fibrancy restrictions, and (from v1.1) indexed families with formal transport. It ports Cubical Agda's rules case by case and invents none. It is delivered across milestones M5 (paths and Kan operations), M6 (Glue and univalence), M7 (higher inductive types) and v1.1 (indexed families). It realizes ADR 0006 (staged indexed families), ADR 0011 (pre-types in `Outer`), ADR 0014 (faces are interval terms), ADR 0025 (Kan rules at `Eff` are the parameterised-data rules) and ADR 0026 (`hcomp` at `String` goes through its code-point view). Its notation (`fun i => …` path abstraction, systems `[phi => u, …]`, `a = b` for paths) is the Lean-shaped ASCII syntax of ADR 0027.

## Requirements

### Requirement: Interval and faces
The interval `I : Outer 0` SHALL have endpoints `i0`, `i1` and operations `/\`, `\/` and `~` forming a De Morgan algebra, kept in a normal form (a disjunction of conjunctions of `i` and `~i`) so that equality is decided syntactically. A face SHALL be an interval term read as "equals `i1`", using the same normaliser. The core SHALL provide face entailment, endpoint restriction `restrict(v, i ↦ i0 | i1)`, and the cubical pre-types `Partial phi A : Outer u` (systems `[phi1 => u1, …]` agreeing on overlaps) and `Sub A phi u : Outer u` (with `inS` and `outS`, such that `outS (inS x) ⟶ x` and `outS x ⟶ u` under face `phi`), ported from Cubical Agda so that `comp` and related combinators can be written in `std`.

#### Scenario: De Morgan normal form
- **WHEN** the normaliser is applied to `~(i /\ ~j) \/ (i /\ i)`
- **THEN** the result is the normal form of `~i \/ j \/ i`, convertible with `i \/ ~i \/ j`

#### Scenario: Faces are interval terms
- **WHEN** a system `[~i => a, i => b]` is checked
- **THEN** `~i` is the face where `i` is `i0` and `i` is the face where `i` is `i1`
- **AND** under the face `~i` the restriction `i ↦ i0` is applied to the arm `a`

### Requirement: Path types
`PathP (fun i => A i) a b` SHALL be a fibrant type for a line of fibrant types, with `Path A a b` (surface `a = b`) the constant-line case. Path abstraction `fun i => t` SHALL check that `t[i0] ≡ a` and `t[i1] ≡ b`; application `p r` SHALL compute `p i0 ≡ a` and `p i1 ≡ b` for any `p`, also when `p` is neutral. Paths SHALL have η.

#### Scenario: Function extensionality
- **GIVEN** canonical theorem T2:
  ```qb
  theorem funext {A : Type} {B : Type} {f g : A -> B} (h : (x : A) -> f x = g x) : f = g :=
    fun i => fun x => h x i
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted

### Requirement: Kan operations
The core SHALL provide `transp (fun i => A i) phi a` and `hcomp a0 [phi => fun j => u]` with reduction rules ported from Cubical Agda for Π, Σ, `PathP`, universes (via Glue), Glue, parameterised inductive types, higher inductive types and `String` (through its code-point view, see core-calculus). On a neutral type head the result SHALL be neutral. Regularity SHALL NOT be assumed; any deviation from the reference rules SHALL require an ADR. `comp` and `transport` are library functions.

#### Scenario: Transport along refl is a path
- **GIVEN** canonical theorem T3:
  ```qb
  theorem transport_refl {A : Type} {x : A} : transport (refl A) x = x :=
    fun i => transp (fun _ => A) i x
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted (the equation holds as a path, not definitionally)

#### Scenario: One golden test per ported rule
- **WHEN** the golden test suite runs
- **THEN** every reduction rule of `transp` and `hcomp` listed in the reference has a golden file whose name contains the rule's former, and each passes

### Requirement: Kan operations on computations
`transp` and `hcomp` at `Eff ε A` SHALL follow `Eff`'s normal form: at the empty row they are the rules of `A`; at a closed non-empty row `Eff ε A` is `EffT ε A` and they are exactly the ported rules for a parameterised data type, applied field by field to `ret` and `op` (the address field is a closed parameter-free inductive type, the argument and continuation fields are transported along `Arg` and `Res`); at a neutral row they are neutral. No rule specific to computations SHALL exist. Rows SHALL have no paths, so the set of labels along a line is constant while their type arguments may vary.

#### Scenario: Transport along a state line
- **GIVEN** a path `p : S0 = S1` of types and `c : Eff {State S0} Nat`
- **WHEN** `transp (fun i => Eff {State (p i)} Nat) i0 c` is normalised for `c = op State.put s k`
- **THEN** the result is an `op put …` node of `EffT` whose argument is `s` transported along `p` and whose continuation transports back along the line, by the parameterised-data rule
- **AND** for `c = ret 3` the result is `ret 3`
- **AND** the golden file is named after the data rule it exercises (`transp-data-EffT.qb`)

### Requirement: Glue and univalence
The core SHALL provide `Glue A [phi => (T, e)]` with `glue` and `unglue`, and their Kan rules ported from Cubical Agda, so that the universe is Kan. The standard library SHALL define `ua {u : Level} {A B : Type u} (e : Equiv A B) : A = B` and `ua_beta`, and `transport (ua e) x` SHALL evaluate to `e.to_fun x` (up to the transport of `x` along a constant line) both during checking and at runtime.

#### Scenario: Transport along ua computes
- **GIVEN** canonical theorem T4: `inductive Bin where | bzero | b0 (b : Bin) | b1 (b : Bin)`, an equivalence `nat_to_bin : Equiv Nat Bin`
- **WHEN** `qb norm` evaluates `transport (ua nat_to_bin) 5`
- **THEN** the result is `b1 (b0 (b1 bzero))` (binary 101)

### Requirement: Higher inductive types
An `inductive` constructor MAY take interval arguments with a boundary system and recursive arguments, following the Coquand–Huber–Mörtberg schema as Cubical Agda implements it. For each path-constructor clause of a match, the elaborator SHALL check under every boundary face that the clause agrees with the point clauses. `hcomp` at a HIT SHALL be a formal constructor; `transp` along a constant line is the identity for unparameterised HITs, and for parameterised HITs follows Cubical Agda's rules (structural on point constructors, and `hcomp`-adjusted using `transpFill` on path constructors and formal `hcomp`).

#### Scenario: Wrong boundary is rejected
- **WHEN** `def f (c : Circle) : Bool := match c with | base => true | loop i => false` is checked
- **THEN** it is rejected because `loop i` restricted to `~i` gives `false`, but the clause for `base` gives `true`

#### Scenario: Winding number computes
- **GIVEN** canonical theorem T5: `winding : (base = base) -> Int` defined through the universal cover with `ua suc_equiv`
- **WHEN** `qb norm` evaluates `winding (trans loop_path loop_path)` where `loop_path` is `fun i => loop i`
- **THEN** the result is `pos 2`

#### Scenario: Truncation is a proposition
- **GIVEN** canonical theorem T6:
  ```qb
  inductive Trunc (A : Type) where
    | inc (a : A)
    | squash (x : Trunc A) (y : Trunc A) (i : I) [~i => x, i => y]

  theorem trunc_is_prop {A : Type} (x : Trunc A) (y : Trunc A) : x = y :=
    fun i => squash x y i
  ```
- **WHEN** `qb check` runs
- **THEN** the declaration and theorem are accepted

### Requirement: Fibrancy restrictions
The checker SHALL reject a path type, `transp`, `hcomp` or `Glue` over a type that is not fibrant, with an error that names the outer type and suggests the fibrant alternative. The interval `I` SHALL NOT appear in an effect operation signature or as data the runtime stores.

#### Scenario: IO computation in a path is rejected
- **GIVEN** canonical theorem T9: `def hello () : Eff {IO} Unit := IO.print "hi"`
- **WHEN** `theorem t : hello = hello := fun _ => hello` is checked
- **THEN** it is rejected with "`Unit -> Eff {IO} Unit` is an outer type and cannot appear in a path; effects with a model (user effects) are fibrant"

#### Scenario: Interval in an operation signature is rejected
- **WHEN** `effect Bad where at : I -> Nat` is checked
- **THEN** it is rejected with "the interval cannot appear in an operation signature"

### Requirement: Indexed families with formal transport
In milestone v1.1 the core SHALL support indexed inductive families declared with their indices after the colon (`inductive Vect (A : Type) : Nat -> Type where …`), following Agda's `--cubical-compatible` design: each indexed family gets formal `hcomp` and `transpX` constructors for transport along its indices, and the pattern-match compiler generates the clauses for them. This requirement is not part of v1 and needs its own ADR before work starts.

#### Scenario: Append on indexed vectors
- **GIVEN** canonical theorem T1′ (v1.1):
  ```qb
  inductive Vect (A : Type) : Nat -> Type where
    | nil : Vect A 0
    | cons {m : Nat} (x : A) (xs : Vect A m) : Vect A (m + 1)

  def append {A : Type} {n m : Nat} (xs : Vect A n) (ys : Vect A m) : Vect A (n + m) :=
    match xs with
    | nil => ys
    | cons x rest => cons x (append rest ys)
  ```
- **WHEN** `qb check` runs in v1.1
- **THEN** it is accepted, and `transp` along a path between indices reduces on the generated `transpX` clauses
