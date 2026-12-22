# Installation

## From PyPI

```bash
pip install compas_nest
```

You need COMPAS 3 and Python 3.9 or newer. There are ready-made wheels for:

| System | Python 3.9, 3.10, 3.11 | Python 3.12 and newer |
|---|---|---|
| Windows x64 | yes | yes |
| macOS 11 or newer, Intel and Apple silicon | yes | yes |
| Linux x86_64 (glibc 2.28 or newer) | yes | yes |

On other systems, `pip` builds the package from source. That needs a C++20 compiler.

The examples draw their results with compas_viewer, which needs Python 3.12 or newer:

```bash
pip install "compas_nest[viewer]"
```

## With COMPAS 2

Version 0.2 and later need COMPAS 3. For COMPAS 2, stay with the older version:

```bash
pip install "compas_nest<0.2"
```

## In Rhino 8

Python scripts in Rhino 8 run on Python 3.9. Add this line at the top of the script:

```python
# r: compas_nest
```

## From source

You need a C++20 compiler (Visual Studio 2022, Xcode, or gcc 10 and newer) and
[uv](https://docs.astral.sh/uv/). The C++ engines are in a git submodule, so clone with `--recurse-submodules`.

```bash
git clone --recurse-submodules https://github.com/petrasvestartas/compas_nest.git
cd compas_nest
bash bash/install.sh
```

This makes a virtual environment in `.venv`, installs everything for development, and builds the package. On Windows,
use Git Bash. After a change in the C++ code:

```bash
bash bash/build.sh --test
```

With conda:

```bash
conda env create -f environment.yml
conda activate compas_nest
pip install --no-build-isolation -ve .
```

## Build the documentation

```bash
source .venv/bin/activate
mkdocs serve
python docs/make_images.py 09   # makes the picture of example 09 again
```
