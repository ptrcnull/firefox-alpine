from dataclasses import dataclass

from .lib.channel import Channel
from .lib.repo import Repo
from .tag import do_tag


@dataclass
class RebaseArgs:
    interactive: bool


def get_latest(repo: Repo) -> tuple[str, str]:
    branch = repo.get_branch()
    if branch is None:
        raise RuntimeError("Branch not found")

    channel = Channel.from_branch(branch)
    if channel == Channel.NIGHTLY:
        refs = repo.list_refs("remotes/origin")
        return ("origin/main", refs["refs/remotes/origin/main"])

    tags = repo.list_release_tags()
    keys = [key for key in tags if key.channel == channel]
    latest = max(keys, key=lambda tag: tag.number)
    return (str(latest), tags[latest])


def do_rebase(args: RebaseArgs) -> None:
    repo = Repo()

    latest, latest_sha = get_latest(repo)

    base_sha = repo.get_base_sha()
    if base_sha is None:
        raise RuntimeError("Could not find base commit")

    updated = False

    if base_sha != latest_sha:
        print(f"[+] updating onto {latest}")
        updated = True
    else:
        print("[*] rebasing on current base commit")

    repo.rebase(latest_sha, args.interactive)

    if updated:
        do_tag(True)
