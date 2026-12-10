from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogEntry:
    filename: str
    summary: str | None = None
