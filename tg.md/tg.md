# Project

This directory defines the high-level concepts, business logic and architecture of the project in markdown, managed with the `tg` CLI (compatible with lat.md). Run `tg check` to validate it.

- [[overview]] — the Qbiq language spec v0.3: goals, the two levels, effects, cubical layer, surface, elaboration, tactics, runtime
- [[principles]] — four project-wide decisions every ADR is measured against: minimal language, port do not invent, teach every cut, small trusted kernel
- [[constraints]] — type-theoretic rules Qbiq cannot change: Cubical Agda rules, fire triangle, K vs univalence, Girard, positivity
- [[concepts]] — glossary: fibrant and outer types, rows, labels, computation type, handlers, interval, faces, Kan operations
- [[idioms]] — how to replace every cut feature; the targets of teaching errors
- [[milestones]] — the effects-first v1 plan M1–M10, v1.1 and v2, with the scenarios that gate each
- [[code-ontology]] — shared vocabulary of intent types and typed edges between intent and code
- [[brand]] — the cubical Q logo and palette
- [[site]] — the static website in site/ that explains why Qbiq exists and how it works
