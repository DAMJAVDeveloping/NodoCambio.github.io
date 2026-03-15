# ==============================================================================
#  Copyright (C) 2026  Jose R. (DAMJAV DEVELOPING)
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation...
# ==============================================================================
import sys
import os
import asyncio
import json
import requests
import datetime
import re
import time
import threading
import traceback

# ==============================================================================
# PARCHE DE RUTAS Y ENTORNO (FASE 0)
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

# ==============================================================================
# IMPORTACIONES GLOBALES FLET (FASE 1)
# ==============================================================================
import flet as ft

# ------------------------------------------------------------------------------
# ESCUDO DE COMPATIBILIDAD FLET (Previene cierres por versiones antiguas/nuevas)
# ------------------------------------------------------------------------------
if not hasattr(ft, "NavigationDestination") and hasattr(ft, "NavigationBarDestination"):
    ft.NavigationDestination = ft.NavigationBarDestination

if not hasattr(ft, "NavigationDestinationLabelBehavior") and hasattr(ft, "NavigationBarLabelBehavior"):
    ft.NavigationDestinationLabelBehavior = ft.NavigationBarLabelBehavior

_original_dropdown_init = ft.Dropdown.__init__
def _patched_dropdown_init(self, *args, **kwargs):
    if 'focused_bgcolor' in kwargs:
        kwargs['focused_border_color'] = kwargs.pop('focused_bgcolor')
    _original_dropdown_init(self, *args, **kwargs)
ft.Dropdown.__init__ = _patched_dropdown_init

_button_classes =['ElevatedButton', 'TextButton', 'OutlinedButton', 'FilledButton', 'FilledTonalButton', 'FloatingActionButton', 'CupertinoButton', 'Chip']
for btn_name in _button_classes:
    if hasattr(ft, btn_name):
        btn_cls = getattr(ft, btn_name)
        orig_init = btn_cls.__init__
        def make_patched_init(orig_f):
            def patched_init(self, *args, **kwargs):
                if 'text' in kwargs:
                    txt = kwargs.pop('text')
                    if 'content' not in kwargs:
                        kwargs['content'] = ft.Text(str(txt))
                orig_f(self, *args, **kwargs)
            return patched_init
        btn_cls.__init__ = make_patched_init(orig_init)

try:
    if hasattr(ft, 'alignment') and not hasattr(ft.alignment, 'center'):
        ft.alignment.center = ft.Alignment(0, 0)
        ft.alignment.top_left = ft.Alignment(-1, -1)
        ft.alignment.top_right = ft.Alignment(1, -1)
        ft.alignment.bottom_left = ft.Alignment(-1, 1)
        ft.alignment.bottom_right = ft.Alignment(1, 1)
        ft.alignment.center_left = ft.Alignment(-1, 0)
        ft.alignment.center_right = ft.Alignment(1, 0)
except Exception:
    pass

_original_buttonstyle_init = ft.ButtonStyle.__init__
def _patched_buttonstyle_init(self, *args, **kwargs):
    if 'weight' in kwargs: kwargs.pop('weight')
    _original_buttonstyle_init(self, *args, **kwargs)
ft.ButtonStyle.__init__ = _patched_buttonstyle_init

import msgpack
_orig_packb = msgpack.packb
def _patched_packb(obj, **kwargs):
    orig_default = kwargs.get('default')
    def safe_default(o):
        if isinstance(o, set): return list(o)
        if orig_default:
            res = orig_default(o)
            if isinstance(res, set): return list(res)
            return res
        raise TypeError(f"Type not serializable: {type(o)}")
    kwargs['default'] = safe_default
    return _orig_packb(obj, **kwargs)
msgpack.packb = _patched_packb

# ==============================================================================
# 📦 MÓDULOS INCRUSTADOS (COMPONENTS, UI, DATA_MANAGER)
# ==============================================================================

# --- Módulo: components/styles.py ---
ACCENT_BLUE = "#0A84FF"  # Azul iOS Apple / Samsung UI Accent
TITLE_STYLE = ft.TextStyle(size=20, weight=ft.FontWeight.BOLD)
SUBTITLE_STYLE = ft.TextStyle(size=14, color="#8AFFFFFF")

# --- Módulo: core/data_manager.py ---
def obtener_directorio_cache_seguro():
    """
    Determina un directorio seguro y con permisos de escritura según el SO.
    Evita el error de 'Solo lectura' en Android/iOS usando rutas del sistema dinámicas.
    """
    if "ANDROID_DATA" in os.environ or "ANDROID_ROOT" in os.environ:
        base_path = os.environ.get("HOME", "/data/local/tmp")
    elif os.name == "posix":
        base_path = os.environ.get("HOME", os.path.expanduser("~"))
    else:
        base_path = os.environ.get("APPDATA", os.path.expanduser("~"))
        
    ruta_segura = os.path.join(base_path, ".nodocambio_cache_app")
    try:
        os.makedirs(ruta_segura, exist_ok=True)
    except Exception:
        # Failsafe local en caso de Desktop
        ruta_segura = os.path.join(BASE_DIR, "core")
        try:
            os.makedirs(ruta_segura, exist_ok=True)
        except Exception:
            pass
    return ruta_segura

SAFE_CACHE_PATH = obtener_directorio_cache_seguro()
CACHE_FILE = os.path.join(SAFE_CACHE_PATH, "datos_cache.json")
TENDENCIA_FILE = os.path.join(SAFE_CACHE_PATH, "tendencia.json")

def obtener_datos_locales(page=None):
    # 1. Capa Primaria: Page Client Storage (Nativo Android SharedPreferences)
    if page:
        try:
            if page.client_storage.contains_key("datos_cache"):
                val = page.client_storage.get("datos_cache")
                if isinstance(val, dict):
                    return val
        except Exception:
            pass
            
    # 2. Capa Secundaria: Lectura Segura de Archivos
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def guardar_tasa(divisa_key, valor, page=None):
    datos = obtener_datos_locales(page)
    datos[divisa_key] = valor
    
    # 1. Capa Primaria: Client Storage Flet
    if page:
        try:
            page.client_storage.set("datos_cache", datos)
        except Exception:
            pass
            
    # 2. Capa Secundaria: Escritura de Respaldo Físico
    try:
        if not os.path.exists(SAFE_CACHE_PATH):
            os.makedirs(SAFE_CACHE_PATH, exist_ok=True)
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=4)
    except Exception as e:
        print(f"Error guardando caché físico: {e}")

# --- Módulo: ui/navigation.py ---
_FletNavDest = getattr(ft, "NavigationBarDestination", getattr(ft, "NavigationDestination", None))

class NeuroNavigation(ft.NavigationBar):
    """
    Barra de navegación inferior.
    Íconos blancos en reposo, indicador azul brillante circular al tocar.
    """
    def __init__(self, on_change_handler, **kwargs):
        super().__init__(
            selected_index=0,
            bgcolor="#121212",
            indicator_color="#0A84FF", 
            destinations=[
                _FletNavDest(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME_ROUNDED, label="Inicio"),
                _FletNavDest(icon=ft.Icons.CALCULATE_OUTLINED, selected_icon=ft.Icons.CALCULATE_ROUNDED, label="Calculadora"),
                _FletNavDest(icon=ft.Icons.LOCAL_OFFER_OUTLINED, selected_icon=ft.Icons.LOCAL_OFFER_ROUNDED, label="Descuento"),
                _FletNavDest(icon=ft.Icons.ACCOUNT_BALANCE_OUTLINED, selected_icon=ft.Icons.ACCOUNT_BALANCE_ROUNDED, label="Finanzas")
            ] if _FletNavDest else[],
            on_change=on_change_handler,
            **kwargs
        )

# ==============================================================================
# IMPORTACIONES DE TERCEROS MOCKS (COMPAC / EURO)
# ==============================================================================
try:
    from core.euro import obtener_tasa_euro
except ImportError:
    obtener_tasa_euro = lambda: 0.0

try:
    from core.compac import Notificador, mostrar_modal_cobro
except ImportError:
    try:
        from core.campac import Notificador, mostrar_modal_cobro
    except ImportError:
        class Notificador:
            def __init__(self, page): pass
            def abrir_centro_notificaciones(self, t, o): pass
        def mostrar_modal_cobro(p, t): pass

# ==============================================================================
# MÓDULO DE INTEGRACIÓN NATIVA FLUTTER / ANDROID / IOS (APK READY)
# ==============================================================================
class FlutterApkManager:
    def __init__(self, page: ft.Page):
        self.page = page
        self.es_movil = self._detectar_entorno_movil()
        self._background_tasks_running = False
        
    def _detectar_entorno_movil(self) -> bool:
        try:
            return self.page.platform in [ft.PagePlatform.ANDROID, ft.PagePlatform.IOS]
        except Exception:
            return False

    def inicializar_sistema(self):
        self._configurar_manejador_de_errores()
        self._configurar_ciclo_de_vida()
        if self.es_movil:
            self._lanzar_daemon_conexion()

    def _configurar_manejador_de_errores(self):
        def on_global_error(e: ft.ControlEvent):
            pass 
        try:
            self.page.on_error = on_global_error
        except Exception:
            pass 

    def _configurar_ciclo_de_vida(self):
        def on_lifecycle(e: ft.ControlEvent):
            pass
        try:
            if hasattr(self.page, "on_app_lifecycle_state_change"):
                self.page.on_app_lifecycle_state_change = on_lifecycle
        except Exception:
            pass

    def _lanzar_daemon_conexion(self):
        self._background_tasks_running = True
        def ping_loop():
            while self._background_tasks_running:
                try:
                    import socket
                    s = socket.create_connection(("8.8.8.8", 53), timeout=3)
                    s.close()
                except Exception:
                    pass
                time.sleep(15) 
        threading.Thread(target=ping_loop, daemon=True).start()

class NativeMobileComponents:
    @staticmethod
    def generar_safe_area(control: ft.Control) -> ft.Control:
        try:
            if hasattr(ft, "SafeArea"):
                return ft.SafeArea(content=control, expand=True)
        except Exception:
            pass
        return ft.Container(content=control, expand=True, padding=ft.padding.only(top=35, bottom=0))

    @staticmethod
    def detonar_haptic_feedback(page: ft.Page):
        try:
            if hasattr(page, "set_clipboard") and hasattr(ft, "HapticFeedback"):
                hf = ft.HapticFeedback()
                page.overlay.append(hf)
                hf.light_impact()
                page.update()
        except Exception:
            pass

# ==============================================================================
# CORE / MOTOR DE TASAS (API OFICIAL)
# ==============================================================================
class TasaService:
    @staticmethod
    def extraer_tasas_reales() -> dict:
        tasas = {"USD": 0.0, "EUR": 0.0, "USDT": 0.0}
        
        def fetch_json(url):
            try:
                res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=5)
                if res.status_code == 200: return res.json()
            except Exception: pass
            return None

        data_rafnixg = fetch_json("https://bcv-api.rafnixg.dev/rates/")
        if isinstance(data_rafnixg, dict) and "USD" in data_rafnixg:
            valor_usd = data_rafnixg["USD"]
            tasas["USD"] = float(valor_usd.get("value", valor_usd) if isinstance(valor_usd, dict) else valor_usd)

        try:
            tasas["EUR"] = float(obtener_tasa_euro())
        except Exception:
            pass

        if tasas["USD"] == 0.0:
            data_usd = fetch_json("https://ve.dolarapi.com/v1/dolares/oficial")
            if isinstance(data_usd, dict): tasas["USD"] = float(data_usd.get("promedio", 0.0))
            
        if tasas["EUR"] == 0.0:
            data_eur = fetch_json("https://ve.dolarapi.com/v1/cotizaciones/eur")
            if isinstance(data_eur, dict): tasas["EUR"] = float(data_eur.get("promedio", 0.0))

        data_usdt = fetch_json("https://criptoya.com/api/binancep2p/USDT/VES")
        if isinstance(data_usdt, dict) and "ask" in data_usdt:
            tasas["USDT"] = float(data_usdt["ask"])
        else:
            data_usdt_fb = fetch_json("https://criptoya.com/api/mexcp2p/USDT/VES")
            if isinstance(data_usdt_fb, dict) and "ask" in data_usdt_fb:
                tasas["USDT"] = float(data_usdt_fb["ask"])

        return tasas

# ==============================================================================
# VARIABLES GLOBALES
# ==============================================================================
TASAS_GLOBALES = {"USD": 0.0, "EUR": 0.0, "USDT": 0.0}
DIVISA_ACTUAL = "USD"
ES_OFFLINE = False

# ==============================================================================
# TENDENCIAS Y PREDICCIONES
# ==============================================================================
def analizar_tendencia(tasas_nuevas: dict, datos_cache: dict, page=None) -> dict:
    now = datetime.datetime.now()
    t = now.time()
    
    if t >= datetime.time(6, 0) and t < datetime.time(12, 0): ciclo_actual = 1
    elif t >= datetime.time(12, 0) and t < datetime.time(13, 30): ciclo_actual = 2
    else: ciclo_actual = 3

    tendencia_data = {"ciclo": ciclo_actual, "tasas": {}}
    data_guardada = None
    
    # 1. Recuperar de Client Storage
    if page:
        try:
            data_guardada = page.client_storage.get("tendencia_cache")
        except Exception: pass
        
    # 2. Respaldo local
    if not data_guardada and os.path.exists(TENDENCIA_FILE):
        try:
            with open(TENDENCIA_FILE, "r", encoding="utf-8") as f:
                data_guardada = json.load(f)
        except Exception: pass

    if data_guardada and data_guardada.get("ciclo") == ciclo_actual:
        tendencia_data = data_guardada

    # Reset por cambio de ciclo
    if tendencia_data.get("ciclo") != ciclo_actual:
        tendencia_data = {"ciclo": ciclo_actual, "tasas": {}}
        if page:
            try: page.client_storage.remove("tendencia_cache")
            except Exception: pass
        if os.path.exists(TENDENCIA_FILE):
            try: os.remove(TENDENCIA_FILE)
            except Exception: pass

    hubo_cambio = False
    for div in ["USD", "EUR", "USDT"]:
        tasa_nueva = tasas_nuevas.get(div, 0.0)
        cache_key = f"Oficial_{div}" if div != "USDT" else "Libre_USDT"
        tasa_vieja = datos_cache.get(cache_key, tasa_nueva)

        if tasa_nueva > 0 and tasa_vieja > 0 and tasa_nueva != tasa_vieja:
            diff = tasa_nueva - tasa_vieja
            pct = abs((diff / tasa_vieja) * 100)
            tendencia_data["tasas"][div] = {"estado": "sube" if diff > 0 else "baja", "color": "#32D74B" if diff > 0 else "#FF453A", "porcentaje": pct}
            hubo_cambio = True

    if hubo_cambio or "tasas" in tendencia_data:
        # Guardado Fuerte
        if page:
            try: page.client_storage.set("tendencia_cache", tendencia_data)
            except Exception: pass
        try:
            with open(TENDENCIA_FILE, "w", encoding="utf-8") as f:
                json.dump(tendencia_data, f, indent=4)
        except Exception: pass
            
    return tendencia_data.get("tasas", {}).get("USD", None)

def solicitar_permisos_android(page: ft.Page):
    try:
        if page.platform in[ft.PagePlatform.ANDROID, ft.PagePlatform.IOS] and hasattr(ft, "PermissionType"):
            page.request_permission(ft.PermissionType.NOTIFICATIONS)
    except Exception: pass

# ==============================================================================
# UI SUPERIOR: APPBAR Y NAVEGACIÓN
# ==============================================================================
def crear_interfaz_navegacion(callback_billetera, callback_campana):
    btn_billetera = ft.IconButton(icon=ft.Icons.ACCOUNT_BALANCE_WALLET_ROUNDED, icon_color="#FFFFFF", on_click=callback_billetera, tooltip="Billetera")
    btn_campana = ft.IconButton(icon=ft.Icons.NOTIFICATIONS_ACTIVE_ROUNDED, icon_color="#0A84FF", on_click=callback_campana, tooltip="Notificaciones")
    return ft.AppBar(leading=btn_billetera, leading_width=50, title=ft.Text("NodoCambio", size=20, weight=ft.FontWeight.BOLD, color="#FFFFFF"), center_title=True, bgcolor="#0a0a0a", elevation=0, actions=[btn_campana])

# ==============================================================================
# MOTOR UNIVERSAL DE BOTONES (ANIMACIÓN SAMSUNG ONE UI)
# ==============================================================================
def construir_boton_animado(texto="", data=None, bgcolor="#2C2C2E", color_txt="#FFFFFF", icon=None, callback=None, page=None):
    """
    Botones con animación de "Rebote" y Hex Code en lugar de ft.colors para evitar crasheos.
    """
    contenido = ft.Icon(icon, color=color_txt, size=28) if icon else ft.Text(value=texto, size=26, weight=ft.FontWeight.W_400)
    
    btn = ft.ElevatedButton(
        content=contenido, 
        data=data or texto, 
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=40), 
            bgcolor=bgcolor, 
            color=color_txt, 
            padding=0,
            overlay_color="#1AFFFFFF" # Transparencia blanca 10% segura
        ), 
        expand=True
    )
    
    wrapper = ft.Container(
        content=btn, 
        expand=1, 
        height=65, 
        padding=2, 
        animate_scale=ft.Animation(duration=120, curve=ft.AnimationCurve.DECELERATE)
    )

    def trigger_animation(e):
        if page: NativeMobileComponents.detonar_haptic_feedback(page)
        wrapper.scale = 0.85
        wrapper.update()
        time.sleep(0.08) 
        wrapper.scale = 1.0
        wrapper.update()
        if callback: callback(e)

    btn.on_click = trigger_animation
    return wrapper

# ==============================================================================
# 1. VISTA: INICIO (HOME VIEW)
# ==============================================================================
def get_home_view(tasas: dict, divisa_actual: str, callback_actualizar, callback_cambio, page: ft.Page):
    tendencia_ui = ft.Container(height=0) 
    
    try:
        data_tendencia = None
        # Priorizar lectura nativa Client Storage
        if page:
            try: data_tendencia = page.client_storage.get("tendencia_cache")
            except Exception: pass
            
        # Fallback de lectura físico
        if not data_tendencia and os.path.exists(TENDENCIA_FILE):
            with open(TENDENCIA_FILE, "r", encoding="utf-8") as f:
                data_tendencia = json.load(f)
                
        if data_tendencia:
            trend = data_tendencia.get("tasas", {}).get(divisa_actual)
            if trend:
                es_subida = (trend["estado"] == "sube")
                icono = ft.Icons.ARROW_UPWARD_ROUNDED if es_subida else ft.Icons.ARROW_DOWNWARD_ROUNDED
                texto_trend = f"Se estima subida de {trend['porcentaje']:.2f}%" if es_subida else f"Se estima bajada de {trend['porcentaje']:.2f}%"
                
                icono_ui = ft.Icon(icono, color=trend["color"], size=18)
                texto_ui = ft.Text(value=texto_trend, color=trend["color"], weight=ft.FontWeight.W_600, size=14)
                tendencia_ui = ft.Container(content=ft.Row(controls=[icono_ui, texto_ui], alignment=ft.MainAxisAlignment.CENTER), padding=ft.padding.only(bottom=5), animate_opacity=300)
    except Exception: pass

    # --- INICIO MODAL DE SOPORTE PREMIUM COMPRIMIDO ---
    def cerrar_modal_soporte(e):
        try:
            if hasattr(page, "close"): page.close(modal_soporte)
            else: modal_soporte.open = False; page.update()
        except Exception: pass

    def abrir_modal_soporte(e):
        try:
            if modal_soporte not in page.overlay: page.overlay.append(modal_soporte)
            if hasattr(page, "open"): page.open(modal_soporte)
            else: modal_soporte.open = True; page.update()
        except Exception: pass

    icono_soporte = ft.Icon(ft.Icons.SUPPORT_AGENT_ROUNDED, color=ACCENT_BLUE, size=40)
    titulo_soporte = ft.Text("Centro de Ayuda y Contacto", size=18, weight=ft.FontWeight.BOLD, color="#FFFFFF", text_align=ft.TextAlign.CENTER)
    
    info_creador = ft.Text("Creadores: DAMJAV Developing", color="#FFFFFF", weight=ft.FontWeight.BOLD, size=14, text_align=ft.TextAlign.CENTER)
    info_email = ft.Row(controls=[ft.Icon(ft.Icons.EMAIL_ROUNDED, color="#0A84FF", size=16), ft.Text("info.damjav@gmail.com", color="#8AFFFFFF", size=12)], alignment=ft.MainAxisAlignment.CENTER)
    
    rack_apis = ft.Row(
        controls=[
            ft.Column([ft.Icon(ft.Icons.CURRENCY_BITCOIN, color="#F3BA2F", size=24), ft.Text("Binance", size=10, color="#8AFFFFFF")], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
            ft.Column([ft.Icon(ft.Icons.API_ROUNDED, color="#0A84FF", size=24), ft.Text("DolarAPI", size=10, color="#8AFFFFFF")], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
            ft.Column([ft.Icon(ft.Icons.DATA_EXPLORATION, color="#32D74B", size=24), ft.Text("CriptoYa", size=10, color="#8AFFFFFF")], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
        ],
        alignment=ft.MainAxisAlignment.SPACE_EVENLY
    )

    sello_bcv = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.VERIFIED, color="#32D74B", size=16),
            ft.Text("Sello Oficial BCV", size=11, color="#32D74B", weight=ft.FontWeight.BOLD)
        ], alignment=ft.MainAxisAlignment.CENTER),
        padding=8, bgcolor="#1A32D74B", border_radius=8, margin=ft.padding.only(top=5, bottom=5)
    )

    # Tarjeta central ultracompacta para evitar recortes en la pantalla
    caja_informacion = ft.Container(
        content=ft.Column(
            controls=[info_creador, info_email, ft.Divider(height=5, color="#1AFFFFFF"), rack_apis, sello_bcv], 
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=3
        ), 
        padding=10, border_radius=15, bgcolor="#1C1C1C"
    )

    btn_entendido = ft.ElevatedButton(content=ft.Text("Entendido", size=15, weight=ft.FontWeight.W_600), style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=20), bgcolor=ACCENT_BLUE, color="#FFFFFF"), width=250, height=45, on_click=cerrar_modal_soporte)
    
    columna_soporte = ft.Column(tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[icono_soporte, titulo_soporte, ft.Divider(height=5, color="#00000000"), caja_informacion, ft.Divider(height=10, color="#00000000"), btn_entendido])
    
    modal_soporte = ft.BottomSheet(bgcolor="#121212", content=ft.Container(padding=15, content=columna_soporte))
    # --- FIN MODAL DE SOPORTE PREMIUM COMPRIMIDO ---

    btn_soporte = ft.Container(
        content=ft.Row(controls=[ft.Icon(ft.Icons.HEADSET_MIC_ROUNDED, color="#FFFFFF", size=20), ft.Text("Soporte Técnico", color="#FFFFFF", weight=ft.FontWeight.W_600, size=15)], alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=ACCENT_BLUE, padding=15, width=220, border_radius=30, ink=True, on_click=abrir_modal_soporte, alignment=ft.Alignment(0, 0), animate_scale=ft.Animation(duration=200, curve=ft.AnimationCurve.BOUNCE_OUT),
        on_hover=lambda e: setattr(e.control, 'scale', 1.05 if e.data == "true" else 1.0) or e.control.update()
    )

    seg_usd = ft.Segment(value="USD", label=ft.Text("USD", weight=ft.FontWeight.BOLD))
    seg_eur = ft.Segment(value="EUR", label=ft.Text("EUR", weight=ft.FontWeight.BOLD))
    seg_usdt = ft.Segment(value="USDT", label=ft.Text("USDT", weight=ft.FontWeight.BOLD))

    selector_divisa = ft.SegmentedButton(
        selected={divisa_actual}, allow_multiple_selection=False, on_change=callback_cambio, segments=[seg_usd, seg_eur, seg_usdt], 
        style=ft.ButtonStyle(color={"selected": "#000000", "": "#FFFFFF"}, bgcolor={"selected": ACCENT_BLUE, "": "#1C1C1C"}, shape=ft.RoundedRectangleBorder(radius=10), padding=15)
    )

    titulo_tasa_ui = ft.Text(value=f"TASA OFICIAL BCV {divisa_actual.upper()}" if divisa_actual != "USDT" else "BINANCE P2P USDT", style=SUBTITLE_STYLE)
    btn_refrescar = ft.IconButton(icon=ft.Icons.SYNC_ROUNDED, icon_color=ACCENT_BLUE, icon_size=60, on_click=callback_actualizar, tooltip="Refrescar tasa", rotate=ft.Rotate(angle=0, alignment=ft.Alignment(0, 0)), animate_rotation=ft.Animation(duration=500, curve=ft.AnimationCurve.DECELERATE))
    precio_destacado = ft.Text(value=f"Bs. {tasas.get(divisa_actual, 0.0):.2f}", size=50, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    
    estado_verificado = ft.Row(controls=[ft.Icon(ft.Icons.VERIFIED_USER_ROUNDED, color="#66BB6A", size=16), ft.Text("Tasa sincronizada y verificada", size=12, color="#8AFFFFFF")], alignment=ft.MainAxisAlignment.CENTER)

    columna_superior = ft.Column(controls=[selector_divisa, ft.Divider(height=10, color="#00000000"), btn_refrescar, titulo_tasa_ui, tendencia_ui, precio_destacado, ft.Divider(height=15, color="#00000000"), estado_verificado], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER)
    
    aviso_legal = ft.Row(controls=[ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color="#8AFFFFFF"), ft.Text("Tasas generadas para propósitos transaccionales reales. Usa BCV como referencia legal para tus operaciones en territorio nacional.", size=12, color="#8AFFFFFF", expand=True, text_align=ft.TextAlign.JUSTIFY)], alignment=ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.START)
    caja_aviso = ft.Container(content=aviso_legal, padding=20, border_radius=15, bgcolor="#05FFFFFF")

    home_content = ft.Column(controls=[ft.Container(content=columna_superior), ft.Divider(height=15, color="#00000000"), caja_aviso, ft.Divider(height=25, color="#00000000"), btn_soporte], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)
    return ft.Container(content=home_content, padding=15, expand=True)

# ==============================================================================
# 2. VISTA: CALCULADORA MODO IOS
# ==============================================================================
def get_calculator_view(tasa: float, divisa_nombre: str, page: ft.Page):
    class EstadoCalculadora:
        def __init__(self):
            self.monto_str = "0"
            self.es_divisa_a_bs = True
            
    estado = EstadoCalculadora()
    simbolo_ext = "€" if divisa_nombre == "EUR" else ("USDT" if divisa_nombre == "USDT" else "$")
    
    lbl_texto_1 = f"De {simbolo_ext} a Bolívares"
    lbl_texto_2 = f"De Bolívares a {simbolo_ext}"

    lbl_modo = ft.Text(value=lbl_texto_1, color="#3E82F7", size=16, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER)
    input_monto = ft.Text(value="0", size=65, color="#FFFFFF", weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER, overflow=ft.TextOverflow.ELLIPSIS)
    txt_resultado = ft.Text(value="Bs. 0.00", size=26, weight=ft.FontWeight.W_400, color="#8E8E93", text_align=ft.TextAlign.CENTER)

    def actualizar_pantalla():
        try:
            monto = float(estado.monto_str) if estado.monto_str else 0.0
            if estado.es_divisa_a_bs: txt_resultado.value = f"Bs. {(monto * tasa):,.2f}"
            else: txt_resultado.value = f"{simbolo_ext} {(monto / tasa if tasa > 0 else 0.0):,.2f}"
        except ValueError:
            txt_resultado.value = "Bs. 0.00" if estado.es_divisa_a_bs else f"{simbolo_ext} 0.00"
        
        longitud = len(estado.monto_str)
        input_monto.size = 65 if longitud <= 8 else 50 if longitud <= 12 else 30
        input_monto.value = estado.monto_str if estado.monto_str else "0"
        lbl_modo.value = lbl_texto_1 if estado.es_divisa_a_bs else lbl_texto_2
        input_monto.update(); txt_resultado.update(); lbl_modo.update()

    def procesar_tecla(e):
        tecla = e.control.data
        if tecla == "C": estado.monto_str = "0"
        elif tecla == "DEL": estado.monto_str = estado.monto_str[:-1] if len(estado.monto_str) > 1 else "0"
        elif tecla == "INV": estado.es_divisa_a_bs = not estado.es_divisa_a_bs
        elif tecla == ".":
            if "." not in estado.monto_str: estado.monto_str += "." if estado.monto_str != "0" else "0."
        else: estado.monto_str = tecla if estado.monto_str == "0" else estado.monto_str + tecla
        actualizar_pantalla()

    def cb(t="", d=None, bg="#2C2C2E", c="#FFFFFF", icon=None):
        return construir_boton_animado(texto=t, data=d, bgcolor=bg, color_txt=c, icon=icon, callback=procesar_tecla, page=page)

    teclado = ft.Column(spacing=5, expand=True, alignment=ft.MainAxisAlignment.END, controls=[
        ft.Row(controls=[cb("C", "C", "#3A3A3C", "#FF3B30"), cb(icon=ft.Icons.SWAP_VERT_ROUNDED, d="INV", bg="#0A84FF", c="#FFFFFF"), cb(icon=ft.Icons.BACKSPACE_ROUNDED, d="DEL", bg="#3A3A3C", c="#FFFFFF")]),
        ft.Row(controls=[cb("7"), cb("8"), cb("9")]), ft.Row(controls=[cb("4"), cb("5"), cb("6")]),
        ft.Row(controls=[cb("1"), cb("2"), cb("3")]), ft.Row(controls=[cb("00"), cb("0"), cb(".")])
    ])

    pantalla = ft.Container(content=ft.Column(controls=[lbl_modo, ft.Row(controls=[input_monto], scroll=ft.ScrollMode.HIDDEN, alignment=ft.MainAxisAlignment.CENTER), txt_resultado], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=5), padding=ft.padding.only(top=30, bottom=10, left=10, right=10), alignment=ft.alignment.center)
    return ft.Container(content=ft.Column(controls=[pantalla, ft.Divider(height=10, color="#1C1C1E"), teclado], expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH), bgcolor="#000000", expand=True, padding=10)

# ==============================================================================
# 3. VISTA: DESCUENTOS / IGTF
# ==============================================================================
def get_descuentos_igtf_view(tasa: float, divisa_nombre: str, page: ft.Page):
    class EstadoIgtf:
        def __init__(self):
            self.monto_str = "0"
            self.aplica_igtf = False
            self.aplica_descuento = False

    estado = EstadoIgtf()
    simbolo_ext = "€" if divisa_nombre == "EUR" else ("USDT" if divisa_nombre == "USDT" else "$")

    lbl_modo = ft.Text(value="Precio + IGTF", color="#FF9F0A", size=16, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.RIGHT)
    input_monto = ft.Text(value="0", size=55, color="#FFFFFF", weight=ft.FontWeight.W_500, text_align=ft.TextAlign.RIGHT)
    
    lbl_base = ft.Text(value=f"Base: {simbolo_ext} 0.00", size=15, color="#8A8A8E", text_align=ft.TextAlign.RIGHT)
    lbl_igtf = ft.Text(value="IGTF (+3%): Bs. 0.00", size=15, color="#FF453A", text_align=ft.TextAlign.RIGHT)
    lbl_desc = ft.Text(value="Descuento (-5%): Bs. 0.00", size=15, color="#32D74B", text_align=ft.TextAlign.RIGHT)
    lbl_total_bs = ft.Text(value="Total a Pagar: Bs. 0.00", size=24, weight=ft.FontWeight.BOLD, color="#FFFFFF", text_align=ft.TextAlign.RIGHT)

    btn_igtf = ft.ElevatedButton(content=ft.Text("IGTF 3%", weight=ft.FontWeight.W_600), style=ft.ButtonStyle(bgcolor="#1C1C1E", color="#FFFFFF", shape=ft.RoundedRectangleBorder(radius=15), padding=10), on_click=lambda e: toggle_igtf())
    btn_desc = ft.ElevatedButton(content=ft.Text("Desc 5%", weight=ft.FontWeight.W_600), style=ft.ButtonStyle(bgcolor="#1C1C1E", color="#FFFFFF", shape=ft.RoundedRectangleBorder(radius=15), padding=10), on_click=lambda e: toggle_desc())

    def toggle_igtf():
        NativeMobileComponents.detonar_haptic_feedback(page)
        estado.aplica_igtf = not estado.aplica_igtf
        btn_igtf.style.bgcolor = "#FF453A" if estado.aplica_igtf else "#1C1C1E"
        btn_igtf.update(); actualizar_pantalla()

    def toggle_desc():
        NativeMobileComponents.detonar_haptic_feedback(page)
        estado.aplica_descuento = not estado.aplica_descuento
        btn_desc.style.bgcolor = "#32D74B" if estado.aplica_descuento else "#1C1C1E"
        btn_desc.update(); actualizar_pantalla()

    def actualizar_pantalla():
        try:
            monto_divisa = float(estado.monto_str) if estado.monto_str else 0.0
            base_bs = monto_divisa * tasa
            monto_igtf = base_bs * 0.03 if estado.aplica_igtf else 0.0
            monto_desc = base_bs * 0.05 if estado.aplica_descuento else 0.0
            total_bs = base_bs + monto_igtf - monto_desc
            
            lbl_base.value = f"Base: Bs. {base_bs:,.2f}"
            lbl_igtf.value = f"IGTF (+3%): Bs. {monto_igtf:,.2f}"
            lbl_desc.value = f"Descuento (-5%): -Bs. {monto_desc:,.2f}"
            lbl_total_bs.value = f"Total a Pagar: Bs. {total_bs:,.2f}"
        except ValueError: pass

        longitud = len(estado.monto_str)
        input_monto.size = 55 if longitud <= 8 else 45 if longitud <= 12 else 30
        input_monto.value = estado.monto_str if estado.monto_str else "0"
        lbl_base.update(); lbl_igtf.update(); lbl_desc.update(); lbl_total_bs.update(); input_monto.update()

    def procesar_tecla(e):
        tecla = e.control.data
        if tecla == "C": estado.monto_str = "0"
        elif tecla == "DEL": estado.monto_str = estado.monto_str[:-1] if len(estado.monto_str) > 1 else "0"
        elif tecla == ".":
            if "." not in estado.monto_str: estado.monto_str += "." if estado.monto_str != "0" else "0."
        else: estado.monto_str = tecla if estado.monto_str == "0" else estado.monto_str + tecla
        actualizar_pantalla()

    def cb(t="", d=None, bg="#2C2C2E", c="#FFFFFF", icon=None):
        return construir_boton_animado(texto=t, data=d, bgcolor=bg, color_txt=c, icon=icon, callback=procesar_tecla, page=page)

    teclado = ft.Column(spacing=5, expand=True, alignment=ft.MainAxisAlignment.END, controls=[
        ft.Row(controls=[cb("C", "C", "#3A3A3C", "#FF453A"), cb("00", "00", "#2C2C2E", "#FFFFFF"), cb(icon=ft.Icons.BACKSPACE_ROUNDED, d="DEL", bg="#3A3A3C", c="#FFFFFF")]),
        ft.Row(controls=[cb("7"), cb("8"), cb("9")]), ft.Row(controls=[cb("4"), cb("5"), cb("6")]),
        ft.Row(controls=[cb("1"), cb("2"), cb("3")]), ft.Row(controls=[cb(".", ".", "#2C2C2E"), cb("0"), cb("", "0", "#2C2C2E")])
    ])

    pantalla = ft.Container(
        content=ft.Column(controls=[
            ft.Row(controls=[ft.Row(controls=[btn_igtf, btn_desc]), lbl_modo], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), 
            ft.Row(controls=[input_monto], scroll=ft.ScrollMode.HIDDEN, expand=True, alignment=ft.MainAxisAlignment.END, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
            ft.Divider(height=5, color="transparent"), lbl_base, lbl_igtf, lbl_desc, lbl_total_bs
        ], horizontal_alignment=ft.CrossAxisAlignment.END, spacing=2), 
        padding=ft.padding.only(top=10, bottom=5, left=10, right=10), alignment=ft.alignment.center_right
    )

    return ft.Container(content=ft.Column(controls=[pantalla, ft.Divider(height=5, color="#1C1C1E"), teclado], expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH), bgcolor="#000000", expand=True, padding=10)

# ==============================================================================
# 4. VISTA: FINANZAS E IMPUESTOS
# ==============================================================================
def get_finanzas_iva_view(tasa: float, divisa_nombre: str, page: ft.Page):
    class EstadoFinanzas:
        def __init__(self):
            self.monto_str = "0"
            self.es_divisa_a_bs = True
            self.aplica_iva = False
            self.aplica_porcentaje = False
            
    estado = EstadoFinanzas()

    lbl_modo = ft.Text(value="De Divisas a Bolívares", color="#3E82F7", size=14, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.RIGHT)
    input_monto = ft.Text(value="0", size=55, color="#FFFFFF", weight=ft.FontWeight.W_500, text_align=ft.TextAlign.RIGHT)
    lbl_base = ft.Text(value="Base: Bs. 0.00", size=15, color="#8A8A8E", text_align=ft.TextAlign.RIGHT)
    lbl_iva = ft.Text(value="IVA (+16%): Bs. 0.00", size=15, color="#FF453A", text_align=ft.TextAlign.RIGHT)
    lbl_pct = ft.Text(value="Porcentaje (+10%): Bs. 0.00", size=15, color="#0A84FF", text_align=ft.TextAlign.RIGHT)
    lbl_total = ft.Text(value="Total: Bs. 0.00", size=24, weight=ft.FontWeight.BOLD, color="#32D74B", text_align=ft.TextAlign.RIGHT)

    btn_iva = ft.ElevatedButton(content=ft.Text("IVA", weight=ft.FontWeight.W_600), style=ft.ButtonStyle(bgcolor="#1C1C1E", color="#FFFFFF", shape=ft.RoundedRectangleBorder(radius=15), padding=10), on_click=lambda e: toggle_iva(e))
    btn_pct = ft.ElevatedButton(content=ft.Text("%", weight=ft.FontWeight.W_600), style=ft.ButtonStyle(bgcolor="#1C1C1E", color="#FFFFFF", shape=ft.RoundedRectangleBorder(radius=15), padding=10), on_click=lambda e: toggle_pct(e))

    def toggle_iva(e):
        NativeMobileComponents.detonar_haptic_feedback(page)
        estado.aplica_iva = not estado.aplica_iva
        btn_iva.style.bgcolor = "#FF453A" if estado.aplica_iva else "#1C1C1E"
        btn_iva.update(); actualizar_pantalla()

    def toggle_pct(e):
        NativeMobileComponents.detonar_haptic_feedback(page)
        estado.aplica_porcentaje = not estado.aplica_porcentaje
        btn_pct.style.bgcolor = "#0A84FF" if estado.aplica_porcentaje else "#1C1C1E"
        btn_pct.update(); actualizar_pantalla()

    def actualizar_pantalla():
        try:
            monto = float(estado.monto_str) if estado.monto_str else 0.0
            base_bs = monto * tasa if estado.es_divisa_a_bs else (monto / tasa if tasa > 0 else 0.0)
            monto_iva = base_bs * 0.16 if estado.aplica_iva else 0.0
            monto_pct = base_bs * 0.10 if estado.aplica_porcentaje else 0.0
            total = base_bs + monto_iva + monto_pct
            lbl_base.value = f"Base: Bs. {base_bs:,.2f}"
            lbl_iva.value = f"IVA (+16%): Bs. {monto_iva:,.2f}"
            lbl_pct.value = f"Porcentaje (+10%): Bs. {monto_pct:,.2f}"
            lbl_total.value = f"Total: Bs. {total:,.2f}"
        except ValueError: pass

        longitud = len(estado.monto_str)
        input_monto.size = 55 if longitud <= 8 else 45 if longitud <= 12 else 30
        input_monto.value = estado.monto_str if estado.monto_str else "0"
        lbl_base.update(); lbl_iva.update(); lbl_pct.update(); lbl_total.update(); input_monto.update()

    def procesar_tecla(e):
        tecla = e.control.data
        if tecla == "C": estado.monto_str = "0"
        elif tecla == "DEL": estado.monto_str = estado.monto_str[:-1] if len(estado.monto_str) > 1 else "0"
        elif tecla == "INV": 
            estado.es_divisa_a_bs = not estado.es_divisa_a_bs
            lbl_modo.value = "De Divisas a Bolívares" if estado.es_divisa_a_bs else "De Bolívares a Divisas"
            lbl_modo.update()
        elif tecla == ".":
            if "." not in estado.monto_str: estado.monto_str += "." if estado.monto_str != "0" else "0."
        else: estado.monto_str = tecla if estado.monto_str == "0" else estado.monto_str + tecla
        actualizar_pantalla()

    def cb(t="", d=None, bg="#2C2C2E", c="#FFFFFF", icon=None):
        return construir_boton_animado(texto=t, data=d, bgcolor=bg, color_txt=c, icon=icon, callback=procesar_tecla, page=page)

    teclado = ft.Column(spacing=5, expand=True, alignment=ft.MainAxisAlignment.END, controls=[
        ft.Row(controls=[cb("C", "C", "#3A3A3C", "#FF453A"), cb(icon=ft.Icons.SWAP_VERT_ROUNDED, d="INV", bg="#0A84FF", c="#FFFFFF"), cb(icon=ft.Icons.BACKSPACE_ROUNDED, d="DEL", bg="#3A3A3C", c="#FFFFFF")]),
        ft.Row(controls=[cb("7"), cb("8"), cb("9")]), ft.Row(controls=[cb("4"), cb("5"), cb("6")]),
        ft.Row(controls=[cb("1"), cb("2"), cb("3")]), ft.Row(controls=[cb("00"), cb("0"), cb(".")])
    ])

    pantalla = ft.Container(
        content=ft.Column(controls=[
            ft.Row(controls=[ft.Row(controls=[btn_iva, btn_pct]), lbl_modo], alignment=ft.MainAxisAlignment.SPACE_BETWEEN), 
            ft.Row(controls=[input_monto], scroll=ft.ScrollMode.HIDDEN, expand=True, alignment=ft.MainAxisAlignment.END, vertical_alignment=ft.CrossAxisAlignment.CENTER), 
            ft.Divider(height=5, color="transparent"), lbl_base, lbl_iva, lbl_pct, lbl_total
        ], horizontal_alignment=ft.CrossAxisAlignment.END, spacing=2), 
        padding=ft.padding.only(top=10, bottom=5, left=10, right=10), alignment=ft.alignment.center_right
    )

    return ft.Container(content=ft.Column(controls=[pantalla, ft.Divider(height=5, color="#1C1C1E"), teclado], expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH), bgcolor="#000000", expand=True, padding=10)

# ==============================================================================
# LÓGICA PRINCIPAL DEL NÚCLEO (MAIN RUN)
# ==============================================================================
def main(page: ft.Page):
    global TASAS_GLOBALES, DIVISA_ACTUAL, ES_OFFLINE

    page.title = "NodoCambio - Panel Principal"
    page.window.width = 390
    page.window.height = 844
    page.window.resizable = False
    page.bgcolor = "#000000"
    page.padding = 0 
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    solicitar_permisos_android(page)
    apk_manager = FlutterApkManager(page)
    apk_manager.inicializar_sistema()

    body = ft.Container(expand=True, alignment=ft.Alignment(0, 0), animate_opacity=300, animate_scale=300, padding=0)
    safe_body = NativeMobileComponents.generar_safe_area(body)
    notificador_app = Notificador(page)

    def notificar_usuario(mensaje: str, color: str = "#FFC107", duracion=4000):
        texto_snack = ft.Text(value=mensaje, color="#FFFFFF", size=13, weight=ft.FontWeight.W_500, expand=True)
        fila_snack = ft.Row(controls=[ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color="#FFFFFF"), texto_snack])
        snack = ft.SnackBar(content=fila_snack, bgcolor=color, duration=duracion, behavior=ft.SnackBarBehavior.FLOATING, shape=ft.RoundedRectangleBorder(radius=10))
        if hasattr(page, "open"): page.open(snack)
        else: page.overlay.append(snack); snack.open = True; page.update()

    def lanzar_alerta_horarios(tasas_actuales, usd_trend):
        if not usd_trend: return
        now = datetime.datetime.now()
        es_hora_critica = (now.hour == 6) or (now.hour == 12) or (now.hour == 13 and now.minute >= 30) or (now.hour == 14 and now.minute < 30)
        if es_hora_critica:
            estado_txt = "Subió" if usd_trend["estado"] == "sube" else "Bajó"
            color_alerta = "#FF453A" if usd_trend["estado"] == "baja" else "#32D74B"
            msg = f"¡Alerta! El Dólar {estado_txt} un {usd_trend['porcentaje']:.2f}% y no te has enterado.\nBCV: {tasas_actuales['USD']} | EUR: {tasas_actuales['EUR']} | USDT: {tasas_actuales['USDT']}"
            notificar_usuario(msg, color=color_alerta, duracion=8000)

    def on_billetera_click(e):
        mostrar_modal_cobro(page, TASAS_GLOBALES)

    def on_campana_click(e):
        notificador_app.abrir_centro_notificaciones(TASAS_GLOBALES, offline=ES_OFFLINE)

    def cambiar_divisa(e):
        global DIVISA_ACTUAL
        val = e.control.selected
        if val: DIVISA_ACTUAL = list(val)[0] if isinstance(val, (list, set)) else val
        guardar_tasa("divisa_cache", DIVISA_ACTUAL, page)
        if page.navigation_bar and page.navigation_bar.selected_index == 0:
            body.content = get_home_view(TASAS_GLOBALES, DIVISA_ACTUAL, refrescar_tasa, cambiar_divisa, page)
        page.update()

    def refrescar_tasa(e=None):
        global TASAS_GLOBALES, ES_OFFLINE
        if e and getattr(e.control, 'page', None):
            e.control.rotate.angle += 3.14159
            e.control.update() 
            
        datos_cache = obtener_datos_locales(page)
        nuevas_tasas = TasaService.extraer_tasas_reales()
        hubo_actualizacion = False
        
        for divisa in["USD", "EUR", "USDT"]:
            if nuevas_tasas.get(divisa, 0.0) > 0:
                TASAS_GLOBALES[divisa] = nuevas_tasas[divisa]
                hubo_actualizacion = True
                guardar_tasa(f"Oficial_{divisa}" if divisa != "USDT" else "Libre_USDT", nuevas_tasas[divisa], page)
        
        ES_OFFLINE = not hubo_actualizacion
        
        if hubo_actualizacion:
            notificar_usuario("Tasas de API actualizadas con éxito.", "#32D74B")
            usd_trend = analizar_tendencia(nuevas_tasas, datos_cache, page)
            lanzar_alerta_horarios(TASAS_GLOBALES, usd_trend)
        else:
            notificar_usuario("Intermitencia en red. Se mantienen tasas en caché.", "#FF9F0A")
            
        if page.navigation_bar and page.navigation_bar.selected_index == 0:
            body.content = get_home_view(TASAS_GLOBALES, DIVISA_ACTUAL, refrescar_tasa, cambiar_divisa, page)
            page.update()

    def inicializar_logica_bcv():
        global TASAS_GLOBALES, DIVISA_ACTUAL, ES_OFFLINE
        datos_cache = obtener_datos_locales(page)
        if datos_cache:
            TASAS_GLOBALES["USD"] = datos_cache.get("Oficial_USD", 0.0)
            TASAS_GLOBALES["EUR"] = datos_cache.get("Oficial_EUR", 0.0)
            TASAS_GLOBALES["USDT"] = datos_cache.get("Libre_USDT", 0.0)
            div_val = datos_cache.get("divisa_cache", "USD")
            if isinstance(div_val, str) and div_val in ["USD", "EUR", "USDT"]: DIVISA_ACTUAL = div_val
            
        tasas_api = TasaService.extraer_tasas_reales()
        hubo_actualizacion = False
        for divisa in["USD", "EUR", "USDT"]:
            if tasas_api.get(divisa, 0.0) > 0:
                TASAS_GLOBALES[divisa] = tasas_api[divisa]
                hubo_actualizacion = True
                guardar_tasa(f"Oficial_{divisa}" if divisa != "USDT" else "Libre_USDT", tasas_api[divisa], page)
                
        ES_OFFLINE = not hubo_actualizacion
        if ES_OFFLINE and TASAS_GLOBALES["USD"] == 0.0:
            TASAS_GLOBALES = {"USD": 36.25, "EUR": 39.50, "USDT": 38.00}
            notificar_usuario("Modo OFFLINE. Fallaron los endpoints externos.", "#FF9F0A")

        if hubo_actualizacion:
            usd_trend = analizar_tendencia(tasas_api, datos_cache, page)
            lanzar_alerta_horarios(TASAS_GLOBALES, usd_trend)

        body.content = get_home_view(TASAS_GLOBALES, DIVISA_ACTUAL, refrescar_tasa, cambiar_divisa, page)
        page.update()

    def on_nav_change(e):
        body.opacity = 0
        body.scale = 0.95
        page.update()
        time.sleep(0.05)

        index = e.control.selected_index
        tasa_activa = TASAS_GLOBALES.get(DIVISA_ACTUAL, 0.0)
        
        vistas = {
            0: lambda: get_home_view(TASAS_GLOBALES, DIVISA_ACTUAL, refrescar_tasa, cambiar_divisa, e.page),
            1: lambda: get_calculator_view(tasa_activa, DIVISA_ACTUAL, e.page),
            2: lambda: get_descuentos_igtf_view(tasa_activa, DIVISA_ACTUAL, e.page),
            3: lambda: get_finanzas_iva_view(tasa_activa, DIVISA_ACTUAL, e.page), 
        }
        
        body.content = vistas.get(index, vistas[0])()
        body.opacity = 1
        body.scale = 1.0
        page.update()

    # ==========================================================================
    # ASIGNACIÓN DIRECTA DE UI AL RENDER
    # ==========================================================================
    page.appbar = crear_interfaz_navegacion(on_billetera_click, on_campana_click)
    page.drawer = None 
    page.navigation_bar = NeuroNavigation(on_change_handler=on_nav_change)
    body.content = ft.ProgressRing(stroke_width=4, color="#3E82F7")
    
    page.add(safe_body)
    inicializar_logica_bcv()

# ==============================================================================
# ENTRY POINT FINAL
# ==============================================================================
if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    if hasattr(ft, "run"):
        try: ft.run(main)
        except Exception: ft.app(target=main)
    else:
        ft.app(target=main)