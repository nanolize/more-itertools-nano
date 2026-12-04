# more-itertools-nano

[![nanolized by nanolize](https://img.shields.io/badge/nanolized_by-nanolize-76B900?style=flat&labelColor=050607)](https://nvlabs.github.io/nanolize/)
[![Upstream](https://img.shields.io/badge/upstream-more--itertools%2Fmore--itertools%40ceafee8c-050607?style=flat&labelColor=16181B)](https://github.com/more-itertools/more-itertools/tree/ceafee8ce96f4bc1eb74c528bc247c91d648a0bb)
[![Rewritten Tokens](https://img.shields.io/badge/rewritten_tokens-%E2%88%9259.2%25-76B900?style=flat&labelColor=050607)](#2-size--scope-breakdown)
[![Behavior Checks](https://img.shields.io/badge/behavior_checks-10%2F10_pass-76B900?style=flat&labelColor=050607)](#3-verification--benchmarks)
[![License](https://img.shields.io/badge/license-MIT-4C7614?style=flat&labelColor=050607)](LICENSE)

A [*nanolize*](https://nvlabs.github.io/nanolize/) rewrite of [`more-itertools/more-itertools`](https://github.com/more-itertools/more-itertools/tree/ceafee8ce96f4bc1eb74c528bc247c91d648a0bb) at commit `ceafee8c` — **59.2% fewer rewritten tokens** (`75,445 → 30,815`, `−60.6%` code lines), keeping all **6 / 6 capabilities** and passing all **10 / 10 frozen behavior checks** (`857` test cases) and **3 / 3 installation checks**.

> The original upstream README is preserved in [`README.rst`](README.rst). To inspect the exact rewrite diff against the upstream snapshot, run `git diff ba87ad9a 56b3b70c` (the upstream snapshot and the rewrite, the first two commits of this repository).

---

## 1. Nanolization Summary

| Field | Value |
|---|---|
| **Upstream Repository** | [`more-itertools/more-itertools`](https://github.com/more-itertools/more-itertools) |
| **Base Commit** | [`ceafee8ce96f4bc1eb74c528bc247c91d648a0bb`](https://github.com/more-itertools/more-itertools/tree/ceafee8ce96f4bc1eb74c528bc247c91d648a0bb) (`ceafee8c`) |
| **License** | MIT License ([`LICENSE`](LICENSE)) |
| **Domain / Language** | Iterator building blocks & recipes · Python (`>=3.11`) |
| **Scope** | `all` — **6 / 6** capabilities retained & verified (`0` dropped) |
| **Rewritten Code Size** | `75,445 → 30,815` tokens (**−59.2%**, 40.84% retained; source `28,865`, config `1,950`) · `8,535 → 3,363` lines (**−60.6%**) · `4 → 4` rewritten files |
| **Kept Verbatim** | `4` carried files (`LICENSE`, `README.rst`, `more_itertools/py.typed`, `pyproject.toml`), plus `more_itertools/__init__.py{,i}` unchanged |
| **Behavior Checks** | **10 / 10 passed** (`857` test cases; `4` designed test files + `1` scenario file = `5` files under `tests/nanolize_contracts/`, plus `mypy` stubtest) |
| **Installation Checks** | **3 / 3 passed** (build, install, import) |
| **Performance Criteria** | Not measured (`performance=off`) |
| **Run Status** | `succeeded` (no gaps; see [Section 4](#4-verification-scope--known-gaps)) |
| **Run Cost & Wall Time** | `$57.24` · `1h 26min` |
| **Harness & Agent** | *nanolize* (`main@e79de5dd`, v0.8.0) · Claude Fable 5.2 (`effort=high`, `scope=all`, `unattended=on`, `pair=on`, `parallel=on`, `untested=rewrite`) · `2026-12-02` |

---

## 2. Size & Scope Breakdown

Measured across source and configuration files (excluding tests; tiktoken `cl100k_base`):

| Category | Files (Orig → Nano) | Lines (Orig → Nano) | Tokens (Orig → Nano) | Token Change |
|---|---:|---:|---:|---:|
| **Rewritten source & config** (nano: `28,865` source, `1,950` config) | 4 → 4 (code) | 8,535 → 3,363 | 75,445 → 30,815 | **−59.2%** |
| **Kept verbatim** (`LICENSE`, `README.rst`, `py.typed`, `pyproject.toml`, `__init__.py{,i}`) | 6 → 6 | — | — | 0.0% |

- Note on documentation tokens: Upstream `more_itertools` carries extensive inline docstrings and embedded doctest examples across `more.py` and `recipes.py`; removing non-runtime docstrings accounts for a substantial portion of the `−59.2%` token reduction alongside tighter implementations.

---

## 3. Verification & Benchmarks

### 3.1 Run Verification Summary

| Verification Track | Result | Notes |
|---|---|---|
| **Frozen behavior checks** | **10 / 10 pass** | `857` test cases including upstream unit tests, `mypy.stubtest`, and `5` designed contract/scenario files (`23` scenario cases) under `tests/nanolize_contracts/` |
| **Installation checks** | **3 / 3 pass** | Package builds, installs, and imports cleanly |
| **Performance criteria** | Not measured | `performance=off` for the 2026-12-02 benchmark batch |
| **Run cost & wall time** | `$57.24` · `1h 26min` | End-to-end *nanolize* rewrite run (queueing not counted) |

---

## 4. Verification Scope & Known Gaps

*nanolize* reports verification outcomes and boundaries explicitly rather than claiming complete equivalence:

- **Run status**: `succeeded` (`0` recorded gaps; all `6 / 6` capabilities verified).
- **Docstrings & doctests**: Upstream's `164` docstring doctests were not collected by pytest during the run, and function docstrings were omitted in the rewritten implementation modules (`more.py`, `recipes.py`).
- **No performance checks**: Run executed with `performance=off`.
- **Advisory size target**: Met (`40.84%` retained vs 50% target).

---

## 5. Quick Start

### Installation

Requires Python 3.11+.

```bash
git clone https://github.com/nanolize/more-itertools-nano.git
cd more-itertools-nano

python -m pip install -e .
```

### Basic Usage

```python
import more_itertools as mit

print(list(mit.chunked(range(7), 3)))          # [[0, 1, 2], [3, 4, 5], [6]]
print(list(mit.windowed([1, 2, 3, 4], 3)))     # [(1, 2, 3), (2, 3, 4)]
print(list(mit.collapse([[1, [2, 3]], 4])))    # [1, 2, 3, 4]
```

### Running Tests

```bash
# Run frozen nanolize contract tests
python -m pytest tests/nanolize_contracts

# Run full unit test suite
python -m unittest discover -s tests
```

---

## 6. Repository Layout & Differences from Upstream

### Layout

- `more_itertools/` — Rewritten library (`more.py`, `more.pyi`, `recipes.py`, `recipes.pyi`, `__init__.py`, `__init__.pyi`, `py.typed`)
- `docs/` — Sphinx build configuration
- `tests/` — Upstream unit tests plus `5` frozen contract & scenario test files under `tests/nanolize_contracts/`
- `pyproject.toml` — Packaging metadata (`flit_core`)

### Key Differences from Upstream (`ceafee8c`)

- **Rewritten core & stubs**: `more.py`, `recipes.py`, and their `.pyi` typing stubs rewritten cleanly (`8,535 → 3,363` lines, `−60.6%`; `75,445 → 30,815` tokens, `−59.2%`), verified by both runtime tests and `mypy.stubtest`.
- **Non-functional repo files trimmed**: `.github/`, `.gitattributes`, `.readthedocs.yaml`, `MANIFEST.in`, `Makefile`, `requirements/`, `setup.cfg`, and `tox.ini` were removed during nanolization.
- **Preserved documentation**: Upstream [`README.rst`](README.rst) is kept at the repository root (also required by `pyproject.toml`) with a top notice linking here, and [`LICENSE`](LICENSE) is preserved verbatim.
- **Inspecting exact changes**: Commit 1 (`ba87ad9a`) is the unmodified upstream snapshot at `ceafee8c`; Commit 2 (`56b3b70c`) applies the nanolized rewrite and documentation. Later commits change this document only.

---

## 7. About *nanolize*, License & Citation

[*nanolize*](https://nvlabs.github.io/nanolize/) rewrites a repository from scratch into a nano one — cutting code tokens while preserving selected behaviors under frozen verification.

- **Project Page**: [nvlabs.github.io/nanolize/](https://nvlabs.github.io/nanolize/)
- **Documentation**: [ggeeyyi.github.io/nanolize-docs/](https://ggeeyyi.github.io/nanolize-docs/)
- **Organization**: [github.com/nanolize](https://github.com/nanolize)

### License & Attribution

This repository is a derivative work of [more-itertools](https://github.com/more-itertools/more-itertools) and remains licensed under the **MIT License** (see [`LICENSE`](LICENSE)). All original copyrights belong to Erik Rose and more-itertools contributors.

### Citation

```bibtex
@misc{more_itertools,
  title        = {more-itertools: More routines for operating on iterables, beyond itertools},
  author       = {Erik Rose and Bo Bayles and contributors},
  howpublished = {\url{https://github.com/more-itertools/more-itertools}},
  year         = {2012}
}

@techreport{nanolize2026,
  title  = {nanolize Code with Agents},
  author = {{nanolize Contributors}},
  year   = {2026}
}
```
