import streamlit as st

from pathlib import Path
from app_model.db import connect_database
from app_model.records import count_records, get_all_records, get_columns, search_records, load_csv
from app_model.session import require_login


st.set_page_config(page_title="Data", layout="wide")
require_login()

# setting up the background and display colours of page
st.markdown("""
<style>

/* Data page background */
.stApp {
    background:
        radial-gradient(ellipse at 15% 15%, rgba(20, 184, 166, 0.13), transparent 40%),
        radial-gradient(ellipse at 85% 80%, rgba(59, 130, 246, 0.10), transparent 40%),
        linear-gradient(135deg, #0B1120 0%, #0F172A 50%, #0B1120 100%);
    background-attachment: fixed;
}

</style>
""", unsafe_allow_html=True)

st.title("Data")
conn = connect_database()

# Load the CSV if the records table is empty.
csv_path = Path(__file__).resolve().parent.parent / "DATA" / "raw.csv"

try:
    total = count_records(conn)
except Exception:
    total = 0

if total == 0:
    if csv_path.exists():
        load_csv(conn, csv_path)
    else:
        st.error("The dataset file DATA/raw.csv could not be found.")
        st.stop()

df = get_all_records(conn)

# search
left, right = st.columns([1, 2])
search_column = left.selectbox("Search in column", get_columns(conn))
search_text = right.text_input("Contains")
if search_text:
    df = search_records(conn, search_column, search_text)

# slider for cases
low, high = float(df["cases"].min()), float(df["cases"].max())
if low == high:
    chosen = (low, high)
else:
    chosen = st.slider("cases range", low, high, (low, high))
df = df[df["cases"].between(*chosen)]

# sort
sort_column = st.selectbox("Sort by", df.columns)
largest_first = st.checkbox("Largest first", value=True)
df = df.sort_values(sort_column, ascending=not largest_first)


st.caption(f"Showing {len(df)} of {count_records(conn)} rows")
st.dataframe(df, hide_index=True)
conn.close()