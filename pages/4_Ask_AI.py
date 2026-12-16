import os

import streamlit as st

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.db import connect_database
from app_model.records import get_all_records, count_records, load_csv
from app_model.session import require_login
from pathlib import Path

st.set_page_config(page_title="Ask AI", layout="wide")
require_login()


def find_api_key():
    """Look in an environment variable first, then in .streamlit/secrets.toml."""
    key = os.environ.get("AI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["AI_API_KEY"]
    except Exception:          # no secrets file, or no such key
        return None


st.title("Ask AI about your data")
st.caption(f"Provider: {AI_PROVIDER}")

# without a key, show setup steps and stop the page
api_key = find_api_key()
if not api_key:
    st.info(
        "This page needs an API key.\n\n"
        "1. Get a free key at console.groq.com (or use an OpenAI key).\n"
        "2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.\n"
        "3. Paste your key in it, then restart the app."
    )
    st.stop()

conn = connect_database()

# Find the dataset and check whether records have been loaded.
csv_path = Path(__file__).resolve().parent.parent / "DATA" / "raw.csv"

try:
    total = count_records(conn)
except Exception:
    total = 0

# fill database from csv file if it is empty, show error and stop if there is no csv file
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
    st.info("The database is empty. Run `python load_data.py` first.")
    st.stop()

# keeping the chat history in the session
if "chat" not in st.session_state:
    st.session_state["chat"] = []

# showing all earlier messages
for message in st.session_state["chat"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask a question about the data")
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.spinner("Thinking..."):
        answer = ask_ai(question, df, api_key, st.session_state["chat"])
    with st.chat_message("assistant"):
        st.write(answer)
    st.session_state["chat"] += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]

if st.session_state["chat"] and st.button("Clear chat"):
    st.session_state["chat"] = []
    st.rerun()