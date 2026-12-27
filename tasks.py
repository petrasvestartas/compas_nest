import os
import site
import sys
import tempfile
from pathlib import Path

from invoke.context import Context
from invoke.tasks import task


@task
def check(ctx: Context) -> None:
    """Run linting and formatting checks."""
    ctx.run("ruff check .")
    ctx.run("ruff format --check .")


@task
def lint(ctx: Context) -> None:
    """Run Ruff linting."""
    ctx.run("ruff check .")


@task(name="format")
def format_code(ctx: Context) -> None:
    """Apply Ruff fixes and formatting."""
    ctx.run("ruff check --fix .")
    ctx.run("ruff format .")


@task
def typecheck(ctx: Context) -> None:
    """Run Pyright on the installed package."""
    ctx.run(f'pyright --pythonpath "{sys.executable}"')
    ctx.run(
        "pyright --verifytypes compas_nest --ignoreexternal",
        env={"PYTHONPATH": os.pathsep.join(site.getsitepackages())},
    )


@task
def test(ctx: Context) -> None:
    """Run the tests."""
    ctx.run("pytest")


@task
def docs(ctx: Context) -> None:
    """Build the documentation strictly into a temporary directory."""

    with tempfile.TemporaryDirectory(prefix="compas-nest-docs-") as directory:
        ctx.run(f'mkdocs build --strict --site-dir "{directory}"')


@task
def images(ctx: Context) -> None:
    """Run the examples in VS Code and take their pictures again, see tools/screens/README.md."""
    ctx.run(f'"{sys.executable}" tools/screens/capture.py')
    ctx.run(f'"{sys.executable}" docs/make_images.py')


@task
def build(ctx: Context, output_directory: str = "dist") -> None:
    """Build the source distribution, a wheel from it, and check their metadata."""
    ctx.run(f'uv build --out-dir "{output_directory}"')
    files = " ".join(f'"{path}"' for path in Path(output_directory).glob("compas_nest-*"))
    ctx.run(f"twine check --strict {files}")
