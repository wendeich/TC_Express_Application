import requests
from urllib.parse import quote

# constants
API_URL = "https://api.tcgdex.net/v2/en"
TIMEOUT = 10 # seconds

s = requests.Session()
# default accepts json
s.headers.update({"Accept": "application/json"})

def _get(path, params=None):
    """ Helper function for GET requests to TCGDex API """
    try:
        r = s.get(f"{API_URL}{path}", params=params, timeout=TIMEOUT)
    except requests.exceptions.RequestException as e: # requests raised exceptions
        raise RuntimeError(f"Request failed: {e}")

    if not r.ok:
        raise RuntimeError(f"Request failed with {r.status_code}: {r.text}")
    return r.json()

def search_card(name, limit=50):
    """ GET request with API_URL/cards?name= """
    """ documentation: https://tcgdex.dev/rest/filtering-sorting-pagination"""
    results = _get("/cards", {
        "name": name,
        "pagination:page": 1,
        "pagination:itemsPerPage": limit,
    })
    return [
        {
            "external_id": card["id"],
            "name": card["name"],
            "collector_number": card["localId"],
            "image_url": f'{card["image"]}' if card.get("image") else None,
        }
        for card in results
    ]
