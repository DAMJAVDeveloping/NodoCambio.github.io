import flet as ft

# Protección de importación del color de acento
try:
    from components.styles import ACCENT_BLUE
except ImportError:
    ACCENT_BLUE = "#3E82F7"

class NeuroNavigation(ft.NavigationBar):
    """Barra de navegación inferior con 4 destinos."""
    def __init__(self, on_change_handler):
        super().__init__(
            selected_index=0,
            on_change=on_change_handler,
            bgcolor="#000000",
            indicator_color=ACCENT_BLUE,
            destinations=[
                ft.NavigationBarDestination(
                    icon=ft.Icons.ANALYTICS_OUTLINED,
                    selected_icon=ft.Icons.ANALYTICS_ROUNDED,
                    label="Inicio",
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.CALCULATE_OUTLINED,
                    selected_icon=ft.Icons.CALCULATE_ROUNDED,
                    label="Calculadora",
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.LOCAL_OFFER_OUTLINED,
                    selected_icon=ft.Icons.LOCAL_OFFER_ROUNDED,
                    label="Descuentos",
                ),
                # NUEVO BOTÓN: Finanza Tributaria
                ft.NavigationBarDestination(
                    icon=ft.Icons.MONETIZATION_ON_OUTLINED,
                    selected_icon=ft.Icons.MONETIZATION_ON_ROUNDED,
                    label="Finanzas",
                ),
            ]
        )

def crear_interfaz_navegacion(page: ft.Page, on_drawer_change):
    """
    Fábrica de Interfaz Superior y Lateral (AppBar + Drawer).
    Retorna los dos objetos para ser inyectados en la página principal.
    """
    
    # Función atada al scope de la página inyectada para abrir el menú lateral
    def abrir_menu(e):
        page.drawer.open = True
        page.update()

    # Creación del Menú Lateral (Drawer)
    mi_drawer = ft.NavigationDrawer(
        bgcolor="#121212",
        on_change=on_drawer_change, # El evento llega desde main.py
        controls=[
            ft.Container(height=15),
            ft.Text("   MENÚ DE HERRAMIENTAS", color="#8AFFFFFF", size=13, weight=ft.FontWeight.W_600),
            ft.Divider(color="#1AFFFFFF", height=20),
            ft.NavigationDrawerDestination(
                label="Inicio (Panel Central)", 
                icon=ft.Icons.HOME_ROUNDED
            ),
            ft.NavigationDrawerDestination(
                label="Calculadora Clásica", 
                icon=ft.Icons.CALCULATE_ROUNDED
            ),
            ft.NavigationDrawerDestination(
                label="Calculadora FAST IGTF", 
                icon=ft.Icons.PERCENT_ROUNDED
            ),
            ft.NavigationDrawerDestination(
                label="Finanza Tributaria", 
                icon=ft.Icons.MONETIZATION_ON_ROUNDED
            ),
        ]
    )

    # Creación de la Barra Superior (AppBar)
    mi_appbar = ft.AppBar(
        leading=ft.IconButton(
            icon=ft.Icons.MENU_ROUNDED, 
            icon_color="#FFFFFF", 
            on_click=abrir_menu # Conexión estricta al evento de apertura
        ),
        title=ft.Text("NodoCambio", color="#FFFFFF", weight=ft.FontWeight.BOLD),
        center_title=True,
        bgcolor="#00000000" # Transparente según la directriz OLED
    )

    return mi_appbar, mi_drawer