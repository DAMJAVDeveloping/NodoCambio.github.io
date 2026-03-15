import flet as ft

# ==========================================
# VARIABLES DE COLOR (Paleta NeuroMap)
# ==========================================
BG_COLOR = "#000000"       # Negro OLED puro
ACCENT_BLUE = "#007BFF"    # Azul vibrante
CARD_BG = "#121212"        # Gris muy oscuro para tarjetas
TEXT_WHITE = "#FFFFFF"     # Blanco para texto principal
TEXT_GREY = "#B3B3B3"      # Gris para texto secundario

# ==========================================
# CONFIGURACIÓN DE BORDES
# ==========================================
CARD_RADIUS = 22
INPUT_RADIUS = 12

# ==========================================
# ESTILOS DE FUENTE
# ==========================================
TITLE_STYLE = ft.TextStyle(
    size=28,
    weight=ft.FontWeight.BOLD,
    color=TEXT_WHITE,
)

SUBTITLE_STYLE = ft.TextStyle(
    size=16,
    weight=ft.FontWeight.W_500,
    color=TEXT_GREY,
)

# ==========================================
# COMPONENTES REUTILIZABLES
# ==========================================
def NeuroCard(content: ft.Control) -> ft.Container:
    """
    Crea una tarjeta con estilo Fluent Design.
    """
    return ft.Container(
        content=content,
        bgcolor=CARD_BG,
        border_radius=ft.border_radius.all(CARD_RADIUS),
        border=ft.border.all(1, ft.Colors.WHITE12),
        padding=ft.padding.all(20),
        margin=ft.margin.all(10),
        alignment=ft.alignment.center,
    )

def NeuroInput(label: str, is_password: bool = False, **kwargs) -> ft.TextField:
    """
    Crea un campo de texto estilizado, limpio y minimalista.
    """
    return ft.TextField(
        label=label,
        password=is_password,
        can_reveal_password=is_password,
        border_radius=ft.border_radius.all(INPUT_RADIUS),
        border_color=ft.Colors.WHITE12,
        focused_border_color=ACCENT_BLUE,
        cursor_color=ACCENT_BLUE,
        color=TEXT_WHITE,
        label_style=ft.TextStyle(color=TEXT_GREY),
        bgcolor=CARD_BG,
        content_padding=ft.padding.all(15),
        border=ft.InputBorder.OUTLINE,
        **kwargs
    )

def NeuroButton(text: str, on_click=None, **kwargs) -> ft.ElevatedButton:
    """
    Crea un botón de acción principal con el color de acento.
    """
    return ft.ElevatedButton(
        text=text,
        on_click=on_click,
        style=ft.ButtonStyle(
            color=ft.Colors.WHITE,
            bgcolor=ACCENT_BLUE,
            shape=ft.RoundedRectangleBorder(radius=INPUT_RADIUS),
            padding=ft.padding.all(15),
            # Efecto sutil al pasar el mouse por encima
            overlay_color=ft.Colors.WHITE10,
        ),
        **kwargs
    )