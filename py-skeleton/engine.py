import requests
from geopy.distance import geodesic

# OSRM_BASE = "http://router.project-osrm.org"
OSRM_BASE = "http://router.project-osrm.org/route/v1/foot/"


def get_nearest_road_point(lat, lon):
    """Checks the map data for the single nearest point on a real road."""
    url = f"{OSRM_BASE}/nearest/v1/driving/{lon},{lat}?number=1"
    try:
        r = requests.get(url, timeout=2)
        data = r.json()
        if data['code'] == 'Ok':
            # This is the 'corrected' coordinate directly on the road center
            return [data['waypoints'][0]['location'][1], data['waypoints'][0]['location'][0]]
    except:
        pass
    return [lat, lon]


def get_osrm_route(p1, p2):
    """Helper function to get a road path between exactly two points."""
    url = f"{OSRM_BASE}{p1[1]},{p1[0]};{p2[1]},{p2[0]}?overview=full&geometries=geojson"
    try:
        r = requests.get(url, timeout=3)
        data = r.json()
        if data['code'] == 'Ok':
            route = data['routes'][0]
            path = [[p[1], p[0]] for p in route['geometry']['coordinates']]
            return path, route['distance']
    except:
        pass
    return [p1, p2], geodesic(p1, p2).meters

def match_points_to_roads(coords):
    """
    The main function called by app.py
    """
    if len(coords) < 2:
        return coords, 0

    # --- 1. DEFINE ANCHORS ---
    # We take the raw 'coords' from the user and pick a few key points.
    # This prevents the 'Pier Trap' by ignoring minor jitter.
    step = max(1, len(coords) // 12)
    anchors = coords[::step]
    if coords[-1] not in anchors:
        anchors.append(coords[-1])

    # --- 2. BUILD THE TRACK PIECE BY PIECE ---
    final_path = []
    total_dist = 0

    for i in range(len(anchors) - 1):
        p1 = anchors[i]
        p2 = anchors[i+1]
        
        # Get the 'Crow Flies' distance (Straight line)
        straight_dist = geodesic(p1, p2).meters
        
        # Get the 'Road' distance from OSRM
        road_path, road_dist = get_osrm_route(p1, p2)
        
        # --- 3. THE SANITY CHECK (Geometry Enforcement) ---
        # If road_dist is 2.5x longer than straight_dist, 
        # the engine has likely detoured down a pier or a dead-end.
        if road_dist > (straight_dist * 2.5):
            # REJECT THE ROAD: Use a straight line instead
            final_path.extend([p1, p2])
            total_dist += straight_dist
        else:
            # ACCEPT THE ROAD: Use the snapped road geometry
            final_path.extend(road_path)
            total_dist += road_dist

    return final_path, total_dist

def get_elevation_data(coords):
    if not coords: return []
    # Sampling 15 points across the track
    step = max(1, len(coords) // 15)
    sample = coords[::step]
    try:
        locs = [{"latitude": c[0], "longitude": c[1]} for c in sample]
        r = requests.post("https://api.open-elevation.com/api/v1/lookup", json={"locations": locs}, timeout=5)
        return [res['elevation'] for res in r.json()['results']]
    except:
        return [10, 25, 40, 30, 15, 20, 50, 45, 30, 20] # Mock if API is down