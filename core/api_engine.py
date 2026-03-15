import requests
from bs4 import BeautifulSoup
import re
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def obtener_tasa_bcv() -> float | None:
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
    })
    
    print("\n[NodoCambio Engine] Iniciando adquisición de datos oficiales...")

    # ==============================
    # NIVEL 1: API (DolarAPI)
    # ==============================
    try:
        response_api = session.get("https://ve.dolarapi.com/v1/dolares/oficial", timeout=6)
        if response_api.status_code == 200:
            datos_json = response_api.json()
            if 'promedio' in datos_json:
                return float(datos_json['promedio'])
    except Exception as e:
        print(f"Fallo Nivel 1: {e}")

    # ==============================
    # NIVEL 2: SCRAPING (BCV)
    # ==============================
    print(" -> Saltando a Nivel 2 (Web Scraping)...")
    try:
        response_bcv = session.get("https://www.bcv.org.ve", timeout=6, verify=False)
        if response_bcv.status_code == 200:
            soup = BeautifulSoup(response_bcv.text, 'html.parser')
            dolar_container = soup.find('div', id='dolar')
            if dolar_container:
                valor_str = dolar_container.find('strong').text.strip()
                match = re.search(r'[\d,\.]+', valor_str)
                if match:
                    valor_maquina = match.group(0).replace(',', '.')
                    return float(valor_maquina)
    except Exception as e: # <--- AQUÍ ESTABA EL ERROR DE SYNTAX EN TU ARCHIVO, faltaba el except
        print(f"Fallo Nivel 2: {e}")

    # ==============================
    # NIVEL 3: FALLBACK
    # ==============================
    print(" -> Retornando None (Fallback activado).")
    return None