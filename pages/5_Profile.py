
import streamlit as st

from app_model.db import connect_database
from app_model.users import get_user
from app_model.user_manager import UserManager
from app_model.session import require_login
from app_model.schema import create_user_table
from app_model.records import get_all_records, count_records, load_csv
from pathlib import Path


# Page configuration
st.set_page_config(page_title="My Profile", layout="wide")
require_login()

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

create_user_table(conn)
username = st.session_state["username"]

user_manager = UserManager(conn)
user = get_user(conn, username)

# Profile page styling
st.markdown("""
    <style>
        .profile-card {
            background: linear-gradient(135deg, #151F32, #0B1120);
            padding: 30px;
            border-radius: 15px;
            border: 1px solid #14B8A6;
            margin-top: 20px;
        }
        .profile-label {
            color: #94A3B8;
            font-size: 14px;
        }
        .profile-value {
            color: #E2E8F0;
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 20px;
        }
    </style>
""", unsafe_allow_html=True)

st.title("My Profile")
st.caption("View and manage your account information.")

if user:
    st.subheader("Account Information")
    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.caption("First Name")
        st.info(user[5] or "Not provided")

        st.caption("Username")
        st.info(user[1])

    with col2:
        st.caption("Last Name")
        st.info(user[6] or "Not provided")

        st.caption("Email Address")
        st.info(user[4] or "Not provided")

        st.divider()

    # Update email address
    st.subheader("Update Email Address")

    with st.form("update_email_form"):
        new_email = st.text_input(
            "New email address",
            value=user[4] or ""
        )

        email_submit = st.form_submit_button("Update Email")

        if email_submit:
            success, message = user_manager.update_email(
                username, new_email
            )

            if success:
                st.success(message)
                user = get_user(conn, username)
            else:
                st.error(message)

    st.divider()

    # Change account password
    st.subheader("Change Password")

    with st.form("change_password_form"):
        current_password = st.text_input(
            "Current password",
            type="password"
        )

        new_password = st.text_input(
            "New password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm new password",
            type="password"
        )

        password_submit = st.form_submit_button("Change Password")

        if password_submit:
            if not current_password or not new_password or not confirm_password:
                st.error("Please complete all password fields.")

            elif new_password != confirm_password:
                st.error("The new passwords do not match.")

            else:
                success, message = user_manager.change_password(
                    username, current_password, new_password
                )

                if success:
                    st.success(message)
                else:
                    st.error(message)

else:
    st.error("Unable to retrieve your profile information.")

conn.close()
