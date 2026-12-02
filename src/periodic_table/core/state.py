from ..services.compare_service import CompareService
from ..services.quiz_service import QuizService


class AppState:
    def __init__(self, page):
        self.page = page
        self.selected_number = 1
        self.sidebar_expanded = False
        self.detail_visible = True
        self.favorite_numbers: set[int] = set()
        self.notes: dict[int, str] = {}
        self.compare = CompareService()
        self.temperature_unit = "K"
        self.dark_mode = False
        self.cell_size = "Normal"
        self.quiz: QuizService | None = None

    def toggle_favorite(self, number: int) -> bool:
        if number in self.favorite_numbers:
            self.favorite_numbers.remove(number)
            return False
        self.favorite_numbers.add(number)
        return True
