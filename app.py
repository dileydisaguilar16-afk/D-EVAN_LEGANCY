
import flet as ft


def main(page: ft.Page):
    page.title = "D'EVAN_LEGANCY"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F7F2EC"
    page.padding = 30

    page.add(
        ft.Column(
            controls=[
                ft.Text(
                    "D'EVAN_LEGANCY",
                    size=32,
                    weight=ft.FontWeight.BOLD,
                    color="#762C3B",
                ),
                ft.Text(
                    "Flores que cuentan historias",
                    size=17,
                    color="#817579",
                ),
                ft.Divider(color="#C6A66B"),
                ft.Text(
                    "Bienvenido a nuestra boutique floral",
                    size=22,
                    color="#54202B",
                ),
                ft.Text(
                    "Descubre nuestras rosas eternas "
                    "y creaciones florales.",
                    size=15,
                    color="#30282A",
                ),
                ft.FilledButton(
                    "Explorar catálogo",
                    bgcolor="#762C3B",
                    color="#FFFFFF",
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        )
    )


ft.run(main)
