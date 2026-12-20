# macros Specification

## Purpose
Qbiq is homoiconic in the way Lean 4 is: every parse produces a `Syntax` tree that is ordinary Qbiq data, the grammar is extensible by syntax categories and `syntax` declarations, and macros are Qbiq programs that rewrite `Syntax` under hygiene. Metaprograms run in two tiers of algebraic effects handled by the elaborator: `Macro` (syntax only) and `Elab` (types and metavariables), with `Tactic` built on `Elab`. The convenience syntax of `std` (`if`, `&&`, comparisons, records, `?`, `for`) is defined here as `Macro`-tier macros, so the kernel never sees it. The macro system, user syntax and `std` sugar are delivered in milestone M4b; the `Elab` tier with M9. It realizes ADR 0028 (homoiconic extensible grammar), ADR 0029 (Macro and Elab tiers) and ADR 0030 (sugar lives in std), and ports Ullrich and de Moura, *Beyond Notations* (IJCAR 2020).

## Requirements

### Requirement: Syntax trees
The parser SHALL produce `Syntax`, a `std` inductive type with an atom form (a token), an identifier form (a name with its macro scopes) and a node form (a kind name and a list of children). Every `Syntax` value from the parser SHALL carry its source position and its leading and trailing trivia (comments and whitespace). `Syntax` SHALL be a fibrant type usable in ordinary code and proofs. Printing an unchanged `Syntax` tree SHALL reproduce the source exactly.

#### Scenario: Unchanged syntax prints back identically
- **GIVEN** a file with comments, blank lines and irregular spacing
- **WHEN** it is parsed to `Syntax` and printed with no macro applied
- **THEN** the printed text is byte-for-byte the original file

#### Scenario: Syntax is ordinary data
- **GIVEN** `def count_nodes (s : Syntax) : Nat` defined by `match` on the `Syntax` forms
- **WHEN** it is applied to the quotation `` `(f a b) ``
- **THEN** `qb norm` returns a natural number like any other function

### Requirement: Syntax categories and declarations
The grammar SHALL be organised in syntax categories: `term`, `command`, `tactic`, `pattern` and `row` are built in, and `declare_syntax_cat c` adds one. A `syntax` command SHALL add a production with a precedence to a category, built from string atoms, categories at a precedence, and the repetition forms `,*` and `*`. A declaration SHALL be usable from the next command on, in the same file and in every file that imports it. Parsing a file SHALL therefore require processing its imports.

#### Scenario: User syntax is usable on the next command
- **GIVEN**
  ```qb
  syntax term " |> " term:51 : term
  macro_rules
    | `($x |> $f) => `($f $x)
  def three : Nat := 1 |> succ |> succ
  ```
- **WHEN** `qb check` runs
- **THEN** `three` elaborates to `succ (succ 1)`

### Requirement: Quotation and splicing
`` `(e) `` SHALL quote `term` syntax and `` `(cat| e) `` syntax of category `cat`, producing a `Syntax` value. Inside a quotation, `$x` SHALL splice a `Syntax` value or, where a `Term` is accepted, a reflected `Term`; `$xs,*` and `$xs*` SHALL splice sequences. In a `macro_rules` alternative, a quotation used as a pattern SHALL match `Syntax` and bind the spliced names.

#### Scenario: Pattern quotation binds parts
- **WHEN** the alternative `` | `(if $c then $a else $b) => … `` is applied to the syntax of `if x then 1 else 2`
- **THEN** `c`, `a` and `b` are bound to the syntax of `x`, `1` and `2`

### Requirement: Hygiene
Macro expansion SHALL be hygienic by macro scopes: each expansion step SHALL tag every identifier a quotation introduces with a fresh scope, so introduced names neither capture nor are captured by names at the use site. Identifiers that come from the macro's input SHALL keep their scopes. Global references in a quotation SHALL resolve where the macro was defined.

#### Scenario: Macro names do not capture
- **GIVEN** `` macro "twice " e:term : term => `(let tmp := $e; tmp + tmp) ``
- **WHEN** `let tmp := 5; twice (tmp + 1)` is elaborated
- **THEN** the result is `12`: the macro's `tmp` and the user's `tmp` are different variables

### Requirement: Macro and Elab tiers
Metaprograms SHALL run in algebraic effects that the elaborator handles. `Macro` SHALL offer fresh macro scopes, the current position and failure, and nothing that inspects types; a `macro_rules` alternative SHALL have row `{Macro, Div, Exn MacroError}`. `Elab` SHALL extend `Macro` with `elab`, `infer`, `whnf`, `unify`, `new_meta`, `assign` and `instantiate_metas`; an `elab_rules : term` alternative SHALL have row `{Elab, Div, Exn ElabError}` and return a reflected `Term`. `Tactic` SHALL extend `Elab` (see the `tactics` capability). No tier SHALL allow `IO`. Every core term any tier produces SHALL be re-checked by the kernel.

#### Scenario: Macro cannot see types
- **WHEN** a `macro_rules` alternative calls `infer`
- **THEN** it is rejected: "`infer` is an `Elab` operation; a macro may only use `Macro` operations. Use `elab_rules`."

#### Scenario: Elab rule is type-directed
- **GIVEN** an `elab_rules : term` for the anonymous constructor `` `(< $xs,* >) `` that reads the expected type, finds its single constructor and elaborates the arguments against its fields
- **WHEN** `def p : (Nat, Bool) := <1, true>` is checked
- **THEN** it elaborates to `(1, true)`

### Requirement: Metaprogram fuel
Macro expansion, `elab_rules` and tactics SHALL share one fuel limit counted in `Div.later` steps (default 10 000 000, set by `qb check --meta-fuel N`). Expansion SHALL also stop after 512 nested macro steps at one position. Running out SHALL be reported at the span being expanded, and checking SHALL continue with the next declaration.

#### Scenario: Looping macro is stopped
- **GIVEN** `` macro "loop!" : term => `(loop!) ``
- **WHEN** `def x : Nat := loop!` is checked
- **THEN** it reports "macro expansion exceeded 512 nested steps" at `loop!` and checks the rest of the file

### Requirement: Std sugar
`std` SHALL define the following as `Macro`-tier syntax, each with exactly one spelling and an unexpander so that diagnostics print it back:
- `if c then a else b`, short-circuit `a && b` and `a || b`, and `!b`, expanding to `match` on `Bool`;
- `==`, `!=`, `<`, `<=`, `>`, `>=`, binary `-`, `/` and `%`, expanding to calls by name (`beq`, `bne`, `lt`, `le`, `gt`, `ge`, `sub`, `div`, `mod`), which instances resolve;
- `structure S binders where field : T …`, expanding to a one-constructor `inductive` with named fields; the instance `{ f := v, … }`; and the update `{ s with f := v }`, expanding to the constructor applied to the new and the projected old fields;
- `e?`, expanding to `match e with | ok x => x | err r => absurd (Exn.raise r)`;
- `for x in xs do body`, expanding to `for_each xs (fun x => body)`, a recursive `std` function;
- list literals `[a, b, c]`, expanding to `cons` chains.

`std` SHALL also define the teaching-error macros for `while`, `loop`, `mut`, `lazy`, `force`, `codata` and `Ref` (see surface-syntax, Teaching errors for cut features).

#### Scenario: If expands to match
- **WHEN** `qb expand` is run on `def max (a b : Nat) : Nat := if a < b then b else a`
- **THEN** it prints `def max (a b : Nat) : Nat := match lt a b with | true => b | false => a`, with no type checking performed

#### Scenario: And short-circuits
- **GIVEN** `def boom (u : Unit) : Eff {Exn String} Bool := Exn.raise "boom"`
- **WHEN** `false && boom ()` is run under an `Exn` handler
- **THEN** the result is `false` and no exception is raised, because `&&` expands to `match false with | true => boom () | false => false`

#### Scenario: Record update rebuilds the record
- **GIVEN** `structure Point where x : Nat; y : Nat` and `p : Point` with `p.x = 1`, `p.y = 2`
- **WHEN** `{ p with y := 5 }` is normalised
- **THEN** the result is `Point.mk 1 5`
