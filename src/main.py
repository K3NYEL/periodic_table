import flet as ft
from periodic_table.app import create_app

def main(page: ft.Page):
    page.title = "Gab Periodic Table"
    page.window.width = 1200
    page.window.height = 800
    create_app(page)

if __name__ == "__main__":
    ft.run(main)