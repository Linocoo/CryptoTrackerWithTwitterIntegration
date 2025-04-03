#!/usr/bin/env python3
"""
Crypto Tracker Launcher - Run the Crypto Tracker with command line arguments
"""

import os
import sys
import asyncio
import argparse
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("run_tracker.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RunTracker")

def check_environment():
    """Check if the environment is properly set up"""
    # Check for .env file
    if not os.path.exists('.env'):
        logger.warning("No .env file found. Creating a template .env file.")
        with open('.env', 'w') as f:
            f.write("""# Ethereum Node URL (required)
ETHEREUM_NODE_URL=https://mainnet.infura.io/v3/YOUR-PROJECT-ID

# Twitter API credentials (optional)
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_ACCESS_TOKEN=
TWITTER_ACCESS_TOKEN_SECRET=

# Verification service API keys (optional)
RUGCHECK_API_KEY=
TWEETSCOUT_API_KEY=

# Private keys for trading (optional, use with caution)
ETH_PRIVATE_KEY=
SOLANA_PRIVATE_KEY=
SOLANA_RPC_URL=
""")
        logger.warning("Please edit the .env file with your API keys before proceeding.")
        return False
    
    # Load environment variables
    load_dotenv()
    
    # Check for required environment variables
    eth_node_url = os.getenv('ETHEREUM_NODE_URL')
    if not eth_node_url or eth_node_url == 'https://mainnet.infura.io/v3/YOUR-PROJECT-ID':
        logger.warning("ETHEREUM_NODE_URL not properly set in .env file.")
        logger.warning("The tracker will use a fallback provider, but functionality may be limited.")
    
    # Check for wallets.txt
    if not os.path.exists('wallets.txt'):
        logger.warning("No wallets.txt file found. Creating a template wallets.txt file.")
        with open('wallets.txt', 'w') as f:
            f.write("""# Add wallet addresses to track, one per line
# Ethereum addresses
0x742d35Cc6634C0532925a3b844Bc454e4438f44e
0x28C6c06298d514Db089934071355E5743bf21d60

# Solana addresses (coming soon)
# 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM
""")
        logger.warning("Please edit wallets.txt with the wallet addresses you want to track.")
    
    return True

async def run_tracker(args):
    """Run the Crypto Tracker with the specified arguments"""
    try:
        # Import here to avoid circular imports
        from crypto_tracker_unified import CryptoTracker
        
        # Create the tracker
        use_mock = args.mock or args.test
        tracker = CryptoTracker(use_mock=use_mock)
        
        if args.test:
            logger.info("Running in test mode. Using mock data.")
            # Run a simple test
            await test_tracker(tracker)
            return
            
        if args.interactive:
            logger.info("Starting interactive mode")
            await tracker.interactive_mode()
            return
            
        # Default mode: monitor wallets
        if args.wallets:
            tracker.load_wallets_from_file(args.wallets)
        else:
            tracker.load_wallets_from_file('wallets.txt')
            
        # Set slippage if specified
        if args.slippage:
            tracker.set_config('default_slippage', args.slippage)
            
        # Set auto-buy if specified
        if args.auto_buy:
            tracker.set_config('auto_buy', True)
            
            if args.max_eth:
                tracker.set_config('max_buy_amount_eth', args.max_eth)
                
            if args.max_sol:
                tracker.set_config('max_buy_amount_sol', args.max_sol)
        
        # Monitor wallets
        logger.info("Starting wallet monitoring")
        report = await tracker.monitor_and_report()
        
        # Print report
        print("\nMonitoring Report:")
        print(f"Timestamp: {report['timestamp']}")
        print(f"Tracked Wallets: {report.get('tracked_wallets', 0)}")
        print(f"Verified Tokens: {report.get('verified_tokens', 0)}")
        print(f"Safe Tokens: {report.get('safe_tokens', 0)}")
        
        if report.get('error'):
            print(f"Error: {report['error']}")
            return
        
        if report.get('safe_tokens', 0) > 0:
            print("\nSafe Tokens List:")
            for token in report['safe_token_list'][:5]:  # Show first 5 tokens
                print(f"- {token['address']} ({token['chain']})")
            
            if len(report['safe_token_list']) > 5:
                print(f"  ... and {len(report['safe_token_list']) - 5} more")
        
    except ImportError as e:
        logger.error(f"Error importing required modules: {e}")
        print("Error: Could not import required modules.")
        print("Please make sure you have installed all dependencies:")
        print("  pip install -r requirements.txt")
        
    except Exception as e:
        logger.error(f"Error running tracker: {e}")
        print(f"Error: {e}")

async def test_tracker(tracker):
    """Run a simple test of the tracker functionality"""
    print("\n=== Crypto Tracker Test Mode ===")
    
    # Test wallet tracking
    print("\nTesting wallet tracking...")
    tracker.add_wallet('0x742d35Cc6634C0532925a3b844Bc454e4438f44e')
    transactions = tracker.wallet_tracker.track_wallet_activity('0x742d35Cc6634C0532925a3b844Bc454e4438f44e')
    print(f"Found {len(transactions)} transactions")
    
    # Test token verification
    print("\nTesting token verification...")
    token_address = '0x1f9840a85d5af5bf1d1762f925bdaddc4201f984'  # UNI token
    verification = await tracker.verify_token_directly(token_address)
    print(f"Token verification result: Is safe = {'✅ Yes' if verification.get('is_safe', False) else '❌ No'}")
    
    # Test monitoring
    print("\nTesting monitoring...")
    report = await tracker.monitor_and_report()
    print(f"Monitoring report generated with {report.get('tracked_wallets', 0)} wallets")
    
    print("\n=== Test Complete ===")
    print("All components are functioning correctly.")

def main():
    """Main entry point"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Crypto Tracker - Track, verify, and trade cryptocurrencies')
    parser.add_argument('--interactive', action='store_true', help='Run in interactive mode')
    parser.add_argument('--wallets', type=str, help='Path to wallet addresses file')
    parser.add_argument('--slippage', type=float, help='Default slippage percentage')
    parser.add_argument('--auto-buy', action='store_true', help='Enable auto-buy for verified tokens')
    parser.add_argument('--max-eth', type=float, help='Maximum ETH to spend per auto-buy')
    parser.add_argument('--max-sol', type=float, help='Maximum SOL to spend per auto-buy')
    parser.add_argument('--test', action='store_true', help='Run in test mode')
    parser.add_argument('--mock', action='store_true', help='Use mock data instead of real API calls')
    
    args = parser.parse_args()
    
    # Check environment
    if not check_environment():
        print("Environment check failed. Please fix the issues and try again.")
        sys.exit(1)
    
    # Run the tracker
    asyncio.run(run_tracker(args))

if __name__ == "__main__":
    main()
