# Crypto Tracker Tool

This Python application allows you to track Ethereum and Solana wallet activity, verify tokens for safety, and automatically trade verified tokens. It includes verification through Rugcheck.xyz and TweetScout.io services to prevent scams and honeypots.

## Setup

### Automated Setup (Recommended)

1. Run the dependency checker to verify and install required packages:
```bash
python check_dependencies.py
```

2. Create a `.env` file with your API keys (the dependency checker can create a template for you):
```
ETHEREUM_NODE_URL=your_ethereum_node_url
TWITTER_API_KEY=your_twitter_api_key
TWITTER_API_SECRET=your_twitter_api_secret
TWITTER_ACCESS_TOKEN=your_twitter_access_token
TWITTER_ACCESS_TOKEN_SECRET=your_twitter_access_token_secret
RUGCHECK_API_KEY=your_rugcheck_api_key
TWEETSCOUT_API_KEY=your_tweetscout_api_key
ETH_PRIVATE_KEY=your_ethereum_private_key
SOLANA_PRIVATE_KEY=your_solana_private_key
SOLANA_RPC_URL=your_solana_rpc_url
```

3. Create a `wallets.txt` file with addresses to track (the dependency checker can create a template for you).

### Manual Setup

1. Create a virtual environment:
```bash
python -m venv .venv
```

2. Activate the virtual environment:
   - Windows: `.venv\Scripts\activate`
   - macOS/Linux: `source .venv/bin/activate`

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file as described above.

## Running the Tool

The Crypto Tracker can be run in several modes:

### Mock Mode (No API Keys Required)
```bash
python run_tracker.py --mock
```
This mode uses mock data instead of making real API calls, perfect for testing or when you don't have API keys.

### Test Mode
```bash
python run_tracker.py --test
```
Runs a series of tests to verify that all components are working correctly.

### Interactive Mode (Recommended for beginners)
```bash
python run_tracker.py --interactive
```
Provides a menu-driven interface for tracking wallets, verifying tokens, and trading.

### Track Multiple Wallets from a File
```bash
python run_tracker.py --wallets wallets.txt
```

### Enable Auto-Buy (Use with caution)
```bash
python run_tracker.py --auto-buy --max-eth 0.1 --max-sol 1.0
```

### Set Custom Slippage
```bash
python run_tracker.py --slippage 1.0
```

## Features

- Track multiple wallet addresses
- Monitor recent transactions
- Parse smart contract information
- Get social media links for tokens
- Load wallet addresses from file
- Verify tokens using Rugcheck.xyz and TweetScout.io services
- Detect potential scams and honeypots
- Analyze token social metrics and community trust
- Purchase verified tokens on Ethereum (pump.fun) and Solana (Raydium)
- Customizable slippage settings for trades
- Mock mode for testing without API keys
- Improved error handling and logging
- Caching for verification results to reduce API calls

## Troubleshooting

### Missing Dependencies
If you encounter missing dependencies, run the dependency checker:
```bash
python check_dependencies.py
```

### Environment Variables
Make sure your `.env` file contains all required variables. At minimum, you need:
- `ETHEREUM_NODE_URL` - For connecting to the Ethereum network

However, you can run the tool in mock mode without any API keys:
```bash
python run_tracker.py --mock
```

### Solana Integration
The Solana integration requires the `solana` package. If you encounter issues with Solana functionality:
1. Make sure you have the correct version of `pyserum` (0.5.0a0)
2. Set `SOLANA_RPC_URL` in your `.env` file
3. Provide a valid `SOLANA_PRIVATE_KEY` for trading

## Security Note

This script requires private keys to execute trades. Always:
- Keep your private keys secure
- Never share your .env file
- Consider using a dedicated wallet with limited funds for trading
- Test with small amounts before executing large trades
- Use the mock mode for initial testing

## Project Structure

- `run_tracker.py` - Main entry point for the application
- `crypto_tracker_unified.py` - Unified tracker that combines all components
- `wallet_tracker.py` - Core wallet tracking functionality
- `token_verification.py` - Token verification services
- `token_trader.py` - Trading functionality for Ethereum and Solana
- `check_dependencies.py` - Utility to check and install dependencies
- `simple_demo.py` - Simple demonstration script for basic functionality

## Logging

The application now includes comprehensive logging to help with debugging:
- `crypto_tracker.log` - Main application log
- `run_tracker.log` - Launcher script log
- `setup.log` - Dependency checker log

## Note

You'll need to provide your own API keys and endpoints for:
- Ethereum node (e.g., Infura)
- Twitter API
- Rugcheck.xyz (optional, will fallback to web scraping)
- TweetScout.io (optional, will fallback to web scraping)

Alternatively, you can use the mock mode which doesn't require any API keys.
