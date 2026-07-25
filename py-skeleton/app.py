import streamlit as st
from streamlit_folium import st_folium
import folium
from folium.plugins import Draw
from engine import match_points_to_roads, get_elevation_data
from geopy.geocoders import Nominatim
import pandas as pd

st.set_page_config(page_title="RaceTrack Sketcher", layout="wide")
geolocator = Nominatim(user_agent="track_builder_app")

# --- Session State ---
if 'map_center' not in st.session_state:
    st.session_state.map_center = [40.7128, -74.0060]
if 'snapped_track' not in st.session_state:
    st.session_state.snapped_track = []
if 'distance' not in st.session_state:
    st.session_state.distance = 0

# --- Sidebar: Search & Suggestions ---
st.sidebar.title("📍 Location")
search_query = st.sidebar.text_input("Search (e.g. Monaco, Alps)")
if st.sidebar.button("Go") and search_query:
    loc = geolocator.geocode(search_query)
    if loc:
        st.session_state.map_center = [loc.latitude, loc.longitude]
        st.session_state.snapped_track = [] # Clear old track
        st.rerun()

st.sidebar.divider()
st.sidebar.subheader("Famous Circuits")
presets = {
    "Monaco GP": [43.7368, 7.4214],
    "Spa-Francorchamps": [50.4372, 5.9714],
    "Laguna Seca": [36.5841, -121.7530]
}
for name, coords in presets.items():
    if st.sidebar.button(name):
        st.session_state.map_center = coords
        st.session_state.snapped_track = []
        st.rerun()

# --- Main Logic ---
st.title("🏎️ Sketch-to-Track")
st.markdown("_Use the **Line Tool** (top left of map) to draw your track. Double-click to finish drawing._")

col_map, col_stats = st.columns([3, 1])

if "last_drawing_hash" not in st.session_state:
    st.session_state.last_drawing_hash = None

with col_map:
    # Initialize Map
    m = folium.Map(
        location=st.session_state.map_center, 
        zoom_start=15, 
        tiles="CartoDB dark_matter"
    )

    # Add Draw Plugin
    draw_plugin = Draw(
        draw_options={
            'polyline': True,
            'rectangle': False,
            'polygon': False,
            'circle': False,
            'marker': False,
            'circlemarker': False,
        },
        edit_options={'remove': True}
    )
    draw_plugin.add_to(m)

    
    # 1. Show the "Pro" track (Neon Green)
    if st.session_state.snapped_track:
        folium.PolyLine(
            st.session_state.snapped_track,
            color="#00FF00",
            weight=8,
            opacity=1.0,
            popup="Final Race Line"
        ).add_to(m)

    

    # Render Map
    # We listen for 'all_drawings' to capture the completed sketch
    print("listen for drawings...")
    map_data = st_folium(m, width="100%", height=650, key="draw_map")

    # --- Processing the Sketch ---
    # When the user finishes drawing a line, it appears in 'all_drawings'
    # (In app.py, inside the 'all_drawings' logic)
    if map_data.get("all_drawings"):
        print("getting last_drawing")
        last_drawing = map_data["all_drawings"][-1]
        draw_coords = last_drawing['geometry']['coordinates']
        draw_hash = str(draw_coords[-1])
        
        if draw_hash != st.session_state.last_drawing_hash:
            formatted_coords = [[c[1], c[0]] for c in draw_coords]
            
            print("starting race line calc")
            with st.spinner("Calculating Racing Line..."):
                # This now calls the updated engine with Spline Smoothing
                print("spline smoothing...")
                
                snapped, dist = match_points_to_roads(formatted_coords)
                print("match_points_to_roads returns:")
                print(snapped)
                
                
                print("checking distance...")
                print(dist)
                if dist > 0:
                    st.session_state.snapped_track = snapped
                    st.session_state.distance = dist
                    st.session_state.last_drawing_hash = draw_hash
                    st.rerun()
                    print("rerun returned")
                    
    # 2. Add the "Last Sketch" in a faint color so the user sees their intent
    # This makes the app feel responsive even if the snapping takes a second
    if map_data.get("all_drawings"):
        print("LAST SKETCH")
        last_sketch = map_data["all_drawings"][-1]['geometry']['coordinates']
        sketch_lat_lon = [[c[1], c[0]] for c in last_sketch]
        folium.PolyLine(
            sketch_lat_lon,
            color="#00FFFF",
            weight=2,
            dash_array='5, 10',
            opacity=0.5
        ).add_to(m)

with col_stats:
    st.header("📊 Track Analysis")
    if st.session_state.distance > 0:
        km = st.session_state.distance / 1000
        st.metric("Length", f"{km:.2f} km")
        
        st.subheader("Elevation Profile")
        elevs = get_elevation_data(st.session_state.snapped_track)
        st.area_chart(pd.DataFrame({"Height (m)": elevs}))
        
        st.divider()
        if st.button("🏁 Clear & Start Over"):
            st.session_state.snapped_track = []
            st.session_state.distance = 0
            st.rerun()
    else:
        st.info("Sketch a line on the map using the toolbar to see the race track generated.")