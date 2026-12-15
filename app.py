
import streamlit as st
import rasterio
import numpy as np
from rasterio.warp import transform
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Elevation Finder",
    page_icon="🌍",
    layout="centered"
)

# Page design
st.title("🌍 Elevation Finder")
st.write("Find ground elevation using X and Y coordinates.")
st.caption("Available area: Strängnäs, Sweden")

st.divider()

# GeoTIFF location
TIF_PATH = (
    Path(__file__).parent
    / "MAP"
    / "Strangnas_compressed.tif"
)

# Load elevation data
@st.cache_resource
def load_raster():
    return rasterio.open(TIF_PATH)

# Check that the file exists
if not TIF_PATH.exists():
    st.error("Elevation data file not found.")
    st.stop()

ds = load_raster()
st.write("Raster coordinate system:", ds.crs)

# Coordinate system selection
st.subheader("Enter coordinates")

coordinate_system = st.selectbox(
    "Choose coordinate system",
    ["SWEREF 99 TM", "Google Maps"]
)

if coordinate_system == "SWEREF 99 TM":

    x = st.number_input(
        "X coordinate (East)",
        value=615750.0,
        format="%.3f"
    )

    y = st.number_input(
        "Y coordinate (North)",
        value=6585378.0,
        format="%.3f"
    )

else:

    latitude = st.number_input(
        "Latitude",
        value=59.39130195,
        format="%.8f"
    )

    longitude = st.number_input(
        "Longitude",
        value=17.03830164,
        format="%.8f"
    )
    
    x, y = transform(
        "EPSG:4326",
        ds.crs,
        [longitude],
        [latitude]
    )
    
    x = x[0]
    y = y[0]

    st.info(
        f"SWEREF 99 TM: X = {x:.3f}, Y = {y:.3f}"
    )

# Calculate elevation
if st.button("Find Elevation", use_container_width=True):

    left, bottom, right, top = ds.bounds

    if not (left <= x <= right and bottom <= y <= top):
        st.error("Coordinates are outside the available area.")

    else:
        value = next(ds.sample([(x, y)]))[0]

        if np.ma.is_masked(value):
            st.error("No elevation data found.")

        else:
            value = float(value)

            if (ds.nodata is not None and value == ds.nodata) or not np.isfinite(value):
                st.error("No valid elevation data found.")

            else:
                st.success("Elevation found!")
                st.metric(
                    label="Z - Elevation",
                    value=f"{round(value, 3):.3f} m"
                )

st.divider()
st.caption("Elevation data source: Lantmäteriet")
