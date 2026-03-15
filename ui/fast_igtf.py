import flet as ft

# Protección de importación
try:
    from components.styles import ACCENT_BLUE
except ImportError:
    ACCENT_BLUE = "#3E82F7"

def get_fastigtf_view(tasa: float):
    """
    Vista FAST IGTF (3%). 
    Estética OLED, cálculos en tiempo real y bidireccionales.
    """
    
    # Estado aislado para la vista
    class EstadoIGTF:
        def __init__(self):
            self.monto_usd = 0.0
            self.monto_ves = 0.0

    estado = EstadoIGTF()

    # Textos Reactivos para el desglose
    txt_igtf_usd = ft.Text("$ 0.00", size=18, color="#FF3B30", weight=ft.FontWeight.W_500)
    txt_igtf_ves = ft.Text("Bs. 0.00", size=18, color="#FF3B30", weight=ft.FontWeight.W_500)
    
    txt_total_usd = ft.Text("$ 0.00", size=26, color="#66BB6A", weight=ft.FontWeight.BOLD)
    txt_total_ves = ft.Text("Bs. 0.00", size=26, color="#66BB6A", weight=ft.FontWeight.BOLD)

    # Lógica de cálculo matemático
    def calcular_y_renderizar():
        igtf_usd = estado.monto_usd * 0.03
        igtf_ves = estado.monto_ves * 0.03
        
        total_usd = estado.monto_usd + igtf_usd
        total_ves = estado.monto_ves + igtf_ves

        txt_igtf_usd.value = f"$ {igtf_usd:,.2f}"
        txt_igtf_ves.value = f"Bs. {igtf_ves:,.2f}"
        txt_total_usd.value = f"$ {total_usd:,.2f}"
        txt_total_ves.value = f"Bs. {total_ves:,.2f}"

        txt_igtf_usd.update()
        txt_igtf_ves.update()
        txt_total_usd.update()
        txt_total_ves.update()
        input_usd.update()
        input_ves.update()

    def on_change_usd(e):
        try:
            val = input_usd.value.replace(',', '.')
            estado.monto_usd = float(val) if val else 0.0
            estado.monto_ves = estado.monto_usd * tasa
            input_ves.value = f"{estado.monto_ves:.2f}"
        except ValueError:
            estado.monto_usd = 0.0
            estado.monto_ves = 0.0
            input_ves.value = ""
        calcular_y_renderizar()

    def on_change_ves(e):
        try:
            val = input_ves.value.replace(',', '.')
            estado.monto_ves = float(val) if val else 0.0
            estado.monto_usd = estado.monto_ves / tasa if tasa > 0 else 0.0
            input_usd.value = f"{estado.monto_usd:.2f}"
        except ValueError:
            estado.monto_usd = 0.0
            estado.monto_ves = 0.0
            input_usd.value = ""
        calcular_y_renderizar()

    # Controles de Entrada (Estética OLED solicitada)
    input_usd = ft.TextField(
        label="Monto Base en Dólares ($)",
        hint_text="0.00",
        keyboard_type=ft.KeyboardType.NUMBER,
        text_align=ft.TextAlign.RIGHT,
        text_size=24,
        border_radius=15,
        bgcolor="#1AFFFFFF", # Equivalente a ft.Colors.WHITE10
        border_color=ACCENT_BLUE,
        color="#FFFFFF",
        focused_border_color="#FFFFFF",
        focused_border_width=2,
        on_change=on_change_usd,
        prefix_icon=ft.Icons.ATTACH_MONEY_ROUNDED
    )

    input_ves = ft.TextField(
        label="Monto Base en Bolívares (Bs)",
        hint_text="0.00",
        keyboard_type=ft.KeyboardType.NUMBER,
        text_align=ft.TextAlign.RIGHT,
        text_size=24,
        border_radius=15,
        bgcolor="#1AFFFFFF", # Equivalente a ft.Colors.WHITE10
        border_color=ACCENT_BLUE,
        color="#FFFFFF",
        focused_border_color="#FFFFFF",
        focused_border_width=2,
        on_change=on_change_ves,
        prefix_icon=ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED
    )

    # Ensamblaje de la vista
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Icon(ft.Icons.PERCENT_ROUNDED, color=ACCENT_BLUE, size=50),
                ft.Text("CÁLCULO FAST IGTF", size=22, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                ft.Text("Impuesto a las Grandes Transacciones Financieras (3%)", color="#8AFFFFFF", size=12, text_align=ft.TextAlign.CENTER),
                
                ft.Divider(height=25, color="#00000000"),
                
                input_usd,
                ft.Divider(height=10, color="#00000000"),
                input_ves,
                
                ft.Divider(height=25, color="#1AFFFFFF"),
                
                # Desglose de Impuestos
                ft.Row([ft.Text("Impuesto IGTF (USD):", color="#8AFFFFFF"), txt_igtf_usd], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Row([ft.Text("Impuesto IGTF (VES):", color="#8AFFFFFF"), txt_igtf_ves], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                
                ft.Divider(height=15, color="#00000000"),
                
                # Totales a Pagar
                ft.Container(
                    content=ft.Column([
                        ft.Row([ft.Text("TOTAL (USD):", color="#FFFFFF", weight=ft.FontWeight.BOLD), txt_total_usd], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Row([ft.Text("TOTAL (VES):", color="#FFFFFF", weight=ft.FontWeight.BOLD), txt_total_ves], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ]),
                    padding=20,
                    border_radius=15,
                    bgcolor="#121212",
                    border=ft.Border(
                        top=ft.BorderSide(1, "#1AFFFFFF"),
                        bottom=ft.BorderSide(1, "#1AFFFFFF"),
                        left=ft.BorderSide(1, "#1AFFFFFF"),
                        right=ft.BorderSide(1, "#1AFFFFFF"),
                    )
                )
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        padding=20,
        expand=True,
        alignment=ft.Alignment(0, 0)
    )