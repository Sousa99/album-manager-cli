from dataclasses import dataclass


@dataclass
class Album:
    date: str
    name: str | None
    asset_fullpaths: list[str]

    def get_qualified_name(
        self,
    ) -> str:
        """Get qualified name for album directory."""
        return f"{self.date}"
