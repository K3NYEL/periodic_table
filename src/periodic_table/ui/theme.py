import flet as ft


COLORS = {
    "primary": "#315CE8",
    "background": "#F4F6F9",
    "surface": "#FFFFFF",
    "surface_muted": "#F0F2F6",
    "text_primary": "#20242B",
    "text_secondary": "#697386",
    "border": "#E2E6ED",
    "selected": "#E7EDFF",
    "success": "#27845B",
    "warning": "#D99A32",
    "error": "#D94A4A",
    "info": "#4383D9",
}

DARK_COLORS = {
    "primary": "#91A8FF",
    "background": "#11151D",
    "surface": "#191F2A",
    "surface_muted": "#242C39",
    "text_primary": "#F2F4F8",
    "text_secondary": "#B0BAC9",
    "border": "#343D4C",
    "selected": "#293653",
    "success": "#83D7AA",
    "warning": "#F0C878",
    "error": "#FF9A9A",
    "info": "#8DBAFF",
}

ELEMENT_COLORS = {
    "nonmetal": "#DDF0E5",
    "noble_gas": "#E9DDF5",
    "alkali_metal": "#F9E5C6",
    "alkaline_earth": "#D9E5FA",
    "metalloid": "#F5DDE2",
    "halogen": "#D5EFEB",
    "post_transition": "#EBEACF",
    "transition": "#E3E6ED",
    "lanthanide": "#F3D9E7",
    "actinide": "#F8DFD0",
}

DARK_ELEMENT_COLORS = {
    "nonmetal": "#274638",
    "noble_gas": "#443653",
    "alkali_metal": "#57432A",
    "alkaline_earth": "#2C3D59",
    "metalloid": "#54333D",
    "halogen": "#244742",
    "post_transition": "#4B4A30",
    "transition": "#343B48",
    "lanthanide": "#503747",
    "actinide": "#563C30",
}

_CATEGORY_KEYS = {
    "Not metal": "nonmetal",
    "Noble Gas": "noble_gas",
    "Alkaline": "alkali_metal",
    "Alkaline earth": "alkaline_earth",
    "Metalloid": "metalloid",
    "Halogen": "halogen",
    "Post-Transition": "post_transition",
    "Transition": "transition",
    "Lanthanide": "lanthanide",
    "Actinide": "actinide",
}


def palette_for(dark_mode: bool) -> dict[str, str]:
    return DARK_COLORS if dark_mode else COLORS


def category_color(category: str, dark_mode: bool = False) -> str:
    key = _CATEGORY_KEYS.get(category)
    if key is None:
        return palette_for(dark_mode)["surface_muted"]
    colors = DARK_ELEMENT_COLORS if dark_mode else ELEMENT_COLORS
    return colors[key]


def apply_page_theme(page: ft.Page, dark_mode: bool) -> None:
    page.theme = ft.Theme(color_scheme_seed=COLORS["primary"], use_material3=True)
    page.dark_theme = ft.Theme(color_scheme_seed=DARK_COLORS["primary"], use_material3=True)
    page.theme_mode = ft.ThemeMode.DARK if dark_mode else ft.ThemeMode.LIGHT
    page.bgcolor = palette_for(dark_mode)["background"]
