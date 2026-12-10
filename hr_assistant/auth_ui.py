"""Streamlit authentication interface."""

import uuid
import time
import math

import streamlit as st

from hr_assistant import config
from hr_assistant.auth import (
    verify_credentials,
    is_auth_configured,
)


def require_login():
    """Require authentication before accessing the application."""

    if not is_auth_configured():
        st.error("Authentication is not configured.")
        st.info("Run: python -m hr_assistant.setup_auth")
        st.stop()

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if "failed_attempts" not in st.session_state:
        st.session_state.failed_attempts = 0

    if "locked_until" not in st.session_state:
        st.session_state.locked_until = 0.0

    if st.session_state.authenticated:
        return

    st.title("HR Policy Assistant")
    st.subheader("Secure Login")

    st.caption(
        "Please sign in to access the HR assistant."
    )

    # Check temporary lockout
    current_time = time.monotonic()

    if current_time < st.session_state.locked_until:

        remaining = math.ceil(
            st.session_state.locked_until - current_time
        )

        st.error(
            f"Too many failed login attempts. "
            f"Try again in {remaining} seconds."
        )

        st.button("Check again")
        st.stop()

    # Reset counters after lockout expires
    if st.session_state.locked_until > 0:
        st.session_state.failed_attempts = 0
        st.session_state.locked_until = 0.0

    with st.form("login_form", clear_on_submit=True):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if submitted:

        if verify_credentials(username, password):

            st.session_state.authenticated = True
            st.session_state.auth_username = username

            st.session_state.failed_attempts = 0
            st.session_state.locked_until = 0.0

            # Initialize a fresh conversation
            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.messages = []

            st.rerun()

        else:

            st.session_state.failed_attempts += 1

            remaining_attempts = (
                config.AUTH_MAX_LOGIN_ATTEMPTS
                - st.session_state.failed_attempts
            )

            if remaining_attempts <= 0:

                st.session_state.locked_until = (
                    time.monotonic()
                    + config.AUTH_LOCKOUT_SECONDS
                )

                st.rerun()

            else:

                st.error(
                    "Invalid username or password. "
                    f"Attempts remaining: {remaining_attempts}"
                )

    st.stop()


def logout():
    """End the current authenticated session."""

    st.session_state.authenticated = False

    st.session_state.pop("auth_username", None)
    st.session_state.pop("thread_id", None)
    st.session_state.pop("messages", None)

    st.session_state.failed_attempts = 0
    st.session_state.locked_until = 0.0

    st.rerun()