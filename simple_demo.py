#!/usr/bin/env python3
"""
Simple demonstration of the Crypto Tracker functionality
"""

import os
import asyncio
import json
from dotenv import load_dotenv
from token_verification import TokenVerifier

async def demo_verification():
    """Demonstrate token verification functionality"""
    print("=" * 50)
    print("CRYPTO TRACKER DEMO - TOKEN VERIFICATION")
    print("=" * 50)
    
    # Initialize the token verifier
    verifier = TokenVerifier()
    
    # Example tokens to verify
    eth_tokens = [
        ("0x1f9840a85d5af5bf1d1762f925bdaddc4201f984", "Uniswap (UNI)"),
        ("0x514910771af9ca656af840dff83e8264ecf986ca", "Chainlink (LINK)"),
        ("0xdac17f958d2ee523a2206206994597c13d831ec7", "Tether (USDT)")
    ]
    
    sol_tokens = [
        ("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "USDC on Solana")
    ]
    
    print("\nVerifying Ethereum tokens...")
    for token_address, token_name in eth_tokens:
        print(f"\nChecking {token_name} ({token_address})")
        result = await verifier.verify_token(token_address)
        
        # Display results
        print(f"  Is Safe: {'✅ Yes' if result['is_safe'] else '❌ No'}")
        
        if result.get('rugcheck_results'):
            risk_score = result['rugcheck_results'].get('risk_score', 'N/A')
            print(f"  Risk Score: {risk_score}")
            
            if result['rugcheck_results'].get('is_honeypot'):
                print("  ⚠️ Potential honeypot detected!")
                
            if result['rugcheck_results'].get('warnings'):
                print("  Warnings:", ", ".join(result['rugcheck_results'].get('warnings', [])))
        
        if result.get('tweetscout_results'):
            twitter = result['tweetscout_results'].get('twitter_followers', 'N/A')
            telegram = result['tweetscout_results'].get('telegram_members', 'N/A')
            print(f"  Social: Twitter ({twitter} followers), Telegram ({telegram} members)")
            
            if result['tweetscout_results'].get('suspicious_activity'):
                print("  ⚠️ Suspicious social media activity detected!")
    
    print("\nVerifying Solana tokens...")
    for token_address, token_name in sol_tokens:
        print(f"\nChecking {token_name} ({token_address})")
        result = await verifier.verify_token(token_address, chain='solana')
        
        # Display results
        print(f"  Is Safe: {'✅ Yes' if result['is_safe'] else '❌ No'}")

async def demo_wallet_tracking():
    """Demonstrate wallet tracking functionality (simplified)"""
    print("\n" + "=" * 50)
    print("CRYPTO TRACKER DEMO - WALLET TRACKING")
    print("=" * 50)
    
    # Example wallet addresses
    wallets = [
        "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
        "0x28C6c06298d514Db089934071355E5743bf21d60"
    ]
    
    print("\nWallets to track:")
    for wallet in wallets:
        print(f"  - {wallet}")
    
    print("\nIn a full implementation, we would:")
    print("1. Monitor these wallets for new transactions")
    print("2. Identify new tokens they interact with")
    print("3. Verify those tokens for safety")
    print("4. Optionally buy verified tokens automatically")

async def main():
    """Run the demo"""
    load_dotenv()
    
    print("\nCRYPTO TRACKER DEMO")
    print("This is a simplified demonstration of the Crypto Tracker functionality.")
    print("For full functionality, use run_tracker.py after setting up your .env file.")
    
    # Demo token verification
    await demo_verification()
    
    # Demo wallet tracking
    await demo_wallet_tracking()
    
    print("\n" + "=" * 50)
    print("DEMO COMPLETE")
    print("=" * 50)
    print("\nTo use the full Crypto Tracker:")
    print("1. Ensure your .env file is properly configured")
    print("2. Run: python run_tracker.py --interactive")

if __name__ == "__main__":
    asyncio.run(main())
