import requests
import folium

# 1. THE MOCK DATA
# Rough coordinates around the Monaco Grand Prix area. 
# Note: These are 'messy'—they aren't exactly on the road.
rough_clicks = [
    [43.7371, 7.4273], # Near Casino
    [43.7374, 7.4209], # Near the hills
    [43.7328, 7.4188], # Near the tunnel entrance
    [43.7371, 7.4273]  # Back to start (Close the loop)
]

def simulate_backend_mapping(coords):
    """
    Simulates the backend logic:
    Takes 4 points -> Queries OSRM -> Returns 100+ road-aligned points.
    """
    # Using the 'foot' profile to ignore traffic laws (A*-like behavior)
    OSRM_URL = "http://router.project-osrm.org/route/v1/foot/"
    
    # Format coordinates for API (lon,lat)
    loc_string = ";".join([f"{p[1]},{p[0]}" for p in coords])
    
    # Requesting the 'full' overview to get high-resolution geometry
    url = f"{OSRM_URL}{loc_string}?overview=full&geometries=geojson"
    
    print(f"DEBUG: Requesting URL: {url}\n")
    
    try:
        r = requests.get(url)
        data = r.json()
        if data['code'] == 'Ok':
            # This is the actual list of road points found by the engine
            snapped_geometry = [[p[1], p[0]] for p in data['routes'][0]['geometry']['coordinates']]
            distance = data['routes'][0]['distance']
            return snapped_geometry, distance
    except Exception as e:
        print(f"Error: {e}")
    return coords, 0

# --- RUN THE TEST ---

print("Step 1: Processing rough coordinates...")
snapped_track, total_dist = simulate_backend_mapping(rough_clicks)

print(f"Step 2: Analysis")
print(f"- Original Points: {len(rough_clicks)}")
print(f"- Road-Snapped Points: {len(snapped_track)}")
print(f"- Total Circuit Length: {total_dist:.2f} meters")

# --- VISUALIZE THE RESULT ---

# Create a map centered in Monaco
m = folium.Map(location=[43.735, 7.422], zoom_start=16, tiles="CartoDB dark_matter")

# DRAW THE ROUGH INTENT (Red, Dashed)
folium.PolyLine(
    rough_clicks, 
    color="red", 
    weight=2, 
    dash_array='5, 10', 
    opacity=0.5, 
    tooltip="Your Rough Clicks"
).add_to(m)

# DRAW THE ROAD-SNAPPED RESULT (Neon Green, Thick)
folium.PolyLine(
    snapped_track, 
    color="#00FF00", 
    weight=6, 
    opacity=0.9, 
    tooltip="Final Road-Mapped Track"
).add_to(m)

# Add Markers for the 4 'Key' points
for i, pt in enumerate(rough_clicks):
    folium.Marker(pt, popup=f"Click {i+1}").add_to(m)

# Save to file
m.save("backend_test.html")
print("\n✅ Success! Open 'backend_test.html' in your browser to see the result.")