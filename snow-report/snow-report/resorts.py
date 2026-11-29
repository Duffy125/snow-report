"""Built-in mountain list. Add your own by copying a line.

Coordinates and elevations (feet) are approximate; check them against the
resort's trail map if precision matters.
"""

_ROWS = [
    # slug, name, region, latitude, longitude, base_ft, summit_ft
    ("snow-summit", "Snow Summit (Big Bear)", "California", 34.236, -116.890, 7000, 8200),
    ("mountain-high", "Mountain High", "California", 34.376, -117.691, 6600, 8200),
    ("mammoth", "Mammoth Mountain", "California", 37.631, -119.033, 7953, 11053),
    ("palisades", "Palisades Tahoe", "California", 39.197, -120.235, 6200, 9050),
    ("heavenly", "Heavenly", "California / Nevada", 38.935, -119.940, 6565, 10067),
    ("mt-bachelor", "Mt. Bachelor", "Oregon", 43.979, -121.688, 5700, 9065),
    ("stevens-pass", "Stevens Pass", "Washington", 47.745, -121.089, 4061, 5845),
    ("alta", "Alta", "Utah", 40.588, -111.638, 8530, 11068),
    ("park-city", "Park City", "Utah", 40.651, -111.508, 6800, 10026),
    ("jackson-hole", "Jackson Hole", "Wyoming", 43.588, -110.828, 6311, 10450),
    ("vail", "Vail", "Colorado", 39.606, -106.355, 8120, 11570),
    ("breckenridge", "Breckenridge", "Colorado", 39.480, -106.067, 9600, 12998),
    ("taos", "Taos Ski Valley", "New Mexico", 36.596, -105.454, 9350, 12481),
    ("stowe", "Stowe", "Vermont", 44.530, -72.786, 1559, 3625),
    ("killington", "Killington", "Vermont", 43.626, -72.797, 1165, 4241),
    ("whistler", "Whistler Blackcomb", "British Columbia", 50.086, -122.953, 2214, 7494),
]

_KEYS = ("slug", "name", "region", "lat", "lon", "base_ft", "summit_ft")

RESORTS = [dict(zip(_KEYS, row)) for row in _ROWS]
BY_SLUG = {resort["slug"]: resort for resort in RESORTS}


def search(query):
    """Return resorts whose name or region contains the query."""
    q = query.casefold()
    return [r for r in RESORTS if q in r["name"].casefold() or q in r["region"].casefold()]
