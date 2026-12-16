import streamlit as st
import plotly.express as px

from app_model.db import connect_database
from app_model.records import get_all_records, load_csv, count_records
from app_model.session import require_login
from app_model.data_analyser import dataAnalyser
from pathlib import Path

## Question: Which country has the highest number of cases?

st.set_page_config(page_title="Dashboard", layout="wide")
require_login()

# setting up the background and display colours of page
st.markdown("""
<style>

/* Dashboard background */
.stApp {
    background:
        radial-gradient(ellipse at 15% 15%, rgba(20, 184, 166, 0.13), transparent 40%),
        radial-gradient(ellipse at 85% 80%, rgba(59, 130, 246, 0.10), transparent 40%),
        linear-gradient(135deg, #0B1120 0%, #0F172A 50%, #0B1120 100%);
    background-attachment: fixed;
}

</style>
""", unsafe_allow_html=True)


st.title("Dashboard")
conn = connect_database()

# Find the dataset and check whether records have been loaded.
csv_path = Path(__file__).resolve().parent.parent / "DATA" / "raw.csv"

try:
    total = count_records(conn)
except Exception:
    total = 0

if total == 0:
    if csv_path.exists():
        load_csv(conn, csv_path)
    else:
        st.error("DATA/raw.csv could not be found.")
        conn.close()
        st.stop()

df = get_all_records(conn)
conn.close()

if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

# choose what to look at
text_columns = list(df.select_dtypes(exclude="number").columns)
number_columns = [c for c in df.select_dtypes("number").columns if c != "row_id"]

category = st.sidebar.selectbox("Group by (text column)", text_columns)
value = st.sidebar.selectbox("Measure (number column)", number_columns)


# filter
choices = sorted(df[category].dropna().unique())
chosen = st.sidebar.multiselect(f"Show these {category} values", choices, default=choices)
df = df[df[category].isin(chosen)].dropna(subset=[value])

if df.empty:
    st.warning("No rows match these filters.")
    st.stop()

# headline numbers
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows", len(df))
c2.metric(f"Average {value}", round(df[value].mean(), 2))
c3.metric(f"Highest {value}", df[value].max())
c4.metric(f"Lowest {value}", df[value].min()) ## added another metric

# Calculations for data analysis
with st.form("Data Analyzer"):
    calculation = st.selectbox("Select Calculation", ["Highest Average", "Highest Total", "Lowest Average", "Lowest Total", "Highest", "Lowest"])
    this_statistic = st.selectbox("Select Statistic for Calculation", number_columns)
    this_category = st.selectbox("Select category for Calculation", text_columns)
    submitted = st.form_submit_button("Calculate")

if submitted:
    calculated = dataAnalyser(df) # creating an object
    selected_category, selected_value = calculated.calculate_by_category(this_category, this_statistic,
                                        calculation)

    if selected_category is not None:
        st.subheader("Analysis Result")
        if calculation == "Highest" or calculation == "Lowest":
            st.success(f"{selected_category} has the {calculation.lower()} {this_statistic} of {selected_value}")
        else:
            st.success(f"{selected_category} has the {calculation.lower()} {this_statistic} of {selected_value}")         
    else:
        st.warning("No results available for this selection.")


# Global COVID-19 map
st.subheader("Global COVID-19 Overview")

map_metric = st.selectbox("Select statistic", ["cases", "deaths", "recovered"])

map_df = df.copy()

# Standardise country names for the map
map_df["country"] = map_df["country"].replace({ "USA": "United States",
                                                "UK": "United Kingdom",
                                                "UAE": "United Arab Emirates" })
                                    
fig = px.choropleth(map_df,
                    locations="country",
                    locationmode="country names",
                    color=map_metric,
                    hover_name="country",
                    hover_data=["continent", "cases", "deaths", "recovered"],
                    color_continuous_scale="Teal",
                    title=f"COVID-19 {map_metric.title()} by Country" )

fig.update_layout(margin={"r": 0, "l": 0, "t": 50, "b": 0})

st.plotly_chart(fig, use_container_width=True)


# charts
left, right = st.columns(2)
left.subheader(f"Rows per {category}")
left.bar_chart(df[category].value_counts())
right.subheader(f"Average {value} per {category}")
right.bar_chart(df.groupby(category)[value].mean())

st.subheader(f"Every row: {value}")
st.line_chart(df[value].reset_index(drop=True))