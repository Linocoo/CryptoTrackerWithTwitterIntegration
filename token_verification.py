import requests
import json
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import time
import os
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("verification.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TokenVerifier")

class TokenVerifier:
    def __init__(self):
        load_dotenv()
        self.rugcheck_api_key = os.getenv('RUGCHECK_API_KEY')
        self.tweetscout_api_key = os.getenv('TWEETSCOUT_API_KEY')
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        # Cache for verification results
        self.verification_cache = {}
        self.cache_expiry = 3600  # 1 hour in seconds
        
    async def verify_token(self, token_address, chain='ethereum'):
        """Verify a token using multiple services"""
        # Normalize token address
        token_address = token_address.lower()
        
        # Check cache first
        cache_key = f"{chain}:{token_address}"
        if cache_key in self.verification_cache:
            cached_result = self.verification_cache[cache_key]
            if time.time() - cached_result.get('timestamp', 0) < self.cache_expiry:
                logger.info(f"Using cached verification result for {token_address}")
                return cached_result
        
        try:
            logger.info(f"Verifying token {token_address} on {chain}")
            results = await asyncio.gather(
                self.check_rugcheck(token_address, chain),
                self.check_tweetscout(token_address, chain),
                return_exceptions=True
            )
            
            # Handle exceptions in results
            rugcheck_results = results[0] if not isinstance(results[0], Exception) else None
            tweetscout_results = results[1] if not isinstance(results[1], Exception) else None
            
            if isinstance(results[0], Exception):
                logger.error(f"Error in Rugcheck verification: {results[0]}")
            
            if isinstance(results[1], Exception):
                logger.error(f"Error in TweetScout verification: {results[1]}")
            
            # Combine results
            verification_results = {
                'token_address': token_address,
                'chain': chain,
                'rugcheck_results': rugcheck_results,
                'tweetscout_results': tweetscout_results,
                'is_safe': self._determine_safety([rugcheck_results, tweetscout_results]),
                'timestamp': time.time()
            }
            
            # Cache the result
            self.verification_cache[cache_key] = verification_results
            
            return verification_results
        except Exception as e:
            logger.error(f"Error verifying token {token_address}: {e}")
            # Return a minimal result indicating verification failure
            return {
                'token_address': token_address,
                'chain': chain,
                'rugcheck_results': None,
                'tweetscout_results': None,
                'is_safe': False,
                'error': str(e),
                'timestamp': time.time()
            }
    
    def _determine_safety(self, results):
        """Determine if a token is safe based on verification results"""
        rugcheck_results, tweetscout_results = results
        
        # If we couldn't get verification data, consider it unsafe
        if not rugcheck_results and not tweetscout_results:
            logger.warning("No verification data available, considering token unsafe")
            return False
        
        # Define safety criteria (customize based on your risk tolerance)
        is_safe = True
        reasons = []
        
        # Check Rugcheck results if available
        if rugcheck_results:
            # Check for honeypot indicators
            if rugcheck_results.get('is_honeypot', False):
                is_safe = False
                reasons.append("Token is a potential honeypot")
            
            # Check for high risk score
            risk_score = rugcheck_results.get('risk_score', 100)
            if risk_score > 70:
                is_safe = False
                reasons.append(f"High risk score: {risk_score}/100")
                
            # Check for high sell tax
            sell_tax = rugcheck_results.get('sell_tax', 0)
            if sell_tax > 20:
                is_safe = False
                reasons.append(f"High sell tax: {sell_tax}%")
        
        # Check TweetScout results if available
        if tweetscout_results:
            # Check for suspicious social metrics
            if tweetscout_results.get('suspicious_activity', False):
                is_safe = False
                reasons.append("Suspicious social media activity detected")
                
            # Check for bot activity
            if tweetscout_results.get('bot_activity', False):
                is_safe = False
                reasons.append("Bot activity detected")
        
        if not is_safe:
            logger.warning(f"Token considered unsafe: {', '.join(reasons)}")
        
        return is_safe
    
    async def check_rugcheck(self, token_address, chain='ethereum'):
        """Check token using Rugcheck.xyz service"""
        try:
            # If you have an API key
            if self.rugcheck_api_key:
                logger.info(f"Using Rugcheck API for {token_address}")
                url = f"https://api.rugcheck.xyz/v1/tokens/{chain}/{token_address}"
                headers = {
                    'Authorization': f'Bearer {self.rugcheck_api_key}',
                    **self.headers
                }
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers, timeout=10) as response:
                        if response.status == 200:
                            data = await response.json()
                            return self._parse_rugcheck_response(data)
                        else:
                            logger.warning(f"Rugcheck API returned status {response.status}, falling back to web scraping")
            
            # Fallback to web scraping
            logger.info(f"Using Rugcheck web scraping for {token_address}")
            url = f"https://rugcheck.xyz/tokens/{chain}/{token_address}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=self.headers, timeout=10) as response:
                    if response.status == 200:
                        html = await response.text()
                        return self._scrape_rugcheck_results(html)
                    else:
                        logger.error(f"Failed to access Rugcheck website: {response.status}")
                        
        except aiohttp.ClientError as e:
            logger.error(f"Network error checking Rugcheck.xyz: {e}")
        except asyncio.TimeoutError:
            logger.error(f"Timeout checking Rugcheck.xyz for {token_address}")
        except Exception as e:
            logger.error(f"Error checking Rugcheck.xyz: {e}")
        
        # Return a default response if all methods fail
        return {
            'is_honeypot': False,
            'risk_score': 50,  # Neutral score
            'buy_tax': 0,
            'sell_tax': 0,
            'liquidity_locked': False,
            'contract_verified': False,
            'warnings': ["Verification failed, using default values"],
            'timestamp': time.time(),
            'verification_failed': True
        }
        
    def _parse_rugcheck_response(self, data):
        """Parse the response from Rugcheck API"""
        try:
            return {
                'is_honeypot': data.get('is_honeypot', False),
                'risk_score': data.get('risk_score', 100),
                'buy_tax': data.get('buy_tax', 0),
                'sell_tax': data.get('sell_tax', 0),
                'liquidity_locked': data.get('liquidity', {}).get('is_locked', False),
                'contract_verified': data.get('contract', {}).get('is_verified', False),
                'warnings': data.get('warnings', []),
                'timestamp': time.time()
            }
        except Exception as e:
            logger.error(f"Error parsing Rugcheck response: {e}")
            return None
            
    def _scrape_rugcheck_results(self, html):
        """Scrape results from Rugcheck website (fallback method)"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # This is a simplified example - you would need to adapt based on the actual website structure
            is_honeypot = 'honeypot' in html.lower()
            risk_elements = soup.select('.risk-score')
            risk_score = 100
            if risk_elements:
                risk_text = risk_elements[0].text
                risk_score = int(''.join(filter(str.isdigit, risk_text))) if any(c.isdigit() for c in risk_text) else 100
                
            return {
                'is_honeypot': is_honeypot,
                'risk_score': risk_score,
                'contract_verified': 'verified' in html.lower(),
                'warnings': [],
                'timestamp': time.time(),
                'note': 'Data obtained via web scraping (limited accuracy)'
            }
        except Exception as e:
            logger.error(f"Error scraping Rugcheck results: {e}")
            return None
    
    async def check_tweetscout(self, token_address, chain='ethereum'):
        """Check token using TweetScout.io service"""
        try:
            # If you have an API key
            if self.tweetscout_api_key:
                logger.info(f"Using TweetScout API for {token_address}")
                url = f"https://api.tweetscout.io/api/v1/token/{chain}/{token_address}"
                headers = {
                    'X-API-KEY': self.tweetscout_api_key,
                    **self.headers
                }
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers, timeout=10) as response:
                        if response.status == 200:
                            data = await response.json()
                            return self._parse_tweetscout_response(data)
                        else:
                            logger.warning(f"TweetScout API returned status {response.status}, falling back to web scraping")
            
            # Fallback to web scraping
            logger.info(f"Using TweetScout web scraping for {token_address}")
            url = f"https://tweetscout.io/token/{chain}/{token_address}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=self.headers, timeout=10) as response:
                    if response.status == 200:
                        html = await response.text()
                        return self._scrape_tweetscout_results(html)
                    else:
                        logger.error(f"Failed to access TweetScout website: {response.status}")
        except aiohttp.ClientError as e:
            logger.error(f"Network error checking TweetScout.io: {e}")
        except asyncio.TimeoutError:
            logger.error(f"Timeout checking TweetScout.io for {token_address}")
        except Exception as e:
            logger.error(f"Error checking TweetScout.io: {e}")
        
        # Return a default response if all methods fail
        return {
            'twitter_followers': 0,
            'telegram_members': 0,
            'suspicious_activity': False,
            'bot_activity': False,
            'social_score': 0,
            'community_trust': 0,
            'timestamp': time.time(),
            'verification_failed': True,
            'note': 'Verification failed, using default values'
        }
        
    def _parse_tweetscout_response(self, data):
        """Parse the response from TweetScout API"""
        try:
            social_data = data.get('social', {})
            return {
                'twitter_followers': social_data.get('twitter', {}).get('followers', 0),
                'telegram_members': social_data.get('telegram', {}).get('members', 0),
                'suspicious_activity': data.get('flags', {}).get('suspicious_activity', False),
                'bot_activity': data.get('flags', {}).get('bot_activity', False),
                'social_score': data.get('scores', {}).get('social', 0),
                'community_trust': data.get('scores', {}).get('trust', 0),
                'timestamp': time.time()
            }
        except Exception as e:
            logger.error(f"Error parsing TweetScout response: {e}")
            return None
            
    def _scrape_tweetscout_results(self, html):
        """Scrape results from TweetScout website (fallback method)"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # This is a simplified example - you would need to adapt based on the actual website structure
            twitter_followers = 0
            telegram_members = 0
            
            social_elements = soup.select('.social-stats')
            for element in social_elements:
                text = element.text.lower()
                if 'twitter' in text and any(c.isdigit() for c in text):
                    twitter_followers = int(''.join(filter(str.isdigit, text)))
                if 'telegram' in text and any(c.isdigit() for c in text):
                    telegram_members = int(''.join(filter(str.isdigit, text)))
            
            return {
                'twitter_followers': twitter_followers,
                'telegram_members': telegram_members,
                'suspicious_activity': 'suspicious' in html.lower() or 'scam' in html.lower(),
                'social_score': 0,  # Default value
                'timestamp': time.time(),
                'note': 'Data obtained via web scraping (limited accuracy)'
            }
        except Exception as e:
            logger.error(f"Error scraping TweetScout results: {e}")
            return None

# Example usage
async def main():
    verifier = TokenVerifier()
    # Example Ethereum token
    eth_result = await verifier.verify_token("0x1f9840a85d5af5bf1d1762f925bdaddc4201f984")  # UNI token
    print(json.dumps(eth_result, indent=2))
    
    # Example Solana token
    sol_result = await verifier.verify_token("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "solana")  # USDC on Solana
    print(json.dumps(sol_result, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
