import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile


@dataclass(frozen=True)
class PersistedPreferences:
    favorite_numbers: frozenset[int] = frozenset()
    notes: dict[int, str] = field(default_factory=dict)
    temperature_unit: str = "K"
    dark_mode: bool = False
    cell_size: str = "Normal"
    sidebar_expanded: bool = False
    detail_visible: bool = True


class JsonPreferencesStore:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else self._default_path()

    def load(self) -> PersistedPreferences:
        try:
            with self.path.open(encoding="utf-8") as preferences_file:
                data = json.load(preferences_file)
        except FileNotFoundError:
            return PersistedPreferences()

        if not isinstance(data, dict):
            raise ValueError("Saved preferences must be a JSON object.")
        schema_version = data.get("schema_version", 1)
        if type(schema_version) is not int or schema_version != 1:
            raise ValueError("Unsupported saved-preferences schema version.")

        favorite_numbers = data.get("favorite_numbers", [])
        if not isinstance(favorite_numbers, list) or any(
            type(number) is not int or not 1 <= number <= 118
            for number in favorite_numbers
        ):
            raise ValueError("Saved favorite numbers must be atomic numbers from 1 to 118.")

        raw_notes = data.get("notes", {})
        if not isinstance(raw_notes, dict):
            raise ValueError("Saved notes must be a JSON object.")
        notes: dict[int, str] = {}
        for number, note in raw_notes.items():
            if (
                not isinstance(number, str)
                or not number.isdecimal()
                or str(int(number)) != number
                or not 1 <= int(number) <= 118
                or not isinstance(note, str)
            ):
                raise ValueError("Saved notes must map atomic numbers to text.")
            notes[int(number)] = note

        temperature_unit = data.get("temperature_unit", "K")
        if not isinstance(temperature_unit, str) or temperature_unit not in {
            "K",
            "°C",
            "°F",
        }:
            raise ValueError("Saved temperature unit is not supported.")

        dark_mode = data.get("dark_mode", False)
        if type(dark_mode) is not bool:
            raise ValueError("Saved dark-mode preference must be a boolean.")

        cell_size = data.get("cell_size", "Normal")
        if not isinstance(cell_size, str) or cell_size not in {
            "Compact",
            "Normal",
            "Large",
        }:
            raise ValueError("Saved cell size is not supported.")

        sidebar_expanded = data.get("sidebar_expanded", False)
        detail_visible = data.get("detail_visible", True)
        if type(sidebar_expanded) is not bool or type(detail_visible) is not bool:
            raise ValueError("Saved panel visibility preferences must be booleans.")

        return PersistedPreferences(
            favorite_numbers=frozenset(favorite_numbers),
            notes=notes,
            temperature_unit=temperature_unit,
            dark_mode=dark_mode,
            cell_size=cell_size,
            sidebar_expanded=sidebar_expanded,
            detail_visible=detail_visible,
        )

    def save(self, preferences: PersistedPreferences) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "schema_version": 1,
            "favorite_numbers": sorted(preferences.favorite_numbers),
            "notes": {
                str(number): note for number, note in preferences.notes.items()
            },
            "temperature_unit": preferences.temperature_unit,
            "dark_mode": preferences.dark_mode,
            "cell_size": preferences.cell_size,
            "sidebar_expanded": preferences.sidebar_expanded,
            "detail_visible": preferences.detail_visible,
        }

        temporary_path: Path | None = None
        try:
            with NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                json.dump(data, temporary_file, ensure_ascii=False, indent=2)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, self.path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

    @staticmethod
    def _default_path() -> Path:
        if os.name == "nt":
            config_directory = Path(
                os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")
            )
        elif sys.platform == "darwin":
            config_directory = Path.home() / "Library" / "Application Support"
        else:
            config_directory = Path(
                os.environ.get("XDG_CONFIG_HOME")
                or Path.home() / ".config"
            )
        return config_directory / "periodic_table" / "preferences.json"
