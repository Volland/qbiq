---
type: Decision
---
# Site

How Qbiq presents itself on the web: a single static page published from the repository.

## Static project website

`site/` holds one hand-written HTML page with a stylesheet and a small highlighter, no build step and no dependencies, published to GitHub Pages by `.github/workflows/pages.yml`.

The page explains why Qbiq exists and how it works, using only the spec: goals and prior art from the overview, the canonical theorems as examples, the kept-and-cut table from the idioms, and the milestones. When the spec changes, the page must follow it.

It follows spec v0.3: every example is in the Lean-shaped ASCII syntax of ADR 0027, "code is data" (homoiconic `Syntax`, `syntax` and `macro_rules`, `qb expand`) is one of its six ideas, and the minimal table has three columns, built-in, `std` sugar and cut, as in the overview.

- motivated_by:: [[adr:0027]] {note: "examples use the Lean-shaped surface"}
- motivated_by:: [[adr:0030]] {note: "the minimal table separates built-in grammar from std sugar"}

- motivated_by:: [[principles#Minimal language]] {note: "no framework, no build step"}
- motivated_by:: [[overview#Qbiq Language Overview]] {weight: primary, note: "the page restates the overview; where they differ, the spec wins"}
- motivated_by:: [[brand#Cubical Q logo]] {note: "the workflow copies brand/logo.svg into the published site"}

<option id="generator" outcome="rejected">

A static-site generator (Astro, Hugo, mdBook). It would render the spec files directly, but it adds a toolchain for what is one page today.

</option>
