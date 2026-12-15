
import streamlit as st
import rasterio
import numpy as np
import pandas as pd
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

# Calculate elevation for one coordinate
def get_height(x, y):

    left, bottom, right, top = ds.bounds

    if not (left <= x <= right and bottom <= y <= top):
        return None

    value = next(ds.sample([(x, y)]))[0]

    if np.ma.is_masked(value):
        return None

    value = float(value)

    if (ds.nodata is not None and value == ds.nodata) or not np.isfinite(value):
        return None

    return round(value, 3)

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

    value = get_height(x, y)

    if value is None:
        st.error("No valid elevation data found.")

    else:
        st.success("Elevation found!")

        st.metric(
            label="Z - Elevation",
            value=f"{value:.3f} m"
        )
        

# Batch Z
st.divider()
st.subheader("Batch Z - Multiple Points")

st.write("Enter multiple coordinate pairs below.")

if coordinate_system == "SWEREF 99 TM":
    st.caption("Enter one X, Y coordinate pair per line.")
else:
    st.caption("Enter one Latitude, Longitude coordinate pair per line.")

batch_coordinates = st.text_area(
    "Coordinates",
    placeholder="615761.858, 6585396.675\n615761.963, 6585397.531\n615758.329, 6585395.672",
    height=150
)

if st.button("Calculate Batch Z", use_container_width=True):

    results = []

    if not batch_coordinates.strip():
        st.warning("Please enter coordinates.")

    else:
        for line_number, line in enumerate(batch_coordinates.strip().split("\n"), start=1):

            if not line.strip():
                continue

            try:
                coordinates = line.replace(";", ",").split(",")

                if len(coordinates) != 2:
                    raise ValueError

                first_value, second_value = map(float, coordinates)

                if coordinate_system == "Google Maps":

                    converted_x, converted_y = transform(
                        "EPSG:4326",
                        ds.crs,
                        [second_value],
                        [first_value]
                    )

                    x_value = converted_x[0]
                    y_value = converted_y[0]

                else:
                    x_value = first_value
                    y_value = second_value

                height = get_height(x_value, y_value)

                results.append({
                    "Point": line_number,
                    "X": round(x_value, 3),
                    "Y": round(y_value, 3),
                    "Z (m)": height
                })

            except (ValueError, TypeError):
                st.error(f"Invalid coordinates on line {line_number}.")
                continue

        if results:
            df = pd.DataFrame(results)

            st.subheader("Batch Z Results")
            st.dataframe(df, use_container_width=True)

            csv = df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download results as CSV",
                data=csv,
                file_name="batch_elevation_results.csv",
                mime="text/csv"
            )



st.divider()
st.caption("Elevation data source: Lantmäteriet")
