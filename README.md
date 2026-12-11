# Formal verification workflow experiments

This repository contains small, parallel harnesses for checking database-query
rewrite ideas:

- [`toy-dafny/`](toy-dafny/README.md) runs Python/SQLite adapters through a
  reviewed Python-to-Dafny lowering and verifies the generated Dafny models.
- [`toy-crosshair/`](toy-crosshair/README.md) runs CrossHair's `diffbehavior`
  over its own copies of the Python/SQLite adapter examples.
- [`toy-pastalean/`](toy-pastalean/README.md) uses PastaLean's Python-to-Lean
  translation and audited theorem-verification workflow, with independent
  SQLite differential checks.

The PastaLean toy deliberately keeps translation, proof, and finite differential
results separate. See its README for the pinned upstream revision, setup, and
trust limitations.
