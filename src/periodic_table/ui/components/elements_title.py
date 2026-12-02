import flet as ft
from flet.controls.border import Border


_CATEGORY_COLORS = {
    "Not metal": ft.Colors.GREEN_100,
    "Noble Gas": ft.Colors.PURPLE_100,
    "Alkaline": ft.Colors.ORANGE_100,
    "Alkaline earth": ft.Colors.BLUE_100,
    "Metalloid": ft.Colors.PINK_100,
    "Halogen": ft.Colors.TEAL_100,
    "Post-Transition": ft.Colors.LIME_100,
    "Transition": ft.Colors.BLUE_GREY_100,
    "Lanthanide": ft.Colors.PINK_50,
    "Actinide": ft.Colors.DEEP_ORANGE_100,
}


class ElementTile(ft.Container):
    def __init__(self, element, on_click=None, selected: bool = False, size: str = "Normal"):
        cell_width, cell_height, symbol_size = {
            "Compacto": (44, 50, 15),
            "Normal": (52, 58, 18),
            "Grande": (60, 66, 20),
        }.get(size, (52, 58, 18))
        bg = _CATEGORY_COLORS.get(element.category.value, ft.Colors.GREY_200)
        super().__init__(
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(str(element.number), size=10),
                    ft.Text(element.symbol, size=symbol_size, weight=ft.FontWeight.BOLD),
                    ft.Text(element.name, size=8, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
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
                ft.Colors.BLUE_700 if selected else bg,
            ),
            on_click=on_click,
        )