#!/usr/bin/env python3
"""Quick test to verify bot is working"""

import requests

TOKEN = "8772339627:AAE12oYO4d3dZnM90hlYyIBJ7K6ge9qV-XU"
CHAT_ID = "7318493574"  # Your chat ID

def send_test():
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    message = """🐢 TURTLE BOT TEST

Bot is running! Here's what to do:

1. Search for @turtle_buy_bot on Telegram
2. Send /start to subscribe
3. Send /status to see current signals

Current Signals:
• TQQQ: BUY signal at $78.95 (20-day breakout)
• UCO: No signal (waiting for breakout above $51.06)

The bot will check for signals at:
• 9:35 AM EST (market open)
• 3:50 PM EST (near close)
• 4:00 PM EST (daily summary)"""

    payload = {
        'chat_id': CHAT_ID,
        'text': message,
        'parse_mode': 'HTML'
    }

    response = requests.post(url, json=payload)
    if response.status_code == 200:
        print("✅ Test message sent successfully!")
        print("Check your Telegram for the message")
    else:
        print(f"❌ Failed to send: {response.text}")

if __name__ == "__main__":
    send_test()