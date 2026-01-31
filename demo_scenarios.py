import random
from datetime import datetime, timedelta

def generate_demo_scenario():
    """
    Generate a compelling demo scenario with a mix of normal and suspicious transactions
    Perfect for presentations - tells a story
    """
    
    base_time = datetime.now()
    
    scenarios = {
        "money_laundering": [
            {
                "name": "Large incoming transfer from unknown source",
                "signature": f"DEMO_ML_001",
                "timestamp": int((base_time - timedelta(minutes=30)).timestamp()),
                "datetime": base_time - timedelta(minutes=30),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "UnknownWallet9999999999999999999999999",
                    "to": "VaultWallet111111111111111111111111111111",
                    "amount": 250000
                }],
                "token_transfers": []
            },
            {
                "name": "Immediate split to multiple wallets",
                "signature": f"DEMO_ML_002",
                "timestamp": int((base_time - timedelta(minutes=28)).timestamp()),
                "datetime": base_time - timedelta(minutes=28),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [
                    {
                        "from": "VaultWallet111111111111111111111111111111",
                        "to": "SuspiciousAddr1111111111111111111111111",
                        "amount": 100000
                    },
                    {
                        "from": "VaultWallet111111111111111111111111111111",
                        "to": "SuspiciousAddr2222222222222222222222222",
                        "amount": 100000
                    },
                    {
                        "from": "VaultWallet111111111111111111111111111111",
                        "to": "SuspiciousAddr3333333333333333333333333",
                        "amount": 50000
                    }
                ],
                "token_transfers": []
            },
            {
                "name": "Transfer to sanctioned address",
                "signature": f"DEMO_ML_003",
                "timestamp": int((base_time - timedelta(minutes=25)).timestamp()),
                "datetime": base_time - timedelta(minutes=25),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "SuspiciousAddr1111111111111111111111111",
                    "to": "3NBReDRTLKMQEKiLD5tGcx4kXbTf88b7f1YG1sNkgsv3",
                    "amount": 50000
                }],
                "token_transfers": []
            }
        ],
        
        "velocity_attack": [
            {
                "name": f"Rapid transaction #{i}",
                "signature": f"DEMO_VEL_{i:03d}",
                "timestamp": int((base_time - timedelta(minutes=15-i)).timestamp()),
                "datetime": base_time - timedelta(minutes=15-i),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "VaultWallet111111111111111111111111111111",
                    "to": f"RapidAddr{i:02d}11111111111111111111111111111",
                    "amount": random.randint(100, 1000)
                }],
                "token_transfers": []
            }
            for i in range(1, 16)
        ],
        
        "round_amount_suspicious": [
            {
                "name": "Suspiciously round amount #1",
                "signature": f"DEMO_ROUND_001",
                "timestamp": int((base_time - timedelta(minutes=10)).timestamp()),
                "datetime": base_time - timedelta(minutes=10),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "NewCounterparty1111111111111111111111111",
                    "to": "VaultWallet111111111111111111111111111111",
                    "amount": 100000
                }],
                "token_transfers": []
            },
            {
                "name": "Suspiciously round amount #2",
                "signature": f"DEMO_ROUND_002",
                "timestamp": int((base_time - timedelta(minutes=8)).timestamp()),
                "datetime": base_time - timedelta(minutes=8),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "VaultWallet111111111111111111111111111111",
                    "to": "NewCounterparty2222222222222222222222222",
                    "amount": 50000
                }],
                "token_transfers": []
            }
        ],
        
        "normal_transactions": [
            {
                "name": "Normal customer deposit",
                "signature": f"DEMO_NORM_001",
                "timestamp": int((base_time - timedelta(minutes=45)).timestamp()),
                "datetime": base_time - timedelta(minutes=45),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "RegularCustomer111111111111111111111111",
                    "to": "VaultWallet111111111111111111111111111111",
                    "amount": 1234.56
                }],
                "token_transfers": []
            },
            {
                "name": "Normal withdrawal",
                "signature": f"DEMO_NORM_002",
                "timestamp": int((base_time - timedelta(minutes=40)).timestamp()),
                "datetime": base_time - timedelta(minutes=40),
                "type": "TRANSFER",
                "fee": 5000,
                "native_transfers": [{
                    "from": "VaultWallet111111111111111111111111111111",
                    "to": "RegularCustomer222222222222222222222222",
                    "amount": 567.89
                }],
                "token_transfers": []
            }
        ]
    }
    
    return scenarios


def print_demo_instructions():
    """Print instructions for using demo scenarios"""
    print("=" * 60)
    print("ChainSentinel - Demo Scenario Generator")
    print("=" * 60)
    print()
    print("Available scenarios:")
    print()
    print("1. MONEY LAUNDERING")
    print("   - Large unknown source → Vault")
    print("   - Immediate split to multiple wallets")
    print("   - Transfer to sanctioned address")
    print("   Use: Perfect for showing network graph + high risk alerts")
    print()
    print("2. VELOCITY ATTACK")
    print("   - 15 rapid transactions in 15 minutes")
    print("   - Use: Shows velocity detection + live feed")
    print()
    print("3. ROUND AMOUNT SUSPICIOUS")
    print("   - Multiple suspiciously round amounts")
    print("   - New counterparties")
    print("   - Use: Shows pattern detection")
    print()
    print("4. NORMAL TRANSACTIONS")
    print("   - Regular customer activity")
    print("   - Use: Shows system doesn't over-flag")
    print()
    print("=" * 60)
    print()
    print("To use in your demo:")
    print("1. Set DEMO_MODE = True in config.py")
    print("2. Modify risk_scorer.py generate_fake_suspicious_transaction()")
    print("   to return scenarios from above")
    print("3. Or manually inject via session_state in app.py")
    print()


if __name__ == "__main__":
    print_demo_instructions()
    
    scenarios = generate_demo_scenario()
    
    print("\nExample: Money Laundering Scenario")
    print("-" * 60)
    for tx in scenarios["money_laundering"]:
        print(f"\n{tx['name']}")
        print(f"  Time: {tx['datetime'].strftime('%H:%M:%S')}")
        print(f"  Transfers: {len(tx['native_transfers'])}")
        for transfer in tx['native_transfers']:
            print(f"    {transfer['from'][:20]}... → {transfer['to'][:20]}... | {transfer['amount']} SOL")
