import os
import json
import time
import asyncio
import logging
from datetime import datetime
import base58
import requests
from solana.rpc.websocket_api import connect
from solana.rpc.api import Client
from solana.publickey import PublicKey

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("whale_tracker.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("SolanaWhaleTracker")

class SolanaWhaleTracker:
    """Track whale activity on Solana for specific tokens"""
    
    def __init__(self):
        """Initialize the Solana whale tracker"""
        # Initialize Solana client
        self.solana_client = Client(os.getenv('SOLANA_RPC_URL', 'https://api.mainnet-beta.solana.com'))
        
        # List of whale wallets to track
        self.wallets = []
        
        # List of tokens to track (including FWOG)
        self.tokens = {
            "FWoGMQZcQVg7xqp8QtJ4zJUF7jtvV4Y7SJ61P8UMFHo2": {  # FWOG token
                "name": "FWOG",
                "symbol": "FWOG",
                "decimals": 9
            }
        }
        
        # Store transaction history
        self.transactions = []
        
        # Load wallets from file if exists
        self.load_wallets()
        
    def load_wallets(self):
        """Load whale wallets from file"""
        try:
            if os.path.exists('whale_wallets.txt'):
                with open('whale_wallets.txt', 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            self.add_wallet(line)
                logger.info(f"Loaded {len(self.wallets)} whale wallets from file")
            else:
                # Add some known whale wallets as examples
                self.add_wallet("9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM")  # Example whale
                self.add_wallet("4Yk1rZUzkJiLJQVA2qZhKpPpjYUJohzLYJHhqLMKdUnQ")  # Example whale
                
                # Save to file
                with open('whale_wallets.txt', 'w') as f:
                    for wallet in self.wallets:
                        f.write(f"{wallet}\n")
                logger.info(f"Created whale_wallets.txt with {len(self.wallets)} example wallets")
        except Exception as e:
            logger.error(f"Error loading whale wallets: {e}")
    
    def add_wallet(self, wallet_address):
        """Add a whale wallet to track"""
        if wallet_address not in self.wallets:
            self.wallets.append(wallet_address)
            logger.info(f"Added whale wallet: {wallet_address}")
    
    def add_token(self, token_address, token_name="Unknown", token_symbol="Unknown", decimals=9):
        """Add a token to track"""
        if token_address not in self.tokens:
            self.tokens[token_address] = {
                "name": token_name,
                "symbol": token_symbol,
                "decimals": decimals
            }
            logger.info(f"Added token to track: {token_name} ({token_address})")
    
    async def get_token_info(self, token_address):
        """Get token information from Jupiter API"""
        try:
            url = f"https://token.jup.ag/all"
            response = requests.get(url)
            
            if response.status_code == 200:
                tokens = response.json()
                for token in tokens:
                    if token.get('address') == token_address:
                        return {
                            "name": token.get('name', 'Unknown'),
                            "symbol": token.get('symbol', 'Unknown'),
                            "decimals": token.get('decimals', 9),
                            "logo": token.get('logoURI', '')
                        }
            
            # If not found, try Solscan API
            url = f"https://api.solscan.io/token/meta?token={token_address}"
            response = requests.get(url)
            
            if response.status_code == 200:
                token_data = response.json().get('data', {})
                if token_data:
                    return {
                        "name": token_data.get('name', 'Unknown'),
                        "symbol": token_data.get('symbol', 'Unknown'),
                        "decimals": token_data.get('decimals', 9),
                        "logo": token_data.get('icon', '')
                    }
            
            return None
        except Exception as e:
            logger.error(f"Error getting token info for {token_address}: {e}")
            return None
    
    async def get_token_price(self, token_address):
        """Get token price from Jupiter API"""
        try:
            url = f"https://price.jup.ag/v4/price?ids={token_address}"
            response = requests.get(url)
            
            if response.status_code == 200:
                data = response.json()
                token_data = data.get('data', {}).get(token_address, {})
                if token_data:
                    return {
                        "price_usd": token_data.get('price', 0),
                        "market_cap": token_data.get('market_cap', 0),
                        "price_change_24h": token_data.get('price_change_24h', 0)
                    }
            
            return {"price_usd": 0, "market_cap": 0, "price_change_24h": 0}
        except Exception as e:
            logger.error(f"Error getting token price for {token_address}: {e}")
            return {"price_usd": 0, "market_cap": 0, "price_change_24h": 0}
    
    async def get_transaction_details(self, signature):
        """Get transaction details from Solana RPC"""
        try:
            tx_data = self.solana_client.get_transaction(
                signature, 
                encoding="jsonParsed",
                max_supported_transaction_version=0
            )
            
            if not tx_data or not tx_data.get('result'):
                return None
                
            result = tx_data.get('result', {})
            meta = result.get('meta', {})
            transaction = result.get('transaction', {})
            
            # Extract basic transaction info
            block_time = result.get('blockTime', 0)
            slot = result.get('slot', 0)
            
            # Extract token transfers
            pre_token_balances = meta.get('preTokenBalances', [])
            post_token_balances = meta.get('postTokenBalances', [])
            
            # Extract transaction type and DEX info
            logs = meta.get('logMessages', [])
            
            # Determine transaction type and DEX
            tx_type = "unknown"
            dex = "unknown"
            
            for log in logs:
                if "Raydium" in log:
                    dex = "Raydium"
                elif "Jupiter" in log:
                    dex = "Jupiter"
                elif "Pump.fun" in log or "pump.fun" in log:
                    dex = "Pump.fun"
                    
                if "Swap" in log:
                    tx_type = "swap"
                elif "Buy" in log:
                    tx_type = "buy"
                elif "Sell" in log:
                    tx_type = "sell"
                elif "Mint" in log:
                    tx_type = "mint"
            
            # Extract token transfers
            token_transfers = []
            
            for post_balance in post_token_balances:
                pre_balance = next((b for b in pre_token_balances if b.get('accountIndex') == post_balance.get('accountIndex')), None)
                
                if pre_balance:
                    pre_amount = int(pre_balance.get('uiTokenAmount', {}).get('amount', 0))
                    post_amount = int(post_balance.get('uiTokenAmount', {}).get('amount', 0))
                    
                    if pre_amount != post_amount:
                        token_mint = post_balance.get('mint')
                        
                        # Check if this is a tracked token
                        if token_mint in self.tokens:
                            token_info = self.tokens[token_mint]
                            decimals = token_info.get('decimals', 9)
                            
                            # Calculate change
                            change = (post_amount - pre_amount) / (10 ** decimals)
                            
                            # Determine if buy or sell
                            if change > 0:
                                action = "buy"
                            else:
                                action = "sell"
                                change = abs(change)
                            
                            # Get token price
                            price_info = await self.get_token_price(token_mint)
                            price_usd = price_info.get('price_usd', 0)
                            
                            # Calculate USD value
                            usd_value = change * price_usd
                            
                            token_transfers.append({
                                "token_address": token_mint,
                                "token_name": token_info.get('name', 'Unknown'),
                                "token_symbol": token_info.get('symbol', 'Unknown'),
                                "amount": change,
                                "action": action,
                                "price_usd": price_usd,
                                "value_usd": usd_value
                            })
            
            # Return transaction details
            return {
                "signature": signature,
                "block_time": block_time,
                "timestamp": datetime.fromtimestamp(block_time).strftime('%Y-%m-%d %H:%M:%S'),
                "slot": slot,
                "transaction_type": tx_type,
                "dex": dex,
                "token_transfers": token_transfers,
                "solscan_link": f"https://solscan.io/tx/{signature}"
            }
            
        except Exception as e:
            logger.error(f"Error getting transaction details for {signature}: {e}")
            return None
    
    async def track_wallet_transactions(self, wallet_address):
        """Track transactions for a specific wallet"""
        try:
            # Get recent transactions for the wallet
            tx_data = self.solana_client.get_signatures_for_address(
                wallet_address,
                limit=10
            )
            
            if not tx_data or not tx_data.get('result'):
                return []
                
            signatures = [tx.get('signature') for tx in tx_data.get('result', [])]
            
            # Process each transaction
            transactions = []
            for signature in signatures:
                tx_details = await self.get_transaction_details(signature)
                
                if tx_details and tx_details.get('token_transfers'):
                    # Add wallet address to transaction details
                    tx_details['wallet_address'] = wallet_address
                    transactions.append(tx_details)
            
            return transactions
            
        except Exception as e:
            logger.error(f"Error tracking wallet transactions for {wallet_address}: {e}")
            return []
    
    async def track_transactions(self):
        """Track transactions for all whale wallets"""
        all_transactions = []
        
        for wallet in self.wallets:
            try:
                wallet_txs = await self.track_wallet_transactions(wallet)
                all_transactions.extend(wallet_txs)
            except Exception as e:
                logger.error(f"Error tracking transactions for wallet {wallet}: {e}")
        
        # Sort by timestamp (newest first)
        all_transactions.sort(key=lambda x: x.get('block_time', 0), reverse=True)
        
        # Add to transaction history (avoid duplicates)
        new_transactions = []
        existing_signatures = [tx.get('signature') for tx in self.transactions]
        
        for tx in all_transactions:
            if tx.get('signature') not in existing_signatures:
                self.transactions.append(tx)
                new_transactions.append(tx)
                
                # Keep transaction history limited to 1000 entries
                if len(self.transactions) > 1000:
                    self.transactions = self.transactions[-1000:]
        
        return new_transactions
    
    async def start_websocket_tracking(self):
        """Start real-time tracking using websockets"""
        async with connect("wss://api.mainnet-beta.solana.com") as websocket:
            subscription_ids = []
            
            # Subscribe to each wallet
            for wallet in self.wallets:
                try:
                    pubkey = PublicKey(wallet)
                    await websocket.account_subscribe(pubkey)
                    
                    # Get subscription ID
                    resp = await websocket.recv()
                    subscription_id = resp[0].result
                    subscription_ids.append(subscription_id)
                    
                    logger.info(f"Subscribed to wallet {wallet} with ID {subscription_id}")
                except Exception as e:
                    logger.error(f"Error subscribing to wallet {wallet}: {e}")
            
            # Listen for events
            while True:
                try:
                    notification = await websocket.recv()
                    
                    # Process notification
                    if notification and len(notification) > 0:
                        # Extract transaction signature
                        signature = None
                        
                        # Process notification data
                        # This is a simplified example - actual implementation would need to parse the notification
                        
                        if signature:
                            # Get transaction details
                            tx_details = await self.get_transaction_details(signature)
                            
                            if tx_details and tx_details.get('token_transfers'):
                                # Add to transaction history
                                self.transactions.append(tx_details)
                                
                                # Keep transaction history limited
                                if len(self.transactions) > 1000:
                                    self.transactions = self.transactions[-1000:]
                                
                                logger.info(f"New transaction detected: {signature}")
                                
                                # Return the new transaction
                                yield tx_details
                
                except Exception as e:
                    logger.error(f"Error processing websocket notification: {e}")
                    await asyncio.sleep(1)

async def main():
    """Run the Solana whale tracker"""
    tracker = SolanaWhaleTracker()
    
    # Add FWOG token
    tracker.add_token(
        "FWoGMQZcQVg7xqp8QtJ4zJUF7jtvV4Y7SJ61P8UMFHo2",
        "FWOG Finance",
        "FWOG",
        9
    )
    
    # Track transactions
    transactions = await tracker.track_transactions()
    
    print(f"Found {len(transactions)} transactions from whale wallets")
    
    # Print transaction details
    for tx in transactions[:5]:  # Show first 5 transactions
        print(f"\nTransaction: {tx.get('signature')}")
        print(f"Time: {tx.get('timestamp')}")
        print(f"DEX: {tx.get('dex')}")
        print(f"Type: {tx.get('transaction_type')}")
        
        for transfer in tx.get('token_transfers', []):
            print(f"Token: {transfer.get('token_symbol')} ({transfer.get('token_name')})")
            print(f"Amount: {transfer.get('amount')} (${transfer.get('value_usd', 0):.2f})")
            print(f"Action: {transfer.get('action')}")

if __name__ == "__main__":
    asyncio.run(main())
