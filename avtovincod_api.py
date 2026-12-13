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
            return {"success": 0, "error": f"Сетевая ошибка: {e}"}
        except ValueError:
            return {"success": 0, "error": "Некорректный ответ"}
