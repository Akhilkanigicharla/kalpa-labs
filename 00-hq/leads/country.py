"""Which country a map point is in, without asking any service (A621, 24 Dec 2026). Used by kalpa_leads.py and the sales desk's rules."""

# Two boxes (south, west, north, east) that hold only Indian land: the south and centre, and the northern plains up to Nepal.
ONLY_INDIA = ((10.0, 72.5, 23.5, 87.9), (23.5, 75.5, 30.0, 80.0))


def country_of(el):
    """IN only when the map point is surely in India (a city name is no proof: Pakistan has a Hyderabad too), else what the map says."""
    at = el.get("center") or el
    lat, lon = at.get("lat"), at.get("lon")
    if lat is not None and lon is not None and any(s <= lat <= n and w <= lon <= e for s, w, n, e in ONLY_INDIA): return "IN"
    return (el.get("tags", {}).get("addr:country") or "").strip().upper()
