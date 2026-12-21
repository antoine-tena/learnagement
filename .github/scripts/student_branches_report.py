"""Ce qu'on sait d'une branche d'upstream."""

from dataclasses import dataclass, field


@dataclass
class BranchReport:
    name: str
    sha: str
    author: str
    date: str
    absent_count: int
    # Les commits absents, hors merges, qu'aucun « Repris de <sha> » de notre histoire ne cite.
    missing_commits: list[tuple[str, str, str]] = field(default_factory=list)
    cited_count: int = 0
    conflicts: list[str] = field(default_factory=list)
    taken_migrations: list[str] = field(default_factory=list)
    moved_files: list[str] = field(default_factory=list)
    merge_changes: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def is_taken_over(self) -> bool:
        return not self.error and not self.missing_commits

    @property
    def status(self) -> str:
        if self.is_taken_over:
            return "reprise"
        return "reprise en partie" if self.cited_count else "non reprise"
