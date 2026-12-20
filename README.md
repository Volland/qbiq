<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-wordmark-dark.png">
    <img src="brand/logo-wordmark-light.png" alt="qbiq" width="360">
  </picture>
</p>

# Qbiq

Qbiq is a new language. Its design intent (decisions, requirements, constraints, test specs) is kept as a typed graph in [`tg.md/`](tg.md/) and checked with the `tg` CLI.

**Website:** https://volland.github.io/qbiq/ explains why Qbiq exists and how it works. Its source is in [`site/`](site/).

## Logo

The mark is a cubical Q: an isometric cube with an open hexagonal counter, crossed by an orange bar as the tail. It is generated from geometry by [`brand/build.py`](brand/build.py).

| File | Use |
| --- | --- |
| `brand/logo.svg` | the mark, any size |
| `brand/logo-512.png`, `brand/logo-128.png` | the mark as PNG |
| `brand/logo-wordmark-light.svg` / `.png` | mark and name, light backgrounds |
| `brand/logo-wordmark-dark.svg` / `.png` | mark and name, dark backgrounds |

Regenerate:

```sh
python3 brand/build.py
rsvg-convert -w 512 brand/logo.svg -o brand/logo-512.png
```
