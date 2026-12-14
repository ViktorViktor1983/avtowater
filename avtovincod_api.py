import os
import requests
from dotenv import load_dotenv

load_dotenv()

AVC_TOKEN = os.getenv("AVC_TOKEN")

# ⚠️ СВЕРЬ С ТЕКУЩИМ ФАЙЛОМ — здесь должен быть реальный адрес API AvtoVinCod:
BASE_URL = "https://api.avtovincod.ru"

# ⚠️ СВЕРЬ С ТЕКУЩИМ ФАЙЛОМ — как именно передаётся токен:
HEADERS = {"Authorization": f"Bearer {AVC_TOKEN}"}


def _get(path: str, params: dict, timeout: int = 90) -> dict:
    try:
        r = requests.get(f"{BASE_URL}/{path}", params=params, headers=HEADERS, timeout=timeout)
        return r.json()
    except Exception as e:
        return {"success": 0, "error": str(e), "code": "REQUEST_FAILED"}


# ============ ДТП ============
def get_accidents(vin: str):
    return _get("accidents", {"vin": vin})


def get_accidents_rt(vin: str):
    # Асинхронный метод — может требовать повторного опроса.
    # Если не сработает сразу — смотрим документацию AvtoVinCod по /accidents-rt.
    return _get("accidents-rt", {"vin": vin}, timeout=120)


# ============ ОГРАНИЧЕНИЯ И ЗАЛОГИ ============
def get_score(vin: str):
    return _get("score", {"vin": vin}, timeout=120)


def get_pledge(vin: str):
    return _get("pledge", {"vin": vin})


def get_lawsuits(vin: str):
    return _get("lawsuits", {"vin": vin})


def get_enforcement(vin: str):
    return _get("enforcement", {"vin": vin})


# ============ ПРОБЕГ И ТО ============
def get_probeg(vin: str):
    return _get("probeg", {"vin": vin})


def get_service(vin: str):
    return _get("service", {"vin": vin})


# ============ ВЛАДЕЛЬЦЫ И ИСТОРИЯ ============
def get_vin(vin: str):
    return _get("vin", {"vin": vin})


def get_offers(vin: str):
    return _get("offers", {"vin": vin})


# ============ ТАКСИ / КАРШЕРИНГ / ЛИЗИНГ ============
def get_taxi(vin: str):
    return _get("taxi", {"vin": vin})


def get_sharing(vin: str):
    return _get("sharing", {"vin": vin})


def get_lizing(vin: str):
    return _get("lizing", {"vin": vin})


# ============ ДОП. ПРОВЕРКИ ============
def get_brief(vin: str):
    return _get("brief", {"vin": vin})


def get_decode(vin: str):
    return _get("decode", {"vin": vin})


def get_vin2gos(vin: str):
    return _get("vin2gos", {"vin": vin})


def get_gos2vin(plate: str):
    return _get("gos2vin", {"plate": plate})


def get_autopark(vin: str):
    return _get("autopark", {"vin": vin})


def get_customs(vin: str):
    return _get("customs", {"vin": vin})
