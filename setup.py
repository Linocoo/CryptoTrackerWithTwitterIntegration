#!/usr/bin/env python3
"""
Setup script for Crypto Tracker
"""

import os
import sys
import subprocess
import platform

def create_virtual_environment():
    """Create a virtual environment"""
    print("Creating virtual environment...")
    
    # Check if venv exists
    if os.path.exists(".venv"):
        print("Virtual environment already exists.")
        return True
    
    try:
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
        print("Virtual environment created successfully.")
        return True
    except subprocess.CalledProcessError:
        print("Failed to create virtual environment.")
        return False

def install_dependencies():
    """Install dependencies from requirements.txt"""
    print("Installing dependencies...")
    
    # Determine the pip path based on the OS
    if platform.system() == "Windows":
        pip_path = os.path.join(".venv", "Scripts", "pip")
    else:
        pip_path = os.path.join(".venv", "bin", "pip")
    
    try:
        # Upgrade pip first
        subprocess.run([pip_path, "install", "--upgrade", "pip"], check=True)
        
        # Install dependencies
        subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
        print("Dependencies installed successfully.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install dependencies: {e}")
        return False

def setup_env_file():
    """Set up the .env file"""
    if not os.path.exists(".env"):
        print("Creating .env file from template...")
        try:
            with open(".env.example", "r") as example_file:
                with open(".env", "w") as env_file:
                    env_file.write(example_file.read())
            print(".env file created. Please edit it to add your API keys.")
        except Exception as e:
            print(f"Failed to create .env file: {e}")
    else:
        print(".env file already exists.")

def main():
    """Main setup function"""
    print("Setting up Crypto Tracker...")
    
    # Create virtual environment
    if not create_virtual_environment():
        print("Setup failed at virtual environment creation.")
        return
    
    # Install dependencies
    if not install_dependencies():
        print("Setup failed at dependency installation.")
        return
    
    # Set up .env file
    setup_env_file()
    
    print("\nSetup complete!")
    print("\nTo activate the virtual environment:")
    if platform.system() == "Windows":
        print("    .venv\\Scripts\\activate")
    else:
        print("    source .venv/bin/activate")
    
    print("\nTo run the crypto tracker:")
    print("    python run_tracker.py")

if __name__ == "__main__":
    main()
