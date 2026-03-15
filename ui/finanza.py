import flet as ft

try:
    from components.styles import ACCENT_BLUE
except ImportError:
    ACCENT_BLUE = "#3E82F7"

def get_finanza_view(tasa: float):
    """
    Calculadora Tributaria Financiera.
    Modos: Porcentaje Libre (%), IGTF (3%), IVA (16%).
    Estética OLED, sin límite de cifras, adaptada a Flet 0.27+.
    """
    
    class EstadoFinanzas:
        def __init__(self):
            self.monto_str = "0"
            self.es_dolar_a_bs = True
            # Modos: 0 = Libre (%), 1 = IGTF (3%), 2 = IVA (16%)
            self.modo_impuesto = 0 
            self.porcentaje_libre = "0"

    estado = EstadoFinanzas()
    
    # ---------------------------------------------------------
    # CONTROLES REACTIVOS DE CABECERA
    # ---------------------------------------------------------
    lbl_moneda = ft.Text(
        "🇺🇸 Divisas a Bolívares 🇻🇪", 
        color=ACCENT_BLUE, 
        size=13,
        weight=ft.FontWeight.W_600,
        text_align=ft.TextAlign.RIGHT
    )

    # Input Principal gigante
    input_monto = ft.Text(
        value="0",
        size=60,
        color="#FFFFFF",
        weight=ft.FontWeight.W_500,
        text_align=ft.TextAlign.RIGHT,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    # Input secundario para Porcentaje libre (solo visible en modo 0)
    input_porcentaje = ft.TextField(
        value="",
        hint_text="%",
        width=70,
        height=40,
        text_size=18,
        text_align=ft.TextAlign.CENTER,
        content_padding=0,
        bgcolor="#1C1C1C",
        color=ACCENT_BLUE,
        border_radius=10,
        border=ft.InputBorder.NONE,
        keyboard_type=ft.KeyboardType.NUMBER,
        visible=True
    )

    # Botón cíclico de modos con animación
    btn_modo_impuesto = ft.ElevatedButton(
        content=ft.Text("%", size=20, weight=ft.FontWeight.BOLD),
        style=ft.ButtonStyle(
            bgcolor=ACCENT_BLUE,
            color="#FFFFFF",
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding(0,0,0,0)
        ),
        width=50,
        height=40,
        animate_scale=ft.Animation(300, ft.AnimationCurve.BOUNCE_OUT)
    )

    # Desglose de Resultados
    txt_subtotal = ft.Text("Subtotal: Bs. 0.00", size=14, color="#8AFFFFFF", text_align=ft.TextAlign.RIGHT)
    txt_impuesto = ft.Text("Impuesto (+0%): Bs. 0.00", size=14, color="#FF3B30", text_align=ft.TextAlign.RIGHT)
    txt_total = ft.Text("Total: Bs. 0.00", size=26, weight=ft.FontWeight.BOLD, color="#66BB6A", text_align=ft.TextAlign.RIGHT)

    # ---------------------------------------------------------
    # MOTORES MATEMÁTICOS Y LÓGICOS
    # ---------------------------------------------------------

    def calcular_tributos(e=None):
        try:
            monto_base = float(estado.monto_str) if estado.monto_str else 0.0
            
            # 1. Aplicar Tasa Cambiaria
            monto_convertido = monto_base * tasa if estado.es_dolar_a_bs else monto_base / tasa if tasa > 0 else 0.0
            simbolo = "Bs." if estado.es_dolar_a_bs else "$"
            
            # 2. Determinar Porcentaje a cobrar
            if estado.modo_impuesto == 0: # Libre
                val_perc = input_porcentaje.value.replace(',', '.')
                porcentaje = float(val_perc) if val_perc else 0.0
                lbl_impuesto = f"Extra (+{porcentaje}%):"
            elif estado.modo_impuesto == 1: # IGTF Legal Venezuela
                porcentaje = 3.0
                lbl_impuesto = "IGTF (+3%):"
            else: # IVA Legal Venezuela
                porcentaje = 16.0
                lbl_impuesto = "IVA (+16%):"

            # 3. Cálculos Finales
            monto_impuesto = monto_convertido * (porcentaje / 100)
            monto_total = monto_convertido + monto_impuesto

            # 4. Renderizado
            txt_subtotal.value = f"Base: {simbolo} {monto_convertido:,.2f}"
            txt_impuesto.value = f"{lbl_impuesto} {simbolo} {monto_impuesto:,.2f}"
            txt_total.value = f"Total: {simbolo} {monto_total:,.2f}"

        except ValueError:
            txt_total.value = "Error en formato"

        # Auto-escalado de fuente principal
        longitud = len(estado.monto_str)
        input_monto.size = 60 if longitud <= 8 else 45 if longitud <= 12 else 30
        
        input_monto.value = estado.monto_str if estado.monto_str else "0"
        
        input_monto.update()
        txt_subtotal.update()
        txt_impuesto.update()
        txt_total.update()

    def alternar_modo_impuesto(e):
        """Cicla entre %, IGTF y IVA con animación."""
        btn_modo_impuesto.scale = 0.8
        btn_modo_impuesto.update()

        estado.modo_impuesto = (estado.modo_impuesto + 1) % 3
        
        if estado.modo_impuesto == 0:
            btn_modo_impuesto.content = ft.Text("%", size=20, weight=ft.FontWeight.BOLD)
            btn_modo_impuesto.style.bgcolor = ACCENT_BLUE
            input_porcentaje.visible = True
        elif estado.modo_impuesto == 1:
            btn_modo_impuesto.content = ft.Text("IG", size=16, weight=ft.FontWeight.BOLD)
            btn_modo_impuesto.style.bgcolor = "#FF3B30" # Rojo IGTF
            input_porcentaje.visible = False
        else:
            btn_modo_impuesto.content = ft.Text("IVA", size=14, weight=ft.FontWeight.BOLD)
            btn_modo_impuesto.style.bgcolor = "#FF9500" # Naranja IVA
            input_porcentaje.visible = False

        btn_modo_impuesto.scale = 1.0
        btn_modo_impuesto.update()
        input_porcentaje.update()
        calcular_tributos()

    # Vinculamos el evento on_change del input de porcentaje libre
    input_porcentaje.on_change = calcular_tributos
    btn_modo_impuesto.on_click = alternar_modo_impuesto

    def al_presionar_tecla(e):
        tecla = e.control.data
        if tecla == "C":
            estado.monto_str = "0"
            input_porcentaje.value = ""
            input_porcentaje.update()
        elif tecla == "DEL":
            estado.monto_str = estado.monto_str[:-1] if len(estado.monto_str) > 1 else "0"
        elif tecla == "INV":
            estado.es_dolar_a_bs = not estado.es_dolar_a_bs
            lbl_moneda.value = "🇺🇸 Divisas a Bolívares 🇻🇪" if estado.es_dolar_a_bs else "🇻🇪 Bolívares a Divisas 🇺🇸"
            lbl_moneda.update()
        elif tecla == ".":
            if "." not in estado.monto_str: estado.monto_str += "." if estado.monto_str != "0" else "0."
        else:
            estado.monto_str = tecla if estado.monto_str == "0" else estado.monto_str + tecla
            
        calcular_tributos()

    # ---------------------------------------------------------
    # TECLADO ESTILO SAMSUNG ONE UI
    # ---------------------------------------------------------
    def crear_boton(texto_boton="", data=None, bgcolor="#1C1C1C", color_txt="#FFFFFF", icon=None):
        contenido = ft.Icon(icon, color=color_txt, size=28) if icon else ft.Text(value=texto_boton, size=24, weight=ft.FontWeight.W_500)
        return ft.Container(
            content=ft.ElevatedButton(
                content=contenido, data=data or texto_boton, on_click=al_presionar_tecla,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=50), bgcolor=bgcolor, color=color_txt, elevation=0, padding=ft.Padding(0,0,0,0)), expand=True,
            ), expand=1, height=70, padding=2
        )
    
    teclado = ft.Column(
        controls=[
            ft.Row([crear_boton("C", "C", "#333333", "#FF3B30"), crear_boton(icon=ft.Icons.SWAP_VERT_ROUNDED, data="INV", bgcolor=ACCENT_BLUE, color_txt="#FFFFFF"), crear_boton(icon=ft.Icons.BACKSPACE_ROUNDED, data="DEL", bgcolor="#333333", color_txt="#FFFFFF")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([crear_boton("7"), crear_boton("8"), crear_boton("9")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([crear_boton("4"), crear_boton("5"), crear_boton("6")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([crear_boton("1"), crear_boton("2"), crear_boton("3")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([crear_boton("00"), crear_boton("0"), crear_boton(".")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ], spacing=5, expand=True, alignment=ft.MainAxisAlignment.END
    )

    # ---------------------------------------------------------
    # ENSAMBLAJE FINAL
    # ---------------------------------------------------------
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Container(
                    content=ft.Column(
                        controls=[
                            lbl_moneda, 
                            ft.Row([input_porcentaje, btn_modo_impuesto], alignment=ft.MainAxisAlignment.END),
                            ft.Row([input_monto], scroll=ft.ScrollMode.HIDDEN, expand=True, alignment=ft.MainAxisAlignment.END, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Divider(height=5, color="#00000000"),
                            txt_subtotal,
                            txt_impuesto,
                            txt_total
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.END,
                        spacing=2,
                    ),
                    padding=ft.Padding(top=10, bottom=5, left=10, right=10),
                ),
                ft.Divider(height=10, color="#1C1C1C"),
                teclado,
            ], expand=True
        ), bgcolor="#000000", expand=True, padding=5
    )   