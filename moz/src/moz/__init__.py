#!/usr/bin/env python3

import argparse

from .patch import PatchArgs, do_patch
from .readme import do_readme
from .rebase import RebaseArgs, do_rebase
from .tag import do_tag
from .version import VersionArgs, do_version


class Args(argparse.Namespace):
    cmd: str  # pyright: ignore [reportUninitializedInstanceVariable]

    # version
    release: str | None  # pyright: ignore [reportUninitializedInstanceVariable]

    # patch
    output: str | None  # pyright: ignore [reportUninitializedInstanceVariable]
    filename: str | None  # pyright: ignore [reportUninitializedInstanceVariable]
    list: bool  # pyright: ignore [reportUninitializedInstanceVariable]

    # tag
    base: bool  # pyright: ignore [reportUninitializedInstanceVariable]

    # rebase
    interactive: bool  # pyright: ignore [reportUninitializedInstanceVariable]

    @staticmethod
    def parse() -> "Args":
        parser = argparse.ArgumentParser()
        _ = parser.add_argument("--release", help="Alpine release to use (e.g. v3.24)")

        cmds = parser.add_subparsers(dest="cmd")

        patch = cmds.add_parser("patch")
        _ = patch.add_argument(
            "--output",
            help="APKBUILD directory to use (default: detected from branch name)",
        )
        _ = patch.add_argument("--filename", help="Single patch filename to apply")
        _ = patch.add_argument("--list", action="store_true", help="Only list commits")

        _ = cmds.add_parser("readme")

        tag = cmds.add_parser("tag")
        _ = tag.add_argument(
            "--base",
            action="store_true",
            help="Create base tag for the current version",
        )

        rebase = cmds.add_parser("rebase")
        _ = rebase.add_argument(
            "--interactive",
            "-i",
            action="store_true",
            help="Perform interactive rebase",
        )

        nsp = Args()
        return parser.parse_args(namespace=nsp)


def main() -> None:
    args = Args.parse()

    match args.cmd:
        case "patch":
            args = PatchArgs(args.output, args.filename, args.list)
            do_patch(args)
        case "readme":
            do_readme()
        case "tag":
            do_tag(args.base)
        case "rebase":
            args = RebaseArgs(args.interactive)
            do_rebase(args)
        case _:
            args = VersionArgs(args.release)
            do_version(args)


if __name__ == "__main__":
    main()
