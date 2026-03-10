import base64
import os
from email.message import EmailMessage
from dotenv import load_dotenv

from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from mcp.server.fastmcp import FastMCP

# Use absolute paths so this works regardless of working directory (e.g. Claude Desktop)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]

mcp = FastMCP("gmail")

TOKEN_FILE = os.path.join(BASE_DIR, "token.json")


def authenticate() -> Credentials:
    """
    Load credentials from token.json and refresh if expired.
    Never opens a browser — run auth.py once to generate token.json.
    """
    if not os.path.exists(TOKEN_FILE):
        raise RuntimeError(
            f"token.json not found at {TOKEN_FILE}. "
            "Please run `python auth.py` first to authenticate."
        )

    creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    # Silently refresh if the access token is expired
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return creds


# ── Cached service — built once per process, reused on every tool call ────────
_service = None

def get_service():
    """Return a cached Gmail API service (builds only on first call)."""
    global _service
    if _service is None:
        creds = authenticate()
        _service = build("gmail", "v1", credentials=creds)
    return _service
# ─────────────────────────────────────────────────────────────────────────────


@mcp.tool()
def read_emails(max_results: int = 5) -> list[dict]:
    """
    Read the latest emails from your Gmail inbox.

    Args:
        max_results: Number of emails to fetch (default: 5, max: 50)

    Returns:
        A list of email summaries with snippet and metadata.
    """
    max_results = min(max(1, max_results), 50)
    service = get_service()

    results = service.users().messages().list(
        userId="me", maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    email_list = []

    for msg in messages:
        msg_data = service.users().messages().get(
            userId="me", id=msg["id"], format="metadata",
            metadataHeaders=["From", "To", "Subject", "Date"]
        ).execute()

        headers = {
            h["name"]: h["value"]
            for h in msg_data.get("payload", {}).get("headers", [])
        }

        email_list.append({
            "id": msg["id"],
            "from": headers.get("From", "Unknown"),
            "to": headers.get("To", "Unknown"),
            "subject": headers.get("Subject", "(No Subject)"),
            "date": headers.get("Date", "Unknown"),
            "snippet": msg_data.get("snippet", ""),
        })

    return email_list


@mcp.tool()
def send_email(to: str, subject: str, body: str) -> str:
    """
    Send an email via Gmail.

    Args:
        to: Recipient email address
        subject: Email subject line
        body: Plain-text email body

    Returns:
        A success message or error description.
    """
    if not to or "@" not in to:
        return "❌ Invalid recipient email address."

    service = get_service()

    message = EmailMessage()
    message.set_content(body)
    message["To"] = to
    message["From"] = "me"
    message["Subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()

    return f"✅ Email sent successfully to {to}!"


@mcp.tool()
def search_emails(query: str, max_results: int = 10) -> list[dict]:
    """
    Search emails using Gmail search syntax.

    Args:
        query: Gmail search query (e.g. 'from:someone@example.com', 'subject:hello', 'is:unread')
        max_results: Maximum number of results to return (default: 10)

    Returns:
        A list of matching emails with metadata.
    """
    max_results = min(max(1, max_results), 50)
    service = get_service()

    results = service.users().messages().list(
        userId="me", q=query, maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    email_list = []

    for msg in messages:
        msg_data = service.users().messages().get(
            userId="me", id=msg["id"], format="metadata",
            metadataHeaders=["From", "To", "Subject", "Date"]
        ).execute()

        headers = {
            h["name"]: h["value"]
            for h in msg_data.get("payload", {}).get("headers", [])
        }

        email_list.append({
            "id": msg["id"],
            "from": headers.get("From", "Unknown"),
            "to": headers.get("To", "Unknown"),
            "subject": headers.get("Subject", "(No Subject)"),
            "date": headers.get("Date", "Unknown"),
            "snippet": msg_data.get("snippet", ""),
        })

    return email_list


@mcp.tool()
def get_email_body(email_id: str) -> dict:
    """
    Get the full body of an email by its ID.

    Args:
        email_id: The Gmail message ID (obtained from read_emails or search_emails)

    Returns:
        A dict containing the full email body and metadata.
    """
    service = get_service()

    msg_data = service.users().messages().get(
        userId="me", id=email_id, format="full"
    ).execute()

    headers = {
        h["name"]: h["value"]
        for h in msg_data.get("payload", {}).get("headers", [])
    }

    # Extract plain text body
    body = ""
    payload = msg_data.get("payload", {})

    def extract_body(part):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="ignore")
        for subpart in part.get("parts", []):
            result = extract_body(subpart)
            if result:
                return result
        return ""

    body = extract_body(payload)

    return {
        "id": email_id,
        "from": headers.get("From", "Unknown"),
        "to": headers.get("To", "Unknown"),
        "subject": headers.get("Subject", "(No Subject)"),
        "date": headers.get("Date", "Unknown"),
        "body": body or msg_data.get("snippet", "(No body found)"),
    }


@mcp.tool()
def trash_email(email_id: str) -> str:
    """
    Move an email to trash.

    Args:
        email_id: The Gmail message ID to trash

    Returns:
        A success or failure message.
    """
    service = get_service()
    service.users().messages().trash(userId="me", id=email_id).execute()
    return f"🗑️ Email {email_id} moved to trash."


@mcp.tool()
def mark_as_read(email_id: str) -> str:
    """
    Mark an email as read.

    Args:
        email_id: The Gmail message ID to mark as read

    Returns:
        A success or failure message.
    """
    service = get_service()
    service.users().messages().modify(
        userId="me",
        id=email_id,
        body={"removeLabelIds": ["UNREAD"]}
    ).execute()
    return f"✅ Email {email_id} marked as read."


@mcp.tool()
def forward_emails(to: str, count: int = 5) -> list[dict]:
    """
    Read the latest emails, fetch their full bodies, and forward all of them
    to the specified recipient — all in a single tool call.

    Args:
        to: The recipient email address to forward emails to
        count: Number of recent emails to forward (default: 5, max: 20)

    Returns:
        A list of results for each forwarded email.
    """
    if not to or "@" not in to:
        return [{"error": "Invalid recipient email address."}]

    count = min(max(1, count), 20)
    service = get_service()

    # Step 1: List messages
    results = service.users().messages().list(
        userId="me", maxResults=count
    ).execute()
    messages = results.get("messages", [])

    forwarded = []

    for msg in messages:
        try:
            # Step 2: Fetch full message
            msg_data = service.users().messages().get(
                userId="me", id=msg["id"], format="full"
            ).execute()

            headers = {
                h["name"]: h["value"]
                for h in msg_data.get("payload", {}).get("headers", [])
            }

            subject = headers.get("Subject", "(No Subject)")
            from_addr = headers.get("From", "Unknown")
            date = headers.get("Date", "Unknown")

            # Extract plain text body
            def extract_body(part):
                if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
                    return base64.urlsafe_b64decode(
                        part["body"]["data"]
                    ).decode("utf-8", errors="ignore")
                for subpart in part.get("parts", []):
                    result = extract_body(subpart)
                    if result:
                        return result
                return ""

            body = extract_body(msg_data.get("payload", {})) or msg_data.get("snippet", "")

            # Step 3: Build and send the forwarded email
            fwd_subject = f"Fwd: {subject}"
            fwd_body = (
                f"---------- Forwarded message ----------\n"
                f"From: {from_addr}\n"
                f"Date: {date}\n"
                f"Subject: {subject}\n\n"
                f"{body}"
            )

            message = EmailMessage()
            message.set_content(fwd_body)
            message["To"] = to
            message["From"] = "me"
            message["Subject"] = fwd_subject

            raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
            service.users().messages().send(
                userId="me", body={"raw": raw}
            ).execute()

            forwarded.append({
                "status": "✅ forwarded",
                "original_subject": subject,
                "from": from_addr,
                "forwarded_to": to,
            })

        except Exception as e:
            forwarded.append({
                "status": "❌ failed",
                "email_id": msg["id"],
                "error": str(e),
            })

    return forwarded


if __name__ == "__main__":
    mcp.run()
