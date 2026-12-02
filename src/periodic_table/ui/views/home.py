import flet as ft

from ...domain.models.element import Category, Element
from ...services.element_service import ElementService
from ..components.elements_title import ElementTile


CATEGORY_LABELS = {
    "Not metal": "No metal",
    "Noble Gas": "Gas noble",
    "Alkaline": "Alcalino",
    "Alkaline earth": "Alcalinotérreo",
    "Metalloid": "Metaloide",
    "Halogen": "Halógeno",
    "Post-Transition": "Post-transición",
    "Transition": "Transición",
    "Lanthanide": "Lantánido",
    "Actinide": "Actínido",
}

def category_label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category)


def temperature_text(value: float | None, unit: str) -> str:
    if value is None:
        return "—"
    if unit == "°C":
        value = value - 273.15
    elif unit == "°F":
        value = (value - 273.15) * 9 / 5 + 32
    return f"{value:,.2f} {unit}"


class HomeView:
    def __init__(self, page, elements: ElementService, state, navigate):
        self.page = page
        self.elements = elements
        self.state = state
        self.navigate = navigate
        self.query = ""
        self.category = "Todas"
        self.phase = "Todas"
        self.block = "Todos"
        self.period = "Todos"
        self.result_count = ft.Text()
        self.grid = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
        self.detail = ft.Container(width=280, padding=18, border_radius=12)
        self.search_field = ft.TextField(
            hint_text="Nombre, símbolo, número o propiedad",
            prefix_icon=ft.Icons.SEARCH,
            on_change=self._on_search,
            expand=True,
        )
        categories = [
            ft.DropdownOption(key="Todas", text="Todas las categorías"),
            ft.DropdownOption(key="Favoritos", text="Favoritos"),
        ]
        categories.extend(
            ft.DropdownOption(key=category.value, text=category_label(category.value))
            for category in Category
        )
        self.category_picker = ft.Dropdown(
            value="Todas",
            options=categories,
            label="Categoría",
            width=230,
            on_select=self._on_category,
        )
        phase_options = (
            ("Todas", "Todos los estados"),
            ("Solid", "Sólido"),
            ("Liquid", "Líquido"),
            ("Gas", "Gas"),
        )
        self.phase_picker = ft.Dropdown(
            value="Todas",
            label="Estado",
            options=[
                ft.DropdownOption(key=value, text=label)
                for value, label in phase_options
            ],
            width=165,
            on_select=self._on_phase,
        )
        block_options = (
            ("Todos", "Todos los bloques"),
            ("s", "Bloque s"),
            ("p", "Bloque p"),
            ("d", "Bloque d"),
            ("f", "Bloque f"),
        )
        self.block_picker = ft.Dropdown(
            value="Todos",
            label="Bloque",
            options=[
                ft.DropdownOption(key=value, text=label)
                for value, label in block_options
            ],
            width=165,
            on_select=self._on_block,
        )
        self.period_picker = ft.Dropdown(
            value="Todos",
            label="Período",
            options=[
                ft.DropdownOption(key="Todos", text="Todos los períodos"),
                *[
                    ft.DropdownOption(key=str(period), text=f"Período {period}")
                    for period in range(1, 8)
                ],
            ],
            width=165,
            on_select=self._on_period,
        )
        self._refresh_grid()
        self._refresh_detail()

    def build(self):
        return ft.Column(
            expand=True,
            spacing=14,
            controls=[
                ft.Row(
                    controls=[
                        self.search_field,
                    ]
                ),
                ft.Row(
                    wrap=True,
                    controls=[
                        self.category_picker,
                        self.phase_picker,
                        self.block_picker,
                        self.period_picker,
                        ft.TextButton(
                            "Limpiar filtros",
                            icon=ft.Icons.CLEAR,
                            on_click=self._clear_filters,
                        ),
                    ],
                ),
                self.result_count,
                ft.Row(
                    expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Container(content=self.grid, expand=True),
                        self.detail,
                    ],
                ),
            ],
        )

    def _on_search(self, event):
        self.query = event.control.value or ""
        self._refresh_grid()
        self.page.update()

    def _on_category(self, event):
        self.category = event.control.value or "Todas"
        self._refresh_grid()
        self.page.update()

    def _on_phase(self, event):
        self.phase = event.control.value or "Todas"
        self._refresh_grid()
        self.page.update()

    def _on_block(self, event):
        self.block = event.control.value or "Todos"
        self._refresh_grid()
        self.page.update()

    def _on_period(self, event):
        self.period = event.control.value or "Todos"
        self._refresh_grid()
        self.page.update()

    def _clear_filters(self, event):
        self.query = ""
        self.category = "Todas"
        self.phase = "Todas"
        self.block = "Todos"
        self.period = "Todos"
        self.search_field.value = ""
        self.category_picker.value = self.category
        self.phase_picker.value = self.phase
        self.block_picker.value = self.block
        self.period_picker.value = self.period
        self._refresh_grid()
        self.page.update()

    def _filtered(self) -> list[Element]:
        found = self.elements.search(self.query)
        if self.category == "Favoritos":
            found = [item for item in found if item.number in self.state.favorite_numbers]
        elif self.category != "Todas":
            found = [item for item in found if item.category.value == self.category]
        if self.phase != "Todas":
            found = [item for item in found if item.phase.value == self.phase]
        if self.block != "Todos":
            found = [item for item in found if item.block == self.block]
        if self.period != "Todos":
            found = [item for item in found if item.period == int(self.period)]
        return found

    def _refresh_grid(self):
        found = self._filtered()
        self.result_count.value = f"{len(found)} elementos · tabla periódica"
        found_by_number = {element.number: element for element in found}
        rows = []

        for period in range(1, 8):
            cells = []
            for group in range(1, 19):
                element = next(
                    (
                        item
                        for item in found_by_number.values()
                        if item.period == period
                        and item.group == group
                        and item.number not in range(57, 72)
                        and item.number not in range(89, 104)
                    ),
                    None,
                )
                if element is None:
                    cells.append(ft.Container(width=54, height=60))
                else:
                    cells.append(self._tile(element))
            rows.append(
                ft.Row(
                    controls=cells,
                    spacing=2,
                    wrap=False,
                    scroll=ft.ScrollMode.AUTO,
                )
            )

        for label, numbers in (
            ("Lantánidos", range(57, 72)),
            ("Actínidos", range(89, 104)),
        ):
            series = [found_by_number[number] for number in numbers if number in found_by_number]
            rows.append(
                ft.Row(
                    controls=[
                        ft.Container(width=88, content=ft.Text(label, size=11)),
                        *[self._tile(element) for element in series],
                    ],
                    spacing=2,
                    wrap=False,
                    scroll=ft.ScrollMode.AUTO,
                )
            )

        self.grid.controls = rows if found else [ft.Text("No se encontraron elementos.")]

    def _tile(self, element: Element):
        return ElementTile(
            element,
            on_click=lambda event, item=element: self._select(item),
            selected=element.number == self.state.selected_number,
            size=self.state.cell_size,
        )

    def _select(self, element: Element):
        self.state.selected_number = element.number
        self._refresh_detail()
        self._refresh_grid()
        self.page.update()

    def _refresh_detail(self):
        element = self.elements.get(self.state.selected_number)
        if element is not None:
            self.detail.content = self._detail_content(element)

    def _detail_content(self, element: Element):
        is_favorite = element.number in self.state.favorite_numbers
        is_compared = element.number in self.state.compare.numbers
        return ft.Column(
            tight=True,
            spacing=9,
            controls=[
                ft.Text("ELEMENTO SELECCIONADO", size=11, weight=ft.FontWeight.BOLD),
                ft.Text(str(element.number), size=14),
                ft.Text(element.symbol, size=42, weight=ft.FontWeight.BOLD),
                ft.Text(element.name, size=20),
                ft.Text(
                    f"Grupo {element.group} · Período {element.period} · Bloque {element.block}"
                ),
                ft.Divider(),
                ft.Text(f"Categoría: {category_label(element.category.value)}"),
                ft.Text(f"Masa atómica: {element.weight:g} u"),
                ft.Text(f"Configuración electrónica: {element.electron_configuration}"),
                ft.Text(f"Electronegatividad: {element.electronegativity or '—'}"),
                ft.Text(f"Fusión: {temperature_text(element.melting_point, self.state.temperature_unit)}"),
                ft.Text(f"Ebullición: {temperature_text(element.boiling_point, self.state.temperature_unit)}"),
                ft.Text(f"Estado: {element.phase.value}"),
                ft.OutlinedButton(
                    "Quitar de favoritos" if is_favorite else "Añadir a favoritos",
                    icon=ft.Icons.FAVORITE if is_favorite else ft.Icons.FAVORITE_BORDER,
                    on_click=lambda event: self._toggle_favorite(element.number),
                ),
                ft.OutlinedButton(
                    "Quitar de comparación" if is_compared else "Comparar",
                    icon=ft.Icons.COMPARE_ARROWS,
                    on_click=lambda event: self._toggle_compare(element.number),
                ),
                ft.TextButton(
                    "Abrir detalle completo",
                    on_click=lambda event: self.navigate(f"/element/{element.number}"),
                ),
            ],
        )

    def _toggle_favorite(self, number: int):
        self.state.toggle_favorite(number)
        self._refresh_detail()
        self._refresh_grid()
        self.page.update()

    def _toggle_compare(self, number: int):
        if not self.state.compare.toggle(number):
            self.detail.content = ft.Column(
                controls=[
                    ft.Text("La comparación admite hasta cuatro elementos."),
                    ft.TextButton("Ir a Comparar", on_click=lambda event: self.navigate("/compare")),
                ]
            )
        else:
            self._refresh_detail()
        self.page.update()
