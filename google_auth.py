"""OAuth2 for Google APIs. First run opens a browser; token.json is reused after."""
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/gmail.modify",  # read, label, trash, drafts
    "https://www.googleapis.com/auth/gmail.send",    # send
]


def get_creds() -> Credentials:
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    return creds


def calendar_service():
    return build("calendar", "v3", credentials=get_creds(), cache_discovery=False)


def gmail_service():
    return build("gmail", "v1", credentials=get_creds(), cache_discovery=False)
