
import flet as ft
import database as db

def main(page: ft.Page):
    db.initialize_database()  
    page.title = "D'EVAN_LEGANCY | Catálogo"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F7F2EC"
    page.padding = 25
    page.scroll = ft.ScrollMode.AUTO

    

    name_field = ft.TextField(
        label="Nombre del producto",
        hint_text="Ej. Ramo de rosas eternas",
        expand=True,
    )

    price_field = ft.TextField(
        label="Precio ($)",
        hint_text="Ej. 15.00",
        width=150,
        keyboard_type=ft.KeyboardType.NUMBER,
    )


    stock_field = ft.TextField(
        label="Cantidad disponible",
        hint_text="Ej. 10",
        width=200,
        keyboard_type=ft.KeyboardType.NUMBER,
    )


    description_field = ft.TextField(
        label="Descripción",
        hint_text="Describe tu creación floral",
        multiline=True,
        min_lines=2,
        max_lines=3,
    )

    message = ft.Text(color="#762C3B")
    product_list = ft.Column(spacing=12)

    def refresh_products():
        product_list.controls.clear()

        products = db.get_products()
        
        if not products:
            product_list.controls.append(
                ft.Text(
                    "Todavía no hay productos registrados.",
                    color="#817579",
                )
            )

        for product in products:
            product_list.controls.append(
                ft.Container(
                    bgcolor="#FFFFFF",
                    padding=15,
                    border_radius=12,
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                product["name"],
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color="#762C3B",
                            ),
                            ft.Text(product["description"]),
                            ft.Text(
                                f'${product["price"]:.2f}',
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color="#A47C43",
                            ),
                            ft.Text("Disponible"),
                        ],
                        spacing=6,
                    ),
                )
            )

        page.update()

    
    def add_product(e):
        name = name_field.value.strip()
        description = description_field.value.strip()
        price_text = price_field.value.strip()
        stock_text = stock_field.value.strip()

        if not name or not price_text or not stock_text:
            message.value = "Completa nombre, precio e inventario."
            page.update()
            return

        try:
            price = float(price_text.replace(",", "."))
            stock = int(stock_text)


            if price <= 0 or stock < 0:
                raise ValueError

            db.add_product(
                name,
                description or "Producto floral",
                price,
                stock
            )

            name_field.value = ""
            price_field.value = ""
            description_field.value = ""

            message.value = "¡Producto guardado correctamente!"

            refresh_products()

        except ValueError:
            message.value = "Introduce un precio válido mayor que cero."
            page.update()

        except Exception as error:
            message.value = f"Error al guardar: {error}"
            page.update()

    page.add(
        ft.Column(
            controls=[
                ft.Text(
                    "D'EVAN_LEGANCY",
                    size=30,
                    weight=ft.FontWeight.BOLD,
                    color="#762C3B",
                ),
                ft.Text(
                    "Flores que cuentan historias",
                    size=16,
                    color="#817579",
                ),
                ft.Divider(color="#C6A66B"),
                ft.Text(
                    "Administrar catálogo",
                    size=23,
                    weight=ft.FontWeight.BOLD,
                    color="#54202B",
                ),
                name_field,
                price_field,
                stock_field,
                description_field,
                ft.FilledButton(
                    "Agregar producto",
                    icon=ft.Icons.ADD,
                    bgcolor="#762C3B",
                    color="#FFFFFF",
                    on_click=add_product,
                ),
                message,
                ft.Divider(color="#C6A66B"),
                ft.Text(
                    "Nuestros productos",
                    size=22,
                    weight=ft.FontWeight.BOLD,
                    color="#762C3B",
                ),
                product_list,
            ],
            spacing=15,
            expand=True,
        )
    )

    refresh_products()


ft.run(main)
