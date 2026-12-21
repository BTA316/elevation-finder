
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

st.write("Choose how you want to enter your coordinates.")

input_method = st.selectbox(
    "Choose input method",
    [
        "Manual coordinates",
        "Upload Excel file",
        "Paste multiple coordinates"
    ]
)

# Manual coordinates
if input_method == "Manual coordinates":

    if "batch_count" not in st.session_state:
        st.session_state.batch_count = 1

    st.write("Enter each coordinate pair separately.")

    coordinate_values = []

    for i in range(st.session_state.batch_count):

        col1, col2 = st.columns(2)

        if coordinate_system == "SWEREF 99 TM":
            first_label = f"X{i + 1} (East)"
            second_label = f"Y{i + 1} (North)"
            first_default = 615750.0
            second_default = 6585378.0
            number_format = "%.3f"

        else:
            first_label = f"Latitude {i + 1}"
            second_label = f"Longitude {i + 1}"
            first_default = 59.39130195
            second_default = 17.03830164
            number_format = "%.8f"

        with col1:
            first_value = st.number_input(
                first_label,
                value=first_default,
                format=number_format,
                key=f"batch_first_{i}"
            )

        with col2:
            second_value = st.number_input(
                second_label,
                value=second_default,
                format=number_format,
                key=f"batch_second_{i}"
            )

        coordinate_values.append((first_value, second_value))

    if st.button("+ Add coordinate"):
        st.session_state.batch_count += 1
        st.rerun()

# Excel upload
elif input_method == "Upload Excel file":

    uploaded_file = st.file_uploader(
        "Upload Excel file",
        type=["xlsx"]
    )

    if uploaded_file is not None:

        try:
            excel_df = pd.read_excel(uploaded_file)

            st.write("Excel preview:")
            st.dataframe(excel_df.head(), use_container_width=True)

            if "X" in excel_df.columns and "Y" in excel_df.columns:
                coordinate_values = list(
                    zip(excel_df["X"], excel_df["Y"])
                )
            else:
                st.error("Excel file must contain columns named X and Y.")
                coordinate_values = []

        except Exception as e:
            st.error(f"Could not read Excel file: {e}")
            coordinate_values = []

# Paste multiple coordinates
else:

    if coordinate_system == "SWEREF 99 TM":
        first_label = "X coordinates (one per line)"
        second_label = "Y coordinates (one per line)"
        first_placeholder = "615761.858\n615761.963\n615758.329"
        second_placeholder = "6585396.675\n6585397.531\n6585395.672"
    else:
        first_label = "Latitude coordinates (one per line)"
        second_label = "Longitude coordinates (one per line)"
        first_placeholder = "59.39130195\n59.39128627"
        second_placeholder = "17.03830164\n17.03823670"

    col1, col2 = st.columns(2)

    with col1:
        first_text = st.text_area(
            first_label,
            placeholder=first_placeholder,
            height=180
        )

    with col2:
        second_text = st.text_area(
            second_label,
            placeholder=second_placeholder,
            height=180
        )

    coordinate_values = []

    try:
        first_values = [
            float(v.strip().replace(",", "."))
            for v in first_text.splitlines() if v.strip()
        ]

        second_values = [
            float(v.strip().replace(",", "."))
            for v in second_text.splitlines() if v.strip()
        ]

        if first_values or second_values:

            if len(first_values) != len(second_values):
                st.error("The number of X and Y coordinates must match.")

            else:
                coordinate_values = list(zip(first_values, second_values))

    except ValueError:
        st.error("Please enter valid numeric coordinates.")
        coordinate_values = []

# Calculate Batch Z
if st.button("Calculate Batch Z", use_container_width=True):

    results = []

    if not coordinate_values:
        st.warning("Please enter or upload coordinates.")

    else:
        for i, (first_value, second_value) in enumerate(coordinate_values, start=1):

            try:
                first_value = float(first_value)
                second_value = float(second_value)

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
                    "Point": i,
                    "X": round(x_value, 3),
                    "Y": round(y_value, 3),
                    "Z (m)": height
                })

            except (ValueError, TypeError):
                st.error(f"Invalid coordinates for point {i}.")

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
