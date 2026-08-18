import os
import sys
import json
import logging
from flask import Flask, request, jsonify

# Add parent directory to path so we can import bot modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import your bot's functions
from bot import handle_update_webhook, get_application
from config import BOT_TOKEN

app = Flask(__name__)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize the application on startup
get_application()

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "online",
        "bot": "2easy",
        "message": "Bot is running! Use /webhook endpoint for Telegram updates."
    })

@app.route('/webhook', methods=['POST'])
def webhook():
    """Handle incoming Telegram updates via webhook"""
    try:
        # Get the update from Telegram
        update_data = request.get_json()
        
        if not update_data:
            return jsonify({"error": "No data received"}), 400
        
        logger.info(f"Received update: {update_data.get('message', {}).get('text', 'No text')}")
        
        # Process the update using your bot's handler
        result = handle_update_webhook(update_data)
        
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        logger.error(f"Error processing update: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/setwebhook', methods=['GET'])
def set_webhook():
    """Set the webhook URL for your bot"""
    try:
        webhook_url = f"https://{request.host}/webhook"
        
        import requests
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
        response = requests.post(url, json={"url": webhook_url})
        
        return jsonify({
            "status": "webhook set",
            "webhook_url": webhook_url,
            "telegram_response": response.json()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/deletewebhook', methods=['GET'])
def delete_webhook():
    """Delete the webhook (useful for switching back to polling)"""
    try:
        import requests
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook"
        response = requests.post(url)
        return jsonify({
            "status": "webhook deleted",
            "telegram_response": response.json()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# This is the app object Vercel needs
app = app