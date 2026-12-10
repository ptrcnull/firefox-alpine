import re
from pathlib import Path


class Commit:
    repo: Path
    sha: str
    raw: str

    message: str
    parent: str
    author_date: str
    committer_date: str

    filename: str | None
    tags: list[str]

    def __init__(self, repo: Path, sha: str, raw: str) -> None:
        self.repo = repo
        self.sha = sha
        self.raw = raw

        self.message = ""

        got_headers = False

        for line in self.raw.splitlines():
            if got_headers:
                self.message += line + "\n"
                continue

            if line == "":
                got_headers = True
                continue

            key, value = line.split(" ", maxsplit=1)

            if key == "author":
                self.author_date = " ".join(value.split(" ")[-2:])

            if key == "committer":
                self.committer_date = " ".join(value.split(" ")[-2:])

            if key == "parent":
                self.parent = value

        raw_filename = self.message.split("\n")[0]

        self.filename = None
        self.tags = []

        match = re.match(
            r"(?:[\[\{](?P<tags>.*)[\]\}] )?(?P<filename>.*\.patch)?", raw_filename
        )
        if match is not None:
            self.filename = match.group("filename")
            tags = match.group("tags")
            if tags:
                self.tags = tags.split(",")

    def __repr__(self) -> str:  # pyright: ignore[reportImplicitOverride]
        return f'Commit("{self.filename}", sha="{self.sha}", tags={self.tags})'
