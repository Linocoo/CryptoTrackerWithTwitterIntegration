#!/usr/bin/env python3
"""
Crypto Tracker Unified - A comprehensive tool for tracking, verifying, and trading cryptocurrencies
"""

import os
import json
import time
import asyncio
import logging
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv

# Import our custom modules
from token_verification import TokenVerifier
from token_trader import TokenTrader
from wallet_tracker import WalletTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("crypto_tracker.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("CryptoTracker")

class CryptoTracker:
    """Unified class that combines wallet tracking, token verification, and trading"""
    
    def __init__(self, use_mock=False):
        """Initialize the CryptoTracker with all components"""
        load_dotenv()
        
        # Store configuration
        self.config = {
            'default_slippage': 0.5,
            'verification_cache_time': 3600,  # 1 hour in seconds
            'auto_buy': False,  # Whether to automatically buy verified tokens
            'max_buy_amount_eth': 0.1,  # Maximum amount to spend on auto-buys (ETH)
            'max_buy_amount_sol': 1.0,  # Maximum amount to spend on auto-buys (SOL),
            'use_mock': use_mock  # Whether to use mock classes for testing
        }
        
        # Initialize components with error handling
        try:
            logger.info(f"Initializing CryptoTracker with use_mock={use_mock}")
            self.wallet_tracker = WalletTracker(use_mock=use_mock)
            self.token_verifier = self.wallet_tracker.token_verifier
            self.token_trader = self.wallet_tracker.token_trader
        except Exception as e:
            logger.error(f"Error initializing components: {e}")
            logger.info("Falling back to mock implementations")
            # Create mock implementations
            self.wallet_tracker = WalletTracker(use_mock=True)
            self.token_verifier = TokenVerifier()
            self.token_trader = self.wallet_tracker.token_trader
        
    async def track_and_verify(self, wallet_address):
        """Track a wallet's activity and verify any tokens it interacts with"""
        logger.info(f"Tracking and verifying tokens for wallet: {wallet_address}")
        
        # Add wallet to tracking list
        self.wallet_tracker.add_wallet(wallet_address)
        
        # Get wallet activity
        transactions = self.wallet_tracker.track_wallet_activity(wallet_address)
        
        if not transactions:
            logger.info("No recent transactions found")
            return []
            
        # Extract token addresses
        token_addresses = set()
        for tx in transactions:
            if tx.get('to') and hasattr(self.wallet_tracker, 'w3') and self.wallet_tracker.w3.is_address(tx['to']):
                token_addresses.add(tx['to'])
        
        # Verify each token
        verified_tokens = []
        for token in token_addresses:
            try:
                verification = await self.wallet_tracker.verify_token(token)
                verified_tokens.append(verification)
                
                # Auto-buy if enabled and token is safe
                if self.config['auto_buy'] and verification and verification.get('is_safe', False):
                    await self.auto_buy_token(token, verification)
            except Exception as e:
                logger.error(f"Error verifying token {token}: {e}")
                
        return verified_tokens
    
    async def auto_buy_token(self, token_address, verification, chain='ethereum'):
        """Automatically buy a token if it passes verification"""
        if not verification or not verification.get('is_safe', False):
            logger.warning(f"Token {token_address} is not safe. Auto-buy skipped.")
            return False
            
        logger.info(f"Auto-buying verified token: {token_address}")
        
        try:
            # Determine amount based on chain
            if chain.lower() == 'ethereum':
                amount = self.config['max_buy_amount_eth']
                result = await self.wallet_tracker.buy_verified_token(
                    token_address, 
                    amount, 
                    chain, 
                    self.config['default_slippage']
                )
            elif chain.lower() == 'solana':
                amount = self.config['max_buy_amount_sol']
                result = await self.wallet_tracker.buy_verified_token(
                    token_address, 
                    amount, 
                    chain, 
                    self.config['default_slippage']
                )
            else:
                logger.error(f"Unsupported chain for auto-buy: {chain}")
                return False
                
            if result:
                logger.info(f"Auto-buy successful: {result}")
                return result
            else:
                logger.error(f"Auto-buy failed for token: {token_address}")
                return False
        except Exception as e:
            logger.error(f"Error during auto-buy of token {token_address}: {e}")
            return False
    
    def set_config(self, config_key, value):
        """Update configuration settings"""
        if config_key in self.config:
            self.config[config_key] = value
            logger.info(f"Updated config: {config_key} = {value}")
            
            # Apply slippage setting to trader
            if config_key == 'default_slippage':
                self.wallet_tracker.set_slippage(value)
                
            return True
        else:
            logger.error(f"Unknown config key: {config_key}")
            return False
    
    def load_wallets_from_file(self, filename):
        """Load wallet addresses from a file"""
        try:
            count = self.wallet_tracker.load_wallets_from_file(filename)
            logger.info(f"Loaded {count} wallets from {filename}")
            return count
        except Exception as e:
            logger.error(f"Error loading wallets from file {filename}: {e}")
            return 0
    
    def get_safe_tokens(self):
        """Get a list of all verified safe tokens"""
        safe_tokens = []
        for address, verification in self.wallet_tracker.verified_tokens.items():
            if verification.get('is_safe', False):
                safe_tokens.append({
                    'address': address,
                    'chain': verification.get('chain', 'ethereum'),
                    'verification': verification
                })
        return safe_tokens
    
    async def verify_token_directly(self, token_address, chain='ethereum'):
        """Directly verify a token without tracking a wallet"""
        logger.info(f"Directly verifying token: {token_address} on {chain}")
        try:
            verification = await self.wallet_tracker.verify_token(token_address, chain)
            return verification
        except Exception as e:
            logger.error(f"Error verifying token {token_address}: {e}")
            return {
                'token_address': token_address,
                'chain': chain,
                'is_safe': False,
                'error': str(e),
                'timestamp': datetime.now().timestamp()
            }
    
    async def monitor_and_report(self):
        """Monitor tracked wallets and report findings"""
        logger.info("Starting wallet monitoring...")
        
        try:
            # Monitor wallets
            transactions = self.wallet_tracker.monitor_wallets()
            
            # Get safe tokens
            safe_tokens = self.get_safe_tokens()
            
            logger.info(f"Found {len(safe_tokens)} safe tokens across all tracked wallets")
            
            # Generate report
            report = {
                'timestamp': datetime.now().isoformat(),
                'tracked_wallets': len(self.wallet_tracker.tracked_wallets),
                'verified_tokens': len(self.wallet_tracker.verified_tokens),
                'safe_tokens': len(safe_tokens),
                'safe_token_list': safe_tokens,
                'recent_transactions': len(transactions)
            }
            
            return report
        except Exception as e:
            logger.error(f"Error during monitoring and reporting: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }

    async def interactive_mode(self):
        """Run the tracker in interactive mode"""
        print("\n=== Crypto Tracker Interactive Mode ===")
        
        # Configure settings
        slippage = input("Enter default slippage percentage (default 0.5%): ")
        if slippage:
            try:
                self.set_config('default_slippage', float(slippage))
            except ValueError:
                print("Invalid slippage value. Using default 0.5%")
        
        auto_buy = input("Enable auto-buy? (y/n, default: n): ").lower()
        if auto_buy == 'y':
            self.set_config('auto_buy', True)
            
            max_eth = input("Max ETH per auto-buy (default 0.1): ")
            if max_eth:
                try:
                    self.set_config('max_buy_amount_eth', float(max_eth))
                except ValueError:
                    print("Invalid amount. Using default 0.1 ETH")
            
            max_sol = input("Max SOL per auto-buy (default 1.0): ")
            if max_sol:
                try:
                    self.set_config('max_buy_amount_sol', float(max_sol))
                except ValueError:
                    print("Invalid amount. Using default 1.0 SOL")
        
        # Load wallets
        wallets_file = input("Enter path to wallets file (default: wallets.txt): ")
        if not wallets_file:
            wallets_file = "wallets.txt"
        
        self.load_wallets_from_file(wallets_file)
        
        # Main interactive loop
        while True:
            print("\n=== Crypto Tracker Menu ===")
            print("1. Monitor wallets")
            print("2. Verify specific token")
            print("3. Buy verified token")
            print("4. List safe tokens")
            print("5. Add wallet to track")
            print("6. Update settings")
            print("7. Exit")
            
            choice = input("\nEnter choice (1-7): ")
            
            if choice == '1':
                print("Monitoring wallets...")
                report = await self.monitor_and_report()
                print(f"Monitoring report: {json.dumps(report, indent=2)}")
                
            elif choice == '2':
                token = input("Enter token address: ")
                chain = input("Enter chain (ethereum/solana, default: ethereum): ")
                if not chain:
                    chain = "ethereum"
                    
                print(f"Verifying token {token} on {chain}...")
                verification = await self.verify_token_directly(token, chain)
                
                print(f"Verification result: {json.dumps(verification, indent=2)}")
                
            elif choice == '3':
                token = input("Enter token address: ")
                chain = input("Enter chain (ethereum/solana, default: ethereum): ")
                if not chain:
                    chain = "ethereum"
                    
                amount = input(f"Enter amount in {chain.upper()}: ")
                try:
                    amount = float(amount)
                except ValueError:
                    print("Invalid amount")
                    continue
                
                print(f"Buying {amount} {chain.upper()} of token {token}...")
                
                # First verify
                verification = await self.verify_token_directly(token, chain)
                if verification and verification.get('is_safe', False):
                    result = await self.wallet_tracker.buy_verified_token(token, amount, chain)
                    print(f"Purchase result: {json.dumps(result, indent=2)}")
                else:
                    print(f"Token {token} failed verification. Purchase aborted.")
                
            elif choice == '4':
                safe_tokens = self.get_safe_tokens()
                print(f"Found {len(safe_tokens)} safe tokens:")
                for token in safe_tokens:
                    print(f"- {token['address']} ({token['chain']})")
                
            elif choice == '5':
                wallet = input("Enter wallet address: ")
                added = self.wallet_tracker.add_wallet(wallet)
                if added:
                    print(f"Added wallet {wallet} to tracking list")
                else:
                    print(f"Failed to add wallet {wallet}")
                
            elif choice == '6':
                print("\nUpdate settings:")
                print("1. Slippage")
                print("2. Auto-buy")
                print("3. Max buy amounts")
                
                setting = input("Enter setting to update (1-3): ")
                
                if setting == '1':
                    slippage = input("Enter new slippage percentage: ")
                    try:
                        self.set_config('default_slippage', float(slippage))
                        print(f"Updated slippage to {slippage}%")
                    except ValueError:
                        print("Invalid slippage value")
                
                elif setting == '2':
                    auto_buy = input("Enable auto-buy? (y/n): ").lower()
                    self.set_config('auto_buy', auto_buy == 'y')
                    print(f"Auto-buy {'enabled' if auto_buy == 'y' else 'disabled'}")
                
                elif setting == '3':
                    max_eth = input("Max ETH per auto-buy: ")
                    max_sol = input("Max SOL per auto-buy: ")
                    
                    try:
                        if max_eth:
                            self.set_config('max_buy_amount_eth', float(max_eth))
                        if max_sol:
                            self.set_config('max_buy_amount_sol', float(max_sol))
                        print("Updated max buy amounts")
                    except ValueError:
                        print("Invalid amount")
                
            elif choice == '7':
                print("Exiting Crypto Tracker...")
                break
                
            else:
                print("Invalid choice. Please enter a number between 1 and 7.")

async def main():
    """Main function to demonstrate usage"""
    # Create tracker with mock mode for testing
    tracker = CryptoTracker(use_mock=True)
    
    # Configure settings
    tracker.set_config('default_slippage', 1.0)  # 1% slippage
    tracker.set_config('auto_buy', False)  # Disable auto-buying for safety
    
    # Example wallet to track
    example_wallet = '0x742d35Cc6634C0532925a3b844Bc454e4438f44e'
    
    # Track and verify tokens
    verified_tokens = await tracker.track_and_verify(example_wallet)
    
    print(f"\nVerified {len(verified_tokens)} tokens for wallet {example_wallet}")
    
    # Verify a specific token
    token_address = '0x1f9840a85d5af5bf1d1762f925bdaddc4201f984'  # UNI token
    verification = await tracker.verify_token_directly(token_address)
    
    print(f"\nToken Verification Result for {token_address}:")
    print(f"Is Safe: {'✅ Yes' if verification.get('is_safe', False) else '❌ No'}")
    
    # Generate monitoring report
    report = await tracker.monitor_and_report()
    print(f"\nMonitoring Report: {json.dumps(report, indent=2)}")
    
    print("\nTo run in interactive mode, use: python run_tracker.py --interactive")

if __name__ == "__main__":
    asyncio.run(main())
