import streamlit as st
import pandas as pd
import joblib
import os

# ----------------------------
# Page config
# ----------------------------
st.set_page_config(page_title="Flight Price Predictor", page_icon="✈️", layout="centered")
st.title("✈️ Flight Price Prediction App")
st.write("Enter flight details to predict the ticket price.")

# ----------------------------
# Load model
# ----------------------------
MODEL_PATH = "best_model.pkl"

if not os.path.exists(MODEL_PATH):
    st.error(f"Model file not found: {MODEL_PATH}")
    st.stop()

try:
    model = joblib.load(MODEL_PATH)
except Exception as e:
    st.error(f"Error loading model: {e}")
    st.stop()

# ----------------------------
# Safe defaults for dropdowns
# Change these if your dataset used other values
# ----------------------------
airline_options = [
    "Air Canada",
    "WestJet",
    "Porter Airlines",
    "Air Transat",
    "Flair Airlines",
    "Sunwing"
]

source_options = ["YOW", "YUL", "YYZ", "YVR", "YYC", "YHZ", "YEG", "YWG"]
destination_options = ["YOW", "YUL", "YYZ", "YVR", "YYC", "YHZ", "YEG", "YWG"]
stop_options = ["non-stop", "1 stop", "2 stops", "3 stops", "4 stops"]

# ----------------------------
# User inputs
# ----------------------------
airline = st.selectbox("Airline", airline_options)
source = st.selectbox("Source", source_options, index=0)
destination = st.selectbox("Destination", destination_options, index=1)

journey_day = st.number_input("Journey Day", min_value=1, max_value=31, value=15, step=1)
journey_month = st.number_input("Journey Month", min_value=1, max_value=12, value=4, step=1)

dep_hour = st.number_input("Departure Hour", min_value=0, max_value=23, value=10, step=1)
dep_minute = st.number_input("Departure Minute", min_value=0, max_value=59, value=30, step=1)

arrival_hour = st.number_input("Arrival Hour", min_value=0, max_value=23, value=12, step=1)
arrival_minute = st.number_input("Arrival Minute", min_value=0, max_value=59, value=15, step=1)

duration_minutes = st.number_input("Duration (minutes)", min_value=1, max_value=5000, value=120, step=1)
total_stops_text = st.selectbox("Total Stops", stop_options)

# Optional route text
route = st.text_input("Route", value=f"{source} → {destination}")

# ----------------------------
# Helper functions
# ----------------------------
def stops_to_number(stops_text: str) -> int:
    mapping = {
        "non-stop": 0,
        "1 stop": 1,
        "2 stops": 2,
        "3 stops": 3,
        "4 stops": 4,
    }
    return mapping.get(stops_text, 0)

def build_input_dataframe():
    """
    Build a raw input row using multiple possible training column names.
    Then later we keep only what the model expects.
    """
    total_stops_num = stops_to_number(total_stops_text)

    raw = {
        # categorical/raw columns
        "Airline": airline,
        "Source": source,
        "Destination": destination,
        "Route": route,
        "Total_Stops": total_stops_text,
        "Additional_Info": "No info",

        # numeric engineered-style columns
        "Journey_Day": float(journey_day),
        "Journey_Month": float(journey_month),

        "Dep_Time_hour": float(dep_hour),
        "Dep_Time_minute": float(dep_minute),

        "Arrival_Time_hour": float(arrival_hour),
        "Arrival_Time_minute": float(arrival_minute),

        "Duration_minutes": float(duration_minutes),
        "Total_Stops_num": float(total_stops_num),

        # backup names in case your old training used these
        "Dep_Hour": float(dep_hour),
        "Dep_Min": float(dep_minute),
        "Arrival_Hour": float(arrival_hour),
        "Arrival_Min": float(arrival_minute),
    }

    return pd.DataFrame([raw])

def align_to_model_features(df: pd.DataFrame, model):
    """
    Make dataframe exactly match model.feature_names_in_
    """
    if not hasattr(model, "feature_names_in_"):
        return df

    expected_cols = list(model.feature_names_in_)

    # Add any missing expected columns
    for col in expected_cols:
        if col not in df.columns:
            # try sensible defaults
            if col in ["Airline", "Source", "Destination", "Route", "Additional_Info", "Total_Stops"]:
                df[col] = ""
            else:
                df[col] = 0

    # Keep only expected columns in exact order
    df = df[expected_cols]
    return df

# ----------------------------
# Prediction
# ----------------------------
if st.button("Predict Price"):
    try:
        input_data = build_input_dataframe()
        aligned_input = align_to_model_features(input_data, model)

        prediction = model.predict(aligned_input)[0]

        st.success(f"Predicted Price: ${float(prediction):,.2f}")

        with st.expander("Show model input used"):
            st.write("Expected model columns:")
            if hasattr(model, "feature_names_in_"):
                st.write(list(model.feature_names_in_))
            else:
                st.write("This model does not expose feature_names_in_")

            st.write("Final input row sent to model:")
            st.dataframe(aligned_input)

    except Exception as e:
        st.error(f"Prediction failed: {e}")

        st.write("Debug info:")
        if hasattr(model, "feature_names_in_"):
            st.write("Model expects these columns:")
            st.write(list(model.feature_names_in_))

        try:
            temp_input = build_input_dataframe()
            st.write("Columns currently created by app:")
            st.write(list(temp_input.columns))
            st.dataframe(temp_input)
        except Exception as inner_e:
            st.write(f"Could not build debug input: {inner_e}")