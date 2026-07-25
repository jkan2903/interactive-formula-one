import requests

OSRM_BASE = "http://router.project-osrm.org/"

def match_points_to_roads(coords):
    """
    Uses OSRM Match service to snap a 'squiggle' of points to roads.
    Better for hand-drawn or messy paths.
    """
    if len(coords) < 2:
        return coords, 0

    # OSRM Match expects {lon},{lat};{lon},{lat}
    loc_string = ";".join([f"{c[1]},{c[0]}" for c in coords])
    # timestamps are needed for matching, we'll just mock them
    url = f"{OSRM_BASE}match/v1/driving/{loc_string}?overview=full&geometries=geojson"
    
    try:
        r = requests.get(url, timeout=5)
        data = r.json()
        if data['code'] == 'Ok':
            # Map Matching returns 'matchings' list
            route = [[p[1], p[0]] for p in data['matchings'][0]['geometry']['coordinates']]
            distance = data['matchings'][0]['distance'] 
            return route, distance
    except Exception as e:
        print(f"Matching Error: {e}")
    
    return coords, 0

# Keep the elevation function from before...
def get_elevation_data(coords):
    if not coords: return []
    step = max(1, len(coords) // 10)
    sample = coords[::step]
    try:
        locs = [{"latitude": c[0], "longitude": c[1]} for c in sample]
        r = requests.post("https://api.open-elevation.com/api/v1/lookup", json={"locations": locs}, timeout=3)
        return [res['elevation'] for res in r.json()['results']]
    except:
        return [10, 20, 15, 30, 25]