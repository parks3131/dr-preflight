"""Small data types shared by every check."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum


class Status(str, Enum):
    OK = "ok"
    WARN = "warn"
    FAIL = "fail"
    SKIP = "skip"


@dataclass(frozen=True)
class CheckResult:
    """One line of the pre-flight report.

    ``fix`` is the exact thing the developer should do next. Every FAIL and WARN
    should have one: a red cross without a fix is just a complaint.
    """

    id: str
    title: str
    status: Status
    detail: str
    fix: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        data = asdict(self)
        data["status"] = self.status.value
        return data
