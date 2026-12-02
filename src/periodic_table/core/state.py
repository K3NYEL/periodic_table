from ..data.json_preferences_store import JsonPreferencesStore, PersistedPreferences
from ..services.compare_service import CompareService
from ..services.quiz_service import QuizService


class AppState:
    def __init__(
        self,
        page,
        preferences_store: JsonPreferencesStore | None = None,
    ):
        self.page = page
        self.selected_number = 1
        self.preferences_store = preferences_store or JsonPreferencesStore()
        preferences = self.preferences_store.load()
        self.sidebar_expanded = preferences.sidebar_expanded
        self.detail_visible = preferences.detail_visible
        self.favorite_numbers = set(preferences.favorite_numbers)
        self.notes = dict(preferences.notes)
        self.compare = CompareService()
        self.temperature_unit = preferences.temperature_unit
        self.dark_mode = preferences.dark_mode
        self.cell_size = preferences.cell_size
        self.quiz: QuizService | None = None

    def toggle_favorite(self, number: int) -> bool:
        if number in self.favorite_numbers:
            self.favorite_numbers.remove(number)
            self.persist()
            return False
        self.favorite_numbers.add(number)
        self.persist()
        return True

    def set_note(self, number: int, note: str) -> None:
        if note:
            self.notes[number] = note
        else:
            self.notes.pop(number, None)
        self.persist()

    def persist(self) -> None:
        self.preferences_store.save(
            PersistedPreferences(
                favorite_numbers=frozenset(self.favorite_numbers),
                notes=dict(self.notes),
                temperature_unit=self.temperature_unit,
                dark_mode=self.dark_mode,
                cell_size=self.cell_size,
                sidebar_expanded=self.sidebar_expanded,
                detail_visible=self.detail_visible,
            )
        )
