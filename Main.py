"""
HRNFT Game Server for Railway
Flask + Telegram Bot + Real-time Multiplayer
"""

from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS
import json, os, time, threading

app = Flask(__name__)
CORS(app)

# Config
BOT_TOKEN = "8450774240:AAGLFCYXT-JhOcejcwrvOCihZiJhVwvggwY"
WALLET = "UQCzBkq6cGThOj8fzHznyJHS4a4Lqa8xGO_A4qxP--JVZ02t"

# In-memory database
DB = {
    "users": {},           # uid -> {name, photo, balance}
    "active_players": {},  # uid -> {name, photo, bet, out, win, ts}
    "round_history": []
}

# Serve game
@app.route('/')
def home():
    return send_from_directory('.', 'index.html')

# API: User joins game
@app.route('/api/join', methods=['POST'])
def join_game():
    data = request.json
    uid = str(data.get('id', ''))
    name = data.get('name', 'لاعب')
    photo = data.get('photo', '')
    
    if not uid:
        return jsonify({"error": "no user id"}), 400
    
    # Save/update user
    if uid not in DB['users']:
        DB['users'][uid] = {
            'id': uid,
            'name': name,
            'photo': photo,
            'balance': 5.0,  # Starting balance
            'created': time.time()
        }
    
    # Add to active players
    DB['active_players'][uid] = {
        'id': uid,
        'name': name,
        'photo': photo,
        'bet': 0,
        'out': False,
        'win': 0,
        'ts': time.time()
    }
    
    return jsonify({
        'ok': True,
        'balance': DB['users'][uid]['balance'],
        'online': get_online_count()
    })

# API: Place bet
@app.route('/api/bet', methods=['POST'])
def place_bet():
    data = request.json
    uid = str(data.get('id', ''))
    bet_amount = float(data.get('bet', 0))
    
    if uid not in DB['active_players']:
        return jsonify({"error": "user not found"}), 404
    
    DB['active_players'][uid]['bet'] = bet_amount
    DB['active_players'][uid]['ts'] = time.time()
    
    return jsonify({'ok': True})

# API: Get active players
@app.route('/api/players', methods=['GET'])
def get_players():
    now = time.time()
    # Only players active in last 30 seconds
    active = [
        p for p in DB['active_players'].values() 
        if now - p['ts'] < 30
    ]
    return jsonify({'players': active})

# API: Cashout
@app.route('/api/cashout', methods=['POST'])
def cashout():
    data = request.json
    uid = str(data.get('id', ''))
    win_amount = float(data.get('win', 0))
    
    if uid in DB['active_players']:
        DB['active_players'][uid]['out'] = True
        DB['active_players'][uid]['win'] = win_amount
        
    if uid in DB['users']:
        DB['users'][uid]['balance'] = round(
            DB['users'][uid]['balance'] + win_amount, 2
        )
    
    return jsonify({'ok': True})

# API: Get online count
@app.route('/api/online', methods=['GET'])
def get_online():
    return jsonify({'count': get_online_count()})

def get_online_count():
    now = time.time()
    return len([
        p for p in DB['active_players'].values() 
        if now - p['ts'] < 30
    ])

# API: Get balance
@app.route('/api/balance', methods=['GET'])
def get_balance():
    uid = request.args.get('user', '')
    if uid in DB['users']:
        return jsonify({'balance': DB['users'][uid]['balance']})
    return jsonify({'balance': 5.0})

# Telegram Bot
try:
    from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from telegram.ext import Application, CommandHandler, ContextTypes
    
    # Get Railway URL
    WEBAPP_URL = os.getenv('RAILWAY_STATIC_URL', 'https://your-app.railway.app')
    if not WEBAPP_URL.startswith('http'):
        WEBAPP_URL = f"https://{WEBAPP_URL}"
    
    async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        
        # Save user
        uid = str(user.id)
        if uid not in DB['users']:
            DB['users'][uid] = {
                'id': uid,
                'name': user.full_name,
                'photo': '',
                'balance': 5.0,
                'created': time.time()
            }
        
        keyboard = [[
            InlineKeyboardButton(
                "🎮 العب",
                web_app=WebAppInfo(url=WEBAPP_URL)
            )
        ]]
        
        await update.message.reply_text(
            f"👋 أهلاً بك يا {user.first_name} في بوت HR\n\n"
            "🚀 العب في وضع الصاروخ واجمع TON\n"
            "🎁 والكثير من هدايا NFT\n\n"
            "اضغط زر العب للبدء!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    def run_bot():
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        bot_app = Application.builder().token(BOT_TOKEN).build()
        bot_app.add_handler(CommandHandler("start", start_command))
        
        print("✅ Telegram Bot started")
        bot_app.run_polling(drop_pending_updates=True)
    
    # Start bot in background thread
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()
    print("✅ Bot thread started")

except Exception as e:
    print(f"⚠️ Bot not started: {e}")

# Health check
@app.route('/health')
def health():
    return jsonify({
        'status': 'ok',
        'users': len(DB['users']),
        'online': get_online_count()
    })

if __name__ == "__main__":
    port = int(os.getenv('PORT', 5000))
    print(f"✅ Server starting on port {port}")
    print(f"✅ Wallet: {WALLET}")
    app.run(host='0.0.0.0', port=port, debug=False)