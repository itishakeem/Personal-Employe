# linkedin_auth.py
# Helper script to obtain LinkedIn OAuth2 access token.
#
# Usage:
#   python linkedin_auth.py
#
# Steps:
#   1. Opens browser for LinkedIn authorization
#   2. You authorize the app
#   3. Script captures the callback and exchanges code for token
#   4. Fetches your Person URN
#   5. Prints values to add to .env

import http.server
import urllib.parse
import webbrowser
import json

try:
    import requests
except ImportError:
    print("ERROR: 'requests' library required. Run: pip install requests")
    exit(1)

# ── Your LinkedIn App Credentials ──
# Set these in your .env file or environment variables
import os

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
except ImportError:
    pass

CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
REDIRECT_URI = "http://localhost:8000/callback"
SCOPES = "openid profile email w_member_social"

if not CLIENT_ID or not CLIENT_SECRET:
    print("ERROR: Set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET in .env")
    exit(1)

auth_code = None


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    """Handles the OAuth2 callback from LinkedIn."""

    def do_GET(self):
        global auth_code
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if "code" in params:
            auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                b"<html><body><h1>Authorization successful!</h1>"
                b"<p>You can close this tab and return to the terminal.</p>"
                b"</body></html>"
            )
        elif "error" in params:
            error = params.get("error", ["unknown"])[0]
            desc = params.get("error_description", [""])[0]
            self.send_response(400)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                f"<html><body><h1>Error: {error}</h1>"
                f"<p>{desc}</p></body></html>".encode()
            )
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # Suppress default logging


def get_access_token(code):
    """Exchange authorization code for access token."""
    response = requests.post(
        "https://www.linkedin.com/oauth/v2/accessToken",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def get_user_info(access_token):
    """Fetch LinkedIn user info to get Person URN."""
    response = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def main():
    global auth_code

    print("=" * 60)
    print("LinkedIn OAuth2 Token Generator")
    print("=" * 60)
    print()
    print(f"Client ID: {CLIENT_ID}")
    print(f"Redirect URI: {REDIRECT_URI}")
    print(f"Scopes: {SCOPES}")
    print()

    # Step 1: Build authorization URL
    auth_url = (
        f"https://www.linkedin.com/oauth/v2/authorization"
        f"?response_type=code"
        f"&client_id={CLIENT_ID}"
        f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
        f"&scope={urllib.parse.quote(SCOPES)}"
    )

    print("Step 1: Opening browser for authorization...")
    print(f"If browser doesn't open, visit this URL manually:\n")
    print(auth_url)
    print()

    # Start local server to capture callback
    server = http.server.HTTPServer(("localhost", 8000), CallbackHandler)

    # Open browser
    webbrowser.open(auth_url)

    print("Waiting for authorization callback on http://localhost:8000 ...")
    print()

    # Wait for callback (single request)
    while auth_code is None:
        server.handle_request()

    server.server_close()

    print(f"Authorization code received!")
    print()

    # Step 2: Exchange code for token
    print("Step 2: Exchanging code for access token...")
    try:
        token_data = get_access_token(auth_code)
    except Exception as e:
        print(f"ERROR: Failed to get access token: {e}")
        return

    access_token = token_data.get("access_token", "")
    expires_in = token_data.get("expires_in", 0)

    print(f"Access token obtained! Expires in {expires_in // 86400} days")
    print()

    # Step 3: Get Person URN
    print("Step 3: Fetching your LinkedIn profile info...")
    try:
        user_info = get_user_info(access_token)
        person_id = user_info.get("sub", "")
        name = user_info.get("name", "Unknown")
        email = user_info.get("email", "Unknown")
        person_urn = f"urn:li:person:{person_id}"

        print(f"  Name: {name}")
        print(f"  Email: {email}")
        print(f"  Person URN: {person_urn}")
    except Exception as e:
        print(f"WARNING: Could not fetch profile info: {e}")
        person_urn = "urn:li:person:UNKNOWN"

    # Step 4: Print .env values
    print()
    print("=" * 60)
    print("Add these to your .env file:")
    print("=" * 60)
    print()
    print(f"LINKEDIN_ACCESS_TOKEN={access_token}")
    print(f"LINKEDIN_PERSON_URN={person_urn}")
    print()
    print(f"Token expires in {expires_in // 86400} days.")
    print("Done!")


if __name__ == "__main__":
    main()
