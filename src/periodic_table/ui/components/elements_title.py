import flet as ft
from flet.controls.border import Border

from ..theme import category_color, palette_for


class ElementTile(ft.Container):
    def __init__(
        self,
        element,
        on_click=None,
        selected: bool = False,
        size: str = "Normal",
        dark_mode: bool = False,
        max_width: float | None = None,
    ):
        base_width, cell_height, symbol_size = {
            "Compact": (44, 50, 15),
            "Normal": (52, 58, 18),
            "Large": (60, 66, 20),
        }.get(size, (52, 58, 18))
        cell_width = min(base_width, max_width) if max_width is not None else base_width
        cell_height = max(30, round(cell_width * 1.12))
        symbol_size = max(8, min(symbol_size, round(cell_width * 0.36)))
        number_size = max(7, min(10, round(cell_width * 0.18)))
        name_size = max(5, min(8, round(cell_width * 0.15)))
        bg = category_color(element.category.value, dark_mode)
        colors = palette_for(dark_mode)
        super().__init__(
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(str(element.number), size=number_size),
                    ft.Text(element.symbol, size=symbol_size, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        element.name,
                        size=name_size,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
                spacing=0,
            ),
            bgcolor=bg,
            border_radius=5,
            width=cell_width,
            height=cell_height,
            padding=2,
            border=Border.all(
                2,
                colors["primary"] if selected else colors["border"],
            ),
            on_click=on_click,
        )