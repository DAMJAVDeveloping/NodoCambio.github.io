import os
import json
import requests
import urllib3
from bs4 import BeautifulSoup

# Desactivar advertencias de seguridad por certificados SSL inválidos (Típico en la web del BCV)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Construir ruta absoluta para el archivo de caché garantizando que busque en "core/"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(BASE_DIR, "cache_tasa.json")

def _guardar_cache(valor: float):
    """Guarda el valor de la tasa en el archivo JSON local."""
    try:
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump({"EUR": valor}, f)
    except Exception as e:
        print(f"[Caché] Error guardando tasa: {e}")

def _leer_cache() -> float:
    """Lee el último valor guardado en caso de emergencia."""
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return float(data.get("EUR", 0.0))
    except Exception as e:
        print(f"[Caché] Error leyendo tasa: {e}")
    return 0.0

def obtener_tasa_euro() -> float:
    """
    Motor de extracción del Euro con Triple Respaldo:
    1. API Principal (DolarVZLA)
    2. Scraping de Emergencia (BCV Web)
    3. Caché Local Offline
    """
    # ---------------------------------------------------------
    # FASE 1: Intento con API Principal
    # ---------------------------------------------------------
    url_api = "https://api.dolarvzla.com/public/bcv/exchange-rate"
    headers = {"x-dolarvzla-key": "37f342a3a7f1314bc765528f2e690e9b568ef5c5821edcd2da2300aeb9705636"}
    
    try:
        res = requests.get(url_api, headers=headers, timeout=5)
        res.raise_for_status()
        tasa_api = float(res.json()["current"]["eur"])
        _guardar_cache(tasa_api)
        return tasa_api
    except Exception as e:
        print(f"[Fallo API] DolarVZLA no responde: {e}. Activando Scraping...")

    # ---------------------------------------------------------
    # FASE 2: Intento con Scraping de Emergencia al BCV
    # ---------------------------------------------------------
    try:
        # Usamos verify=False porque el BCV a menudo tiene el SSL vencido
        res_bcv = requests.get("https://www.bcv.org.ve/", verify=False, timeout=8)
        res_bcv.raise_for_status()
        
        soup = BeautifulSoup(res_bcv.text, 'html.parser')
        euro_div = soup.find('div', id='euro')
        
        if euro_div:
            # Extraer texto, limpiar espacios y cambiar la coma por punto
            valor_str = euro_div.find('strong').text.strip().replace(',', '.')
            tasa_scraping = float(valor_str)
            _guardar_cache(tasa_scraping)
            return tasa_scraping
    except Exception as e:
        print(f"[Fallo Scraping] La web del BCV no está accesible: {e}. Activando Caché...")

    # ---------------------------------------------------------
    # FASE 3: Fallback Total (Caché Offline)
    # ---------------------------------------------------------
    print("[Modo Offline] Retornando último valor en caché para el Euro.")
    return _leer_cache()