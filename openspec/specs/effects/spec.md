# effects Specification

## Purpose
Algebraic effects and handlers in Qbiq: effect declarations, the built-in `Row` sort with Koka-style scoped labels, prenex row polymorphism, the `Eff ε A` free-monad family (written `Eff {row} A`) that computes on its row, deep multi-shot handlers, the value-only dependency rule that avoids the fire triangle, and the two primitive effects. User effects that are fully handled are pure and usable in proofs. It is delivered in milestone M4. It realizes ADR 0002 (computations as free-monad data), ADR 0003 (row sort and prenex rows), ADR 0004 (the computation type computes on the row), ADR 0008 (`Div` as a delay operation), ADR 0017 (primitive effects are only `IO` and `Div`), ADR 0023 (row kinds decide the sort of a computation), ADR 0024 (delay trees are outer and possibly infinite) and ADR 0025 (the computation type is an ordinary parameterised inductive type over row families). Its syntax follows ADR 0027 (Lean-shaped ASCII syntax), which also renamed the core type `Comp` to `Eff` and `CompT` to `EffT`.

## Requirements

### Requirement: Effect declarations
An `effect E params where` block of operations `op : (x : P) -> R x` SHALL declare a signature: for each operation an argument type `P : Type v` and a result family `R : P -> Type v` (for some universe level `v`, defaulting to `0`; `effect` declarations MAY take prenex `{u : Level}` parameters). Operation types MAY depend on the argument value. Performing an operation SHALL be an ordinary call `E.op v` (or `op v` when unambiguous) whose type is `Eff ε (R v)` for any row `ε` containing `E`. Signatures SHALL be strictly positive, and every argument type `P` and result type `R x` SHALL be fibrant; this rules out `I`, functions out of `I`, and computations whose row contains a primitive effect. The effect being declared SHALL NOT occur in its own signatures, and a signature has no row parameter of its own, so it cannot mention the row its operation runs in. Scoped (higher-order) operations whose arguments are computations of the ambient row, such as `catch`, `local` or a resource bracket, are not operations; they are written as functions that install a handler (idiom: Scoped operations as handler functions).

#### Scenario: Scoped catch is a handler function
- **GIVEN**
  ```qb
  def catch {A E : Type} {e : Row} (body : Unit -> Eff {Exn E | e} A) (h : E -> Eff {e} A) : Eff {e} A :=
    handle body () with
    | Exn.raise x => h x
    | return v => v
  ```
- **WHEN** `qb check` runs
- **THEN** it is accepted, and with `def t () : Nat := catch (fun () => absurd (Exn.raise "x")) (fun _ => 0)` the term `t ()` normalises to `0` (the expected type `Nat` fixes `e := {}`)
- **AND** `effect Catch where catch : (Unit -> Eff {Catch} Nat) -> Nat` is rejected with "`Catch` occurs in its own signature; write `catch` as a handler function"

#### Scenario: Outer type in a signature is rejected
- **WHEN** `effect Sneaky where op : Unit -> (Unit -> Eff {IO} Unit)` is checked
- **THEN** it is rejected with "operation signatures must be fibrant; `Unit -> Eff {IO} Unit` is outer"

#### Scenario: Operation type depends on its argument
- **GIVEN**
  ```qb
  effect Choose where
    choose : (n : Nat) -> Fin n
  ```
  with `Fin` defined by recursion on `n` (`Fin zero = Void`, `Fin (succ n) = Option (Fin n)`)
- **WHEN** `Choose.choose 3` is checked
- **THEN** it has type `Eff {Choose | e} (Fin 3)`

### Requirement: Row sort
`Row` SHALL be a built-in sort, not a type in any universe, whose values normalise to a finite map from effect label to an ordered stack of instances (each with its fibrant type arguments) plus an optional tail variable or metavariable. Conversion SHALL compare normal forms; users SHALL NOT match on rows. Swapping different labels SHALL be invisible, while occurrences of one label keep their order. `Eff` SHALL address an operation by (label, depth), never by position.

#### Scenario: Swapped labels are convertible
- **WHEN** conversion compares `Eff {State Nat, Exn String} A` with `Eff {Exn String, State Nat} A`
- **THEN** they are convertible with no coercion inserted

#### Scenario: Duplicate labels keep their order
- **WHEN** a handler for `Exn String` is applied to `Eff {Exn String, Exn String} A`
- **THEN** it handles the first (innermost) occurrence and the result has type `Eff {Exn String} B`

### Requirement: Prenex row polymorphism
Row variables SHALL be prenex schema parameters of a top-level definition, written as implicit binders `{e : Row u}` or `{e : TypeRow u}` (bare `Row` means `Row 0` and bare `TypeRow` means `TypeRow 0`; see Row kinds) and given by name when explicit, `f (e := {IO})`; they are instantiated at each use. The core SHALL have no Π over `Row`. A type that quantifies over a row inside an argument (a higher-rank row) SHALL be rejected.

#### Scenario: Higher-rank row is rejected
- **WHEN** `def apply (f : {e : Row} -> Unit -> Eff {e} Nat) : Nat` is checked
- **THEN** it is rejected with "row parameters must be declared on the definition, not inside a type"

### Requirement: Row kinds
A row parameter SHALL have one of two level-indexed kinds: `Row v` (bare `Row` = `Row 0`), which ranges over every row of universe level at most `v` including primitive effects, or `TypeRow v` (bare `TypeRow` = `TypeRow 0`), which ranges only over rows of level at most `v` whose labels are user effects and whose tail, if any, is a `TypeRow`. `TypeRow v ⊆ Row v`. Instantiating a `TypeRow` parameter with a row that contains `IO` or `Div`, or instantiating a level-`v` row parameter with a row whose operation signatures exceed level `v`, SHALL be rejected. The level of a row `ε` SHALL be the maximum of the operation signature levels of its labels and the level of its tail (or `0` for `{}`). The sort of `Eff ε A` (where `A : Type u` or `A : Outer u` and `ε` has level `v`) SHALL be computed from `A` and the normal form of `ε`: it is `Type (max u v)` when `A` is fibrant and `ε` has no primitive label and no tail of kind `Row`, and `Outer (max u v)` otherwise (including whenever `A` is `Outer u`). Kan operations at `Eff e A` with a neutral `e : TypeRow v` SHALL be neutral.

#### Scenario: Generic row is outer
- **WHEN** the sort of `Eff {State Nat | e} Nat` is computed with `e : Row`
- **THEN** it is `Outer 0`
- **AND** `theorem t {e : Row} (c : Eff {State Nat | e} Nat) : c = c := fun _ => c` is rejected with "a path needs a fibrant type; `e : Row` may contain `IO`; declare `e : TypeRow`"

#### Scenario: Type row is fibrant
- **WHEN** the sort of `Eff {State Nat | e} Nat` is computed with `e : TypeRow`
- **THEN** it is `Type 0`, and a path type over it is accepted

#### Scenario: Large effect raises the computation universe level
- **GIVEN** `effect State {u : Level} (S : Type u) where get : Unit -> S; put : S -> Unit`
- **WHEN** the sort of `Eff {State (Type 0)} Nat` is computed
- **THEN** it is `Type 1`, not `Type 0` (preserving predicativity)
- **AND** instantiating `{e : Row}` (i.e. `Row 0`) with `{State (Type 0)}` is rejected with a universe level mismatch

#### Scenario: Primitive effect rejected at a type row
- **GIVEN**
  ```qb
  def f {e : TypeRow} (c : Unit -> Eff {e} Nat) : Eff {e} Nat := c ()
  def noisy () : Eff {IO} Nat :=
    IO.print "x"
    0
  ```
- **WHEN** `f noisy` is checked, which forces `e := {IO}`
- **THEN** it is rejected with "`{IO}` contains a primitive effect and cannot instantiate `e : TypeRow`"
- **AND** `f (e := {IO})` (the row parameter given by name) is rejected the same way
- **AND** a definition with `e : Row` may be instantiated at a `TypeRow` variable

### Requirement: Computation type
`Eff ε A` SHALL be a built-in family computing on the normal form of `ε`: `Eff ∅ A ⟶ A`; a closed non-empty row of level `v` gives `EffT ε A`, an ordinary parameterised inductive type in `Type (max u v)` (or `Outer (max u v)` when outer) with constructors `ret (a : A)` and `op (a : Addr ε) (x : Arg ε a) (k : Res ε a x -> EffT ε A)`; a row with a variable or metavariable tail gives a neutral. `Addr ε` SHALL be the finite, parameter-free inductive type of (label, depth) addresses in `ε`, and `Arg ε : Addr ε -> Type v` and `Res ε : (a : Addr ε) -> Arg ε a -> Type v` SHALL compute to the addressed operation's argument and result types at the label's type arguments (lifting with `Lift` when an individual label's signature lives below `v`). `EffT`, `Addr`, `Arg`, `Res`, `ret`, `op` and `bind` SHALL be core-only (not surface names); `handle` is the sole user eliminator of `Eff`. The core terms `ret`, `bind` and `handle` SHALL be folds over `EffT` and compute likewise. Rows with a primitive label also unfold to `EffT`, but `Eff ε A` is then outer, no user handler may eliminate those primitive labels, and when `Div` is in `ε` its values may unfold forever (see core-calculus, Evaluator totality). `Eff e` SHALL be injective in its type argument, and the surface type `Eff {ε} A` elaborates to the core `Eff ε A`. The non-empty case stays inductive so that effect laws can later add path constructors.

#### Scenario: Empty row reduces to the value type
- **WHEN** `def map {e : Row} {A B : Type} (f : A -> Eff {e} B) (xs : List A) : Eff {e} (List B)` is instantiated at `e := {}`
- **THEN** its type is convertible with `(A -> B) -> List A -> List B`

#### Scenario: Non-empty row unfolds to an ordinary enum
- **WHEN** `qb norm` normalises the type `Eff {State Nat} Bool`
- **THEN** the result is `EffT {State Nat} Bool`, and `Addr {State Nat}` normalises to a two-constructor inductive type for `get` and `put`
- **AND** `Arg {State Nat} put` normalises to `Nat` and `Res {State Nat} get ()` to `Nat`

#### Scenario: Unknown row postpones unification
- **WHEN** the elaborator meets `Eff ?e ?X =?= Eff {State Nat} Nat` with `?e` unsolved
- **THEN** it postpones the constraint instead of choosing between `?e := {State Nat}` and `?e := {}`
- **AND** solves it once `?e` is known

#### Scenario: Computation sort follows its row
- **WHEN** the sorts of `Eff {State Nat} Nat` and `Eff {State Nat, IO} Nat` are computed
- **THEN** the first is `Type 0` (fibrant, usable in proofs) and the second is `Outer 0`

### Requirement: Deep handlers
`handle c with | E.op x => h | … | return v => r` SHALL be a deep handler: a fold over the free-monad tree of `c : Eff {E | ε'} A` producing `Eff ε' B`. One `handle` SHALL handle exactly one user-declared effect `E` at depth 0 of `E`'s stack in the row (unifying `E`'s type arguments with that top instance), and SHALL provide a clause for every operation of `E` plus one `return` clause; missing, duplicate or cross-effect operation clauses SHALL be rejected. In each operation clause `resume : R x -> Eff ε' B` re-installs the handler. Operations of other labels (and deeper occurrences of `E`) SHALL be forwarded unchanged; forwarding an `op` node SHALL build a new node whose continuation is the fold of the old continuation, without forcing it. Operation clauses and the `return` clause SHALL be direct-style expressions elaborated at the output row `ε'` by the same effect translation as function bodies, so a pure clause body is lifted automatically. `ret` and `bind` are core terms and SHALL NOT be surface names. Shallow handlers SHALL NOT exist in v1.

#### Scenario: Run state normalises
- **GIVEN** canonical theorem T7 (part a):
  ```qb
  def run_state {S A : Type} {e : Row} (s : S) (body : Unit -> Eff {State S | e} A) : Eff {e} (A, S) :=
    let step := handle body () with
      | State.get () => fun s => resume s s
      | State.put t  => fun _ => resume () t
      | return v     => fun s => (v, s)
    step s
  def counter () : Eff {State Nat} Nat :=
    State.put (State.get () + 1)
    State.put (State.get () + 1)
    State.put (State.get () + 1)
    State.get ()
  ```
- **WHEN** `qb norm` evaluates `run_state 0 counter`
- **THEN** the result is `(3, 3)`

#### Scenario: Run state equals by refl
- **GIVEN** canonical theorem T7 (part b), milestone M5:
  ```qb
  theorem counter_three : run_state 0 counter = (3, 3) := fun _ => (3, 3)
  ```
- **WHEN** `qb check` runs
- **THEN** the theorem is accepted because both sides normalise to `(3, 3)`

### Requirement: Multi-shot resume
`resume` SHALL be a first-class value that MAY be called zero, one or many times, and MAY be stored or returned. Continuations SHALL be immutable closures, so every call resumes from the same state.

#### Scenario: Two flips give four results
- **GIVEN** canonical theorem T8:
  ```qb
  effect Flip where
    flip : Unit -> Bool
  def all_results {A : Type} (body : Unit -> Eff {Flip} A) : List A :=
    handle body () with
    | Flip.flip () => append (resume true) (resume false)
    | return v => cons v nil
  def two () : Eff {Flip} (Bool, Bool) := (Flip.flip (), Flip.flip ())
  ```
- **WHEN** `qb norm` evaluates `all_results two`
- **THEN** the result is `cons (true, true) (cons (true, false) (cons (false, true) (cons (false, false) nil)))`, the four pairs in that order

### Requirement: Value-only dependency
In a block `let x := c` followed by `k`, where `c` has a non-empty or unknown row, the type of `k` SHALL NOT mention `x`; a dependent result must be packed into a Σ. When the row of `c` is known to be empty, `let` SHALL be the ordinary dependent `let`. The check SHALL be postponed while the row is a metavariable.

#### Scenario: Effectful let cannot leak into a type
- **WHEN** the block `let n := State.get ()` then `replicate_vect n 0` is checked against a type that mentions `n`
- **THEN** it is rejected with "the type depends on `n`, which comes from an effectful computation; return `(n ** v)` as a dependent pair"

#### Scenario: Pure dependent let
- **WHEN** the block `let n := 3` then `v`, with `v : Vect Nat n`, is checked in a pure function
- **THEN** it is accepted with type `Vect Nat 3`

### Requirement: Primitive effects
The primitive effects SHALL be exactly `IO` with operations `print : String -> Unit` and `read_line : Unit -> String`, and `Div` with operation `later : Unit -> Unit`. They have no free-monad interpretation in the static layer and no user handler; only the runtime driver interprets them. A computation type whose row contains a primitive effect SHALL be in `Outer`. There SHALL be no `Heap` effect and no `Ref` type in v1.

#### Scenario: IO computation is outer
- **WHEN** the sort of `Unit -> Eff {IO} Unit` is computed
- **THEN** it is `Outer 0`, not `Type 0`
- **AND** a `handle` clause for `IO.print` is rejected with "primitive effects are handled only by the runtime"
