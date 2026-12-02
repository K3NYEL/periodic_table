import flet as ft
from flet.controls.padding import Padding

from .core.router import AppRouter
from .core.state import AppState
from .data.json_repository import JsonElementRepository
from .services import ElementService, SearchService
from .services.quiz_service import QuizService
from .ui.views.home import HomeView, category_label, temperature_text


_NAVIGATION = [
    ("/", "Tabla", ft.Icons.TABLE_CHART),
    ("/compare", "Comparar", ft.Icons.COMPARE_ARROWS),
    ("/quiz", "Quiz", ft.Icons.QUIZ),
    ("/favorites", "Favoritos", ft.Icons.FAVORITE),
    ("/settings", "Ajustes", ft.Icons.SETTINGS),
]


class PeriodicTableApplication:
    def __init__(self, page: ft.Page, repository: JsonElementRepository):
        self.page = page
        self.repository = repository
        self.elements = ElementService(repository)
        self.search_service = SearchService(repository)
        self.state = AppState(page)
        self.router = AppRouter(page)
        for path, _label, _icon in _NAVIGATION:
            self.router.register(path, lambda path=path: self._render_route(path))
        self.router.register_element_route(self._render_element)
        self.router.register("/not-found", self._render_not_found)
        self.router.start()

    def _render_route(self, path: str):
        renderer = {
            "/": self._home,
            "/compare": self._compare,
            "/quiz": self._quiz,
            "/favorites": self._favorites,
            "/settings": self._settings,
        }[path]
        title, subtitle, content = renderer()
        return self._shell(path, title, subtitle, content)

    def _shell(self, path: str, title: str, subtitle: str, content):
        nav_paths = [item[0] for item in _NAVIGATION]
        selected_path = "/" if path.startswith("/element/") else path
        selected_index = nav_paths.index(selected_path) if selected_path in nav_paths else 0
        navigation = ft.NavigationRail(
            selected_index=selected_index,
            label_type=ft.NavigationRailLabelType.ALL,
            destinations=[
                ft.NavigationRailDestination(icon=icon, label=label)
                for _route, label, icon in _NAVIGATION
            ],
            on_change=self._navigate_from_rail,
        )
        header = ft.Container(
            padding=Padding.only(left=24, right=24, top=20, bottom=12),
            content=ft.Column(
                spacing=3,
                controls=[
                    ft.Text(title, size=26, weight=ft.FontWeight.BOLD),
                    ft.Text(subtitle, color=ft.Colors.GREY_700),
                ],
            ),
        )
        body = ft.Container(
            expand=True,
            padding=Padding.only(left=24, right=24, bottom=20),
            content=content,
        )
        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    width=150,
                    padding=Padding.only(top=16),
                    content=navigation,
                ),
                ft.Container(width=1, bgcolor=ft.Colors.GREY_300),
                ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[header, body],
                ),
            ],
        )

    def _navigate_from_rail(self, event) -> None:
        selected_index = event.control.selected_index
        if selected_index is not None:
            self.router.navigate(_NAVIGATION[selected_index][0])

    def _home(self):
        view = HomeView(self.page, self.elements, self.state, self.router.navigate)
        return (
            "Tabla periódica · 118 elementos",
            "Busca elementos y consulta sus propiedades",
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
            f"Elemento {element.number} · {category_label(element.category.value)}",
            detail,
        )

    def _element_detail(self, element):
        favorite = element.number in self.state.favorite_numbers
        compared = element.number in self.state.compare.numbers
        properties = [
            ("Número atómico", str(element.number)),
            ("Masa atómica", f"{element.weight:g} u"),
            ("Grupo", str(element.group)),
            ("Período", str(element.period)),
            ("Bloque", element.block),
            ("Categoría", category_label(element.category.value)),
            ("Estado", element.phase.value),
            ("Configuración electrónica", element.electron_configuration or "—"),
            ("Electronegatividad", str(element.electronegativity or "—")),
            ("Punto de fusión", temperature_text(element.melting_point, self.state.temperature_unit)),
            ("Punto de ebullición", temperature_text(element.boiling_point, self.state.temperature_unit)),
            (
                "Densidad",
                f"{element.density:g} {element.density_unit}" if element.density is not None else "—",
            ),
        ]
        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=105,
                            height=105,
                            alignment=ft.Alignment.CENTER,
                            bgcolor=ft.Colors.BLUE_100,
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
                                ft.Text(f"Elemento {element.number}"),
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
                            bgcolor=ft.Colors.BLUE_GREY_50,
                            content=ft.Column(
                                tight=True,
                                controls=[
                                    ft.Text(label, size=12, color=ft.Colors.GREY_700),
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
                            "Quitar de favoritos" if favorite else "Añadir a favoritos",
                            icon=ft.Icons.FAVORITE,
                            on_click=lambda event: self._toggle_favorite(element.number),
                        ),
                        ft.OutlinedButton(
                            "Quitar de comparación" if compared else "Añadir a comparación",
                            icon=ft.Icons.COMPARE_ARROWS,
                            on_click=lambda event: self._toggle_compare(element.number),
                        ),
                        ft.TextButton(
                            "Volver a la tabla",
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
                    ft.Text("Aún no hay elementos para comparar."),
                    ft.Text("Selecciona un elemento en la tabla y pulsa «Comparar»."),
                    ft.FilledButton(
                        "Ir a la tabla",
                        icon=ft.Icons.TABLE_CHART,
                        on_click=lambda event: self.router.navigate("/"),
                    ),
                ],
            )
        else:
            rows = [
                ("Masa atómica", lambda item: f"{item.weight:g} u"),
                ("Categoría", lambda item: category_label(item.category.value)),
                ("Estado", lambda item: item.phase.value),
                ("Grupo", lambda item: str(item.group)),
                ("Período", lambda item: str(item.period)),
                ("Configuración electrónica", lambda item: item.electron_configuration or "—"),
                ("Electronegatividad", lambda item: str(item.electronegativity or "—")),
                (
                    "Punto de fusión",
                    lambda item: temperature_text(item.melting_point, self.state.temperature_unit),
                ),
                (
                    "Densidad",
                    lambda item: f"{item.density:g} {item.density_unit}" if item.density is not None else "—",
                ),
            ]
            columns = []
            for element in elements:
                columns.append(
                    ft.Container(
                        width=210,
                        padding=14,
                        border_radius=10,
                        bgcolor=ft.Colors.BLUE_GREY_50,
                        content=ft.Column(
                            tight=True,
                            controls=[
                                ft.Text(element.symbol, size=30, weight=ft.FontWeight.BOLD),
                                ft.Text(element.name, size=18),
                                ft.TextButton(
                                    "Quitar",
                                    icon=ft.Icons.CLOSE,
                                    on_click=lambda event, number=element.number: self._remove_comparison(number),
                                ),
                                ft.Divider(),
                                *[
                                    ft.Column(
                                        tight=True,
                                        spacing=2,
                                        controls=[
                                            ft.Text(label, size=11, color=ft.Colors.GREY_700),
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
                        "Añadir otro elemento",
                        icon=ft.Icons.ADD,
                        on_click=lambda event: self.router.navigate("/"),
                    ),
                ],
            )
        return "Comparar elementos", "Compara propiedades lado a lado · hasta cuatro elementos", content

    def _quiz(self):
        quiz = self._get_quiz()
        modes = [
            ft.DropdownOption(key="symbols", text="Símbolos"),
            ft.DropdownOption(key="names", text="Nombres"),
            ft.DropdownOption(key="categories", text="Categorías"),
        ]
        result = None
        if quiz.answered:
            result = ft.Text(
                "¡Correcto!" if quiz.last_correct else f"Respuesta: {quiz.answer_for(quiz.question)}",
                color=ft.Colors.GREEN_700 if quiz.last_correct else ft.Colors.RED_700,
                weight=ft.FontWeight.BOLD,
            )
        controls = [
            ft.Dropdown(
                label="Modo",
                value=quiz.mode,
                options=modes,
                width=220,
                on_select=self._change_quiz_mode,
            ),
            ft.Text(f"Pregunta {quiz.question_number + 1}", size=14),
            ft.Text(quiz.prompt(), size=24, weight=ft.FontWeight.BOLD),
            ft.Text(
                f"Puntuación: {quiz.score} · Racha: {quiz.streak} · Mejor racha: {quiz.best_streak}"
            ),
        ]
        if result is not None:
            controls.append(result)
            controls.append(
                ft.FilledButton(
                    "Siguiente pregunta",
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
            "Practica símbolos, nombres y categorías",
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
                    ft.Text("Todavía no tienes favoritos."),
                    ft.Text("Guarda elementos desde la tabla o desde su ficha."),
                    ft.FilledButton(
                        "Explorar la tabla",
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
                    label="Nota",
                    value=self.state.notes.get(number, ""),
                    multiline=True,
                    min_lines=1,
                    max_lines=3,
                    on_change=lambda event, item_number=number: self.state.notes.__setitem__(
                        item_number, event.control.value or ""
                    ),
                )
                cards.append(
                    ft.Container(
                        width=300,
                        padding=16,
                        border_radius=12,
                        bgcolor=ft.Colors.BLUE_GREY_50,
                        content=ft.Column(
                            tight=True,
                            controls=[
                                ft.Text(f"{element.number} · {element.symbol}", size=22, weight=ft.FontWeight.BOLD),
                                ft.Text(element.name, size=18),
                                ft.Text(
                                    f"{element.weight:g} u · Grupo {element.group} · Período {element.period}"
                                ),
                                note,
                                ft.Row(
                                    controls=[
                                        ft.TextButton(
                                            "Ver detalle",
                                            on_click=lambda event, item_number=number: self.router.navigate(
                                                f"/element/{item_number}"
                                            ),
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.FAVORITE,
                                            tooltip="Quitar de favoritos",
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
        return "Favoritos", "Tus elementos guardados y sus notas", content

    def _settings(self):
        return (
            "Ajustes",
            "Preferencias de la aplicación",
            ft.Column(
                spacing=18,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("Tema oscuro", width=180),
                            ft.Switch(
                                value=self.state.dark_mode,
                                on_change=self._toggle_theme,
                            ),
                        ],
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Unidad de temperatura", width=180),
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
                            ft.Text("Tamaño de casillas", width=180),
                            ft.Dropdown(
                                value=self.state.cell_size,
                                options=[
                                    ft.DropdownOption(key="Compacto", text="Compacto"),
                                    ft.DropdownOption(key="Normal", text="Normal"),
                                    ft.DropdownOption(key="Grande", text="Grande"),
                                ],
                                width=220,
                                on_select=self._change_cell_size,
                            ),
                        ],
                    ),
                    ft.Divider(),
                    ft.Text(f"Fuente de datos: {self.repository.data_path.name}"),
                    ft.Text(f"Elementos cargados: {len(self.elements.all())}"),
                    ft.Text("Datos locales · 118 elementos"),
                ],
            ),
        )

    def _render_not_found(self):
        return self._shell(
            "/not-found",
            "Página no encontrada",
            "La ruta solicitada no existe",
            ft.FilledButton(
                "Volver a la tabla",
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
        self.page.theme_mode = ft.ThemeMode.DARK if self.state.dark_mode else ft.ThemeMode.LIGHT
        self.router.route("/settings")

    def _change_temperature_unit(self, event):
        self.state.temperature_unit = event.control.value or "K"
        self.router.route("/settings")

    def _change_cell_size(self, event):
        self.state.cell_size = event.control.value or "Normal"
        self.router.navigate("/")


def create_app(page: ft.Page):
    repository = JsonElementRepository()
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = ft.Colors.BLUE_GREY_50
    application = PeriodicTableApplication(page, repository)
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
