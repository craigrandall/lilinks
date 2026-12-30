"""Repository file inventory for documentation tools.

Inside a Git work tree, files come from Git: tracked files plus
non-ignored untracked files. Git ignore rules are respected.

Outside a Git work tree, files are discovered by walking the directory
and applying SKIP_DIRS and simple .gitignore names. This fallback is
approximate and does not support wildcard or negation rules.
"""

import os
import posixpath
import subprocess
from pathlib import Path

SKIP_DIRS = {".git", "target", "node_modules"}


def _git_files(root: Path):
    try:
        top = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True,
            check=True,
        ).stdout

        if not os.path.samefile(os.fsdecode(top).strip(), root):
            return None  # Root is inside another repository.

        output = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            check=True,
        ).stdout

    except (OSError, subprocess.CalledProcessError, ValueError):
        return None

    names = {os.fsdecode(name) for name in output.split(b"\0") if name}

    # A tracked file deleted from disk is not available.
    return sorted(name for name in names if (root / name).is_file())


def _ignored_names(root: Path):
    names = set()
    gitignore = root / ".gitignore"

    if gitignore.is_file():
        lines = gitignore.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines()

        for line in lines:
            name = line.strip()

            if (
                name
                and not name.startswith(("#", "!"))
                and not any(char in name for char in "*?[")
            ):
                names.add(name.strip("/"))

    return names


def _walk_files(root: Path):
    skip = SKIP_DIRS | _ignored_names(root)
    found = []

    for current, dirs, names in os.walk(root):
        dirs[:] = sorted(directory for directory in dirs if directory not in skip)

        found.extend(
            Path(current, name).relative_to(root).as_posix()
            for name in names
            if name not in skip
        )

    return sorted(found)


def _ancestors(rel: str):
    parts = rel.split("/")[:-1]
    return ["/".join(parts[: index + 1]) for index in range(len(parts))]


class Repo:
    """The files of one repository root, with case-sensitive lookups."""

    def __init__(self, root):
        self.root = Path(root)

        files = _git_files(self.root)
        self.source = "git: tracked and untracked files, .gitignore applied"

        if files is None:
            files = _walk_files(self.root)
            self.source = (
                "directory walk (not a git work tree; .gitignore applied approximately)"
            )

        self.files = files
        self._files = set(files)
        self._dirs = {directory for file in files for directory in _ancestors(file)}
        self.names = {posixpath.basename(file) for file in files}

    def has(self, rel: str) -> bool:
        """Is rel (repo-relative, POSIX) a file or folder in the repository?"""
        rel = posixpath.normpath(rel)
        return rel in self._files or rel in self._dirs

    def has_link(self, from_file: str, link: str) -> bool:
        """Does a relative link point to a repository file or folder?"""
        path = posixpath.normpath(posixpath.join(posixpath.dirname(from_file), link))

        if path == ".." or path.startswith("../"):
            return False

        return path == "." or self.has(path)
