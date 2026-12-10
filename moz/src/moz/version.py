import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.client import HTTPResponse


@dataclass
class VersionArgs:
    release: str | None


def parse_versions(resp: HTTPResponse) -> dict[str, str]:
    data = json.load(resp)  # pyright: ignore[reportAny]

    res: dict[str, str] = {}

    if not isinstance(data, dict):
        raise TypeError(f"data is not a dict: {data}")

    for key, value in data.items():  # pyright: ignore[reportUnknownVariableType]
        if isinstance(key, str) and isinstance(value, str):
            if "esr" in value:
                res[key] = value.replace("esr", "")
            elif "b" in value:
                res[key] = value.replace("b", "_beta")
            else:
                res[key] = value

    return res


def get_upstream_versions(product: str = "firefox") -> dict[str, str]:
    url = f"https://product-details.mozilla.org/1.0/{product}_versions.json"
    res: HTTPResponse = urllib.request.urlopen(url)  # pyright: ignore[reportAny]
    return parse_versions(res)


def get_aports_version(pkg: str, branch: str) -> str | None:
    url = f"https://git.alpinelinux.org/aports/plain/{pkg}/APKBUILD?h={branch}"

    try:
        res: HTTPResponse = urllib.request.urlopen(url)  # pyright: ignore[reportAny]
    except urllib.error.HTTPError as ex:
        if ex.code == 404:
            return None
        raise

    version = None
    for line in res:
        if line.startswith(b"pkgver"):
            version = line.decode()[7:].strip()
    return version


def do_version(args: VersionArgs):
    release = args.release or "edge"
    branch = "master" if release == "edge" else release.removeprefix("v") + "-stable"
    pkgs = [
        ("LATEST_FIREFOX_VERSION", "community/firefox"),
        ("FIREFOX_ESR", "community/firefox-esr"),
        ("LATEST_THUNDERBIRD_VERSION", "community/thunderbird"),
        ("THUNDERBIRD_ESR", "community/thunderbird-esr"),
    ]
    if release == "edge":
        pkgs.append(("FIREFOX_DEVEDITION", "testing/firefox-developer-edition"))

    versions = get_upstream_versions() | get_upstream_versions("thunderbird")

    for key, pkg in pkgs:
        latest = versions[key]

        current = get_aports_version(pkg, branch)

        if current == latest:
            print(f"{pkg}: up to date!")
        else:
            print(f"{pkg}: outdated (have {current}, want {latest})")
