import time
from dataclasses import dataclass, field

from loguru import logger


def format_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(value) < 1024 or unit == "TiB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.2f} {unit}"
        value /= 1024
    return f"{int(size)} B"


def format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes, remaining = divmod(int(seconds), 60)
    if minutes < 60:
        return f"{minutes}m {remaining}s"
    hours, remaining_minutes = divmod(minutes, 60)
    return f"{hours}h {remaining_minutes}m"


@dataclass
class RunStats:
    started_at: float = field(default_factory=time.monotonic)
    albums: int = 0
    assets_scanned: int = 0
    assets_processed: int = 0
    assets_planned: int = 0
    assets_skipped: int = 0
    version_conflicts: int = 0
    uncategorized_assets: int = 0
    mismatches: int = 0
    errors: int = 0
    bytes_hashed: int = 0
    bytes_copied: int = 0
    bytes_planned: int = 0

    @property
    def elapsed_seconds(self) -> float:
        return time.monotonic() - self.started_at

    def add_hashed(self, size: int) -> None:
        self.bytes_hashed += size

    def add_copied(self, size: int) -> None:
        self.bytes_copied += size

    def add_planned(self, size: int) -> None:
        self.bytes_planned += size

    def summary_lines(self) -> list[str]:
        lines = [f"Elapsed: {format_duration(self.elapsed_seconds)}"]
        if self.albums:
            lines.append(f"Albums: {self.albums}")
        if self.assets_scanned:
            lines.append(f"Assets scanned: {self.assets_scanned}")
        if self.assets_processed:
            lines.append(f"Assets processed: {self.assets_processed}")
        if self.assets_planned:
            lines.append(f"Assets to copy: {self.assets_planned}")
        if self.assets_skipped:
            lines.append(f"Assets skipped: {self.assets_skipped}")
        if self.version_conflicts:
            lines.append(f"Version conflicts: {self.version_conflicts}")
        if self.uncategorized_assets:
            lines.append(f"Unknown-date assets: {self.uncategorized_assets}")
        if self.bytes_hashed:
            lines.append(f"Bytes hashed: {format_bytes(self.bytes_hashed)}")
        if self.bytes_copied:
            lines.append(f"Bytes copied: {format_bytes(self.bytes_copied)}")
        if self.bytes_planned:
            lines.append(f"Bytes to copy: {format_bytes(self.bytes_planned)}")
        if self.mismatches:
            lines.append(f"Mismatches: {self.mismatches}")
        if self.errors:
            lines.append(f"Errors: {self.errors}")
        return lines

    def log_summary(self, title: str = "Run summary") -> None:
        logger.info(f"===== {title} =====")
        for line in self.summary_lines():
            logger.info(f"  {line}")
        logger.info("=" * (len(title) + 14))
