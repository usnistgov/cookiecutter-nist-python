from __future__ import annotations

import hashlib
import json
import logging
import runpy
from pathlib import Path
from textwrap import dedent
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest

from .utils import run_inside_dir

if TYPE_CHECKING:
    from collections.abc import Iterable

logger = logging.getLogger(__name__)

DEFAULT_PYTHON = (
    (Path(__file__).parent.absolute().parent / ".python-version")
    .read_text(encoding="utf-8")
    .strip()
)


# * Actual testing
# ** Utilities


def _add_extras(x: list[str], extras: str | Iterable[str] | None) -> list[str]:
    if extras is None:
        out = x
    elif isinstance(extras, str):
        out = [*x, extras]
    else:
        out = x + list(extras)

    return out


def check_directory(
    path: str | Path,
    extra_files: str | Iterable[str] | None = None,
    extra_directories: str | Iterable[str] | None = None,
    files: list[str] | None = None,
    directories: list[str] | None = None,
    ignore_paths: list[str] | None = None,
    use_jupyter: bool = True,
) -> None:
    """Check path for files and directories"""
    path = Path(path)

    if ignore_paths is None:
        ignore_paths = ["__pycache__", ".venv"]

    if files is None:
        files = [
            ".editorconfig",
            ".git_archival.txt",
            ".gitattributes",
            ".gitignore",
            ".markdownlint.yaml",
            ".pre-commit-config.yaml",
            ".prettierrc.yaml",
            ".prettierignore",
            ".python-version",
            ".pylintrc.toml",
            ".taplo.toml",
            "pyproject.toml",
            "noxfile.py",
            "noxfile.py.lock",
            "CHANGELOG.md",
            "CONTRIBUTING.md",
            "LICENSE",
            "justfile",
            "README.md",
            "AUTHORS.md",
            "uv.lock",
        ]

    if directories is None:
        directories = [
            # These are added by the example creation
            ".nox",
            ".git",
            # These are created from the template
            ".github",
            "config",
            "docs",
            "requirements",
            "src",
            "tests",
            "tools",
        ]
        if use_jupyter:
            directories.append("examples")

    files = _add_extras(files, extra_files)
    directories = _add_extras(directories, extra_directories)

    found_files: list[str] = []
    found_directories: list[str] = []

    for p in Path(path).iterdir():
        if p.name in ignore_paths:
            continue

        if p.is_dir():
            found_directories.append(p.name)
        else:
            found_files.append(p.name)

    assert set(files) == set(found_files)
    assert set(directories) == set(found_directories)


def get_python_version() -> str:
    import sys

    return "{}.{}".format(*sys.version_info[:2])


# ** fixtures
def test_baked_create(example_path: Path) -> None:
    logging.info("in directory %s", Path.cwd())
    assert Path.cwd().resolve() == example_path.resolve()

    extra_files = [".copier-answers.yml"] if "copier" in example_path.name else None
    use_jupyter = "nojupyter" not in example_path.name

    check_directory(path=example_path, extra_files=extra_files, use_jupyter=use_jupyter)


def test_baked_conda_cache_create(example_path: Path, tmp_path: Path) -> None:
    # Nox runs outside the test environment. The rendered helper only needs its logger.
    with patch.dict("sys.modules", {"nox.logger": SimpleNamespace(logger=logger)}):
        tools = runpy.run_path(str(example_path / "tools" / "noxtools.py"))
    check = tools["check_for_change_manager"]

    env = tmp_path / "env.yaml"
    cache = tmp_path / "env.json"
    env.write_bytes(b"dependencies: [python]\n")

    # Start with the old MD5 fingerprint of the same file.
    cache.write_bytes(b'{"env.yaml": "959a48e86a8aecc8e1041626c28c5269"}')
    with check(env, hash_path=cache) as changed:
        assert changed
    expected = hashlib.sha256(env.read_bytes()).hexdigest()
    assert json.loads(cache.read_bytes()) == {env.name: expected}

    with check(env, hash_path=cache) as changed:
        assert not changed

    env.write_bytes(b"dependencies: [python, pytest]\n")
    with check(env, hash_path=cache) as changed:
        assert changed


@pytest.mark.disable
def test_baked_version(example_path: Path) -> None:
    if get_python_version() == DEFAULT_PYTHON:
        run_inside_dir("nox -s build -- ++build version", example_path)


def test_baked_test(example_path: Path, nox_opts: str, nox_session_opts: str) -> None:
    run_inside_dir(
        f"nox {nox_opts} -s test-{get_python_version()} -- {nox_session_opts}",
        example_path,
        env={"TYPER_USE_RICH": "False"},
    )


def test_baked_lint(example_path: Path, nox_opts: str, nox_session_opts: str) -> None:
    if get_python_version() == DEFAULT_PYTHON:
        # Create zizmor.yml to ignore unpinned actions
        # These will be pinned by actions-lock
        path_config = example_path / "zizmor.yml"
        path_config.write_text(
            dedent("""
rules:
  unpinned-uses:
    disable: true
            """),
            encoding="utf-8",
        )
        run_inside_dir(
            f"nox {nox_opts} -s lint -- {nox_session_opts} ++lint-options --stage=manual --skip=typecheck --skip check-hooks-apply --skip check-useless-excludes",
            example_path,
        )
        path_config.unlink()


def test_baked_docs(example_path: Path, nox_opts: str, nox_session_opts: str) -> None:
    if get_python_version() == DEFAULT_PYTHON:
        run_inside_dir(
            f"nox {nox_opts} -s docs -- +d html ++docs-options -W {nox_session_opts}",
            example_path,
        )


def test_baked_typecheck(
    example_path: Path, nox_opts: str, nox_session_opts: str
) -> None:
    run_inside_dir(
        f"nox {nox_opts} -s typecheck-{get_python_version()} -- +m all {nox_session_opts}",
        example_path,
    )


def test_baked_notebook(
    example_path: Path, nox_opts: str, nox_session_opts: str
) -> None:
    if "nojupyter" in example_path.name:
        pytest.skip("no jupyter")

    if (py := get_python_version()) == DEFAULT_PYTHON:
        run_inside_dir(
            f"nox {nox_opts} -s test-notebook-{py} -- {nox_session_opts}",
            example_path,
        )
