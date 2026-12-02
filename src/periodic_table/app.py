import flet as ft
from flet.controls.padding import Padding

from .core.router import AppRouter
from .core.state import AppState
from .data.json_repository import JsonElementRepository
from .data.json_preferences_store import JsonPreferencesStore
from .services import ElementService, SearchService
from .services.quiz_service import QuizService
from .ui.theme import apply_page_theme, category_color, palette_for
from .ui.views.home import HomeView, category_label, temperature_text
from .ui.views.search import SearchView


_NAVIGATION = [
    ("/", "Periodic table", ft.Icons.TABLE_CHART),
    ("/search", "Search", ft.Icons.SEARCH),
    ("/compare", "Compare", ft.Icons.COMPARE_ARROWS),
    ("/quiz", "Quiz", ft.Icons.QUIZ),
    ("/favorites", "Favorites", ft.Icons.FAVORITE),
    ("/settings", "Settings", ft.Icons.SETTINGS),
]


class PeriodicTableApplication:
    def __init__(
        self,
        page: ft.Page,
        repository: JsonElementRepository,
        preferences_store: JsonPreferencesStore | None = None,
    ):
        self.page = page
        self.repository = repository
        self.elements = ElementService(repository)
        self.search_service = SearchService(repository)
        self.state = AppState(page, preferences_store)
        self.colors = palette_for(self.state.dark_mode)
        apply_page_theme(self.page, self.state.dark_mode)
        self.home_view: HomeView | None = None
        self.router = AppRouter(page)
        for path, _label, _icon in _NAVIGATION:
            self.router.register(path, lambda path=path: self._render_route(path))
        self.router.register_element_route(self._render_element)
        self.router.register("/not-found", self._render_not_found)
        self.page.on_resize = self._on_resize
        self.router.start()

    def _render_route(self, path: str):
        renderer = {
            "/": self._home,
            "/search": self._search,
            "/compare": self._compare,
            "/quiz": self._quiz,
            "/favorites": self._favorites,
            "/settings": self._settings,
        }[path]
        title, subtitle, content = renderer()
        return self._shell(path, title, subtitle, content)

    def _shell(self, path: str, title: str, subtitle: str, content):
        main = ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    padding=Padding(left=28, right=28, top=24, bottom=16),
                    content=ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text(
                                title,
                                size=26,
                                weight=ft.FontWeight.BOLD,
                                color=self.colors["text_primary"],
                            ),
                            ft.Text(subtitle, color=self.colors["text_secondary"]),
                        ],
                    ),
                ),
                ft.Container(
                    expand=True,
                    padding=Padding(left=28, right=28, bottom=24),
                    content=content,
                ),
            ],
        )
        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                self._sidebar(path),
                ft.Container(width=1, bgcolor=self.colors["border"]),
                ft.Container(
                    expand=True,
                    bgcolor=self.colors["background"],
                    content=main,
                ),
            ],
        )

    def _sidebar(self, path: str):
        expanded = self.state.sidebar_expanded
        selected_path = "/" if path.startswith("/element") else path
        destinations = []
        for route, label, icon in _NAVIGATION:
            selected = route == selected_path
            destination_controls: list[ft.Control] = [
                ft.Icon(
                    icon,
                    color=(
                        self.colors["primary"]
                        if selected
                        else self.colors["text_secondary"]
                    ),
                    size=20,
                )
            ]
            if expanded:
                destination_controls.append(
                    ft.Text(
                        label,
                        color=(
                            self.colors["primary"]
                            if selected
                            else self.colors["text_primary"]
                        ),
                        weight=(
                            ft.FontWeight.BOLD
                            if selected
                            else ft.FontWeight.NORMAL
                        ),
                    )
                )
            destinations.append(
                ft.Container(
                    padding=Padding(
                        left=12 if expanded else 8,
                        right=12 if expanded else 8,
                        top=11,
                        bottom=11,
                    ),
                    border_radius=10,
                    bgcolor=self.colors["selected"] if selected else None,
                    on_click=lambda event, target=route: self._navigate_from_sidebar(target),
                    content=ft.Row(
                        spacing=12,
                        alignment=(
                            ft.MainAxisAlignment.START
                            if expanded
                            else ft.MainAxisAlignment.CENTER
                        ),
                        controls=destination_controls,
                    ),
                )
            )
        app_icon = ft.Image(
            src="icon/android-chrome-192x192.png",
            width=40,
            height=40,
            fit=ft.BoxFit.CONTAIN,
        )
        menu_button = ft.IconButton(
            icon=ft.Icons.MENU,
            tooltip="Collapse sidebar" if expanded else "Expand sidebar",
            on_click=self._toggle_sidebar,
        )
        sidebar_header = (
            ft.Row(
                spacing=8,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[app_icon, menu_button],
            )
            if expanded
            else ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[app_icon, menu_button],
            )
        )
        sidebar_controls = [sidebar_header, ft.Container(height=20)]

        sidebar_controls.append(ft.Column(spacing=4, controls=destinations))
        sidebar_controls.append(ft.Container(expand=True))
        if expanded:
            sidebar_controls.append(
                ft.Container(
                    padding=12,
                    border_radius=10,
                    bgcolor=self.colors["surface_muted"],
                    content=ft.Column(
                        spacing=3,
                        controls=[
                            ft.Text(
                                "Periodic table",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=self.colors["text_primary"],
                            ),
                            ft.Text(
                                "118 elements",
                                size=11,
                                color=self.colors["text_secondary"],
                            ),
                        ],
                    ),
                )
            )
        return ft.Container(
            width=228 if expanded else 68,
            bgcolor=self.colors["surface"],
            padding=Padding(
                left=16 if expanded else 8,
                right=16 if expanded else 8,
                top=20,
                bottom=16,
            ),
            content=ft.Column(expand=True, controls=sidebar_controls),
        )

    def _navigate_from_sidebar(self, path: str) -> None:
        self.router.navigate(path)

    def _on_resize(self, event) -> None:
        if self.router.current_route == "/" and self.home_view is not None:
            self.home_view._refresh_layout()
            self.page.update()

    def _toggle_sidebar(self, event) -> None:
        self.state.sidebar_expanded = not self.state.sidebar_expanded
        self.state.persist()
        self.router.route(self.router.current_route)

    def _home(self):
        home_view = HomeView(
            self.page,
            self.elements,
            self.state,
            self.router.navigate,
            self.colors,
        )
        content = home_view.build()
        self.home_view = home_view
        return (
            "Periodic table",
            "Explore the elements and their properties",
            content,
        )

    def _search(self):
        view = SearchView(
            self.page,
            self.search_service,
            self.router.navigate,
            self.colors,
            self.state.dark_mode,
        )
        return (
            "Search elements",
            "Find elements and open their full details",
            view.build(),
        )

    def _render_element(self, number: int):
        element = self.elements.get(number)
        if element is None:
            return self._render_not_found()
        selected_path = "/element"
        detail = self._element_detail(element)
        return self._shell(
            selected_path,
            f"{element.name} ({element.symbol})",
            f"Element {element.number} · {category_label(element.category.value)}",
            detail,
        )

    def _element_detail(self, element):
        favorite = element.number in self.state.favorite_numbers
        compared = element.number in self.state.compare.numbers
        properties = [
            ("Atomic number", str(element.number)),
            ("Atomic mass", f"{element.weight:g} u"),
            ("Group", str(element.group)),
            ("Period", str(element.period)),
            ("Block", element.block),
            ("Category", category_label(element.category.value)),
            ("Phase", element.phase.value),
            ("Electron configuration", element.electron_configuration or "—"),
            ("Electronegativity", str(element.electronegativity or "—")),
            ("Melting point", temperature_text(element.melting_point, self.state.temperature_unit)),
            ("Boiling point", temperature_text(element.boiling_point, self.state.temperature_unit)),
            (
                "Density",
                f"{element.density:g} {element.density_unit}" if element.density is not None else "—",
            ),
        ]
        if element.sublimation_point is not None:
            properties.append(
                (
                    "Sublimation point",
                    temperature_text(element.sublimation_point, self.state.temperature_unit),
                )
            )
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.ALWAYS,
            controls=[
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=105,
                            height=105,
                            alignment=ft.Alignment.CENTER,
                            bgcolor=category_color(element.category.value, self.state.dark_mode),
                            border_radius=14,
                            content=ft.Text(
                                element.symbol,
                                size=42,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(element.name, size=28, weight=ft.FontWeight.BOLD),
                                ft.Text(f"Element {element.number}"),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    wrap=True,
                    controls=[
                        ft.Container(
                            width=230,
                            padding=14,
                            border_radius=10,
                            bgcolor=self.colors["surface_muted"],
                            content=ft.Column(
                                tight=True,
                                controls=[
                                    ft.Text(label, size=12, color=self.colors["text_secondary"]),
                                    ft.Text(value, size=17, weight=ft.FontWeight.W_500),
                                ],
                            ),
                        )
                        for label, value in properties
                    ],
                ),
                ft.Row(
                    controls=[
                        ft.FilledButton(
                            "Remove from favorites" if favorite else "Add to favorites",
                            icon=ft.Icons.FAVORITE,
                            on_click=lambda event: self._toggle_favorite(element.number),
                        ),
                        ft.OutlinedButton(
                            "Remove from comparison" if compared else "Add to comparison",
                            icon=ft.Icons.COMPARE_ARROWS,
                            on_click=lambda event: self._toggle_compare(element.number),
                        ),
                        ft.TextButton(
                            "Back to periodic table",
                            icon=ft.Icons.ARROW_BACK,
                            on_click=lambda event: self.router.navigate("/"),
                        ),
                    ],
                ),
            ],
            spacing=16,
        )

    def _compare(self):
        elements = []
        for number in self.state.compare.numbers:
            element = self.elements.get(number)
            if element is not None:
                elements.append(element)
        if not elements:
            content = ft.Column(
                tight=True,
                controls=[
                    ft.Text("No elements selected for comparison yet."),
                    ft.Text("Select an element in the table and choose “Compare”."),
                    ft.FilledButton(
                        "Go to periodic table",
                        icon=ft.Icons.TABLE_CHART,
                        on_click=lambda event: self.router.navigate("/"),
                    ),
                ],
            )
        else:
            rows = [
                ("Atomic mass", lambda item: f"{item.weight:g} u"),
                ("Category", lambda item: category_label(item.category.value)),
                ("Phase", lambda item: item.phase.value),
                ("Group", lambda item: str(item.group)),
                ("Period", lambda item: str(item.period)),
                ("Electron configuration", lambda item: item.electron_configuration or "—"),
                ("Electronegativity", lambda item: str(item.electronegativity or "—")),
                (
                    "Melting point",
                    lambda item: temperature_text(item.melting_point, self.state.temperature_unit),
                ),
                (
                    "Density",
                    lambda item: f"{item.density:g} {item.density_unit}" if item.density is not None else "—",
                ),
            ]
            if any(item.sublimation_point is not None for item in elements):
                rows.append(
                    (
                        "Sublimation point",
                        lambda item: temperature_text(
                            item.sublimation_point,
                            self.state.temperature_unit,
                        ),
                    )
                )
            columns = []
            for element in elements:
                columns.append(
                    ft.Container(
                        width=210,
                        padding=14,
                        border_radius=10,
                        bgcolor=self.colors["surface"],
                        content=ft.Column(
                            tight=True,
                            controls=[
                                ft.Text(element.symbol, size=30, weight=ft.FontWeight.BOLD),
                                ft.Text(element.name, size=18),
                                ft.TextButton(
                                    "Remove",
                                    icon=ft.Icons.CLOSE,
                                    on_click=lambda event, number=element.number: self._remove_comparison(number),
                                ),
                                ft.Divider(),
                                *[
                                    ft.Column(
                                        tight=True,
                                        spacing=2,
                                        controls=[
                                            ft.Text(label, size=11, color=self.colors["text_secondary"]),
                                            ft.Text(value(element), size=14),
                                        ],
                                    )
                                    for label, value in rows
                                ],
                            ],
                        ),
                    )
                )
            content = ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Row(
                        scroll=ft.ScrollMode.AUTO,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=columns,
                    ),
                    ft.FilledButton(
                        "Add another element",
                        icon=ft.Icons.ADD,
                        on_click=lambda event: self.router.navigate("/"),
                    ),
                ],
            )
        return "Compare elements", "Compare properties side by side · up to four elements", content

    def _quiz(self):
        quiz = self._get_quiz()
        modes = [
            ft.DropdownOption(key="symbols", text="Symbols"),
            ft.DropdownOption(key="names", text="Names"),
            ft.DropdownOption(key="categories", text="Categories"),
        ]
        result = None
        if quiz.answered:
            result = ft.Text(
                "Correct!" if quiz.last_correct else f"Answer: {quiz.answer_for(quiz.question)}",
                color=(
                    self.colors["success"]
                    if quiz.last_correct
                    else self.colors["error"]
                ),
                weight=ft.FontWeight.BOLD,
            )
        controls = [
            ft.Dropdown(
                label="Mode",
                value=quiz.mode,
                options=modes,
                width=220,
                on_select=self._change_quiz_mode,
            ),
            ft.Text(f"Question {quiz.question_number + 1}", size=14),
            ft.Text(quiz.prompt(), size=24, weight=ft.FontWeight.BOLD),
            ft.Text(
                f"Score: {quiz.score} · Streak: {quiz.streak} · Best streak: {quiz.best_streak}"
            ),
        ]
        if result is not None:
            controls.append(result)
            controls.append(
                ft.FilledButton(
                    "Next question",
                    icon=ft.Icons.ARROW_FORWARD,
                    on_click=lambda event: self._next_question(),
                )
            )
        else:
            controls.append(
                ft.Row(
                    controls=[
                        ft.OutlinedButton(
                            answer,
                            width=220,
                            on_click=lambda event, choice=answer: self._answer_quiz(choice),
                        )
                        for answer in quiz.options
                    ],
                    wrap=True,
                )
            )
        return (
            "Quiz",
            "Practice symbols, names, and categories",
            ft.Column(controls=controls, spacing=18),
        )

    def _get_quiz(self) -> QuizService:
        if self.state.quiz is None:
            self.state.quiz = QuizService(self.elements.all())
        return self.state.quiz

    def _favorites(self):
        favorites = []
        for number in sorted(self.state.favorite_numbers):
            element = self.elements.get(number)
            if element is not None:
                favorites.append(element)
        if not favorites:
            content = ft.Column(
                tight=True,
                controls=[
                    ft.Text("You don’t have any favorites yet."),
                    ft.Text("Save elements from the table or their detail page."),
                    ft.FilledButton(
                        "Explore the table",
                        icon=ft.Icons.TABLE_CHART,
                        on_click=lambda event: self.router.navigate("/"),
                    ),
                ],
            )
        else:
            cards = []
            for element in favorites:
                number = element.number
                note = ft.TextField(
                    label="Note",
                    value=self.state.notes.get(number, ""),
                    multiline=True,
                    min_lines=1,
                    max_lines=3,
                    on_change=lambda event, item_number=number: self.state.set_note(
                        item_number,
                        event.control.value or "",
                    ),
                )
                cards.append(
                    ft.Container(
                        width=300,
                        padding=16,
                        border_radius=12,
                        bgcolor=self.colors["surface"],
                        content=ft.Column(
                            tight=True,
                            controls=[
                                ft.Text(f"{element.number} · {element.symbol}", size=22, weight=ft.FontWeight.BOLD),
                                ft.Text(element.name, size=18),
                                ft.Text(
                                    f"{element.weight:g} u · Group {element.group} · Period {element.period}"
                                ),
                                note,
                                ft.Row(
                                    controls=[
                                        ft.TextButton(
                                            "View details",
                                            on_click=lambda event, item_number=number: self.router.navigate(
                                                f"/element/{item_number}"
                                            ),
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.FAVORITE,
                                            tooltip="Remove from favorites",
                                            on_click=lambda event, item_number=number: self._toggle_favorite(
                                                item_number, "/favorites"
                                            ),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    )
                )
            content = ft.Row(controls=cards, wrap=True, spacing=12, run_spacing=12)
        return "Favorites", "Your saved elements and notes", content

    def _settings(self):
        return (
            "Settings",
            "Application preferences",
            ft.Column(
                spacing=18,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("Dark theme", width=180),
                            ft.Switch(
                                value=self.state.dark_mode,
                                on_change=self._toggle_theme,
                            ),
                        ],
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Temperature unit", width=180),
                            ft.Dropdown(
                                value=self.state.temperature_unit,
                                options=[
                                    ft.DropdownOption(key="K", text="Kelvin (K)"),
                                    ft.DropdownOption(key="°C", text="Celsius (°C)"),
                                    ft.DropdownOption(key="°F", text="Fahrenheit (°F)"),
                                ],
                                width=220,
                                on_select=self._change_temperature_unit,
                            ),
                        ],
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Cell size", width=180),
                            ft.Dropdown(
                                value=self.state.cell_size,
                                options=[
                                    ft.DropdownOption(key="Compact", text="Compact"),
                                    ft.DropdownOption(key="Normal", text="Normal"),
                                    ft.DropdownOption(key="Large", text="Large"),
                                ],
                                width=220,
                                on_select=self._change_cell_size,
                            ),
                        ],
                    ),
                    ft.Divider(),
                    ft.Text(f"Data source: {self.repository.data_path.name}"),
                    ft.Text(f"Elements loaded: {len(self.elements.all())}"),
                    ft.Text("Local data · 118 elements"),
                ],
            ),
        )

    def _render_not_found(self):
        return self._shell(
            "/not-found",
            "Page not found",
            "The requested route does not exist",
            ft.FilledButton(
                "Back to periodic table",
                on_click=lambda event: self.router.navigate("/"),
            ),
        )

    def _toggle_favorite(self, number: int, return_route: str | None = None):
        self.state.toggle_favorite(number)
        self.router.route(return_route or f"/element/{number}")

    def _toggle_compare(self, number: int):
        if self.state.compare.toggle(number):
            self.router.route(f"/element/{number}")
        else:
            self.router.route("/compare")

    def _remove_comparison(self, number: int):
        self.state.compare.remove(number)
        self.router.route("/compare")

    def _answer_quiz(self, answer: str):
        self._get_quiz().submit(answer)
        self.router.route("/quiz")

    def _next_question(self):
        self._get_quiz().next_question()
        self.router.route("/quiz")

    def _change_quiz_mode(self, event):
        self._get_quiz().change_mode(event.control.value)
        self.router.route("/quiz")

    def _toggle_theme(self, event):
        self.state.dark_mode = bool(event.control.value)
        self.state.persist()
        self.colors = palette_for(self.state.dark_mode)
        apply_page_theme(self.page, self.state.dark_mode)
        self.router.route(self.router.current_route)

    def _change_temperature_unit(self, event):
        self.state.temperature_unit = event.control.value or "K"
        self.state.persist()
        self.router.route("/settings")

    def _change_cell_size(self, event):
        self.state.cell_size = event.control.value or "Normal"
        self.state.persist()
        self.router.navigate("/")


def create_app(
    page: ft.Page,
    preferences_store: JsonPreferencesStore | None = None,
):
    repository = JsonElementRepository()
    application = PeriodicTableApplication(page, repository, preferences_store)
    return {
        "router": application.router,
        "state": application.state,
        "repo": repository,
        "services": {
            "elements": application.elements,
            "search": application.search_service,
            "compare": application.state.compare,
        },
        "app": application,
    }
