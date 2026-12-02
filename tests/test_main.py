from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import flet as ft

from periodic_table.app import create_app
from periodic_table.repository import JsonElementRepository
from periodic_table.services import CompareService
from periodic_table.services.quiz_service import QuizService
from periodic_table.services.search_service import SearchService
from periodic_table.ui.theme import COLORS
from periodic_table.ui.views.home import HomeView
from periodic_table.ui.views.search import SearchView


class FakePage:
    def __init__(self):
        self.controls: list[ft.Control] = []
        self.width = 1200
        self.height = 800
        self.theme_mode: ft.ThemeMode | None = None
        self.bgcolor: str | None = None
        self.on_route_change: Callable[..., None] = lambda _: None

    def clean(self):
        self.controls.clear()

    def add(self, control: ft.Control):
        self.controls.append(control)

    def update(self):
        pass

    def navigate(self, route: str):
        self.on_route_change(SimpleNamespace(route=route))


def create_fake_app(page: FakePage):
    return create_app(cast(ft.Page, page))


def test_repository_loads_and_searches_all_elements():
    repository = JsonElementRepository()

    assert len(repository.all()) == 118
    hydrogen = repository.get(1)
    oganesson = repository.get(118)
    assert hydrogen is not None
    assert oganesson is not None
    assert hydrogen.symbol == "H"
    assert oganesson.symbol == "Og"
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

    assert quiz.prompt().startswith("What is the symbol for ")
    answer = quiz.answer_for(quiz.question)
    assert quiz.submit(answer) is True
    assert quiz.submit(answer) is True
    assert quiz.score == 1
    assert quiz.streak == 1
    assert quiz.best_streak == 1
    quiz.change_mode("names")
    assert quiz.prompt().startswith("Which element has the symbol ")


def test_app_registers_all_routes():
    page = FakePage()
    application = create_fake_app(page)

    for route in (
        "/",
        "/search",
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
    application["app"]._navigate_from_sidebar("/search")
    assert application["router"].current_route == "/search"


def test_dark_theme_updates_page_palette():
    page = FakePage()
    application = create_fake_app(page)

    application["app"]._toggle_theme(
        SimpleNamespace(control=SimpleNamespace(value=True))
    )

    assert application["state"].dark_mode is True
    assert page.theme_mode == ft.ThemeMode.DARK
    assert page.bgcolor == application["app"].colors["background"]
    assert page.bgcolor != ft.Colors.BLUE_GREY_50
    application["app"]._toggle_theme(
        SimpleNamespace(control=SimpleNamespace(value=False))
    )
    assert page.theme_mode == ft.ThemeMode.LIGHT
    assert page.bgcolor == COLORS["background"]


def test_search_view_shows_matching_element():
    class FakePage:
        def update(self):
            pass

    view = SearchView(
        FakePage(),
        SearchService(JsonElementRepository()),
        lambda _: None,
    )

    view._on_search(SimpleNamespace(control=SimpleNamespace(value="Au")))
    result_card = view.results.controls[0]
    assert isinstance(result_card, ft.Container)

    assert len(view.results.controls) == 1


def test_sidebar_and_properties_panel_collapse_without_table_x_scroll():
    page = FakePage()
    application = create_fake_app(page)
    app = application["app"]
    root = page.controls[0]
    assert isinstance(root, ft.Row)
    sidebar = root.controls[0]
    assert isinstance(sidebar, ft.Container)
    assert sidebar.width == 68
    brand = sidebar.content
    assert isinstance(brand, ft.Column)
    header = brand.controls[0]
    assert isinstance(header, ft.Column)
    app_icon = header.controls[0]
    assert isinstance(app_icon, ft.Image)
    assert app_icon.src == "icon/android-chrome-192x192.png"

    app._toggle_sidebar(SimpleNamespace())
    assert app.state.sidebar_expanded is True
    root = page.controls[0]
    assert isinstance(root, ft.Row)
    sidebar = root.controls[0]
    assert isinstance(sidebar, ft.Container)
    assert sidebar.width == 228

    home = HomeView(
        page,
        app.elements,
        app.state,
        app.router.navigate,
        app.colors,
    )
    home.build()
    assert isinstance(home.detail.content, ft.Column)
    assert home.detail.content.scroll == ft.ScrollMode.ALWAYS
    visible_width = home._cell_width()
    period_row = home.grid.controls[0]
    assert isinstance(period_row, ft.Row)
    row_width = sum(
        control.width or 0
        for control in period_row.controls
        if isinstance(control, ft.Container)
    ) + 2 * (len(period_row.controls) - 1)
    available_width = page.width - 228 - 260 - 67
    assert row_width <= available_width + 1
    assert period_row.scroll is None

    home._toggle_detail_visibility(SimpleNamespace())
    assert app.state.detail_visible is False
    assert len(home.table_row.controls) == 1
    assert home._cell_width() > visible_width
    home._toggle_detail_visibility(SimpleNamespace())
    assert app.state.detail_visible is True
    assert len(home.table_row.controls) == 2

    page.width = 800
    app._on_resize(SimpleNamespace())
    resized_home = app.home_view
    assert resized_home is not None
    assert len(resized_home.table_row.controls) == 1
    assert len(resized_home.content_area.controls) == 2
    resized_period_row = resized_home.grid.controls[0]
    assert isinstance(resized_period_row, ft.Row)
    resized_row_width = sum(
        control.width or 0
        for control in resized_period_row.controls
        if isinstance(control, ft.Container)
    ) + 2 * (len(resized_period_row.controls) - 1)
    assert resized_row_width <= page.width - 228 - 67 + 1
    assert resized_period_row.scroll is None


def test_data_file_is_json_backed():
    data_path = Path(__file__).resolve().parents[1] / "assets" / "data" / "elements.json"
    assert data_path.exists()
