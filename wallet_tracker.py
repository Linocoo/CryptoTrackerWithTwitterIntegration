from web3 import Web3
import json
import os
import logging
from dotenv import load_dotenv
import tweepy
import requests
from datetime import datetime
import pandas as pd
import asyncio
from token_verification import TokenVerifier
from token_trader import TokenTrader

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("wallet_tracker.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("WalletTracker")

class WalletTracker:
    def __init__(self, use_mock=False):
        load_dotenv()
        
        if use_mock:
            logger.info("Initializing WalletTracker in mock mode")
            self.w3 = MockWeb3()
            self.twitter_api = MockTwitterAPI()
            self.token_verifier = TokenVerifier()
            self.token_trader = MockTokenTrader()
        else:
            logger.info("Initializing WalletTracker with real providers")
            # Initialize Web3 (using Ethereum mainnet)
            eth_node_url = os.getenv('ETHEREUM_NODE_URL', 'https://mainnet.infura.io/v3/YOUR-PROJECT-ID')
            
            # Check if the URL is properly formatted
            if eth_node_url and eth_node_url != 'https://mainnet.infura.io/v3/YOUR-PROJECT-ID':
                try:
                    self.w3 = Web3(Web3.HTTPProvider(eth_node_url))
                    if not self.w3.is_connected():
                        logger.warning("Could not connect to Ethereum node. Using fallback provider.")
                        self.w3 = Web3(Web3.HTTPProvider('https://mainnet.infura.io/v3/00000000000000000000000000000000'))
                except Exception as e:
                    logger.error(f"Error connecting to Ethereum node: {e}")
                    self.w3 = Web3(Web3.HTTPProvider('https://mainnet.infura.io/v3/00000000000000000000000000000000'))
            else:
                # Use a fallback provider for testing
                self.w3 = Web3(Web3.HTTPProvider('https://mainnet.infura.io/v3/00000000000000000000000000000000'))
                logger.warning("Using fallback Ethereum provider. Set ETHEREUM_NODE_URL for production use.")
            
            # Initialize social media API connections
            self.twitter_api = self._setup_twitter()
            
            # Initialize token verifier
            self.token_verifier = TokenVerifier()
            
            # Initialize token trader
            self.token_trader = TokenTrader()
        
        # Store wallet addresses to track
        self.tracked_wallets = []
        
        # Store contract information
        self.contracts = {}
        
        # Store verified tokens
        self.verified_tokens = {}

    def _setup_twitter(self):
        """Setup Twitter API connection"""
        try:
            auth = tweepy.OAuth1UserHandler(
                os.getenv('TWITTER_API_KEY'),
                os.getenv('TWITTER_API_SECRET'),
                os.getenv('TWITTER_ACCESS_TOKEN'),
                os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
            )
            return tweepy.API(auth)
        except Exception as e:
            logger.error(f"Error setting up Twitter API: {e}")
            return MockTwitterAPI()

    def add_wallet(self, address):
        """Add a wallet address to track"""
        try:
            if self.w3.is_address(address):
                normalized_address = self.w3.to_checksum_address(address)
                if normalized_address not in self.tracked_wallets:
                    self.tracked_wallets.append(normalized_address)
                    logger.info(f"Added wallet {normalized_address} to tracking list")
                    return True
            else:
                logger.warning(f"Invalid Ethereum address: {address}")
        except Exception as e:
            logger.error(f"Error adding wallet {address}: {e}")
        return False

    def load_wallets_from_file(self, filename):
        """Load wallet addresses from a file"""
        try:
            with open(filename, 'r') as file:
                addresses = file.read().splitlines()
                added_count = 0
                for address in addresses:
                    address = address.strip()
                    if address and not address.startswith('#'):  # Skip empty lines and comments
                        if self.add_wallet(address):
                            added_count += 1
                logger.info(f"Added {added_count} wallets from {filename}")
                return added_count
        except FileNotFoundError:
            logger.error(f"File {filename} not found")
        except Exception as e:
            logger.error(f"Error loading wallets from file {filename}: {e}")
        return 0

    def track_wallet_activity(self, address):
        """Track recent transactions for a specific wallet"""
        try:
            # Get the latest block number
            latest_block = self.w3.eth.block_number
            
            # Get recent transactions
            transactions = []
            for i in range(latest_block - 100, latest_block):
                try:
                    block = self.w3.eth.get_block(i, full_transactions=True)
                    for tx in block.transactions:
                        if tx['from'].lower() == address.lower() or (tx['to'] and tx['to'].lower() == address.lower()):
                            transactions.append({
                                'hash': tx['hash'].hex(),
                                'from': tx['from'],
                                'to': tx['to'],
                                'value': self.w3.from_wei(tx['value'], 'ether'),
                                'block': i
                            })
                except Exception as block_error:
                    logger.error(f"Error processing block {i}: {block_error}")
                    continue
            
            return transactions
        except Exception as e:
            logger.error(f"Error tracking wallet activity: {e}")
            return []

    def parse_contract(self, contract_address):
        """Parse contract information"""
        try:
            # Get contract ABI (you'll need to implement this based on your needs)
            contract_abi = self._get_contract_abi(contract_address)
            
            if contract_abi:
                contract = self.w3.eth.contract(address=contract_address, abi=contract_abi)
                self.contracts[contract_address] = contract
                return {
                    'address': contract_address,
                    'functions': [func.function_identifier for func in contract.all_functions()]
                }
        except Exception as e:
            logger.error(f"Error parsing contract: {e}")
        return None

    async def verify_token(self, token_address, chain='ethereum'):
        """Verify a token using Rugcheck and TweetScout services"""
        if token_address in self.verified_tokens:
            # Check if verification is recent (less than 1 hour old)
            last_check = self.verified_tokens[token_address].get('timestamp', 0)
            current_time = datetime.now().timestamp()
            if current_time - last_check < 3600:  # 1 hour in seconds
                return self.verified_tokens[token_address]
        
        # Perform new verification
        result = await self.token_verifier.verify_token(token_address, chain)
        
        # Store result
        if result:
            self.verified_tokens[token_address] = result
            
        return result

    def is_token_safe(self, token_address, chain='ethereum'):
        """Check if a token is safe based on verification results"""
        verification = self.verified_tokens.get(token_address)
        
        if not verification:
            logger.warning(f"Token {token_address} has not been verified yet. Use verify_token() first.")
            return False
            
        return verification.get('is_safe', False)

    async def buy_verified_token(self, token_address, amount, chain='ethereum', slippage=None):
        """Buy a token only if it passes verification"""
        # First verify the token
        verification_result = await self.verify_token(token_address, chain)
        
        if not verification_result or not verification_result.get('is_safe', False):
            logger.warning(f"Token {token_address} failed verification. Purchase aborted.")
            return False
            
        logger.info(f"Token {token_address} passed verification. Proceeding with purchase...")
        
        # Buy the token based on the chain
        if chain.lower() == 'ethereum':
            return await self.token_trader.buy_verified_token_eth(token_address, amount, slippage)
        elif chain.lower() == 'solana':
            return await self.token_trader.buy_verified_token_solana(token_address, amount, slippage)
        else:
            logger.error(f"Unsupported chain: {chain}")
            return False
    
    def set_slippage(self, slippage_percentage):
        """Set the default slippage percentage for trades"""
        return self.token_trader.set_slippage(slippage_percentage)

    def _get_contract_abi(self, contract_address):
        """Get contract ABI from Etherscan or similar service"""
        # Implement based on your preferred source (Etherscan, etc.)
        pass

    def get_social_links(self, token_address):
        """Get social media links for a token"""
        try:
            # This is a placeholder - you'd typically get this from a token's website or API
            social_links = {
                'twitter': None,
                'telegram': None,
                'website': None
            }
            
            # Implementation would depend on your data source
            return social_links
        except Exception as e:
            logger.error(f"Error getting social links: {e}")
            return None

    def monitor_wallets(self):
        """Monitor all tracked wallets"""
        if not self.tracked_wallets:
            logger.warning("No wallets to monitor. Add wallets first.")
            return []
            
        all_transactions = []
        for wallet in self.tracked_wallets:
            logger.info(f"Monitoring wallet: {wallet}")
            transactions = self.track_wallet_activity(wallet)
            all_transactions.extend(transactions)
            
            if transactions:
                df = pd.DataFrame(transactions)
                logger.info(f"Found {len(transactions)} recent transactions for {wallet}")
            else:
                logger.info(f"No recent transactions found for {wallet}")
                
        return all_transactions

# Mock classes for testing
class MockWeb3:
    def __init__(self):
        self.eth = MockEth()
    
    def is_address(self, address):
        return True if address.startswith('0x') and len(address) == 42 else False
    
    def to_checksum_address(self, address):
        return address
        
    def is_connected(self):
        return True
        
    def from_wei(self, value, unit):
        return float(value) / 1e18

class MockEth:
    def __init__(self):
        self.block_number = 1000000
    
    def get_block(self, block_number, full_transactions=False):
        return MockBlock()
        
    def contract(self, address, abi):
        return MockContract()

class MockBlock:
    def __init__(self):
        self.transactions = []

class MockContract:
    def __init__(self):
        pass
    
    def all_functions(self):
        return []

class MockTwitterAPI:
    def __init__(self):
        pass

class MockTokenTrader:
    def __init__(self):
        self.slippage = 0.5
    
    def set_slippage(self, slippage_percentage):
        self.slippage = slippage_percentage
        return True
    
    async def buy_verified_token_eth(self, token_address, amount, slippage=None):
        logger.info(f"[MOCK] Buying token {token_address} with {amount} ETH")
        return {
            'success': True,
            'transaction_hash': f'0x{token_address[2:10]}',
            'amount': amount,
            'token': token_address,
            'note': 'This is a mock transaction'
        }
    
    async def buy_verified_token_solana(self, token_address, amount, slippage=None):
        logger.info(f"[MOCK] Buying token {token_address} with {amount} SOL")
        return {
            'success': True,
            'transaction_hash': f'{token_address[:8]}',
            'amount': amount,
            'token': token_address,
            'note': 'This is a mock transaction'
        }

async def main():
    """Example usage of WalletTracker"""
    # Create a tracker instance
    tracker = WalletTracker(use_mock=True)
    
    # Add wallets to track
    tracker.add_wallet('0x742d35Cc6634C0532925a3b844Bc454e4438f44e')
    tracker.add_wallet('0x28C6c06298d514Db089934071355E5743bf21d60')
    
    # Or load from file
    # tracker.load_wallets_from_file('wallets.txt')
    
    # Monitor wallet activity
    transactions = tracker.monitor_wallets()
    
    # Verify a token
    token_address = '0x1f9840a85d5af5bf1d1762f925bdaddc4201f984'  # UNI token
    verification = await tracker.verify_token(token_address)
    
    print(f"\nToken Verification Result for {token_address}:")
    print(f"Is Safe: {'✅ Yes' if verification.get('is_safe', False) else '❌ No'}")
    
    # Buy a verified token (if safe)
    if verification.get('is_safe', False):
        amount = 0.1  # ETH
        result = await tracker.buy_verified_token(token_address, amount)
        if result and result.get('success', False):
            print(f"Successfully bought {token_address} with {amount} ETH")
            print(f"Transaction hash: {result.get('transaction_hash')}")
    else:
        print(f"Token {token_address} is not safe. Purchase aborted.")

if __name__ == "__main__":
    asyncio.run(main())
