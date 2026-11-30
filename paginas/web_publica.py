
import sys
from pathlib import Path
from urllib.parse import quote

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import flet as ft
import database as db

BURGUNDY = "#702C40"
CREAM = "#FBF6F2"
GOLD = "#C5A16B"
DARK = "#40232D"
GRAY = "#81717A"
WHITE = "#FFFFFF"


def main(page: ft.Page):
    db.initialize_database()

    page.title = "D'EVAN_LEGANCY | catálogo"
    page.bgcolor = CREAM
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    name = ft.TextField(label="Nombre completo")
    phone = ft.TextField(label=" Teléfono/ WhatsApp")
    email = ft.TextField(label="Correo \electrónico")
    delivery = ft.TextField(label="Fecha deseada (DD/MM/AAAA)")
    notes = ft.TextField(
        label="Detalles de tu pedido",
        multiline=True,
        min_lines=2,
        max_lines=4
    )

    products = db.get_products()
    quantities = {}

    catalog = ft.Column(spacing=15)

    def send_whatsapp(product_name):
        message = quote(
            f"Hola, quiero información sobre {product_name} "
            "de D'EVAN_LEGANCY."
        )
        page.launch_url(f"https://wa.me/?text={message}")

    def build_catalog():
        catalog.controls.clear()

        if not products:
            catalog.controls.append(
                ft.Text(
                    "Próximamente tendremos productos disponibles.",
                    color=GRAY
                )
            )
            catalog.update()
            return

        for product in products:
            product_id = product["id"]

            quantities[product_id] = ft.TextField(
                label="Cantidad",
                value="0",
                width=110,
                keyboard_type=ft.KeyboardType.NUMBER
            )

            catalog.controls.append(
                ft.Container(
                    bgcolor=WHITE,
                    padding=18,
                    border_radius=15,
                    content=ft.Column([
                        ft.Text(
                            product["name"],
                            size=19,
                            weight=ft.FontWeight.BOLD,
                            color=BURGUNDY
                        ),
                        ft.Text(
                            product["description"] or "",
                            color=GRAY
                        ),
                        ft.Text(
                            f"${float(product['price']):.2f}",
                            size=18,
                            color=GOLD,
                            weight=ft.FontWeight.BOLD
                        ),
                        ft.Text(
                            f"Disponibles: {product['stock']}",
                            color=DARK
                        ),
                        quantities[product_id],
                        ft.OutlinedButton(
                            "Consultar por WhatsApp",
                            on_click=lambda e, p=product:
                                send_whatsapp(p["name"])
                        )
                    ], spacing=9)
                )
            )

        catalog.update()

    def submit_request(e):
        try:
            if not name.value or not name.value.strip():
                raise ValueError("Escribe tu nombre completo.")

            if not phone.value or not phone.value.strip():
                raise ValueError("Escribe tu nÃºmero de WhatsApp.")

            selected = []

            for product in products:
                product_id = product["id"]

                quantity = int(
                    quantities[product_id].value or "0"
                )

                if quantity < 0:
                    raise ValueError("La cantidad no puede ser negativa.")

                if quantity > int(product["stock"]):
                    raise ValueError(
                        f"No hay suficiente disponibilidad de "
                        f"{product['name']}."
                    )

                if quantity > 0:
                    selected.append({
                        "product_id": product_id,
                        "name": product["name"],
                        "quantity": quantity,
                        "price": float(product["price"])
                    })

            if not selected:
                raise ValueError("Selecciona al menos un producto.")

            request_id = db.create_public_request(
                customer_name=name.value.strip(),
                phone=phone.value.strip(),
                email=email.value or "",
                delivery_date=delivery.value or "",
                items=selected,
                notes=notes.value or ""
            )

            page.open(
                ft.SnackBar(
                    content=ft.Text(
                        f"¡Solicitud #{request_id} enviada correctamente!"
                    )
                )
            )

            name.value = ""
            phone.value = ""
            email.value = ""
            delivery.value = ""
            notes.value = ""

            for field in quantities.values():
                field.value = "0"

            page.update()

        except Exception as error:
            page.open(
                ft.SnackBar(content=ft.Text(str(error)))
            )

    page.add(
        ft.Container(
            width=950,
            content=ft.Column(
                [
                    ft.Image(
                        src="portada.jpg",
                        width=950,
                        height=260,
                        fit="cover",
                        border_radius=18
                    ),

                    ft.Container(
                        padding=15,
                        content=ft.Column([
                            ft.Text(
                                "D'EVAN_LEGANCY",
                                size=32,
                                weight=ft.FontWeight.BOLD,
                                color=BURGUNDY,
                                text_align=ft.TextAlign.CENTER
                            ),
                            ft.Text(
                                "Detalles que florecen para siempre",
                                size=18,
                                color=GOLD,
                                text_align=ft.TextAlign.CENTER
                            ),
                            ft.Text(
                                "Creamos detalles especiales para "
                                "convertir cada ocasión en un recuerdo.",
                                color=GRAY,
                                text_align=ft.TextAlign.CENTER
                            )
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                    ),

                    ft.Divider(color=GOLD),

                    ft.Text(
                        "Nuestro catálogo",
                        size=25,
                        color=BURGUNDY,
                        weight=ft.FontWeight.BOLD
                    ),

                    catalog,

                    ft.Divider(color=GOLD),

                    ft.Text(
                        "Un detalle especial para cada ocasión",
                        size=21,
                        color=BURGUNDY,
                        weight=ft.FontWeight.BOLD
                    ),

                    ft.Row(
                        controls=[
                            ft.Image(
                                src="flores.jpg",
                                width=250,
                                height=160,
                                fit="cover"
                            ),
                            ft.Image(
                                src="rosas.jpg",
                                width=250,
                                height=160,
                                fit="cover"
                            )
                        ],
                        wrap=True,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),

                    ft.Divider(color=GOLD),

                    ft.Text(
                        "Solicita tu pedido",
                        size=25,
                        color=BURGUNDY,
                        weight=ft.FontWeight.BOLD
                    ),

                    name,
                    phone,
                    email,
                    delivery,
                    notes,

                    ft.FilledButton(
                        "Enviar solicitud",
                        bgcolor=BURGUNDY,
                        color=WHITE,
                        on_click=submit_request
                    ),

                    ft.Text(
                        "Tu solicitud serÃ¡ revisada antes de confirmar "
                        "el pedido.",
                        color=GRAY,
                        size=12
                    ),

                    ft.Divider(color=GOLD),

                    ft.Text(
                        "D'EVAN_LEGANCY | Gracias por elegirnos",
                        color=BURGUNDY,
                        text_align=ft.TextAlign.CENTER
                    )
                ],
                spacing=18,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )
    )

    build_catalog()


ft.run(main, assets_dir=str(BASE_DIR / "imagenes"))

