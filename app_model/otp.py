import streamlit as st
import smtplib
import secrets
from email.message import EmailMessage


def generate_otp():
    """Creates a random 6-digit verification code"""
    return str(secrets.randbelow(900000) + 100000)


def send_otp(receiver_email, otp):
    """Sends the otp to the user's email through gmail"""

    # storing email details in Stremlit's secrets
    sender_email = st.secrets["EMAIL_ADDRESS"]
    app_password = st.secrets["EMAIL_APP_PASSWORD"]

    message = EmailMessage()
    message["Subject"] = "COVID-19 Data Insights - Email Verification"
    message["From"] = f"COVID-19 Data Insights <{sender_email}>"
    message["To"] = receiver_email

    message.set_content(f"""
Hello,

Thank you for registering with COVID-19 Data Insights!

To verify your email address, please enter the
following verification code:

{otp}

This code expires in 5 minutes.

If you did not request this verification code,
you can safely ignore this email.

""")

    # Connecting to Gmail, switching to an encrypted connection, then sending the email
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(sender_email, app_password)
        server.send_message(message)


def resend_otp(receiver_email):
    """Generates and sends a new six-digit OTP to the specified email address"""
    otp = generate_otp()
    send_otp(receiver_email, otp)

    return otp

