import json
import os
from datetime import datetime, timedelta
from pathlib import Path

# Configuración de la ruta del archivo (se guardará en la carpeta core)
BASE_DIR = Path(__file__).resolve().parent
CACHE_FILE = BASE_DIR / "cache_tasa.json"

def guardar_tasa(monto: float, fuente: str):
    """
    Guarda la información de la tasa en un archivo JSON local.
    """
    datos = {
        "tasa": monto,
        "fuente": fuente,
        "timestamp": datetime.now().isoformat()
    }
    
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error al guardar el caché: {e}")

def obtener_datos_locales() -> dict | None:
    """
    Intenta leer el archivo de caché y devuelve su contenido.
    Retorna None si el archivo no existe o está corrupto.
    """
    if not CACHE_FILE.exists():
        return None
        
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        # Si el archivo está vacío o corrupto, lo tratamos como si no existiera
        return None

def verificar_expiracion() -> bool:
    """
    Compara el timestamp guardado con la hora actual.
    Retorna True si han pasado más de 12 horas o si no hay datos.
    """
    datos = obtener_datos_locales()
    
    if not datos or "timestamp" not in datos:
        return True # Expirado (o no existe)
    
    try:
        fecha_guardada = datetime.fromisoformat(datos["timestamp"])
        diferencia = datetime.now() - fecha_guardada
        
        # Retorna True si la diferencia es mayor a 12 horas
        return diferencia > timedelta(hours=12)
    except ValueError:
        return True # Error en formato de fecha, forzar actualización