# 📧 Gmail MCP Server

A **Model Context Protocol (MCP)** server that exposes Gmail actions as tools — allowing AI assistants (like Claude) to read, send, search, and manage your emails.

---

## ✨ Features

| Tool | Description |
|------|-------------|
| `read_emails` | Fetch the latest N emails with metadata |
| `send_email` | Send a new email to any recipient |
| `search_emails` | Search using Gmail query syntax |
| `get_email_body` | Get full body of a specific email |
| `trash_email` | Move an email to trash |
| `mark_as_read` | Mark an email as read |

---

## 🚀 Quick Start

### 1. Clone / Set Up the Project

```bash
cd gmail-mcp-server
python -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create a Google Cloud Project & OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Enable the **Gmail API**:
   - Navigate to **APIs & Services → Library**
   - Search for **Gmail API** → Click **Enable**
4. Create **OAuth 2.0 Credentials**:
   - Navigate to **APIs & Services → Credentials**
   - Click **Create Credentials → OAuth client ID**
   - Set Application type to **Web application**
   - Add `http://localhost` as an **Authorized redirect URI**
   - Copy your **Client ID** and **Client Secret**

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```env
CLIENT_ID=your_google_client_id_here
CLIENT_SECRET=your_google_client_secret_here
REDIRECT_URI=http://localhost
```

### 4. First-Time Authentication

Run the server once to authenticate:

```bash
python main.py
```

- A URL will be printed in the terminal.
- Open it in your browser and sign in with your Google account.
- After granting access, you'll be redirected to `http://localhost/?code=...`
- Copy the **`code`** value from the URL and paste it in the terminal.
- A `token.json` file will be saved for future use.

### 5. Connect to Claude Desktop (or any MCP client)

Add the following to your Claude Desktop configuration (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "gmail": {
      "command": "/absolute/path/to/venv/bin/python",
      "args": ["/absolute/path/to/kamesh/main.py"]
    }
  }
}
```

> Replace paths with your actual absolute paths.

---

## 🛠️ Tool Reference

### `read_emails(max_results=5)`
```
Fetch the latest emails from your inbox.
- max_results: 1–50 (default: 5)
```

### `send_email(to, subject, body)`
```
Send a new email.
- to: recipient email address
- subject: email subject
- body: plain-text email body
```

### `search_emails(query, max_results=10)`
```
Search emails using Gmail query syntax.
- query examples: "is:unread", "from:boss@company.com", "subject:invoice"
- max_results: 1–50
```

### `get_email_body(email_id)`
```
Get the full text body of an email.
- email_id: ID from read_emails or search_emails
```

### `trash_email(email_id)`
```
Move an email to trash.
- email_id: the Gmail message ID
```

### `mark_as_read(email_id)`
```
Mark a specific email as read.
- email_id: the Gmail message ID
```

---

## 🔒 Security Notes

- **Never commit `.env` or `token.json`** — they contain sensitive credentials.
- Both files are in `.gitignore` by default.
- If your token is compromised, delete `token.json` and re-authenticate.

---

## 📁 Project Structure

```
kamesh/
├── main.py             # MCP server with all Gmail tools
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── .env                # Your secrets (gitignored)
├── token.json          # OAuth token (auto-generated, gitignored)
├── .gitignore          # Ignored files
└── README.md           # This file
```
"# Smart-Agent" 
