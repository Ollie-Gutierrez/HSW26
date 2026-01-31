import requests
from typing import List, Dict, Optional
from datetime import datetime
import time
from config import HELIUS_API_KEY, HELIUS_BASE_URL

class HeliusClient:
    def __init__(self, api_key: str = HELIUS_API_KEY):
        self.api_key = api_key
        self.base_url = HELIUS_BASE_URL
        
    def get_transaction_history(self, address: str, limit: int = 100) -> List[Dict]:
        url = f"{self.base_url}/addresses/{address}/transactions"
        params = {
            "api-key": self.api_key,
            "limit": limit
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching transactions: {e}")
            return []
    
    def get_latest_transactions(self, address: str, since_signature: Optional[str] = None) -> List[Dict]:
        url = f"{self.base_url}/addresses/{address}/transactions"
        params = {
            "api-key": self.api_key,
            "limit": 10
        }
        
        if since_signature:
            params["before"] = since_signature
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            transactions = response.json()
            return transactions
        except requests.exceptions.RequestException as e:
            print(f"Error fetching latest transactions: {e}")
            return []
    
    def parse_transaction(self, tx: Dict) -> Dict:
        signature = tx.get("signature", "")
        timestamp = tx.get("timestamp", int(time.time()))
        
        native_transfers = tx.get("nativeTransfers", [])
        token_transfers = tx.get("tokenTransfers", [])
        
        parsed = {
            "signature": signature,
            "timestamp": timestamp,
            "datetime": datetime.fromtimestamp(timestamp),
            "type": tx.get("type", "UNKNOWN"),
            "fee": tx.get("fee", 0),
            "native_transfers": [],
            "token_transfers": []
        }
        
        for transfer in native_transfers:
            parsed["native_transfers"].append({
                "from": transfer.get("fromUserAccount", ""),
                "to": transfer.get("toUserAccount", ""),
                "amount": transfer.get("amount", 0) / 1e9  # Convert lamports to SOL
            })
        
        for transfer in token_transfers:
            parsed["token_transfers"].append({
                "from": transfer.get("fromUserAccount", ""),
                "to": transfer.get("toUserAccount", ""),
                "amount": transfer.get("tokenAmount", 0),
                "mint": transfer.get("mint", ""),
                "symbol": transfer.get("tokenSymbol", "UNKNOWN")
            })
        
        return parsed
