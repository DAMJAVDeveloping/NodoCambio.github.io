import flet as ft

def view_calculadora(tasa_actual: float):
    # Variables de estado local
    estado = {
        "monto": "",
        "usd_a_bs": False # False = Bs -> $, True = $ -> Bs
    }

    # ==========================================
    # COMPONENTES VISUALES
    # ==========================================
    
    # Campo de entrada (read_only para usar el teclado personalizado)
    txt_input = ft.TextField(
        value="",
        hint_text="0.00",
        text_align=ft.TextAlign.RIGHT,
        text_size=35,
        border_radius=15,
        read_only=True,
        bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.WHITE),
        border_color=ft.Colors.TRANSPARENT,
        color=ft.Colors.WHITE,
    )

    # Etiqueta de resultado gigante
    txt_resultado = ft.Text(
        "0.00",
        size=50,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.BLUE_400,
        text_align=ft.TextAlign.RIGHT,
    )

    # Etiquetas dinámicas para el Switch
    lbl_moneda_origen = ft.Text("Bolívares (Bs)", size=14, color=ft.Colors.WHITE70)
    lbl_moneda_destino = ft.Text("Dólares ($)", size=14, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD)

    # ==========================================
    # LÓGICA DE ACTUALIZACIÓN
    # ==========================================

    def calcular_resultado():
        try:
            # Convertir entrada a float. Si está vacío o es solo ".", falla intencionalmente
            monto = float(estado["monto"]) if estado["monto"] else 0.0
            
            if estado["usd_a_bs"]:
                # Dólares a Bolívares
                resultado = monto * tasa_actual
                txt_resultado.value = f"Bs. {resultado:,.2f}"
            else:
                # Bolívares a Dólares
                resultado = monto / tasa_actual if tasa_actual > 0 else 0.0
                txt_resultado.value = f"$ {resultado:,.2f}"
                
        except ValueError:
            txt_resultado.value = "0.00"
        
        # Actualizamos solo los controles afectados (Optimización Senior)
        txt_input.value = estado["monto"]
        txt_input.update()
        txt_resultado.update()

    def al_presionar_tecla(e):
        tecla = e.control.data
        
        if tecla == "DEL":
            estado["monto"] = estado["monto"][:-1]
        elif tecla == ".":
            if "." not in estado["monto"]:
                # Evitar multiples puntos decimales
                estado["monto"] += "." if estado["monto"] else "0."
        else:
            # Limitar longitud para que no se desborde la pantalla
            if len(estado["monto"]) < 12:
                estado["monto"] += tecla
                
        calcular_resultado()

    def alternar_moneda(e):
        estado["usd_a_bs"] = e.control.value
        if estado["usd_a_bs"]:
            lbl_moneda_origen.value = "Dólares ($)"
            lbl_moneda_destino.value = "Bolívares (Bs)"
        else:
            lbl_moneda_origen.value = "Bolívares (Bs)"
            lbl_moneda_destino.value = "Dólares ($)"
            
        lbl_moneda_origen.update()
        lbl_moneda_destino.update()
        calcular_resultado()

    # ==========================================
    # CONSTRUCCIÓN DEL TECLADO (Estilo Windows 11)
    # ==========================================

    def crear_boton(texto, dato=None, color_fondo=ft.Colors.WHITE10):
        return ft.ElevatedButton(
            text=texto,
            data=dato or texto,
            on_click=al_presionar_tecla,
            width=75,
            height=75,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=15),
                bgcolor=color_fondo,
                color=ft.Colors.WHITE,
                text_style=ft.TextStyle(size=24, weight=ft.FontWeight.W_500)
            )
        )

    teclado = ft.Column(
        controls=[
            ft.Row([crear_boton("7"), crear_boton("8"), crear_boton("9")], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([crear_boton("4"), crear_boton("5"), crear_boton("6")], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([crear_boton("1"), crear_boton("2"), crear_boton("3")], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([
                crear_boton(".", ".", ft.Colors.with_opacity(0.02, ft.Colors.WHITE)), 
                crear_boton("0"), 
                crear_boton("⌫", "DEL", ft.Colors.RED_900)
            ], alignment=ft.MainAxisAlignment.CENTER),
        ],
        spacing=10
    )

    # ===========