"""GMA fixture: PEP 604 union types in Python source."""


class UnionDetectionSamples:
    def accept_pair(self, value: str | int) -> None:
        _ = value

    def maybe_label(self, label: str | None) -> None:
        _ = label

    def pick_value(self) -> str | bool:
        return "fixture"