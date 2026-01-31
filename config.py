import os
from dotenv import load_dotenv

load_dotenv()

HELIUS_API_KEY = os.getenv("HELIUS_API_KEY", "")
HELIUS_BASE_URL = "https://api.helius.xyz/v0"

VAULT_WALLET = "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4"  # Jupiter aggregator as example

RISK_THRESHOLDS = {
    "high": 0.5,
    "medium": 0.25,
    "low": 0.1
}

RISK_WEIGHTS = {
    "large_transaction": 0.25,
    "new_counterparty": 0.15,
    "velocity_spike": 0.3,
    "round_amount": 0.2,
    "suspicious_pattern": 0.25,
    "sanctioned_address": 1.0,
    "multi_hop_risk": 0.35
}

LARGE_TRANSACTION_THRESHOLD = 10000  # USD
VELOCITY_WINDOW_MINUTES = 60
VELOCITY_THRESHOLD = 5  # transactions per hour

POLL_INTERVAL_SECONDS = 15

DEMO_MODE = False  # Set to True to inject fake suspicious transactions
