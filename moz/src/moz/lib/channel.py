from enum import Enum


class Channel(Enum):
    STABLE = "stable"
    ESR = "esr"
    AURORA = "aurora"
    NIGHTLY = "nightly"

    @staticmethod
    def from_branch(name: str) -> "Channel":
        match name:
            case "aports-esr":
                return Channel.ESR
            case "aports-stable" | "aports-thunderbird":
                return Channel.STABLE
            case "aports-aurora":
                return Channel.AURORA
            case "aports-nightly":
                return Channel.NIGHTLY
            case _:
                raise ValueError(f"Unsupported branch: {name}")

    @staticmethod
    def from_tag(name: str) -> "Channel":
        if "esr" in name:
            return Channel.ESR
        if "b" in name:
            return Channel.AURORA
        if "a" in name:
            return Channel.NIGHTLY
        return Channel.STABLE

    def tag_matches(self, tag: str) -> bool:
        tag_channel = Channel.from_tag(tag)
        return self == tag_channel
