import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .lib.commit import Commit
from .lib.repo import Repo, find_git_repo


@dataclass
class PatchArgs:
    output: str | None
    filename: str | None
    list: bool


class Patcher:
    repo: Repo
    commits: list[Commit]
    branch: str
    strip: int

    target_dir: Path

    def __init__(self, repo: Path, output: Path | None, strip: int = 1) -> None:
        self.repo = Repo(repo)
        self.commits = self.repo.get_commits()
        branch = self.repo.get_branch()
        if branch is None:
            raise RuntimeError("Branch not found")
        self.branch = branch
        self.strip = strip

        if output:
            self.target_dir = output
        else:
            self.target_dir = self.get_target_dir()

    def get_target_dir(self) -> Path:
        homedir = Path(os.environ.get("HOME") or "/")
        aportsdir_env = os.environ.get("APORTSDIR")
        aports = Path(aportsdir_env) if aportsdir_env else homedir / "aports"

        match self.branch:
            case "aports-esr":
                return aports / "community/firefox-esr"
            case "aports-stable":
                return aports / "community/firefox"
            case "aports-thunderbird":
                return aports / "community/thunderbird"
            case "aports-aurora":
                return aports / "testing/firefox-developer-edition"
            case "aports-nightly":
                # special case :)
                twoports = homedir / "2ports"
                if twoports.is_dir():
                    return twoports / "testing/firefox-nightly"
                return aports / "testing/firefox-nightly"
            case ref:
                raise RuntimeError(f"Unknown branch name: {ref}")

    def print_list(self) -> None:
        for commit in self.commits[::-1]:
            if commit.filename is None:
                continue
            print(commit)

        if self.branch == "aports-thunderbird":
            subrepo = Repo(self.repo.path / "comm")

            if not (subrepo.path / ".git").exists():
                raise RuntimeError("Submodule 'comm' not initialized")

            subrepo_commits = subrepo.get_commits()
            for commit in subrepo_commits[::-1]:
                if commit.filename is None:
                    continue
                print("[comm]", commit)

    def get_filenames(self) -> list[str]:
        subrepo_commits = []
        if self.branch == "aports-thunderbird":
            subrepo = Repo(self.repo.path / "comm")
            subrepo_commits = subrepo.get_commits()

        return [
            commit.filename
            for commit in self.commits + subrepo_commits
            if commit.filename is not None
        ]

    def cleanup_patches(self) -> None:
        filenames = self.get_filenames()

        # remove patch files that do not exist in the git tree
        existing = self.target_dir.glob("*.patch")
        for file in existing:
            if file.name not in filenames:
                print(f"[-] {file.name}")
                file.unlink()

    def write_commit(self, commit: Commit, output: Path):
        self.repo.format_patch(commit, output)
        if self.strip > 1:
            fixup_patch_file(output, self.repo.path.name)

    def process_commit(self, commit: Commit) -> None:
        # repo = self.repo.path.name
        # deets = f"sha={commit.sha}, parent={commit.parent}"
        # print(f"[handle {repo}] {commit.filename} ({deets})")

        if commit.filename is None:
            if "skip" in commit.tags:
                return
            raise RuntimeError(f"Filename not found for commit {commit.sha}")

        output_file = self.target_dir / commit.filename

        if not output_file.is_file():
            print(f"[+] {commit.filename}")
            self.repo.format_patch(commit, output_file)
            return

        head = self.repo.get_head()
        if head != commit.parent:
            self.repo.switch(commit.parent, detach=True)

        try:
            self.repo.apply_patch(commit, output_file, self.strip)
        except subprocess.CalledProcessError:
            print(f"[*] {commit.filename}")
            self.repo.format_patch(commit, output_file)
            return

        head = self.repo.get_head()
        if head != commit.sha:
            print(f"[*] {commit.filename}")
            self.repo.format_patch(commit, output_file)

    def ensure_comm(self) -> None:
        if self.branch == "aports-thunderbird":
            comm_path = self.repo.path / "comm"
            if not (comm_path / ".git").exists():
                self.repo.update_submodules()

            repo = Repo(comm_path)
            if repo.get_branch() is None:
                repo.switch("aports")

    def run(self, args: PatchArgs) -> None:
        for commit in self.commits[::-1]:
            if args.filename is not None and commit.filename != args.filename:
                continue
            self.process_commit(commit)

        self.repo.switch(self.branch)

        if self.branch == "aports-thunderbird":
            comm_path = self.repo.path / "comm"
            subpatcher = Patcher(comm_path, self.target_dir, 2)
            subpatcher.run(args)


def fixup_patch_file(patch: Path, path: str) -> None:
    with patch.open("r+") as file:
        lines: list[str] = []
        for line in file:
            if line.startswith(("diff --git", "+++", "---")):
                line = line.replace(" a/", f" a/{path}/")
                line = line.replace(" b/", f" b/{path}/")
            lines.append(line)
        _ = file.seek(0)
        file.writelines(lines)
        _ = file.truncate()


def do_patch(args: PatchArgs) -> None:
    path = find_git_repo()

    version_file = path / "browser" / "config" / "version_display.txt"
    if not version_file.is_file():
        print("error: not in a gecko-dev repository")
        sys.exit(1)

    output = Path(args.output) if args.output is not None else None

    patcher = Patcher(path, output)
    patcher.ensure_comm()

    if args.list:
        patcher.print_list()
        return

    patcher.run(args)
    patcher.cleanup_patches()
