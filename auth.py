"""
One-time authentication script for Gmail MCP Server.
IMPORTANT: Do NOT close this terminal until authentication is complete!
"""
import os
import subprocess
import webbrowser
from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
TOKEN_FILE = "token.json"
PORT = 8080

if not CLIENT_ID or not CLIENT_SECRET:
    print("❌ ERROR: CLIENT_ID or CLIENT_SECRET missing in .env file!")
    exit(1)

# ── Patch webbrowser so macOS `open` command is used instead of the default ──
def _mac_open(url, new=0, autoraise=True):
    print(f"\n📋 Opening browser with URL:\n{url}\n")
    subprocess.Popen(["open", url])
    return True

webbrowser.open = _mac_open
# ─────────────────────────────────────────────────────────────────────────────

flow = InstalledAppFlow.from_client_config(
    {
        "installed": {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    },
    SCOPES,
)

print("\n" + "=" * 60)
print("  Gmail MCP Server — One-Time Authentication")
print("=" * 60)
print("\n⚠️  Keep this terminal OPEN until you see 'Authentication successful!'")
print(f"\n⏳ Starting local server on port {PORT} and opening browser...\n")

# run_local_server handles EVERYTHING: state, redirect_uri, URL, and the callback
# Our patched webbrowser.open ensures the Mac browser opens correctly
creds = flow.run_local_server(
    port=PORT,
    open_browser=True,
    authorization_prompt_message="",
    success_message="<h1 style='font-family:sans-serif;color:green'>✅ Authentication complete!</h1><p style='font-family:sans-serif'>You can close this tab and return to the terminal.</p>",
)

with open(TOKEN_FILE, "w") as token:
    token.write(creds.to_json())

print("\n" + "=" * 60)
print("  ✅ Authentication successful! token.json saved.")
print("=" * 60)
print("\nYour Gmail MCP server is ready!\n")
