import os
import json
import requests

DISCORD_API_BASE = "https://discord.com/api/v10"


def send_report_to_discord(
    bot_token,
    channel_id,
    applicant_name,
    applicant_email,
    company_name,
    website,
    pdf_path,
):
    """
    Sends a summary message + the generated PDF report to a Discord channel
    using the Discord Bot API (multipart upload with an embedded JSON payload).

    Returns (success: bool, message: str) so the caller can show a
    success/error toast in the UI without raising.
    """

    if not bot_token or not channel_id:
        return False, "Discord Bot Token and Channel ID are required."

    if not pdf_path or not os.path.exists(pdf_path):
        return False, "PDF report not found — generate a report first."

    url = f"{DISCORD_API_BASE}/channels/{channel_id}/messages"

    headers = {
        "Authorization": f"Bot {bot_token}"
    }

    content = (
        "**📊 New Company Research Report Generated**\n\n"
        f"**Applicant:** {applicant_name or 'N/A'}\n"
        f"**Email:** {applicant_email or 'N/A'}\n\n"
        f"**Company:** {company_name or 'N/A'}\n"
        f"**Website:** {website or 'N/A'}"
    )

    payload_json = json.dumps({"content": content})

    try:
        with open(pdf_path, "rb") as f:
            files = {
                "file": (os.path.basename(pdf_path), f, "application/pdf")
            }
            response = requests.post(
                url,
                headers=headers,
                data={"payload_json": payload_json},
                files=files,
                timeout=15,
            )
    except requests.RequestException as e:
        return False, f"Could not reach Discord: {str(e)}"

    if response.status_code in (200, 201):
        return True, "✅ Report sent to Discord successfully."

    if response.status_code == 401:
        return False, "❌ Discord rejected the Bot Token (401 Unauthorized). Check the token."

    if response.status_code == 403:
        return False, "❌ Bot lacks permission to post in that channel (403 Forbidden)."

    if response.status_code == 404:
        return False, "❌ Channel ID not found (404). Double-check the Channel ID."

    return False, f"❌ Discord API error ({response.status_code}): {response.text[:200]}"