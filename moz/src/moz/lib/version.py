from .channel import Channel


class Version:
    channel: Channel
    major: int
    minor: int
    patch: int

    def __init__(self, ver: str, channel: Channel | None = None) -> None:
        self.channel = channel or Channel.from_tag(ver)
        self.major = 0
        self.minor = 0
        self.patch = 0

        parts = list(
            filter(
                lambda x: len(x) > 0,
                (
                    ver.strip()
                    .replace("_", ".")
                    .replace("esr", "")
                    .replace("a", ".")
                    .replace("b", ".")
                    .split(".")
                ),
            )
        )

        if len(parts) > 0:
            self.major = int(parts[0])

        if len(parts) > 1:
            if self.channel == Channel.AURORA or self.channel == Channel.NIGHTLY:
                self.patch = int(parts[1])
            else:
                self.minor = int(parts[1])

        if len(parts) > 2:
            self.patch = int(parts[2])

        if len(parts) > 3:
            raise ValueError(f"what: {parts}")

    @staticmethod
    def from_tag(tag: str) -> "Version":
        tag = tag.removeprefix("refs/tags/")

        tag = tag.removeprefix("FIREFOX_")
        tag = tag.removesuffix("_RELEASE")

        if "aports-" in tag:
            tag = tag.split("-")[2]

        return Version(tag)

    @property
    def short(self) -> str:
        match self.channel:
            case Channel.STABLE:
                if self.patch != 0:
                    return f"{self.major}r{self.patch}"
                return f"{self.major}"
            case Channel.ESR:
                return f"{self.major}.{self.minor}"
            case Channel.AURORA:
                return f"{self.major}b{self.patch}"
            case Channel.NIGHTLY:
                return f"{self.major}a{self.patch}"

    @property
    def display(self) -> str:
        match self.channel:
            case Channel.STABLE:
                if self.patch != 0:
                    return f"{self.major}.{self.minor}.{self.patch}"
                return f"{self.major}.{self.minor}"
            case Channel.ESR:
                return f"{self.major}.{self.minor}.{self.patch}"
            case Channel.AURORA:
                return f"{self.major}.{self.minor}b{self.patch}"
            case Channel.NIGHTLY:
                return f"{self.major}.{self.minor}a{self.patch}"

    @property
    def aports(self) -> str:
        match self.channel:
            case Channel.STABLE:
                if self.patch != 0:
                    return f"{self.major}.{self.minor}.{self.patch}"
                return f"{self.major}.{self.minor}"
            case Channel.ESR:
                return f"{self.major}.{self.minor}.{self.patch}"
            case Channel.AURORA:
                return f"{self.major}.{self.minor}_beta{self.patch}"
            case Channel.NIGHTLY:
                return f"{self.major}.{self.minor}_alpha{self.patch}"

    @property
    def number(self) -> tuple[int, int, int]:
        offset = 0
        if self.channel == Channel.NIGHTLY:
            offset = 9000

        if self.channel == Channel.AURORA:
            offset = 8000

        return (self.major + offset, self.minor, self.patch)

    def __gt__(self, other: "Version") -> bool:
        return self.number > other.number

    def __repr__(self) -> str:  # pyright: ignore[reportImplicitOverride]
        return f'Version("{self.display}")'
