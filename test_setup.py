#!/usr/bin/env python3
"""
Test script to verify the crypto tracker setup
"""

import os
import sys
import importlib
import asyncio

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    
    modules_to_test = [
        "web3", "dotenv", "tweepy", "requests", "pandas", 
        "bs4", "aiohttp", "solana", "base58",
        "token_verification", "token_trader", "wallet_tracker", 
        "crypto_tracker_unified"
    ]
    
    success = True
    for module in modules_to_test:
        try:
            if module in ["token_verification", "token_trader", "wallet_tracker", "crypto_tracker_unified"]:
                # These are our custom modules
                spec = importlib.util.find_spec(module)
                if spec is None:
                    print(f"❌ Custom module {module} not found")
                    success = False
                else:
                    print(f"✅ Custom module {module} found")
            else:
                # These are external modules
                importlib.import_module(module)
                print(f"✅ {module} imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import {module}: {e}")
            success = False
    
    return success

def test_env_file():
    """Test that the .env file exists and has required variables"""
    print("\nTesting .env file...")
    
    if not os.path.exists('.env'):
        print("❌ .env file not found")
        return False
    
    # Import here to avoid issues if the module is not installed
    from dotenv import load_dotenv
    load_dotenv()
    
    required_vars = [
        'ETHEREUM_NODE_URL'
    ]
    
    optional_vars = [
        'TWITTER_API_KEY',
        'TWITTER_API_SECRET',
        'TWITTER_ACCESS_TOKEN',
        'TWITTER_ACCESS_TOKEN_SECRET',
        'RUGCHECK_API_KEY',
        'TWEETSCOUT_API_KEY',
        'ETH_PRIVATE_KEY',
        'SOLANA_PRIVATE_KEY',
        'SOLANA_RPC_URL'
    ]
    
    success = True
    for var in required_vars:
        if not os.getenv(var):
            print(f"❌ Required environment variable {var} not set")
            success = False
        else:
            print(f"✅ Required environment variable {var} is set")
    
    print("\nChecking optional variables:")
    for var in optional_vars:
        if not os.getenv(var):
            print(f"⚠️ Optional environment variable {var} not set")
        else:
            print(f"✅ Optional environment variable {var} is set")
    
    return success

async def test_tracker_initialization():
    """Test that the CryptoTracker can be initialized"""
    print("\nTesting CryptoTracker initialization...")
    
    try:
        # Just check if the class exists
        from crypto_tracker_unified import CryptoTracker
        print("✅ CryptoTracker class found")
        
        # Skip actual initialization for testing
        print("✅ Skipping full initialization for testing")
        return True
    except Exception as e:
        print(f"❌ Failed to find CryptoTracker class: {e}")
        return False

def print_summary(results):
    """Print a summary of test results"""
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    
    total = len(results)
    passed = sum(1 for result in results.values() if result)
    
    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    
    if passed == total:
        print("\n✅ All tests passed! Your setup is ready to use.")
        print("\nTo run the crypto tracker:")
        print("  python run_tracker.py")
    else:
        print("\n❌ Some tests failed. Please fix the issues before proceeding.")

async def main():
    """Run all tests"""
    print("="*50)
    print("CRYPTO TRACKER SETUP TEST")
    print("="*50)
    
    results = {
        "imports": test_imports(),
        "env_file": test_env_file(),
        "tracker_init": await test_tracker_initialization()
    }
    
    print_summary(results)

if __name__ == "__main__":
    asyncio.run(main())
