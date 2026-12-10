from .lib.channel import Channel
from .lib.repo import Repo
from .lib.version import Version


def get_nightly_tag_name(repo: Repo) -> str:
    version_file = repo.path / "browser" / "config" / "version_display.txt"
    with version_file.open() as file:
        version = Version(file.read())

    current_tags = repo.list_aports_tags()
    latest = max(current_tags)

    if latest.major == version.major:
        version.patch += 1
    else:
        version.patch = 1

    return f"aports-nightly-{version.short}"


def get_tag_name(repo: Repo, parent_sha: str) -> str | None:
    branch = repo.get_branch()
    if branch is None:
        raise RuntimeError("Branch not found")

    channel = Channel.from_branch(branch)
    if channel == Channel.NIGHTLY:
        return get_nightly_tag_name(repo)

    tags = repo.list_release_tags()
    for tag, sha in tags.items():
        if sha == parent_sha:
            return f"{branch}-{tag.short}"


def do_tag(base: bool) -> None:
    repo = Repo()

    branch = repo.get_branch()
    if branch is None:
        raise RuntimeError("Branch not found")

    base_sha = repo.get_base_sha()
    if base_sha is None:
        raise RuntimeError("Could not find base commit")

    raw_tags = repo.list_refs("tags")

    tag_name = get_tag_name(repo, base_sha)

    if tag_name is None:
        raise RuntimeError(f"Could not find tag name for base commit {base_sha}")

    target = repo.get_head()

    if base:
        tag_name += "-base"
        target = base_sha

    if f"refs/tags/{tag_name}" in raw_tags:
        print(f"[*] tag {tag_name} already exists")
        return

    print(f"[+] creating tag {tag_name} at {target}")
    repo.create_tag(tag_name, target)
