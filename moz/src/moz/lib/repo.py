from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .commit import Commit
from .version import Version


class Repo:
    path: Path

    def __init__(self, path: Path | None = None) -> None:
        if path is None:
            path = find_git_repo()

        if not (path / ".git").exists():
            raise RuntimeError(f"Not a Git repository: {path}")

        self.path = path

    def get_head(self) -> str:
        cmd = ["git", "rev-parse", "HEAD"]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, check=True, cwd=self.path)
        return res.stdout.decode().strip()

    def get_commit(self, sha: str) -> Commit:
        raw = subprocess.run(
            ["git", "cat-file", "-p", sha],
            stdout=subprocess.PIPE,
            check=True,
            cwd=self.path,
        ).stdout.decode()

        return Commit(sha, raw)

    def format_patch(self, commit: Commit, output: Path) -> None:
        cmd = [
            "git",
            "format-patch",
            "-1",
            commit.sha,
            "--output=" + str(output),
        ]
        _ = subprocess.run(cmd, check=True, cwd=self.path)

    def get_commits(self, sha: str | None = None) -> list[Commit]:
        if sha is None:
            sha = self.get_head()

        commits = [self.get_commit(sha)]

        while commits[-1].parent:
            commit = self.get_commit(commits[-1].parent)
            if commit.filename is None and "skip" not in commit.tags:
                break

            commits.append(commit)

        return commits

    def list_release_tags(self) -> dict[Version, str]:
        return {
            Version.from_tag(tag): sha
            for tag, sha in self.list_refs("tags").items()
            if tag.startswith("refs/tags/FIREFOX_") and tag.endswith("_RELEASE")
        }

    def list_aports_tags(self) -> dict[Version, str]:
        return {
            Version.from_tag(tag): sha
            for tag, sha in self.list_refs("tags").items()
            if tag.startswith("refs/tags/aports-") and not tag.endswith("-base")
        }

    def list_refs(self, kind: str) -> dict[str, str]:
        refs: dict[str, str] = {}

        packed = self.path / ".git" / "packed-refs"
        if packed.is_file():
            with packed.open() as file:
                for line in file:
                    if line.startswith("#"):
                        continue
                    if f" refs/{kind}/" not in line:
                        continue
                    hash, target = line.strip().split(" ", maxsplit=1)
                    refs[target] = hash

        refs_dir = self.path / ".git" / "refs" / kind
        for path in refs_dir.glob("**/*"):
            if not path.is_file():
                continue

            with path.open() as file:
                hash = file.read().strip()
                target = str(path.relative_to(self.path / ".git"))
                refs[target] = hash

        return refs

    def apply_patch(self, commit: Commit, patch: Path, strip: int = 1) -> None:
        env = os.environ.copy()
        env["GIT_COMMITTER_DATE"] = commit.committer_date or ""

        try:
            _ = subprocess.run(
                ["git", "am", f"-p{strip}", patch],
                env=env,
                check=True,
                cwd=self.path,
            )
        except subprocess.CalledProcessError:
            _ = subprocess.run(
                ["git", "am", "--abort"],
                check=True,
                cwd=self.path,
            )
            raise

    def get_base_sha(self) -> str | None:
        commits = self.get_commits()
        return commits[-1].parent

    def get_branch(self) -> str | None:
        refs = self.list_refs("heads")
        head = self.get_head()
        for ref, sha in refs.items():
            if sha == head:
                return ref[len("refs/heads/") :]

    def switch(self, target: str, detach: bool = False) -> None:
        cmd = ["git", "switch", target]
        if detach:
            cmd.append("--detach")
        _ = subprocess.run(cmd, check=True, cwd=self.path)

    def update_submodules(self) -> None:
        cmd = ["git", "submodule", "update", "--init", "--recursive"]
        _ = subprocess.run(cmd, check=True, cwd=self.path)

    def create_tag(self, name: str, target: str) -> None:
        cmd = ["git", "tag", name, target]
        _ = subprocess.run(cmd, check=True, cwd=self.path)

    def rebase(self, target: str, interactive: bool = False) -> None:
        cmd = ["git", "rebase", target]
        if interactive:
            cmd.append("-i")
        _ = subprocess.run(cmd, check=True, cwd=self.path)


def find_git_repo() -> Path:
    path = Path(".").absolute()

    while not (path / ".git").exists():
        path = path.parent
        if path == Path("/"):
            raise RuntimeError("Could not find Git repository")

    return path
