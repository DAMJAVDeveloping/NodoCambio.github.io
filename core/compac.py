import flet as ft
import datetime
import urllib.parse
import json
import os

# ==========================================
# 1. GESTOR DE NOTIFICACIONES (LA CAMPANA)
# ==========================================
class Notificador:
    def __init__(self, page: ft.Page):
        self.page = page

    def generar_alertas(self, tasas_actuales: dict, offline: bool) -> list:
        """Genera dinámicamente el historial de novedades y horarios."""
        alertas =[]
        ahora = datetime.datetime.now()
        
        # 1. Novedades de la App
        alertas.append(self._crear_tarjeta_alerta(
            "NodoCambio Actualizado", 
            "Nueva interfaz limpia sin Drawer. Botón de Billetera activo.", 
            ft.Icons.NEW_RELEASES_ROUNDED, 
            "#0A84FF"
        ))

        # 2. Estado de Red y Caché
        if offline:
            alertas.append(self._crear_tarjeta_alerta(
                "Modo Offline Activado", 
                "Sin internet. Mostrando tasas guardadas en cache_tasa.json", 
                ft.Icons.WIFI_OFF_ROUNDED, 
                "#FF9F0A"
            ))
        else:
            alertas.append(self._crear_tarjeta_alerta(
                "Conexión Estable", 
                "Conectado a APIs oficiales. Tasas sincronizadas.", 
                ft.Icons.WIFI_ROUNDED, 
                "#32D74B"
            ))

        # 3. Horarios Críticos de Mercado
        hora = ahora.hour
        minuto = ahora.minute
        hora_str = ahora.strftime("%I:%M %p")
        
        if hora == 6 and minuto <= 59:
            msg_horario = f"({hora_str}) Apertura de mercado. Tasa referencial disponible."
        elif hora == 12 and minuto <= 59:
            msg_horario = f"({hora_str}) Corte de mediodía. Verifica actualizaciones del BCV."
        elif hora == 13 and minuto >= 30:
            msg_horario = f"({hora_str}) Cierre de mesas. Tasa fijada para mañana."
        else:
            msg_horario = f"({hora_str}) Mercado en curso o cerrado. Mantente atento."
            
        alertas.append(self._crear_tarjeta_alerta(
            "Reloj de Mercado", 
            msg_horario, 
            ft.Icons.ACCESS_TIME_FILLED_ROUNDED, 
            "#BF5AF2"
        ))

        return alertas

    def _crear_tarjeta_alerta(self, titulo, mensaje, icono, color):
        """UI Apple Style para las tarjetas de notificación"""
        return ft.Container(
            content=ft.Row([
                ft.Container(
                    content=ft.Icon(icono, color="#FFFFFF", size=24), 
                    bgcolor=color, 
                    padding=12, 
                    border_radius=15
                ),
                ft.Column([
                    ft.Text(titulo, weight=ft.FontWeight.BOLD, color="#FFFFFF", size=14),
                    ft.Text(mensaje, color="#8A8A8E", size=12, width=220)
                ], spacing=2)
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor="#2C2C2E", 
            padding=15, 
            border_radius=20, 
            margin=ft.margin.only(bottom=10)
        )

    def abrir_centro_notificaciones(self, tasas_actuales: dict, offline: bool = False):
        """Abre un BottomSheet con el historial de alertas al tocar la campana"""
        lista_alertas = self.generar_alertas(tasas_actuales, offline)
        
        bs = ft.BottomSheet(
            bgcolor="#1C1C1E",
            content=ft.Container(
                padding=25,
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED, color="#FFFFFF"), 
                        ft.Text("Centro de Novedades", size=20, weight=ft.FontWeight.BOLD, color="#FFFFFF")
                    ], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(height=20, color="transparent"),
                    *lista_alertas,
                    ft.Divider(height=10, color="transparent"),
                ], tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
            )
        )
        self.page.overlay.append(bs)
        bs.open = True
        self.page.update()


# ==========================================
# 2. FORMULARIO APPLE STYLE "MÁNDAME EL PRECIO"
# ==========================================
def mostrar_modal_cobro(page: ft.Page, tasas_globales: dict):
    estado = {"divisa": "USD"} # Divisa seleccionada por defecto

    # Lista completa de Bancos solicitada
    lista_bancos =[
        "0102-VENEZUELA", "0104-VENEZOLANO DE CREDITO", "0105-MERCANTIL", "0108-PROVINCIAL", 
        "0114-BANCARIBE", "0115-EXTERIOR", "0128-CARONI", "0134-BANESCO", "0137-SOFITASA", 
        "0138-PLAZA", "0146-BANGENTE", "0151-FONDO COMUN", "0156-100% BANCO", "0157-DELSUR", 
        "0163-TESORO", "0168-BANCRECER", "0169-MI BANCO", "0171-ACTIVO", "0172-BANCAMIGA", 
        "0173-BID", "0174-BANPLUS", "0175-B.D. TRABAJADORES", "0177-BANFANB", "0178-N58 BANCO DIGITAL", "0191-BNC"
    ]

    # --- Componentes UI de Formularios ---
    dropdown_banco = ft.Dropdown(
        label="Selecciona tu Banco",
        options=[ft.dropdown.Option(b) for b in lista_bancos],
        border_radius=15, 
        filled=True, 
        bgcolor="#2C2C2E", 
        border_color="transparent", 
        color="#FFFFFF", 
        focused_bgcolor="#3A3A3C", 
        focused_border_color="#0A84FF", 
        height=60
    )
    
    #[CORRECCIÓN APLICADA AQUÍ]
    txt_cedula = ft.TextField(
        label="Cédula (Ej: V12345678)", 
        border_radius=15, 
        filled=True, 
        bgcolor="#2C2C2E", 
        border_color="transparent", 
        color="#FFFFFF", 
        focused_bgcolor="#3A3A3C", 
        focused_border_color="#0A84FF", 
        prefix_icon=ft.Icon(ft.Icons.BADGE_ROUNDED), # Pasado como una instancia explicita
        height=60
    )
    
    # [CORRECCIÓN APLICADA AQUÍ]
    txt_telefono = ft.TextField(
        label="Teléfono (Ej: 04141234567)", 
        border_radius=15, 
        filled=True, 
        bgcolor="#2C2C2E", 
        border_color="transparent", 
        color="#FFFFFF", 
        keyboard_type=ft.KeyboardType.PHONE, 
        focused_bgcolor="#3A3A3C", 
        focused_border_color="#0A84FF", 
        prefix_icon=ft.Icon(ft.Icons.PHONE_IPHONE_ROUNDED), # Pasado como una instancia explicita
        height=60
    )
    
    # [CORRECCIÓN APLICADA AQUÍ]
    txt_monto = ft.TextField(
        label="Monto en Divisas", 
        value="", 
        hint_text="Ej: 15.50", 
        keyboard_type=ft.KeyboardType.NUMBER, 
        border_radius=15, 
        filled=True, 
        bgcolor="#2C2C2E", 
        border_color="transparent", 
        color="#FFFFFF", 
        focused_bgcolor="#3A3A3C", 
        focused_border_color="#0A84FF", 
        prefix_icon=ft.Icon(ft.Icons.MONETIZATION_ON_ROUNDED), # Pasado como una instancia explicita
        height=60
    )
    
    lbl_total = ft.Text("Bs. 0.00", size=32, weight=ft.FontWeight.BOLD, color="#32D74B")

    # --- Calculadora Automática Interna ---
    def actualizar_total(e=None):
        try:
            monto = float(txt_monto.value.replace(',', '.')) if txt_monto.value else 0.0
            tasa = tasas_globales.get(estado["divisa"], 0.0)
            total = monto * tasa
            lbl_total.value = f"Bs. {total:,.2f}"
        except ValueError:
            lbl_total.value = "Bs. 0.00"
        page.update()

    txt_monto.on_change = actualizar_total

    def cambiar_divisa(e):
        if e.control.selected:
            estado["divisa"] = list(e.control.selected)[0]
            actualizar_total()

    selector_divisa = ft.SegmentedButton(
        selected={"USD"}, 
        allow_multiple_selection=False, 
        on_change=cambiar_divisa,
        segments=[
            ft.Segment(value="USD", label=ft.Text("BCV $", weight=ft.FontWeight.BOLD)),
            ft.Segment(value="EUR", label=ft.Text("EUR €", weight=ft.FontWeight.BOLD)),
            ft.Segment(value="USDT", label=ft.Text("USDT 🟡", weight=ft.FontWeight.BOLD)),
        ],
        style=ft.ButtonStyle(
            color={"selected": "#1C1C1E", "": "#FFFFFF"}, 
            bgcolor={"selected": "#FFFFFF", "": "#2C2C2E"}, 
            shape=ft.RoundedRectangleBorder(radius=10)
        )
    )

    # --- Integración con WhatsApp ---
    def enviar_whatsapp(e):
        banco = dropdown_banco.value or "N/A"
        ced = txt_cedula.value or "N/A"
        tel = txt_telefono.value or "N/A"
        
        try:
            monto = float(txt_monto.value.replace(',', '.')) if txt_monto.value else 0.0
            total_bs = monto * tasas_globales.get(estado['divisa'], 0.0)
            total_str = f"Bs. {total_bs:,.2f}"
        except:
            total_str = "Bs. 0.00"
        
        # Mensaje programado solicitado
        mensaje = f"Mi pago móvil es: {tel} | Cédula: {ced} | Banco: {banco}. Total a pagar: {total_str}. Usa NodoCambio para calcular la tasa y enviartela."
        
        url = f"https://wa.me/?text={urllib.parse.quote(mensaje)}"
        page.launch_url(url)
        cerrar_modal(e)

    def cerrar_modal(e):
        modal.open = False
        page.update()

    # --- UI: Modal Estilo Apple (iPhone 15) ---
    modal = ft.AlertDialog(
        modal=True,
        title=ft.Row([
            ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, color="#FFFFFF", size=28), 
            ft.Text("Datos de tu Pago Móvil", weight=ft.FontWeight.BOLD, size=18, color="#FFFFFF")
        ], alignment=ft.MainAxisAlignment.CENTER),
        content=ft.Container(
            width=350,
            content=ft.Column([
                ft.Text("INFORMACIÓN BANCARIA", color="#8A8A8E", size=11, weight=ft.FontWeight.BOLD),
                dropdown_banco, 
                txt_cedula, 
                txt_telefono,
                ft.Divider(height=10, color="transparent"),
                ft.Text("CALCULADORA DE COBRO", color="#8A8A8E", size=11, weight=ft.FontWeight.BOLD),
                ft.Container(content=selector_divisa, alignment=ft.alignment.center),
                txt_monto,
                ft.Container(
                    content=ft.Column([
                        ft.Text("Monto Total en Bolívares", size=13, color="#8A8A8E", weight=ft.FontWeight.W_500), 
                        lbl_total
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0),
                    alignment=ft.alignment.center, 
                    padding=15, 
                    bgcolor="#121212", 
                    border_radius=20, 
                    margin=ft.margin.only(top=10)
                )
            ], tight=True, spacing=10)
        ),
        actions=[
            ft.TextButton(
                "Cancelar", 
                on_click=cerrar_modal, 
                style=ft.ButtonStyle(color="#FF453A")
            ),
            # [CORRECCIÓN APLICADA AQUÍ]
            ft.ElevatedButton(
                "Enviar", 
                icon=ft.Icon(ft.Icons.SEND_ROUNDED), # Pasado como una instancia explicita
                on_click=enviar_whatsapp, 
                style=ft.ButtonStyle(
                    bgcolor="#32D74B", 
                    color="#1C1C1E", 
                    shape=ft.RoundedRectangleBorder(radius=20), 
                    weight=ft.FontWeight.BOLD
                )
            )
        ],
        actions_alignment=ft.MainAxisAlignment.SPACE_BETWEEN, 
        shape=ft.RoundedRectangleBorder(radius=30), # Bordes muy curvos
        bgcolor="#1C1C1E", 
        title_padding=25, 
        content_padding=25, 
        actions_padding=20
    )
    
    page.overlay.append(modal)
    modal.open = True
    page.update()