import os
from twilio.rest import Client
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

SID  = os.getenv("TWILIO_ACCOUNT_SID")
TOK  = os.getenv("TWILIO_AUTH_TOKEN")
FROM = os.getenv("TWILIO_PHONE")

client = Client(SID, TOK)

def send_sms_e164(to_number: str, body: str) -> str:
    """
    Send SMS in E.164 format, e.g., +917287073690
    Returns Twilio Message SID if successful.
    """
    msg = client.messages.create(
        to=to_number,
        from_=FROM,
        body=body
    )
    return msg.sid
