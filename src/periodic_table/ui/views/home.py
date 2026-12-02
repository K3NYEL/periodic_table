import flet as ft

from ...domain.models.element import Category, Element
from ...services.element_service import ElementService
from ..components.elements_title import ElementTile
from ..theme import COLORS


DETAIL_PANEL_WIDTH = 260
TABLE_ROW_SPACING = 10
MIN_TABLE_WIDTH = 478

CATEGORY_LABELS = {
    "Not metal": "Nonmetal",
    "Noble Gas": "Noble gas",
    "Alkaline": "Alkali metal",
    "Alkaline earth": "Alkaline earth metal",
    "Metalloid": "Metalloid",
    "Halogen": "Halogen",
    "Post-Transition": "Post-transition metal",
    "Transition": "Transition metal",
    "Lanthanide": "Lanthanide",
    "Actinide": "Actinide",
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
    def __init__(
        self,
        page,
        elements: ElementService,
        state,
        navigate,
        colors: dict[str, str] | None = None,
    ):
        self.page = page
        self.elements = elements
        self.state = state
        self.navigate = navigate
        self.colors = colors or COLORS
        self.query = ""
        self.category = "All"
        self.phase = "All"
        self.block = "All"
        self.period = "All"
        self.result_count = ft.Text()
        self.grid = ft.Column(spacing=8, scroll=ft.ScrollMode.ALWAYS, expand=True)
        self.detail = ft.Container(
            width=DETAIL_PANEL_WIDTH,
            padding=18,
            border_radius=12,
            bgcolor=self.colors["surface"],
        )
        self.search_field = ft.TextField(
            hint_text="Name, symbol, atomic number, or property",
            prefix_icon=ft.Icons.SEARCH,
            on_change=self._on_search,
            expand=True,
        )
        categories = [
            ft.DropdownOption(key="All", text="All categories"),
            ft.DropdownOption(key="Favorites", text="Favorites"),
        ]
        categories.extend(
            ft.DropdownOption(key=category.value, text=category_label(category.value))
            for category in Category
        )
        self.category_picker = ft.Dropdown(
            value="All",
            options=categories,
            label="Category",
            width=230,
            on_select=self._on_category,
        )
        phase_options = (
            ("All", "All phases"),
            ("Solid", "Solid"),
            ("Liquid", "Liquid"),
            ("Gas", "Gas"),
        )
        self.phase_picker = ft.Dropdown(
            value="All",
            label="Phase",
            options=[
                ft.DropdownOption(key=value, text=label)
                for value, label in phase_options
            ],
            width=165,
            on_select=self._on_phase,
        )
        block_options = (
            ("All", "All blocks"),
            ("s", "s block"),
            ("p", "p block"),
            ("d", "d block"),
            ("f", "f block"),
        )
        self.block_picker = ft.Dropdown(
            value="All",
            label="Block",
            options=[
                ft.DropdownOption(key=value, text=label)
                for value, label in block_options
            ],
            width=165,
            on_select=self._on_block,
        )
        self.period_picker = ft.Dropdown(
            value="All",
            label="Period",
            options=[
                ft.DropdownOption(key="All", text="All periods"),
                *[
                    ft.DropdownOption(key=str(period), text=f"Period {period}")
                    for period in range(1, 8)
                ],
            ],
            width=165,
            on_select=self._on_period,
        )
        self._refresh_grid()
        self._refresh_detail()

    def build(self):
        self.detail_toggle = self._make_detail_toggle()
        self.table_row = self._make_table_row()
        self.content_area = ft.Column(
            expand=True,
            spacing=TABLE_ROW_SPACING,
            scroll=ft.ScrollMode.AUTO,
        )
        self._refresh_layout()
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
                            "Clear filters",
                            icon=ft.Icons.CLEAR,
                            on_click=self._clear_filters,
                        ),
                    ],
                ),
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        self.result_count,
                        ft.Container(expand=True),
                        self.detail_toggle,
                    ],
                ),
                self.content_area,
            ],
        )

    def _detail_side_by_side(self) -> bool:
        page_width = getattr(self.page, "width", None) or 1200
        sidebar_width = 228 if self.state.sidebar_expanded else 68
        available_width = page_width - sidebar_width - 67
        return self.state.detail_visible and available_width >= (
            DETAIL_PANEL_WIDTH + TABLE_ROW_SPACING + MIN_TABLE_WIDTH
        )

    def _table_controls(self) -> list[ft.Control]:
        controls: list[ft.Control] = [ft.Container(content=self.grid, expand=True)]
        if self._detail_side_by_side():
            controls.append(self.detail)
        return controls

    def _content_controls(self) -> list[ft.Control]:
        controls: list[ft.Control] = [self.table_row]
        if self.state.detail_visible and not self._detail_side_by_side():
            controls.append(self.detail)
        return controls

    def _refresh_layout(self) -> None:
        side_by_side = self._detail_side_by_side()
        self.detail.width = DETAIL_PANEL_WIDTH if side_by_side else None
        self.detail.height = None if side_by_side or not self.state.detail_visible else 280
        self.table_row.controls = self._table_controls()
        self.content_area.controls = self._content_controls()
        self._refresh_grid()

    def _toggle_detail_visibility(self, event):
        self.state.detail_visible = not self.state.detail_visible
        self.detail_toggle.icon = (
            ft.Icons.VISIBILITY_OFF
            if self.state.detail_visible
            else ft.Icons.VISIBILITY
        )
        self.detail_toggle.tooltip = (
            "Hide properties panel"
            if self.state.detail_visible
            else "Show properties panel"
        )
        self._refresh_layout()
        self.page.update()

    def _make_detail_toggle(self):
        return ft.IconButton(
            icon=(
                ft.Icons.VISIBILITY_OFF
                if self.state.detail_visible
                else ft.Icons.VISIBILITY
            ),
            tooltip=(
                "Hide properties panel"
                if self.state.detail_visible
                else "Show properties panel"
            ),
            on_click=self._toggle_detail_visibility,
        )

    def _make_table_row(self):
        return ft.Row(
            expand=True,
            spacing=TABLE_ROW_SPACING,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=self._table_controls(),
        )

    def _on_search(self, event):
        self.query = event.control.value or ""
        self._refresh_grid()
        self.page.update()

    def _on_category(self, event):
        self.category = event.control.value or "All"
        self._refresh_grid()
        self.page.update()

    def _on_phase(self, event):
        self.phase = event.control.value or "All"
        self._refresh_grid()
        self.page.update()

    def _on_block(self, event):
        self.block = event.control.value or "All"
        self._refresh_grid()
        self.page.update()

    def _on_period(self, event):
        self.period = event.control.value or "All"
        self._refresh_grid()
        self.page.update()

    def _clear_filters(self, event):
        self.query = ""
        self.category = "All"
        self.phase = "All"
        self.block = "All"
        self.period = "All"
        self.search_field.value = ""
        self.category_picker.value = self.category
        self.phase_picker.value = self.phase
        self.block_picker.value = self.block
        self.period_picker.value = self.period
        self._refresh_grid()
        self.page.update()

    def _filtered(self) -> list[Element]:
        found = self.elements.search(self.query)
        if self.category == "Favorites":
            found = [item for item in found if item.number in self.state.favorite_numbers]
        elif self.category != "All":
            found = [item for item in found if item.category.value == self.category]
        if self.phase != "All":
            found = [item for item in found if item.phase.value == self.phase]
        if self.block != "All":
            found = [item for item in found if item.block == self.block]
        if self.period != "All":
            found = [item for item in found if item.period == int(self.period)]
        return found

    def _refresh_grid(self):
        found = self._filtered()
        self.result_count.value = f"{len(found)} elements · periodic table"
        found_by_number = {element.number: element for element in found}
        rows = []
        cell_width = self._cell_width()
        cell_height = max(30, round(cell_width * 1.12))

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
                    cells.append(ft.Container(width=cell_width, height=cell_height))
                else:
                    cells.append(self._tile(element))
            rows.append(
                ft.Row(
                    controls=cells,
                    spacing=2,
                    wrap=False,
                )
            )

        for label, numbers in (
            ("Lanthanides", range(57, 72)),
            ("Actinides", range(89, 104)),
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
                )
            )

        self.grid.controls = rows if found else [ft.Text("No elements found.")]

    def _cell_width(self) -> float:
        page_width = getattr(self.page, "width", None) or 1200
        sidebar_width = 228 if self.state.sidebar_expanded else 68
        table_width = page_width - sidebar_width - 67
        if self._detail_side_by_side():
            table_width -= DETAIL_PANEL_WIDTH + TABLE_ROW_SPACING
        fit_width = min(
            (table_width - 34) / 18,
            (table_width - 118) / 15,
        )
        base_width = {"Compact": 44, "Normal": 52, "Large": 60}.get(
            self.state.cell_size,
            52,
        )
        return max(1, min(base_width, fit_width))

    def _tile(self, element: Element):
        return ElementTile(
            element,
            on_click=lambda event, item=element: self._select(item),
            selected=element.number == self.state.selected_number,
            size=self.state.cell_size,
            dark_mode=self.state.dark_mode,
            max_width=self._cell_width(),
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
            expand=True,
            scroll=ft.ScrollMode.ALWAYS,
            spacing=9,
            controls=[
                ft.Text("SELECTED ELEMENT", size=11, weight=ft.FontWeight.BOLD),
                ft.Text(str(element.number), size=14),
                ft.Text(element.symbol, size=42, weight=ft.FontWeight.BOLD),
                ft.Text(element.name, size=20),
                ft.Text(
                    f"Group {element.group} · Period {element.period} · Block {element.block}"
                ),
                ft.Divider(),
                ft.Text(f"Category: {category_label(element.category.value)}"),
                ft.Text(f"Atomic mass: {element.weight:g} u"),
                ft.Text(f"Electron configuration: {element.electron_configuration}"),
                ft.Text(f"Electronegativity: {element.electronegativity or '—'}"),
                ft.Text(f"Melting point: {temperature_text(element.melting_point, self.state.temperature_unit)}"),
                ft.Text(f"Boiling point: {temperature_text(element.boiling_point, self.state.temperature_unit)}"),
                ft.Text(f"Phase: {element.phase.value}"),
                ft.OutlinedButton(
                    "Remove from favorites" if is_favorite else "Add to favorites",
                    icon=ft.Icons.FAVORITE if is_favorite else ft.Icons.FAVORITE_BORDER,
                    on_click=lambda event: self._toggle_favorite(element.number),
                ),
                ft.OutlinedButton(
                    "Remove from comparison" if is_compared else "Compare",
                    icon=ft.Icons.COMPARE_ARROWS,
                    on_click=lambda event: self._toggle_compare(element.number),
                ),
                ft.TextButton(
                    "Open full details",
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
                    ft.Text("Up to four elements can be compared."),
                    ft.TextButton("Go to comparison", on_click=lambda event: self.navigate("/compare")),
                ]
            )
        else:
            self._refresh_detail()
        self.page.update()
