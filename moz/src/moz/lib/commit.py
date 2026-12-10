import re
import subprocess
from pathlib import Path


class Commit:
    repo: Path
    sha: str
    raw: str
    tags: list[str]
    filename: str | None

    def __init__(self, repo: Path, sha: str) -> None:
        self.repo = repo
        self.sha = sha
        self.raw = subprocess.run(
            ["git", "cat-file", "-p", sha], stdout=subprocess.PIPE, check=True, cwd=repo
        ).stdout.decode()

        raw_filename = "unknown"

        for line in self.raw.splitlines():
            if ".patch" in line:
                raw_filename = line
                break

        match = re.match(r"\[(.*)\] (.*)", raw_filename)
        if match is None:
            self.filename = raw_filename
            self.tags = []
        else:
            self.filename = match.group(2)
            self.tags = match.group(1).split(",")

        if self.filename == "unknown":
            self.filename = None

    @property
    def parent(self) -> str | None:
        parentm = re.findall(r"parent (.*)", self.raw)
        if len(parentm) == 0:
            return None
        if isinstance(parentm[0], str):
            return parentm[0]
        return None

    def format_patch(self, output: Path | str) -> None:
        cmd = [
            "git",
            "format-patch",
            "-1",
            self.sha,
            "--output=" + str(output),
        ]
        _ = subprocess.run(cmd, check=True, cwd=self.repo)

    def __repr__(self) -> str:  # pyright: ignore[reportImplicitOverride]
        if len(self.tags) == 0:
            return f'Commit("{self.filename}")'
        else:
            return f'Commit("{self.filename}", tags={self.tags})'
