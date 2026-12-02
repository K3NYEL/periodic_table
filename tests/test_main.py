from pathlib import Path
from types import SimpleNamespace

from periodic_table.app import create_app
from periodic_table.repository import JsonElementRepository
from periodic_table.services import CompareService
from periodic_table.services.quiz_service import QuizService


def test_repository_loads_and_searches_all_elements():
    repository = JsonElementRepository()

    assert len(repository.all()) == 118
    assert repository.get(1).symbol == "H"
    assert repository.get(118).symbol == "Og"
    assert repository.get(0) is None
    assert repository.search("iron")[0].symbol == "Fe"
    assert repository.search("Au")[0].name == "Gold"
    assert repository.search("79")[0].symbol == "Au"
    assert [element.number for element in repository.search("Z > 90")] == list(range(91, 119))


def test_compare_is_limited_to_four_and_can_remove():
    compare = CompareService()

    assert all(compare.toggle(number) for number in (6, 26, 79, 8))
    assert compare.toggle(1) is False
    assert compare.toggle(26) is True
    assert 26 not in compare.numbers
    compare.clear()
    assert compare.numbers == []


def test_quiz_answers_once_and_tracks_streak():
    quiz = QuizService(JsonElementRepository().all())

    answer = quiz.answer_for(quiz.question)
    assert quiz.submit(answer) is True
    assert quiz.submit(answer) is True
    assert quiz.score == 1
    assert quiz.streak == 1
    assert quiz.best_streak == 1


def test_app_registers_all_routes():
    class FakePage:
        def __init__(self):
            self.controls = []

        def clean(self):
            self.controls.clear()

        def add(self, control):
            self.controls.append(control)

        def update(self):
            pass

        def navigate(self, route):
            self.on_route_change(SimpleNamespace(route=route))

    page = FakePage()
    application = create_app(page)

    for route in (
        "/",
        "/compare",
        "/quiz",
        "/favorites",
        "/settings",
        "/element/26",
        "/element/999",
        "/unknown",
    ):
        application["router"].route(route)
        assert len(page.controls) == 1
    application["router"].navigate("/compare")
    assert application["router"].current_route == "/compare"


def test_data_file_is_json_backed():
    data_path = Path(__file__).resolve().parents[1] / "assets" / "data" / "elements.json"
    assert data_path.exists()
