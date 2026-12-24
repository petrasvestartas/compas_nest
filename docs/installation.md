# Installation

```bash
pip install compas_nest
```

You need Python 3.12 or newer and COMPAS 3. There are ready-made wheels for these systems, each for all Python versions
from 3.12 on:

| System | Processor |
|---|---|
| Windows | x64 |
| macOS 11 or newer | Intel and Apple silicon |
| Linux, glibc 2.28 or newer | x86_64 |

On other systems, `pip` builds the package from source. That needs a C++20 compiler.

To check the installation:

```python
import compas_nest

print(compas_nest.__version__)
```

## The viewer

The examples show their results in [COMPAS Desktop](https://github.com/compas-dev/compas_desktop). Nesting works without
it. COMPAS Desktop is not on PyPI yet, so install it from GitHub, after `compas_nest`:

```bash
pip install "compas_desktop @ git+https://github.com/compas-dev/compas_desktop"
```

This needs git. It also replaces your COMPAS with the development version that COMPAS Desktop is built on, so use a
separate virtual environment if you need the released one.

## With COMPAS 2 or an older Python

Version 0.2 and later need COMPAS 3 and Python 3.12. For COMPAS 2 or Python 3.9 to 3.11, stay with the old version 0.1:

```bash
pip install "compas_nest==0.1.0"
```

Rhino 8 has Python 3.9, so a script there starts with `# r: compas_nest==0.1.0` and gets this old version. For all three
solvers in Rhino, use the [OpenNest plug-in](https://petrasvestartas.github.io/OpenNest/).
