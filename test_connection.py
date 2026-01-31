from helius_client import HeliusClient
from config import VAULT_WALLET
import json

def test_helius_connection():
    print("🔍 Testing Helius API connection...")
    
    client = HeliusClient()
    
    print(f"📍 Fetching transactions for: {VAULT_WALLET[:8]}...{VAULT_WALLET[-8:]}")
    
    transactions = client.get_transaction_history(VAULT_WALLET, limit=5)
    
    if not transactions:
        print("❌ No transactions found. Check your API key or wallet address.")
        return
    
    print(f"✅ Successfully fetched {len(transactions)} transactions\n")
    
    for i, tx in enumerate(transactions[:3], 1):
        parsed = client.parse_transaction(tx)
        print(f"Transaction {i}:")
        print(f"  Signature: {parsed['signature'][:16]}...")
        print(f"  Time: {parsed['datetime']}")
        print(f"  Type: {parsed['type']}")
        print(f"  Native transfers: {len(parsed['native_transfers'])}")
        print(f"  Token transfers: {len(parsed['token_transfers'])}")
        print()

if __name__ == "__main__":
    test_helius_connection()
