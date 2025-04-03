#!/usr/bin/env python3
"""
Dependency checker for Crypto Tracker
"""

import importlib
import sys
import subprocess
import os
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("setup.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("DependencyChecker")

def check_dependency(module_name, package_name=None):
    """Check if a dependency is installed"""
    if package_name is None:
        package_name = module_name
        
    try:
        importlib.import_module(module_name)
        print(f"✅ {package_name} is installed")
        return True
    except ImportError:
        print(f"❌ {package_name} is not installed")
        return False

def create_requirements_file(dependencies, optional_dependencies):
    """Create or update requirements.txt file"""
    try:
        with open('requirements.txt', 'w') as f:
            # Write required dependencies
            for _, package_name in dependencies:
                f.write(f"{package_name}\n")
            
            # Write optional dependencies as comments
            f.write("\n# Optional dependencies\n")
            for _, package_name in optional_dependencies:
                f.write(f"# {package_name}\n")
        
        print("✅ Created/updated requirements.txt file")
        return True
    except Exception as e:
        print(f"❌ Failed to create requirements.txt: {e}")
        return False

def check_files():
    """Check if essential files exist"""
    essential_files = [
        ('token_verification.py', 'Token verification module'),
        ('wallet_tracker.py', 'Wallet tracking module'),
        ('token_trader.py', 'Token trading module'),
        ('crypto_tracker_unified.py', 'Main crypto tracker module'),
        ('run_tracker.py', 'Launcher script')
    ]
    
    print("\nChecking essential files:")
    missing_files = []
    
    for filename, description in essential_files:
        if os.path.exists(filename):
            print(f"✅ {filename} ({description}) exists")
        else:
            print(f"❌ {filename} ({description}) is missing")
            missing_files.append(filename)
    
    return missing_files

def main():
    """Check all dependencies"""
    print("Checking dependencies for Crypto Tracker...\n")
    
    # List of dependencies to check
    dependencies = [
        ("web3", "web3"),
        ("dotenv", "python-dotenv"),
        ("tweepy", "tweepy"),
        ("requests", "requests"),
        ("pandas", "pandas"),
        ("bs4", "beautifulsoup4"),
        ("aiohttp", "aiohttp"),
        ("solana", "solana"),
        ("eth_account", "eth-account"),
        ("eth_typing", "eth-typing"),
        ("base58", "base58")
    ]
    
    # Optional dependencies
    optional_dependencies = [
        ("pyserum", "pyserum")
    ]
    
    # Check required dependencies
    missing = []
    for module_name, package_name in dependencies:
        if not check_dependency(module_name, package_name):
            missing.append(package_name)
    
    # Check optional dependencies
    print("\nChecking optional dependencies:")
    missing_optional = []
    for module_name, package_name in optional_dependencies:
        if not check_dependency(module_name, package_name):
            missing_optional.append(package_name)
    
    # Check essential files
    missing_files = check_files()
    
    # Create or update requirements.txt
    create_requirements_file(dependencies, optional_dependencies)
    
    # Report results
    print("\nDependency check complete!")
    
    if missing:
        print(f"\n❌ Missing {len(missing)} required dependencies:")
        for package in missing:
            print(f"  - {package}")
        
        # Offer to install missing dependencies
        install = input("\nWould you like to install the missing dependencies? (y/n): ").strip().lower()
        if install == 'y':
            cmd = [sys.executable, "-m", "pip", "install"] + missing
            print(f"\nRunning: {' '.join(cmd)}")
            try:
                subprocess.run(cmd, check=True)
                print("\nInstallation complete. Please run this script again to verify.")
                logger.info(f"Installed dependencies: {', '.join(missing)}")
            except subprocess.CalledProcessError as e:
                print(f"\nError installing dependencies: {e}")
                logger.error(f"Error installing dependencies: {e}")
    else:
        print("\n✅ All required dependencies are installed!")
    
    if missing_optional:
        print(f"\n⚠️ Missing {len(missing_optional)} optional dependencies:")
        for package in missing_optional:
            print(f"  - {package}")
        
        # Offer to install missing optional dependencies
        install = input("\nWould you like to install the optional dependencies? (y/n): ").strip().lower()
        if install == 'y':
            cmd = [sys.executable, "-m", "pip", "install"] + missing_optional
            print(f"\nRunning: {' '.join(cmd)}")
            try:
                subprocess.run(cmd, check=True)
                print("\nInstallation complete. Please run this script again to verify.")
                logger.info(f"Installed optional dependencies: {', '.join(missing_optional)}")
            except subprocess.CalledProcessError:
                print("\nSome optional dependencies could not be installed.")
                print("This is okay - the core functionality will still work.")
                logger.warning("Some optional dependencies could not be installed")
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("\n⚠️ No .env file found. You'll need to create one with your API keys.")
        
        # Offer to create a basic .env file
        create_env = input("\nWould you like to create a basic .env file? (y/n): ").strip().lower()
        if create_env == 'y':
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
            print("\n✅ Created basic .env file. Please edit it to add your API keys.")
            logger.info("Created .env file template")
    
    # Check if wallets.txt exists
    if not os.path.exists('wallets.txt'):
        print("\n⚠️ No wallets.txt file found. You'll need to create one with wallet addresses to track.")
        
        # Offer to create a basic wallets.txt file
        create_wallets = input("\nWould you like to create a basic wallets.txt file? (y/n): ").strip().lower()
        if create_wallets == 'y':
            with open('wallets.txt', 'w') as f:
                f.write("""# Add wallet addresses to track, one per line
# Ethereum addresses
0x742d35Cc6634C0532925a3b844Bc454e4438f44e
0x28C6c06298d514Db089934071355E5743bf21d60

# Solana addresses (coming soon)
# 9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM
""")
            print("\n✅ Created basic wallets.txt file. Please edit it to add your wallet addresses.")
            logger.info("Created wallets.txt file template")
    
    # Provide information about mock mode
    print("\n📋 Usage Information:")
    print("  - To run with mock data (no API keys needed): python run_tracker.py --mock")
    print("  - To run in interactive mode: python run_tracker.py --interactive")
    print("  - To run tests: python run_tracker.py --test")
    print("  - For more options: python run_tracker.py --help")
    
    print("\nSetup check complete!")
    logger.info("Setup check completed successfully")

if __name__ == "__main__":
    main()
