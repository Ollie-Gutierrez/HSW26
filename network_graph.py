import networkx as nx
from typing import List, Dict, Tuple
from collections import defaultdict

class NetworkGraphBuilder:
    def __init__(self):
        self.graph = nx.DiGraph()
        self.edge_weights = defaultdict(float)
        
    def add_transaction(self, tx: Dict, vault_address: str):
        for transfer in tx.get("native_transfers", []):
            from_addr = transfer["from"]
            to_addr = transfer["to"]
            amount = transfer["amount"]
            
            self.graph.add_node(from_addr, type="address")
            self.graph.add_node(to_addr, type="address")
            
            edge_key = (from_addr, to_addr)
            self.edge_weights[edge_key] += amount
            
            if self.graph.has_edge(from_addr, to_addr):
                self.graph[from_addr][to_addr]["weight"] += amount
                self.graph[from_addr][to_addr]["count"] += 1
            else:
                self.graph.add_edge(
                    from_addr, to_addr, 
                    weight=amount, 
                    count=1,
                    signature=tx["signature"]
                )
        
        if vault_address in self.graph:
            self.graph.nodes[vault_address]["type"] = "vault"
    
    def get_connected_addresses(self, vault_address: str, max_hops: int = 2) -> List[str]:
        if vault_address not in self.graph:
            return []
        
        connected = set([vault_address])
        current_level = {vault_address}
        
        for _ in range(max_hops):
            next_level = set()
            for node in current_level:
                neighbors = set(self.graph.predecessors(node)) | set(self.graph.successors(node))
                next_level.update(neighbors)
            
            connected.update(next_level)
            current_level = next_level
        
        return list(connected)
    
    def get_subgraph(self, vault_address: str, max_hops: int = 2):
        connected = self.get_connected_addresses(vault_address, max_hops)
        return self.graph.subgraph(connected)
    
    def trace_funds_forward(self, start_address: str, max_hops: int = 3) -> List[List[str]]:
        """Trace where funds went from a specific address"""
        paths = []
        
        def dfs(current: str, path: List[str], hops: int):
            if hops >= max_hops:
                paths.append(path)
                return
            
            successors = list(self.graph.successors(current))
            if not successors:
                paths.append(path)
                return
            
            for successor in successors:
                if successor not in path:  # Avoid cycles
                    dfs(successor, path + [successor], hops + 1)
        
        if start_address in self.graph:
            dfs(start_address, [start_address], 0)
        
        return paths
    
    def trace_funds_backward(self, end_address: str, max_hops: int = 3) -> List[List[str]]:
        """Trace where funds came from to a specific address"""
        paths = []
        
        def dfs(current: str, path: List[str], hops: int):
            if hops >= max_hops:
                paths.append(path)
                return
            
            predecessors = list(self.graph.predecessors(current))
            if not predecessors:
                paths.append(path)
                return
            
            for predecessor in predecessors:
                if predecessor not in path:
                    dfs(predecessor, [predecessor] + path, hops + 1)
        
        if end_address in self.graph:
            dfs(end_address, [end_address], 0)
        
        return paths
    
    def get_graph_stats(self) -> Dict:
        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "total_volume": sum(self.edge_weights.values()),
            "unique_counterparties": self.graph.number_of_nodes() - 1  # Exclude vault
        }
    
    def get_top_counterparties(self, vault_address: str, limit: int = 10) -> List[Tuple[str, float]]:
        """Get top counterparties by transaction volume"""
        volumes = defaultdict(float)
        
        for from_addr, to_addr in self.edge_weights.keys():
            amount = self.edge_weights[(from_addr, to_addr)]
            
            if from_addr == vault_address:
                volumes[to_addr] += amount
            elif to_addr == vault_address:
                volumes[from_addr] += amount
        
        sorted_volumes = sorted(volumes.items(), key=lambda x: x[1], reverse=True)
        return sorted_volumes[:limit]
