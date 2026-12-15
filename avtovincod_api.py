import httpx
from config import AVC_TOKEN

BASE_URL = "https://api.avtovincod.ru"

async def call_avc(method: str, params: dict) -> dict:
    headers = {"Authorization": f"Bearer {AVC_TOKEN}"}
    url = f"{BASE_URL}/{method}"
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            billing = data.get("billing", {})
            if billing.get("charged", 0) > 0:
                print(f"[{method}] Списано: {billing['charged']} ₽")
            elif data.get("testMode"):
                print(f"[{method}] Тестовый режим, 0 ₽")
            return data
        except httpx.RequestError as e:
            return {"success": 0, "error": f"Сетевая ошибка: {str(e)}"}
        except ValueError:
            return {"success": 0, "error": "Некорректный JSON в ответе"}

# ============ ОБЕРТКИ ДЛЯ ВСЕХ УСЛУГ ============

# ДТП
async def get_accidents(vin: str): return await call_avc("accidents", {"vin": vin})
async def get_accidents_rt(vin: str): return await call_avc("accidents-rt", {"vin": vin})
async def get_hidden(vin: str): return await call_avc("hidden-damage", {"vin": vin})
async def get_europrotocol(vin: str): return await call_avc("europrotocol", {"vin": vin})
async def get_gibdd_archive(vin: str): return await call_avc("gibdd_archive", {"vin": vin})

# Документы и полисы
async def get_elpts(vin: str): return await call_avc("elpts", {"vin": vin})
async def get_osago(vin: str): return await call_avc("osago", {"vin": vin})
async def get_osago_history(vin: str): return await call_avc("osago_history", {"vin": vin})

# Фото
async def get_nomerogram(vin: str): return await call_avc("nomerogram", {"vin": vin})

# Штрафы
async def get_fines(vin: str): return await call_avc("fines", {"vin": vin})

# Ограничения и залоги
async def get_score(vin: str): return await call_avc("score", {"vin": vin})
async def get_pledge(vin: str): return await call_avc("pledge", {"vin": vin})
async def get_lawsuits(vin: str): return await call_avc("lawsuits", {"vin": vin})
async def get_enforcement(vin: str): return await call_avc("enforcement", {"vin": vin})

# Пробег и ТО
async def get_probeg(vin: str): return await call_avc("probeg", {"vin": vin})
async def get_service(vin: str): return await call_avc("service", {"vin": vin})

# Владельцы и история
async def get_vin(vin: str): return await call_avc("vin", {"vin": vin})
async def get_offers(vin: str): return await call_avc("offers", {"vin": vin})

# Такси / Каршеринг / Лизинг
async def get_taxi(vin: str): return await call_avc("taxi", {"vin": vin})
async def get_sharing(vin: str): return await call_avc("sharing", {"vin": vin})
async def get_lizing(vin: str): return await call_avc("lizing", {"vin": vin})

# Доп. проверки
async def get_brief(vin: str): return await call_avc("brief", {"vin": vin})
async def get_decode(vin: str): return await call_avc("decode", {"vin": vin})
async def get_vin2gos(vin: str): return await call_avc("vin2gos", {"vin": vin})
async def get_gos2vin(plate: str): return await call_avc("gos2vin", {"plate": plate})
async def get_autopark(vin: str): return await call_avc("autopark", {"vin": vin})
async def get_customs(vin: str): return await call_avc("customs", {"vin": vin})
