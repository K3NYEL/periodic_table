import flet as ft

from ...services.search_service import SearchService
from ..theme import COLORS, category_color


class SearchView:
    def __init__(
        self,
        page,
        search: SearchService,
        navigate,
        colors: dict[str, str] | None = None,
        dark_mode: bool = False,
    ):
        self.page = page
        self.search = search
        self.navigate = navigate
        self.colors = colors or COLORS
        self.dark_mode = dark_mode
        self.results = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=8)
        self.search_field = ft.TextField(
            label="Buscar un elemento",
            hint_text="Nombre, símbolo, número o propiedad",
            prefix_icon=ft.Icons.SEARCH,
            autofocus=True,
            on_change=self._on_search,
        )
        self._show_message("Type to search all 118 elements.")

    def build(self):
        return ft.Column(
            expand=True,
            spacing=14,
            controls=[
                self.search_field,
                ft.Text(
                    "Busca por nombre, símbolo, número atómico, categoría o estado.",
                    color=self.colors["text_secondary"],
                ),
                self.results,
            ],
        )

    def _on_search(self, event):
        query = (event.control.value or "").strip()
        if not query:
            self._show_message("Type to search all 118 elements.")
        else:
            matches = self.search.search(query)
            if matches:
                self.results.controls = [self._result_card(element) for element in matches]
            else:
                self._show_message("No elements found.")
        self.page.update()

    def _show_message(self, message: str) -> None:
        self.results.controls = [
            ft.Container(
                padding=18,
                border_radius=10,
                bgcolor=self.colors["surface"],
                content=ft.Text(message, color=self.colors["text_secondary"]),
            )
        ]

    def _result_card(self, element):
        return ft.Container(
            padding=12,
            border_radius=10,
            bgcolor=self.colors["surface"],
            on_click=lambda event: self.navigate(f"/element/{element.number}"),
            content=ft.Row(
                controls=[
                    ft.Container(
                        width=58,
                        height=58,
                        border_radius=9,
                        bgcolor=category_color(element.category.value, self.dark_mode),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Column(
                            tight=True,
                            alignment=ft.MainAxisAlignment.CENTER,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=0,
                            controls=[
                                ft.Text(str(element.number), size=10),
                                ft.Text(
                                    element.symbol,
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                        ),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=3,
                        controls=[
                            ft.Text(element.name, size=17, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"{element.category.value} · {element.phase.value} · "
                                f"Group {element.group} · Period {element.period}",
                                color=self.colors["text_secondary"],
                            ),
                        ],
                    ),
                    ft.Icon(ft.Icons.ARROW_FORWARD, color=self.colors["text_secondary"]),
                ],
            ),
        )
