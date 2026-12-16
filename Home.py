import streamlit as st

from app_model.db import connect_database
from app_model.schema import create_user_table
from app_model.session import init_session, log_in, log_out
from app_model.users import get_user, login_user, register_user, get_user_by_email, update_password
from app_model.otp import generate_otp, send_otp, resend_otp

from datetime import datetime, timedelta
import hmac

st.set_page_config(page_title="COVID-19 Data Insights", layout="wide")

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

# setting up the login state used across the app
init_session()

# keeping verification details between Streamlit reruns
st.session_state.setdefault("pending_registration", None)
st.session_state.setdefault("registration_otp", None)
st.session_state.setdefault("otp_expiry", None)
st.session_state.setdefault("otp_attempts", 0)

st.session_state.setdefault("pending_login", None)
st.session_state.setdefault("login_otp", None)
st.session_state.setdefault("login_otp_expiry", None)
st.session_state.setdefault("login_otp_attempts", 0)

st.session_state.setdefault("forgot_password_mode", False)
st.session_state.setdefault("pending_password_reset", None)
st.session_state.setdefault("password_reset_otp", None)
st.session_state.setdefault("password_reset_expiry", None)
st.session_state.setdefault("password_reset_attempts", 0)
st.session_state.setdefault("password_reset_verified", False)

st.session_state.setdefault("failed_login_attempts", 0)
st.session_state.setdefault("login_locked_until", None)

# refreshing the lockout message every second without rerunning the whole page
@st.fragment(run_every="1s") 

def show_login_countdown():
    """Displays a live countdown until the login lockout expires."""

    locked_until = st.session_state["login_locked_until"]

    if locked_until:
        remaining = int((locked_until - datetime.now()).total_seconds()) # calculating remaining time

        if remaining > 0:
            minutes, seconds = divmod(remaining, 60)

            # displaying countdown as a warning
            st.warning(f"Login temporarily locked. "
                       f"Try again in {minutes:02d}:{seconds:02d}") 

        else:
            # reseting login_locked_intil session state and failed_login_attempts after countdown reaches 0
            st.session_state["login_locked_until"] = None 
            st.session_state["failed_login_attempts"] = 0

            st.success("Your login lockout has expired. You can try again")
            st.rerun()

conn = connect_database()
create_user_table(conn)

st.title("COVID-19 Data Insights")
st.caption("A Deep Dive into COVID-19: Trends, Statistics and Discoveries.")

st.divider()

# displaying the account welcome screen to logged in users
if st.session_state["logged_in"]:

    st.markdown(f"### Welcome Back, {st.session_state['username']}")
    st.write("You are successfully logged in.")
    st.info(
        "Use the navigation menu on the left to access "
        "Data, Dashboard and Manage."
    )

    if st.button("Log out"):
        log_out()
        st.rerun()
else:
    # displaying the account welcome screen to non-logged int users
    st.markdown("### Welcome")
    st.write("Log in to access your account or register to get started.")

    login_tab, register_tab = st.tabs(["Log in", "Register"])

    # handling login, password recovery and email verification
    with login_tab:
        if st.session_state["pending_login"] is None:

            if st.session_state["login_locked_until"]:
                show_login_countdown()
        
            st.caption("Enter your details to access your account.")

            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)


            if st.button("Forgot password?", key="forgot_password_button"):
                st.session_state["forgot_password_mode"] = True
                st.rerun()

            # verifying the user's email before allowing a password reset
            if st.session_state["forgot_password_mode"]:
                st.subheader("Forgot Password")

                username = st.text_input("Enter your username", key="forgot_username")
                if st.button("Send verification code", key="send_reset_otp"):
                    user = get_user(conn, username.strip())

                    if user and user[4]:
                        email = user[4] 
                        otp = generate_otp()

                        st.session_state["pending_password_reset"] = username.strip()
                        st.session_state["password_reset_otp"] = otp
                        st.session_state["password_reset_expiry"] = datetime.now() + timedelta(minutes=5)
                        st.session_state["password_reset_attempts"] = 0

                        try:
                            send_otp(email, otp)
                            st.success("A verification code has been sent to your registered email.")
                        except Exception:
                            st.error("Unable to send the verification code. Please try again.")

                    else:
                        st.error("Account not found or no registered email address.")

                if st.session_state["pending_password_reset"]:
                    st.write("Enter the verification code sent to your email.")
                    entered_otp = st.text_input("Verification code", max_chars=6, key="reset_otp_input")

                    if st.button("Verify code", key="verify_reset_otp"):
                        if datetime.now() > st.session_state["password_reset_expiry"]:
                            st.error("Your verification code has expired. Please request a new one.")

                        elif st.session_state["password_reset_attempts"] >= 5:
                            st.error("Too many incorrect attempts. Please request a new code.")

                        else:
                            st.session_state["password_reset_attempts"] += 1

                            if hmac.compare_digest(
                                entered_otp,
                                st.session_state["password_reset_otp"]
                            ):
                                st.session_state["password_reset_verified"] = True
                                st.success("Email verified successfully")

                            else:
                                st.error("Incorrect verification code.")

                if st.session_state["password_reset_verified"]:
                    st.subheader("Create a new password")
                    new_password = st.text_input("New password", type="password", key="new_reset_password")
                    confirm_password = st.text_input("Confirm new password", type="password", key="confirm_reset_password") 

                    if st.button("Reset password", key="reset_password_button"):

                        if new_password != confirm_password:
                            st.error("Passwords do not match.")

                        elif (
                            len(new_password) < 8
                            or not any(c.isupper() for c in new_password)
                            or not any(c.islower() for c in new_password)
                            or not any(c.isdigit() for c in new_password)
                            or not any(c in "!@#$%^&*()_+-=" for c in new_password)
                            or " " in new_password
                        ):
                            st.error(
                                "Password must contain at least 8 characters, "
                                "an uppercase letter, a lowercase letter, a number "
                                "and a special character. Spaces are not allowed."
                            )

                        else:
                            username = st.session_state["pending_password_reset"]

                            update_password(conn, username, new_password)

                            st.success("Password updated successfully. You can now log in.")

                            st.session_state["forgot_password_mode"] = False
                            st.session_state["pending_password_reset"] = None
                            st.session_state["password_reset_otp"] = None
                            st.session_state["password_reset_expiry"] = None
                            st.session_state["password_reset_attempts"] = 0
                            st.session_state["password_reset_verified"] = False

                            st.rerun()

                    if st.button("Back to Login", key="back_to_login"):

                        st.session_state["forgot_password_mode"] = False
                        st.session_state["pending_password_reset"] = None
                        st.session_state["password_reset_otp"] = None
                        st.session_state["password_reset_expiry"] = None
                        st.session_state["password_reset_attempts"] = 0
                        st.session_state["password_reset_verified"] = False

                        st.rerun()

            # checking the password first then sending an email verification code
            if submitted:

                # checking whether the user is locked out
                if (not st.session_state["login_locked_until"]
                    and (not username.strip() or not password)
                ):
                    st.warning("Please enter both your username and password.")

                elif not st.session_state["login_locked_until"]:
                    ok, message = login_user(conn, username, password)

                    if ok:
                        # reseting failed attempts and locked session state after correct password
                        st.session_state["failed_login_attempts"] = 0
                        st.session_state["login_locked_until"] = None

                        user = get_user(conn, username.strip())

                        if not user[4]:
                            st.warning(
                                "This account has no email address. "
                                "Please contact the administrator."
                            )
                        else:
                            otp = generate_otp()

                            try:
                                send_otp(user[4], otp)

                                st.session_state["pending_login"] = {"username": user[1], "role": user[3]}
                                st.session_state["login_otp"] = otp
                                st.session_state["login_otp_expiry"] = (datetime.now() + timedelta(minutes=5))
                                st.session_state["login_otp_attempts"] = 0

                                st.success("Verification code sent to your email")
                                conn.close()
                                st.rerun()

                            except Exception:
                                st.error("Unable to send the verification email. "
                                         "Please try again.")

                    else:
                        # incrementing count for number of failed login attempts
                        st.session_state["failed_login_attempts"] += 1

                        if st.session_state["failed_login_attempts"] >= 3:
                            st.session_state["login_locked_until"] = (datetime.now() + timedelta(minutes=5))
                            
                        else:
                            remaining = 3 - st.session_state["failed_login_attempts"]
                            st.error(f"{message} You have {remaining} attempts remaining.")


        else:
            # complete login only after the emailed code is verified
            st.caption("Enter the six-digit verification code sent to your email.")

            with st.form("login_otp_form"):
                entered_otp = st.text_input("Verification code", max_chars=6, placeholder="Enter your six-digit code")
                verify = st.form_submit_button("Verify and log in", type="primary", use_container_width=True)

            if verify:

                # checking whether login otp has expired
                if datetime.now() > st.session_state["login_otp_expiry"]:

                    st.session_state["pending_login"] = None
                    st.session_state["login_otp"] = None
                    st.session_state["login_otp_expiry"] = None
                    st.session_state["login_otp_attempts"] = 0
                    st.error("Your verification code has expired. Please log in again.")

                elif hmac.compare_digest(
                    entered_otp.strip(),
                    st.session_state["login_otp"]
                ):
                    details = st.session_state["pending_login"]
                    log_in(details["username"], details["role"])

                    st.session_state["pending_login"] = None
                    st.session_state["login_otp"] = None
                    st.session_state["login_otp_expiry"] = None
                    st.session_state["login_otp_attempts"] = 0

                    st.success("Login successful. Welcome back.")

                    conn.close()
                    st.rerun()

                else:
                    # incrementing number of failed login attempts
                    st.session_state["login_otp_attempts"] += 1

                    if st.session_state["login_otp_attempts"] >= 5:

                        st.session_state["pending_login"] = None
                        st.session_state["login_otp"] = None
                        st.session_state["login_otp_expiry"] = None
                        st.session_state["login_otp_attempts"] = 0

                        st.error("Too many incorrect attempts. Please log in again.")

                    else:
                        remaining = (5 - st.session_state["login_otp_attempts"])

                        st.error(
                            f"Incorrect verification code. "
                            f"You have {remaining} attempts remaining."
                        )

            if st.button("Resend verification code", key="resend_login_otp"):
                details = st.session_state["pending_login"]

                try:
                    user = get_user(conn, details["username"])
                    new_otp = resend_otp(user[4])

                    st.session_state["login_otp"] = new_otp
                    st.session_state["login_otp_expiry"] = (datetime.now() + timedelta(minutes=5))
                    st.session_state["login_otp_attempts"] = 0

                    st.success("A new verification code has been sent")

                except Exception:
                    st.error("Unable to resend the verification email. Please try again.")

    # collecting new account details and verifying the email before registration        
    with register_tab:
        if st.session_state["pending_registration"] is None:

            st.caption("Fill in the details below to register.")

            with st.form("register_form"):
                first_name = st.text_input("First Name", placeholder="Enter your first name") 
                last_name = st.text_input("Last Name", placeholder="Enter your last name") 
                email = st.text_input("Email Address", placeholder="Enter your email address")
                new_name = st.text_input("Username", placeholder="Choose a username")
                new_password = st.text_input("Password", type="password", placeholder="Create a password")
                st.caption("""
                            Your password must contain:
                            - At least 8 characters
                            - At least one uppercase letter (A-Z)
                            - At least one lowercase letter (a-z)
                            - At least one number (0-9)
                            - At least one special character (@, #, !, etc.)
                            - No spaces
                            """)
                confirm = st.text_input("Confirm password", type="password", placeholder="Enter your password again")
                registered = st.form_submit_button("Register", type="primary", use_container_width=True)

            # checking the submitted details before sending a registration code
            if registered:

                if not first_name.strip() or not last_name.strip():
                    st.warning("Please enter your first and last name.")

                if new_password != confirm:
                    st.error("The two passwords do not match, Please try again")

                elif not new_name.strip():
                    st.warning("Please choose a username.")

                elif not email.strip() or "@" not in email or "." not in email.split("@")[-1]:
                        st.warning("Please enter a valid email address.")

                elif not new_password:
                    st.warning("Please create a password.")

                elif len(new_password) < 8:
                    st.warning("Password must be at least 8 characters long.")

                elif not any(char.isupper() for char in new_password):
                    st.warning("Password must contain at least one uppercase letter.")

                elif not any(char.islower() for char in new_password):
                    st.warning("Password must contain at least one lowercase letter.")

                elif not any(char.isdigit() for char in new_password):
                    st.warning("Password must contain at least one number.")

                elif " " in new_password:
                    st.warning("Password must not contain spaces.")

                elif not any(char in "!@#$%^&*()_+-=" for char in new_password):
                    st.warning("Password must contain at least one special character.")

                elif get_user(conn, new_name.strip()) is not None:
                    st.error("That username is already taken.")

                elif get_user_by_email(conn, email.strip().lower()) is not None:
                    st.error("That email address is already registered.")

                else :
                    otp = generate_otp()
                    try:
                        send_otp(email.strip(), otp)

                        st.session_state["pending_registration"] = {
                            "first_name": first_name.strip(),
                            "last_name": last_name.strip(),
                            "username": new_name.strip(),
                            "password": new_password,
                            "email": email.strip().lower()
                        }

                        st.session_state["registration_otp"] = otp
                        st.session_state["otp_expiry"] = (datetime.now() + timedelta(minutes=5))
                        st.session_state["otp_attempts"] = 0

                        st.success("Verification code sent to your email")

                        conn.close()
                        st.rerun()

                    except Exception:
                        st.error("Unable to send the verification email. "
                                 "Please check your email configuration.")

        else:
            # creating the account after the registration code is confirmed
            st.caption("Enter the six-digit verification code sent to your email.")

            with st.form("registration_otp_form"):
                entered_otp = st.text_input("Verification code", max_chars=6, placeholder="Enter your six-digit code")
                verify = st.form_submit_button("Verify email", type="primary", use_container_width=True)

            if verify:
                if datetime.now() > st.session_state["otp_expiry"]:
                    st.session_state["pending_registration"] = None
                    st.session_state["registration_otp"] = None
                    st.session_state["otp_expiry"] = None
                    st.session_state["otp_attempts"] = 0

                    st.error("Your verification code has expired. Please register again.")

                elif hmac.compare_digest(
                    entered_otp.strip(),
                    st.session_state["registration_otp"]
                ):
                    details = st.session_state["pending_registration"]
                    
                    ok, message = register_user(
                                conn,
                                details["username"],
                                details["password"],
                                details["email"],
                                details["first_name"],
                                details["last_name"]
                            )

                    if ok:
                        st.session_state["pending_registration"] = None
                        st.session_state["registration_otp"] = None
                        st.session_state["otp_expiry"] = None
                        st.session_state["otp_attempts"] = 0

                        st.success("Email verified. Account created successfully.")
                        st.info("You can now switch to the Log in tab.")

                    else:
                        st.error(message)

                else:
                    # incrementing number of failed otp attempts
                    st.session_state["otp_attempts"] += 1

                    if st.session_state["otp_attempts"] >= 5:
                        st.session_state["pending_registration"] = None
                        st.session_state["registration_otp"] = None
                        st.session_state["otp_expiry"] = None
                        st.session_state["otp_attempts"] = 0

                        st.error("Too many incorrect attempts. Please register again.")

                    else:
                        remaining = 5 - st.session_state["otp_attempts"]
                        st.error(
                            f"Incorrect verification code. "
                            f"You have {remaining} attempts remaining."
                        )

            if st.button("Resend verification code", key="resend_registration_otp"):
                details = st.session_state["pending_registration"]

                try:
                    new_otp = resend_otp(details["email"])

                    st.session_state["registration_otp"] = new_otp
                    st.session_state["otp_expiry"] = (datetime.now() + timedelta(minutes=5))
                    st.session_state["otp_attempts"] = 0

                    st.success("A new verification code has been sent.")

                except Exception:
                    st.error("Unable to resend the verification email. Please try again.")        

            
conn.close()