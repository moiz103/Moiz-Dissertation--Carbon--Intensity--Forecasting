import time

import requests

session = requests.Session()
session.headers["User-Agent"] = "carbon-intensity-forecasting (MSc research project)"


def get(url, params=None, retries=5, timeout=120, stream=False):
    for attempt in range(retries):
        try:
            r = session.get(url, params=params, timeout=timeout, stream=stream)
            if r.status_code == 200:
                if not stream and "json" in r.headers.get("Content-Type", ""):
                    body = r.json()
                    # Open-Meteo answers overload with HTTP 200 and an error flag
                    if isinstance(body, dict) and body.get("error"):
                        raise RuntimeError(body.get("reason"))
                return r
            if r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
        except (requests.ConnectionError, requests.Timeout, RuntimeError) as e:
            if attempt == retries - 1:
                raise
            print(f"  retry {attempt + 1} after error: {e}")
        time.sleep(2 ** attempt * 3)
    raise RuntimeError(f"failed after {retries} attempts: {url}")
