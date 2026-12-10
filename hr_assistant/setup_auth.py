"""Configure local authentication credentials."""

from getpass import getpass, GetPassWarning
from pathlib import Path
import warnings

from dotenv import set_key

from hr_assistant.auth import generate_salt, hash_password


def setup_auth():

    env_path = Path(".env")

    if not env_path.is_file():
        raise FileNotFoundError(".env file not found.")

    print("HR RAG Assistant - Authentication Setup")
    print("-" * 45)

    username = input("Enter username [admin]: ").strip()

    if not username:
        username = "admin"

    warnings.simplefilter("error", GetPassWarning)

    password = getpass("Enter password: ")
    confirm_password = getpass("Confirm password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    salt = generate_salt()

    password_hash = hash_password(password, salt)

    credentials = {
        "AUTH_USERNAME": username,
        "AUTH_PASSWORD_SALT": salt,
        "AUTH_PASSWORD_HASH": password_hash,
    }

    for key, value in credentials.items():

        success, _, _ = set_key(
            str(env_path),
            key,
            value
        )

        if not success:
            raise RuntimeError(f"Could not save {key}")

    print("\nAuthentication credentials saved successfully.")
    print("Password stored as a salted hash.")
    print("Plaintext password stored: False")


if __name__ == "__main__":
    setup_auth()