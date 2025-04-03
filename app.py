import os
import json
import time
import asyncio
import logging
from datetime import datetime
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO
from dotenv import load_dotenv
import pandas as pd
from crypto_tracker_unified import CryptoTracker
from solana_whale_tracker import SolanaWhaleTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("whale_tracker.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("WhaleTrackerApp")

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev_key_change_in_production')
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize trackers
crypto_tracker = CryptoTracker(use_mock=False)
whale_tracker = SolanaWhaleTracker()

# Store the latest transactions and token data
latest_transactions = []
token_data = {}
whale_wallets = []

@app.route('/')
def index():
    """Render the main dashboard page"""
    return render_template('index.html')

@app.route('/api/transactions')
def get_transactions():
    """API endpoint to get the latest transactions"""
    global latest_transactions
    return jsonify(latest_transactions[-50:])  # Return the last 50 transactions

@app.route('/api/tokens')
def get_tokens():
    """API endpoint to get token data"""
    global token_data
    return jsonify(token_data)

@app.route('/api/whales')
def get_whales():
    """API endpoint to get the list of tracked whale wallets"""
    global whale_wallets
    return jsonify(whale_wallets)

@app.route('/api/add_whale', methods=['POST'])
def add_whale():
    """API endpoint to add a new whale wallet to track"""
    data = request.json
    wallet_address = data.get('wallet_address')
    
    if not wallet_address:
        return jsonify({"success": False, "error": "No wallet address provided"})
    
    try:
        # Add the wallet to the tracker
        whale_tracker.add_wallet(wallet_address)
        
        # Add to the list if not already there
        if wallet_address not in whale_wallets:
            whale_wallets.append(wallet_address)
            
            # Save to file
            with open('whale_wallets.txt', 'w') as f:
                for wallet in whale_wallets:
                    f.write(f"{wallet}\n")
        
        return jsonify({"success": True, "message": f"Added whale wallet: {wallet_address}"})
    except Exception as e:
        logger.error(f"Error adding whale wallet: {e}")
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/add_token', methods=['POST'])
def add_token():
    """API endpoint to add a new token to track"""
    data = request.json
    token_address = data.get('token_address')
    token_name = data.get('token_name', 'Unknown')
    
    if not token_address:
        return jsonify({"success": False, "error": "No token address provided"})
    
    try:
        # Add the token to the tracker
        whale_tracker.add_token(token_address, token_name)
        
        return jsonify({"success": True, "message": f"Added token: {token_name} ({token_address})"})
    except Exception as e:
        logger.error(f"Error adding token: {e}")
        return jsonify({"success": False, "error": str(e)})

async def update_data():
    """Background task to update transaction data and emit to clients"""
    global latest_transactions, token_data, whale_wallets
    
    while True:
        try:
            # Load whale wallets if empty
            if not whale_wallets:
                whale_tracker.load_wallets()
                whale_wallets = whale_tracker.wallets
            
            # Track new transactions
            new_transactions = await whale_tracker.track_transactions()
            
            if new_transactions:
                # Update latest transactions
                latest_transactions.extend(new_transactions)
                latest_transactions = latest_transactions[-500:]  # Keep only the last 500
                
                # Update token data
                for tx in new_transactions:
                    token = tx.get('token_address')
                    if token:
                        if token not in token_data:
                            token_data[token] = {
                                'name': tx.get('token_name', 'Unknown'),
                                'symbol': tx.get('token_symbol', 'Unknown'),
                                'total_volume': 0,
                                'buy_count': 0,
                                'sell_count': 0,
                                'last_price': tx.get('price', 0),
                                'last_transaction': tx
                            }
                        
                        # Update token stats
                        token_data[token]['total_volume'] += tx.get('amount_usd', 0)
                        if tx.get('transaction_type') == 'buy':
                            token_data[token]['buy_count'] += 1
                        elif tx.get('transaction_type') == 'sell':
                            token_data[token]['sell_count'] += 1
                        token_data[token]['last_price'] = tx.get('price', token_data[token]['last_price'])
                        token_data[token]['last_transaction'] = tx
                
                # Emit updates to connected clients
                socketio.emit('new_transactions', new_transactions)
                socketio.emit('token_update', token_data)
            
            # Sleep for a short time
            await asyncio.sleep(5)
            
        except Exception as e:
            logger.error(f"Error in update_data task: {e}")
            await asyncio.sleep(10)  # Sleep longer on error

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected: {request.sid}")
    
    # Send initial data to the new client
    socketio.emit('initial_data', {
        'transactions': latest_transactions[-50:],
        'tokens': token_data,
        'whales': whale_wallets
    }, room=request.sid)

def start_background_tasks():
    """Start background tasks"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.create_task(update_data())
    loop.run_forever()

if __name__ == '__main__':
    # Start background task in a separate thread
    import threading
    bg_thread = threading.Thread(target=start_background_tasks)
    bg_thread.daemon = True
    bg_thread.start()
    
    # Start the Flask app
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
