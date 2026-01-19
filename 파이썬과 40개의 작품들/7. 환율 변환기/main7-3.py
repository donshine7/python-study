import requests, json

def get_rate_api(t1: str, t2: str, amount: float = 1.0) -> float:
    url = f"https://api.exchangerate.host/convert?from={t1.upper()}&to={t2.upper()}&amount={amount}"
    r = requests.get(url, timeout=5)
    r.raise_for_status()                     # 4xx·5xx 예외

    data = r.json()
    if not data.get("success", True):
        raise ValueError(f"API 오류: {data.get('error', {}).get('type', '원인 불명')}")

    # ① 우선 result 시도
    rate = data.get("result")
    if rate is None:                         # ② 없으면 info.rate 사용
        rate = data["info"]["rate"] * amount

    return float(rate)

print(get_rate_api("eur", "usd"))