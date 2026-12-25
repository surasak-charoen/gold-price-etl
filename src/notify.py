import os
import requests

def send_discord_alert(message: str):
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        return  # ถ้าไม่ได้ตั้งค่าไว้ ก็ข้ามไปไม่ให้โค้ดพัง

    payload = {"content": message}
    try:
        requests.post(webhook_url, json=payload, timeout=10)
    except Exception as e:
        print(f"Failed to send alert: {e}")