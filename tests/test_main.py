from collections.abc import Callable
from json import JSONDecodeError
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import cast

import flet as ft

from periodic_table.app import create_app
from periodic_table.core.state import AppState
from periodic_table.data.json_preferences_store import JsonPreferencesStore
from periodic_table.domain.models.element import Category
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
        self.temporary_directory = TemporaryDirectory()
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
    store = JsonPreferencesStore(
        Path(page.temporary_directory.name) / "preferences.json"
    )
    return create_app(cast(ft.Page, page), store)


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


def test_category_filter_options_match_dataset():
    application = create_fake_app(FakePage())
    home = application["app"].home_view
    assert home is not None

    option_keys = {option.key for option in home.category_picker.options}
    data_categories = {element.category.value for element in home.elements.all()}
    assert option_keys == {"All", "Favorites", *data_categories}
    assert data_categories == {category.value for category in Category}

    for category in data_categories:
        home.category = category
        assert home._filtered()


def test_halogen_categories_and_carbon_sublimation_are_explicit():
    repository = JsonElementRepository()
    elements = {element.name: element for element in repository.all()}

    for name in ("Fluorine", "Chlorine", "Bromine", "Iodine", "Tennessine"):
        assert elements[name].category.value == "Halogen"
    assert elements["Astatine"].category.value == "Metalloid"

    carbon = elements["Carbon"]
    assert carbon.melting_point is None
    assert carbon.boiling_point is None
    assert carbon.sublimation_point == 4098

    home = create_fake_app(FakePage())["app"].home_view
    assert home is not None
    detail = home._detail_content(carbon)
    assert isinstance(detail, ft.Column)
    assert any(
        isinstance(control, ft.Text)
        and control.value == "Sublimation point: 4,098.00 K"
        for control in detail.controls
    )
    application = create_fake_app(FakePage())
    full_detail = application["app"]._element_detail(carbon)
    assert isinstance(full_detail, ft.Column)
    property_cards = full_detail.controls[1]
    assert isinstance(property_cards, ft.Row)
    assert any(
        isinstance(card, ft.Container)
        and isinstance(card.content, ft.Column)
        and isinstance(card.content.controls[0], ft.Text)
        and card.content.controls[0].value == "Sublimation point"
        for card in property_cards.controls
    )


def test_persisted_preferences_round_trip_and_invalid_json_is_reported():
    with TemporaryDirectory() as temporary_directory:
        store = JsonPreferencesStore(Path(temporary_directory) / "preferences.json")
        state = AppState(None, store)
        state.toggle_favorite(79)
        state.set_note(79, "A useful note")
        state.temperature_unit = "°C"
        state.dark_mode = True
        state.cell_size = "Large"
        state.sidebar_expanded = True
        state.detail_visible = False
        state.persist()

        restored = AppState(None, store)
        assert restored.favorite_numbers == {79}
        assert restored.notes == {79: "A useful note"}
        assert restored.temperature_unit == "°C"
        assert restored.dark_mode is True
        assert restored.cell_size == "Large"
        assert restored.sidebar_expanded is True
        assert restored.detail_visible is False

        page = FakePage()
        application = create_app(cast(ft.Page, page), store)
        assert page.theme_mode == ft.ThemeMode.DARK
        assert page.bgcolor == application["app"].colors["background"]

        store.path.write_text("{invalid json", encoding="utf-8")
        try:
            store.load()
        except JSONDecodeError:
            pass
        else:
            raise AssertionError("Invalid preferences JSON should raise an error.")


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


def test_initial_home_route_builds_view_before_resize():
    page = FakePage()
    application = create_fake_app(page)
    home = application["app"].home_view

    assert home is not None
    assert isinstance(home.table_row, ft.Row)
    assert isinstance(home.content_area, ft.Column)

    page.width = 600
    application["app"]._on_resize(SimpleNamespace())
    assert home._compact_mode_enabled()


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
    assert home._active_grid() is home.grid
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
    assert resized_home._compact_mode_enabled()
    assert resized_home._active_grid() is resized_home.compact_grid
    assert resized_home.compact_grid.horizontal is False
    assert resized_home.compact_grid.runs_count > 1
    assert len(resized_home.compact_grid.controls) == 118
    for width in (600, 400):
        page.width = width
        app._on_resize(SimpleNamespace())
        resized_home = app.home_view
        assert resized_home is not None
        assert resized_home._compact_mode_enabled()
        assert resized_home.compact_grid.horizontal is False
        assert all(
            isinstance(tile, ft.Container)
            and tile.width is not None
            and tile.width >= 44
            for tile in resized_home.compact_grid.controls
        )
    resized_home.query = "no matching element"
    resized_home._refresh_grid()
    assert len(resized_home.compact_grid.controls) == 1
    assert isinstance(resized_home.compact_grid.controls[0], ft.Text)


def test_data_file_is_json_backed():
    data_path = Path(__file__).resolve().parents[1] / "assets" / "data" / "elements.json"
    assert data_path.exists()
