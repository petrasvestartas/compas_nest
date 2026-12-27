# Contributing

You need [uv](https://docs.astral.sh/uv/) and a C++20 compiler: Visual Studio 2022, Xcode, or gcc 10 and newer. The C++
engines are in a git submodule, so clone with `--recurse-submodules`.

```bash
git clone --recurse-submodules https://github.com/petrasvestartas/compas_nest.git
cd compas_nest
uv sync --locked
uv run --no-sync invoke check typecheck test docs
```

`uv sync` builds the package and installs it with all tools into `.venv`. After a change in the C++ code, build again:

```bash
uv sync --locked --reinstall-package compas_nest
```

| Task | What it does |
|---|---|
| `invoke check` | Lint and check the format with Ruff |
| `invoke format` | Fix both |
| `clang-format -i src/*.cpp src/*.hpp` | Format the C++ code |
| `invoke typecheck` | Check the types with Pyright |
| `invoke test` | Run the tests, including the code on these pages |
| `invoke docs` | Build this documentation, with warnings as errors |
| `invoke images` | Run the examples in VS Code and take their pictures again, see `tools/screens/README.md` (Linux) |
| `invoke build` | Build the source distribution and a wheel |

If you change what a compiled module offers, write its type stub again:

```bash
uv run --no-sync python -m nanobind.stubgen -m compas_nest._nfp_nest -o src/compas_nest/_nfp_nest.pyi
```

## Release

The style is that of [OpenNest](https://github.com/petrasvestartas/OpenNest/blob/main/DEVELOPING.md#style-of-the-code). Every push to `main` builds the wheels, tests them, and publishes them on PyPI. Put `[skip ci]` in the message of the
last commit to avoid that. The version comes from the git tags: a tag `v0.2.0` on the pushed commit gives 0.2.0, later
commits give 0.2.0.post1 and so on. Push the tag together with the commit:

```bash
git tag v0.2.0
git push --atomic origin main v0.2.0
```

A pull request builds and tests everything without publishing.
