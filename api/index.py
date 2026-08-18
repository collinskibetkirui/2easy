import os
import sys
import json
import logging
from flask import Flask, request, jsonify

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Import config
try:
    from config import BOT_TOKEN, OWNER_ID, SUPPORT_USERNAME, SHOP_CATEGORIES
    logger.info("Config loaded successfully")
except Exception as e:
    logger.error(f"Config error: {str(e)}")
    BOT_TOKEN = None
    OWNER_ID = None
    SUPPORT_USERNAME = None
    SHOP_CATEGORIES = {}

# Import database
try:
    from database import init_db, populate_inventory, get_active_items, get_item_by_id, mark_item_sold, add_payment_record, create_user, get_user_language, set_user_language
    init_db()
    populate_inventory()
    logger.info("Database initialized")
except Exception as e:
    logger.error(f"Database error: {str(e)}")

# Simple bot handler - process updates directly
def process_update_simple(update_data):
    """Process a Telegram update directly"""
    try:
        import requests
        
        # Extract message info
        message = update_data.get('message')
        if not message:
            return {"status": "no_message"}
        
        chat_id = message.get('chat', {}).get('id')
        text = message.get('text', '')
        user_id = message.get('from', {}).get('id')
        username = message.get('from', {}).get('username', '')
        first_name = message.get('from', {}).get('first_name', '')
        
        if not chat_id:
            return {"status": "no_chat_id"}
        
        # Handle commands
        if text == '/start':
            # Create user in database
            try:
                create_user(user_id, username, first_name)
            except:
                pass
            
            # Send welcome message
            welcome_text = """✨ *Welcome to official 2easy marketplace* ✨

🏦 Buy realistic demo bank accounts and digital assets.

📌 *Shop Categories:*
• Bank Logs
• Coinbase
• CashApp
• PayPal
• Fullz
• Credit Cards
• Non-VBV
• Dumps
• Gift Cards

All items are for educational purposes only.

Use the buttons below to navigate:"""
            
            send_telegram_message(chat_id, welcome_text, parse_mode="Markdown")
            
            # Send inline keyboard
            keyboard = {
                "inline_keyboard": [
                    [{"text": "🏪 SHOP", "callback_data": "shop"}],
                    [{"text": "🆘 SUPPORT", "callback_data": "support"}],
                    [{"text": "💰 ACCOUNT BALANCE", "callback_data": "account_balance"}],
                    [{"text": "🌐 LANGUAGES", "callback_data": "languages"}]
                ]
            }
            send_telegram_message(chat_id, "Select an option:", reply_markup=keyboard, parse_mode="Markdown")
            
        elif text == '/help':
            send_telegram_message(chat_id, "Send /start to see the menu.", parse_mode="Markdown")
        else:
            send_telegram_message(chat_id, "Please use the buttons below. Send /start to see the menu.", parse_mode="Markdown")
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Process update error: {str(e)}")
        return {"status": "error", "error": str(e)}

def send_telegram_message(chat_id, text, reply_markup=None, parse_mode=None):
    """Send a message via Telegram API"""
    try:
        import requests
        if not BOT_TOKEN:
            logger.error("BOT_TOKEN is None")
            return None
            
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": text
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode
        if reply_markup:
            payload["reply_markup"] = json.dumps(reply_markup)
        
        response = requests.post(url, json=payload)
        return response.json()
    except Exception as e:
        logger.error(f"Send message error: {str(e)}")
        return None

def handle_callback_query(callback_data, callback_id, chat_id, user_id):
    """Handle button clicks"""
    try:
        if callback_data == "shop":
            # Show shop categories
            keyboard = {
                "inline_keyboard": [
                    [{"text": "🏦 Bank Logs", "callback_data": "shop_bank_logs"}],
                    [{"text": "💰 Coinbase", "callback_data": "shop_coinbase"}],
                    [{"text": "💵 CashApp", "callback_data": "shop_cashapp"}],
                    [{"text": "💳 PayPal", "callback_data": "shop_paypal"}],
                    [{"text": "📋 Fullz", "callback_data": "shop_fullz"}],
                    [{"text": "💳 Credit Cards", "callback_data": "shop_cc"}],
                    [{"text": "🔓 Non-VBV Cards", "callback_data": "shop_non_vbv"}],
                    [{"text": "💾 Dumps", "callback_data": "shop_dumps"}],
                    [{"text": "🛍️ Gift Cards", "callback_data": "shop_shopwithscrip"}],
                    [{"text": "🔙 BACK", "callback_data": "back_to_menu"}]
                ]
            }
            send_telegram_message(chat_id, "🏪 *SHOP – Choose Category*", reply_markup=keyboard, parse_mode="Markdown")
            
        elif callback_data == "support":
            text = f"🆘 *SUPPORT CENTER*\n\n📱 Telegram: @{SUPPORT_USERNAME}\n⏰ Response time: 15–30 min (24/7)"
            keyboard = {
                "inline_keyboard": [
                    [{"text": "📞 CONTACT SUPPORT", "url": f"https://t.me/{SUPPORT_USERNAME}"}],
                    [{"text": "🔙 Back", "callback_data": "back_to_menu"}]
                ]
            }
            send_telegram_message(chat_id, text, reply_markup=keyboard, parse_mode="Markdown")
            
        elif callback_data == "account_balance":
            text = "💰 *Account Balance*\n\nYou have not purchased any items yet.\nVisit the *SHOP* to buy demo items."
            keyboard = {
                "inline_keyboard": [
                    [{"text": "🔙 Back", "callback_data": "back_to_menu"}]
                ]
            }
            send_telegram_message(chat_id, text, reply_markup=keyboard, parse_mode="Markdown")
            
        elif callback_data == "languages":
            keyboard = {
                "inline_keyboard": [
                    [{"text": "🇬🇧 English", "callback_data": "lang_en"}],
                    [{"text": "🇪🇸 Español", "callback_data": "lang_es"}],
                    [{"text": "🇫🇷 Français", "callback_data": "lang_fr"}],
                    [{"text": "🇩🇪 Deutsch", "callback_data": "lang_de"}],
                    [{"text": "🇨🇳 中文", "callback_data": "lang_zh"}],
                    [{"text": "🔙 Back", "callback_data": "back_to_menu"}]
                ]
            }
            send_telegram_message(chat_id, "🌐 *Select your language*", reply_markup=keyboard, parse_mode="Markdown")
            
        elif callback_data == "back_to_menu":
            keyboard = {
                "inline_keyboard": [
                    [{"text": "🏪 SHOP", "callback_data": "shop"}],
                    [{"text": "🆘 SUPPORT", "callback_data": "support"}],
                    [{"text": "💰 ACCOUNT BALANCE", "callback_data": "account_balance"}],
                    [{"text": "🌐 LANGUAGES", "callback_data": "languages"}]
                ]
            }
            send_telegram_message(chat_id, "✨ *Welcome back!*", reply_markup=keyboard, parse_mode="Markdown")
            
        elif callback_data.startswith("shop_"):
            category = callback_data.replace("shop_", "")
            if category == "bank_logs":
                # Show bank logs countries
                keyboard = {
                    "inline_keyboard": [
                        [{"text": "🇺🇸 USA", "callback_data": "shop_bank_logs_USA"}],
                        [{"text": "🇬🇧 UK", "callback_data": "shop_bank_logs_UK"}],
                        [{"text": "🇨🇦 Canada", "callback_data": "shop_bank_logs_Canada"}],
                        [{"text": "🇦🇺 Australia", "callback_data": "shop_bank_logs_Australia"}],
                        [{"text": "🔙 Back", "callback_data": "shop"}]
                    ]
                }
                send_telegram_message(chat_id, "🌍 *Select Country for Bank Logs*", reply_markup=keyboard, parse_mode="Markdown")
            else:
                # Show items in category
                show_category_items_simple(chat_id, category)
                
        elif callback_data.startswith("shop_bank_logs_"):
            country = callback_data.replace("shop_bank_logs_", "")
            show_category_items_simple(chat_id, "bank_logs", country)
            
        elif callback_data.startswith("lang_"):
            lang_code = callback_data.split("_")[1]
            try:
                set_user_language(user_id, lang_code)
            except:
                pass
            lang_names = {'en':'English','es':'Español','fr':'Français','de':'Deutsch','zh':'中文','ar':'العربية','ru':'Русский'}
            send_telegram_message(chat_id, f"✅ Language set to *{lang_names.get(lang_code, lang_code)}*.", parse_mode="Markdown")
            
        # Answer callback query
        answer_callback_query(callback_id)
        
    except Exception as e:
        logger.error(f"Callback handler error: {str(e)}")

def show_category_items_simple(chat_id, category, country=None):
    """Show items in a category"""
    try:
        if category == "bank_logs" and country:
            items = get_active_items_by_country(category, country)
            cat_name = f"Bank Logs - {country}"
        else:
            items = get_active_items(category)
            cat_name = SHOP_CATEGORIES.get(category, {}).get('name', category)
        
        if not items:
            send_telegram_message(chat_id, f"❌ No active items in {cat_name}.", parse_mode="Markdown")
            return
        
        # Show first 5 items
        keyboard = {"inline_keyboard": []}
        for i, item in enumerate(items[:5]):
            item_id, item_data_json, price, status = item
            item_data = json.loads(item_data_json)
            
            if category == "bank_logs":
                display = f"🏦 {item_data.get('bank', 'Account')} | Balance: {item_data.get('balance', '$0')} | ${price}"
            else:
                display = f"Item #{item_id} | ${price}"
            
            keyboard["inline_keyboard"].append([{"text": display, "callback_data": f"buy_item_{item_id}"}])
        
        keyboard["inline_keyboard"].append([{"text": "🔙 Back", "callback_data": "shop" if category != "bank_logs" else "shop_bank_logs"}])
        
        send_telegram_message(chat_id, f"🛍️ *{cat_name}*\n\nShowing {len(items[:5])} items:", reply_markup=keyboard, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Show items error: {str(e)}")

def answer_callback_query(callback_id):
    """Answer a callback query"""
    try:
        import requests
        if not BOT_TOKEN:
            return None
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery"
        response = requests.post(url, json={"callback_query_id": callback_id})
        return response.json()
    except Exception as e:
        logger.error(f"Answer callback error: {str(e)}")
        return None

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "online",
        "bot": "2easy",
        "message": "Bot is running!",
        "token_set": BOT_TOKEN is not None
    })

@app.route('/webhook', methods=['POST'])
def webhook():
    """Handle incoming Telegram updates"""
    try:
        update_data = request.get_json()
        
        if not update_data:
            return jsonify({"error": "No data"}), 400
        
        logger.info(f"Received update")
        
        # Check if it's a message
        if 'message' in update_data:
            result = process_update_simple(update_data)
            return jsonify(result), 200
        
        # Check if it's a callback query (button click)
        elif 'callback_query' in update_data:
            callback = update_data['callback_query']
            callback_data = callback.get('data')
            callback_id = callback.get('id')
            chat_id = callback.get('message', {}).get('chat', {}).get('id')
            user_id = callback.get('from', {}).get('id')
            
            handle_callback_query(callback_data, callback_id, chat_id, user_id)
            return jsonify({"status": "ok"}), 200
        
        return jsonify({"status": "ignored"}), 200
        
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/setwebhook', methods=['GET'])
def set_webhook():
    """Set the webhook URL"""
    try:
        if not BOT_TOKEN:
            return jsonify({"error": "BOT_TOKEN not set"}), 500
        
        import requests
        webhook_url = f"https://{request.host}/webhook"
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook"
        response = requests.post(url, json={"url": webhook_url})
        
        return jsonify({
            "status": "webhook set",
            "webhook_url": webhook_url,
            "telegram_response": response.json()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/debug', methods=['GET'])
def debug():
    """Debug endpoint"""
    return jsonify({
        "status": "ok",
        "token_set": BOT_TOKEN is not None,
        "python_version": sys.version,
        "vercel": os.environ.get('VERCEL', False)
    })

# This is the app object Vercel needs
app = app