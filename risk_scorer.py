from typing import Dict, List, Set
from datetime import datetime, timedelta
from collections import defaultdict
import random
from config import (
    RISK_WEIGHTS, 
    LARGE_TRANSACTION_THRESHOLD,
    VELOCITY_WINDOW_MINUTES,
    VELOCITY_THRESHOLD,
    RISK_THRESHOLDS
)

class RiskScorer:
    def __init__(self):
        self.known_counterparties: Set[str] = set()
        self.transaction_history: List[Dict] = []
        self.sanctioned_addresses: Set[str] = {
            "3NBReDRTLKMQEKiLD5tGcx4kXbTf88b7f1YG1sNkgsv3",
            "7XawhbbxtsRcQA8KTkHT9f9nc6d69UwqCDh6U5EEbEmX"
        }
        
    def calculate_risk_score(self, tx: Dict, graph_builder=None, vault_address: str = None) -> Dict:
        risk_factors = {}
        risk_score = 0.0
        
        risk_factors["large_transaction"] = self._check_large_transaction(tx)
        risk_factors["new_counterparty"] = self._check_new_counterparty(tx)
        risk_factors["velocity_spike"] = self._check_velocity_spike(tx)
        risk_factors["round_amount"] = self._check_round_amount(tx)
        risk_factors["suspicious_pattern"] = self._check_suspicious_pattern(tx)
        risk_factors["sanctioned_address"] = self._check_sanctioned_address(tx)
        
        if graph_builder and vault_address:
            risk_factors["multi_hop_risk"] = self._check_multi_hop_risk(tx, graph_builder, vault_address)
        
        for factor, detected in risk_factors.items():
            if detected:
                risk_score += RISK_WEIGHTS.get(factor, 0)
        
        risk_score = min(risk_score, 1.0)
        
        risk_level = "low"
        if risk_score >= RISK_THRESHOLDS["high"]:
            risk_level = "high"
        elif risk_score >= RISK_THRESHOLDS["medium"]:
            risk_level = "medium"
        
        self._update_history(tx)
        
        return {
            "score": risk_score,
            "level": risk_level,
            "factors": [f for f, detected in risk_factors.items() if detected],
            "details": self._generate_details(risk_factors, tx)
        }
    
    def _check_large_transaction(self, tx: Dict) -> bool:
        for transfer in tx.get("native_transfers", []):
            if transfer["amount"] * 100 > LARGE_TRANSACTION_THRESHOLD:  # Rough SOL price
                return True
        return False
    
    def _check_new_counterparty(self, tx: Dict) -> bool:
        counterparties = self._get_counterparties(tx)
        for addr in counterparties:
            if addr not in self.known_counterparties:
                self.known_counterparties.add(addr)
                return True
        return False
    
    def _check_velocity_spike(self, tx: Dict) -> bool:
        current_time = tx["datetime"]
        window_start = current_time - timedelta(minutes=VELOCITY_WINDOW_MINUTES)
        
        recent_txs = [
            t for t in self.transaction_history 
            if t["datetime"] >= window_start
        ]
        
        return len(recent_txs) >= VELOCITY_THRESHOLD
    
    def _check_round_amount(self, tx: Dict) -> bool:
        for transfer in tx.get("native_transfers", []):
            amount = transfer["amount"]
            if amount > 0 and amount == int(amount) and amount >= 10:
                return True
        return False
    
    def _check_suspicious_pattern(self, tx: Dict) -> bool:
        if len(tx.get("native_transfers", [])) > 5:
            return True
        
        if tx.get("type") == "UNKNOWN":
            return True
        
        return False
    
    def _check_multi_hop_risk(self, tx: Dict, graph_builder, vault_address: str) -> bool:
        """Check if counterparties have suspicious connections within 2 hops"""
        counterparties = self._get_counterparties(tx)
        
        for addr in counterparties:
            if addr == vault_address:
                continue
            
            paths_forward = graph_builder.trace_funds_forward(addr, max_hops=2)
            paths_backward = graph_builder.trace_funds_backward(addr, max_hops=2)
            
            all_connected = set()
            for path in paths_forward + paths_backward:
                all_connected.update(path)
            
            if all_connected & self.sanctioned_addresses:
                return True
            
            if len(all_connected) > 15:
                return True
        
        return False
    
    def _check_sanctioned_address(self, tx: Dict) -> bool:
        counterparties = self._get_counterparties(tx)
        return bool(counterparties & self.sanctioned_addresses)
    
    def _get_counterparties(self, tx: Dict) -> Set[str]:
        counterparties = set()
        for transfer in tx.get("native_transfers", []):
            counterparties.add(transfer["from"])
            counterparties.add(transfer["to"])
        for transfer in tx.get("token_transfers", []):
            counterparties.add(transfer["from"])
            counterparties.add(transfer["to"])
        return counterparties
    
    def _update_history(self, tx: Dict):
        self.transaction_history.append(tx)
        cutoff = datetime.now() - timedelta(hours=24)
        self.transaction_history = [
            t for t in self.transaction_history 
            if t["datetime"] >= cutoff
        ]
    
    def _generate_details(self, risk_factors: Dict, tx: Dict) -> str:
        details = []
        
        if risk_factors.get("sanctioned_address"):
            details.append("⚠️ SANCTIONED ADDRESS DETECTED")
        if risk_factors.get("multi_hop_risk"):
            details.append("🔗 Connected to suspicious network")
        if risk_factors.get("large_transaction"):
            details.append("Large transaction amount")
        if risk_factors.get("new_counterparty"):
            details.append("New counterparty address")
        if risk_factors.get("velocity_spike"):
            details.append("High transaction velocity")
        if risk_factors.get("round_amount"):
            details.append("Suspicious round amount")
        if risk_factors.get("suspicious_pattern"):
            details.append("Unusual transaction pattern")
        
        return " | ".join(details) if details else "No significant risk factors"


def generate_fake_suspicious_transaction() -> Dict:
    """Generate fake suspicious transactions for demo purposes"""
    now = datetime.now()
    
    suspicious_templates = [
        {
            "signature": f"FAKE_HIGH_RISK_{random.randint(1000, 9999)}",
            "timestamp": int(now.timestamp()),
            "datetime": now,
            "type": "TRANSFER",
            "fee": 5000,
            "native_transfers": [{
                "from": "DemoVault1111111111111111111111111111111",
                "to": "3NBReDRTLKMQEKiLD5tGcx4kXbTf88b7f1YG1sNkgsv3",
                "amount": 50000
            }],
            "token_transfers": []
        },
        {
            "signature": f"FAKE_NEW_PARTY_{random.randint(1000, 9999)}",
            "timestamp": int(now.timestamp()),
            "datetime": now,
            "type": "TRANSFER",
            "fee": 5000,
            "native_transfers": [{
                "from": f"NewWallet{random.randint(100,999)}11111111111111111111",
                "to": "DemoVault1111111111111111111111111111111",
                "amount": 100
            }],
            "token_transfers": []
        },
        {
            "signature": f"FAKE_LARGE_{random.randint(1000, 9999)}",
            "timestamp": int(now.timestamp()),
            "datetime": now,
            "type": "TRANSFER",
            "fee": 5000,
            "native_transfers": [{
                "from": "DemoVault1111111111111111111111111111111",
                "to": f"HighValue{random.randint(100,999)}1111111111111111111",
                "amount": 25000
            }],
            "token_transfers": []
        },
        {
            "signature": f"FAKE_NORMAL_{random.randint(1000, 9999)}",
            "timestamp": int(now.timestamp()),
            "datetime": now,
            "type": "TRANSFER",
            "fee": 5000,
            "native_transfers": [{
                "from": "RegularCustomer111111111111111111111111",
                "to": "DemoVault1111111111111111111111111111111",
                "amount": 123.45
            }],
            "token_transfers": []
        }
    ]
    
    return random.choice(suspicious_templates)
