import streamlit as st
from streamlit_folium import st_folium
import folium
from engine import match_points_to_roads, get_elevation_data
from geopy.geocoders import Nominatim
import pandas as pd

st.set_page_config(page_title="RaceTrack Builder Pro", layout="wide")
geolocator = Nominatim(user_agent="track_builder_app")

# 1. Session State Initialization
if 'map_center' not in st.session_state:
    st.session_state.map_center = [40.7128, -74.0060] # NYC Default
if 'raw_points' not in st.session_state:
    st.session_state.raw_points = []
if 'snapped_track' not in st.session_state:
    st.session_state.snapped_track = []
if 'distance' not in st.session_state:
    st.session_state.distance = 0

# 2. Sidebar Search & Suggestions
st.sidebar.title("📍 Navigation")
search_query = st.sidebar.text_input("Search Location (e.g. Monaco, Tokyo)")

if st.sidebar.button("Go to Location") and search_query:
    location = geolocator.geocode(search_query)
    if location:
        st.session_state.map_center = [location.latitude, location.longitude]
        st.rerun()

st.sidebar.divider()
st.sidebar.subheader("Suggestions")
suggestions = {
    "Monte Carlo": [43.7384, 7.4246],
    "Nürburgring": [50.3341, 6.9427],
    "Shibuya, Tokyo": [35.6580, 139.7016],
    "San Francisco Hills": [37.7749, -122.4194]
}

for name, coords in suggestions.items():
    if st.sidebar.button(name):
        st.session_state.map_center = coords
        st.session_state.raw_points = [] # Clear track for new location
        st.session_state.snapped_track = []
        st.rerun()

st.sidebar.divider()
if st.sidebar.button("🗑️ Reset Track"):
    st.session_state.raw_points = []
    st.session_state.snapped_track = []
    st.rerun()

# 3. Main Layout
st.title("🏎️ Geo-Race Track Builder")
col_map, col_stats = st.columns([3, 1])

with col_map:
    # Build Map
    m = folium.Map(
        location=st.session_state.map_center, 
        zoom_start=15, 
        tiles="CartoDB dark_matter"
    )

    # Highlight Raw Clicks (the 'dots') so user sees where they 'squiggled'
    for pt in st.session_state.raw_points:
        folium.CircleMarker(pt, radius=2, color="cyan").add_to(m)

    # Draw Snapped Road Track
    if len(st.session_state.snapped_track) > 1:
        folium.PolyLine(
            st.session_state.snapped_track, 
            color="#00FF00", 
            weight=6, 
            opacity=0.9,
            tooltip="Race Line"
        ).add_to(m)

    # IMPORTANT: Use the center from session state
    map_output = st_folium(
        m, 
        center=st.session_state.map_center,
        width="100%", 
        height=600,
        key="main_map"
    )

    # Click Handling
    if map_output.get("last_clicked"):
        new_pt = (map_output["last_clicked"]["lat"], map_output["last_clicked"]["lng"])
        
        # Add point if it's new
        if not st.session_state.raw_points or new_pt != st.session_state.raw_points[-1]:
            st.session_state.raw_points.append(new_pt)
            
            # Use MATCHING instead of ROUTING for a smoother 'squiggle' feel
            if len(st.session_state.raw_points) > 1:
                with st.spinner("Smoothing track to roads..."):
                    path, dist = match_points_to_roads(st.session_state.raw_points)
                    st.session_state.snapped_track = path
                    st.session_state.distance = dist
            st.rerun()

with col_stats:
    st.header("Circuit Data")
    st.metric("Total Length", f"{st.session_state.distance / 1000:.2f} KM")
    
    if len(st.session_state.snapped_track) > 2:
        st.subheader("Altitude Profile")
        elevs = get_elevation_data(st.session_state.snapped_track)
        if elevs:
            st.area_chart(pd.DataFrame({"Meters": elevs}))
        
        st.divider()
        avg_speed = 150 # km/h
        est_time = (st.session_state.distance / 1000) / avg_speed * 60
        st.write(f"⏱️ **Est. Lap Time:** {int(est_time)}m {int((est_time%1)*60)}s")
        st.caption("Based on 150km/h avg speed")
    else:
        st.info("💡 **Pro Tip:** Click rapidly in a line to 'draw' a squiggle. The app will snap the whole shape to the best road fit.")