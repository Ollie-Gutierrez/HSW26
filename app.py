import streamlit as st

st.set_page_config(page_title="ChainSentinel", page_icon="🛡️", layout="wide")

import pandas as pd
import plotly.graph_objects as go
import networkx as nx
from datetime import datetime, timedelta
import time
import math
import random
import numpy as np
from helius_client import HeliusClient
from risk_scorer import RiskScorer, generate_fake_suspicious_transaction
from network_graph import NetworkGraphBuilder
from config import VAULT_WALLET, POLL_INTERVAL_SECONDS, DEMO_MODE


def init_components():
    if "client" not in st.session_state:
        st.session_state.client = HeliusClient()
    if "scorer" not in st.session_state:
        st.session_state.scorer = RiskScorer()
    if "graph_builder" not in st.session_state:
        st.session_state.graph_builder = NetworkGraphBuilder()
    return (
        st.session_state.client,
        st.session_state.scorer,
        st.session_state.graph_builder,
    )


def init_session_state():
    defaults = {
        "transactions": [],
        "last_signature": None,
        "last_update": 0,
        "selected_tx": None,
        "active_trace_tab": "live",
        "current_vault": None,
        "address_risk_map": {},
        "risk_dict": {},
        "reviewed_signatures": set(),
        "demo_addresses": set(),
        "layout_choice": "spring",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def format_address(address: str, length: int = 8) -> str:
    if len(address) <= length:
        return address
    return f"{address[:length//2]}...{address[-length//2:]}"


def get_risk_color(risk_level: str) -> str:
    colors = {
        "high": "#ef4444",
        "medium": "#f59e0b",
        "low": "#22c55e",
        "vault": "#3b82f6",
        "unknown": "#6b7280",
    }
    return colors.get(risk_level, "#6b7280")


def update_address_risks():
    if not st.session_state.transactions:
        return
    for tx in st.session_state.transactions:
        risk = st.session_state.risk_dict.get(tx["signature"])
        if not risk:
            continue
        for transfer in tx.get("native_transfers", []):
            for addr in [transfer["from"], transfer["to"]]:
                if any(x in addr for x in ["Mixer", "Layer", "Source", "Exit"]):
                    st.session_state.demo_addresses.add(addr)
                if addr not in st.session_state.address_risk_map:
                    st.session_state.address_risk_map[addr] = risk
                else:
                    current = st.session_state.address_risk_map[addr].get("score", 0)
                    if risk.get("score", 0) > current:
                        st.session_state.address_risk_map[addr] = risk


def get_address_risk(address: str, vault_address: str):
    if address == vault_address:
        return "vault", 0
    info = st.session_state.address_risk_map.get(address, {})
    return info.get("level", "unknown"), info.get("score", 0)


def seed_initial_data(vault_address, graph_builder, scorer):
    now = datetime.now()
    txs = [
        {"f": "Exchange1", "t": vault_address, "a": 500000},
        {"f": "DarkSource", "t": vault_address, "a": 200000},
        {"f": vault_address, "t": "MixerAlpha", "a": 150000},
        {"f": vault_address, "t": "MixerBeta", "a": 100000},
        {"f": "MixerAlpha", "t": "Layer1", "a": 140000},
        {"f": "MixerBeta", "t": "Layer2", "a": 95000},
        {"f": "Layer1", "t": "BridgeX", "a": 130000},
        {"f": "BridgeX", "t": "SanctionedAddr", "a": 120000},
        {"f": "Layer2", "t": "SanctionedAddr", "a": 90000},
        {"f": "CustomerA", "t": vault_address, "a": 5000},
    ]
    for i, t in enumerate(txs):
        tx = {
            "signature": f"INIT_{i}",
            "timestamp": int((now - timedelta(minutes=20 - i)).timestamp()),
            "datetime": now - timedelta(minutes=20 - i),
            "type": "TRANSFER",
            "fee": 5000,
            "native_transfers": [{"from": t["f"], "to": t["t"], "amount": t["a"]}],
            "token_transfers": [],
        }
        st.session_state.transactions.append(tx)
        graph_builder.add_transaction(tx, vault_address)
        risk = scorer.calculate_risk_score(tx, graph_builder, vault_address)
        st.session_state.risk_dict[tx["signature"]] = risk


def generate_tx(vault_address):
    existing = (
        list(st.session_state.demo_addresses) if st.session_state.demo_addresses else []
    )
    scenarios = [
        {
            "f": f"Source{random.randint(1,99)}",
            "t": vault_address,
            "a": random.randint(10000, 100000),
        },
        {
            "f": vault_address,
            "t": f"Mixer{random.randint(1,99)}",
            "a": random.randint(20000, 80000),
        },
        {
            "f": random.choice(existing) if existing else vault_address,
            "t": f"Layer{random.randint(1,99)}",
            "a": random.randint(10000, 50000),
        },
    ]
    s = random.choice(scenarios)
    return {
        "signature": f"DEMO_{int(time.time())}_{random.randint(1000,9999)}",
        "timestamp": int(time.time()),
        "datetime": datetime.now(),
        "type": "TRANSFER",
        "fee": 5000,
        "native_transfers": [{"from": s["f"], "to": s["t"], "amount": s["a"]}],
        "token_transfers": [],
    }


def calculate_layout(G, layout_type, vault_address):
    """
    Calculate positions using various NetworkX layout algorithms
    """
    if G.number_of_nodes() == 0:
        return {}

    try:
        if layout_type == "spring":
            # Fruchterman-Reingold force-directed
            pos = nx.spring_layout(G, seed=42, k=1, iterations=50, weight="weight")

        elif layout_type == "kamada_kawai":
            # Path-length cost function
            pos = nx.kamada_kawai_layout(G, weight="weight")

        elif layout_type == "circular":
            # Nodes on a circle
            pos = nx.circular_layout(G)

        elif layout_type == "shell":
            # Concentric circles by risk level
            high = [
                n
                for n in G.nodes()
                if get_address_risk(n, vault_address)[0] == "high"
                and n != vault_address
            ]
            medium = [
                n
                for n in G.nodes()
                if get_address_risk(n, vault_address)[0] == "medium"
            ]
            low = [
                n for n in G.nodes() if get_address_risk(n, vault_address)[0] == "low"
            ]
            vault_list = [vault_address] if vault_address in G else []

            nlist = [low, medium, vault_list, high] if (low or medium or high) else None
            pos = nx.shell_layout(G, nlist=nlist if nlist and any(nlist) else None)

        elif layout_type == "spectral":
            # Eigenvectors of Laplacian
            pos = nx.spectral_layout(G, weight="weight")

        elif layout_type == "random":
            # Random positions
            pos = nx.random_layout(G, seed=42)

        elif layout_type == "spiral":
            # Spiral layout
            pos = nx.spiral_layout(G, resolution=0.35)

        elif layout_type == "planar":
            # No edge intersections (only for planar graphs)
            if nx.check_planarity(G)[0]:
                pos = nx.planar_layout(G)
            else:
                st.warning("Graph is not planar, falling back to spring layout")
                pos = nx.spring_layout(G, seed=42)

        elif layout_type == "multipartite":
            # Layers based on BFS distance from vault
            layers = {}
            for node in G.nodes():
                if node == vault_address:
                    layers[node] = 0
                else:
                    try:
                        dist = nx.shortest_path_length(
                            G, source=vault_address, target=node
                        )
                        layers[node] = dist
                    except:
                        layers[node] = 4
            nx.set_node_attributes(G, layers, "layer")
            pos = nx.multipartite_layout(G, subset_key="layer", align="horizontal")

        elif layout_type == "bfs":
            # Breadth-first search layout
            if vault_address in G:
                pos = nx.bfs_layout(G, start=vault_address, align="horizontal")
            else:
                pos = nx.spring_layout(G, seed=42)

        elif layout_type == "bipartite":
            # Two straight lines (if bipartite)
            try:
                bottom, top = nx.bipartite.sets(G)
                pos = nx.bipartite_layout(G, bottom)
            except:
                st.warning("Graph is not bipartite, falling back to spring layout")
                pos = nx.spring_layout(G, seed=42)

        elif layout_type == "arf":
            # Attractive and Repulsive Forces
            try:
                pos = nx.arf_layout(G, a=1.1, etol=1e-6, dt=0.001, max_iter=1000)
            except:
                pos = nx.spring_layout(G, seed=42)

        elif layout_type == "forceatlas2":
            # ForceAtlas2 (PyVis-style)
            try:
                import forceatlas2 as fa2

                pos = nx.forceatlas2_layout(G, seed=42)
            except ImportError:
                st.warning("forceatlas2 not installed, using spring layout")
                pos = nx.spring_layout(G, seed=42)
        else:
            pos = nx.spring_layout(G, seed=42)

        # Center vault at origin if it exists
        if vault_address in pos:
            vx, vy = pos[vault_address]
            pos = {k: (v[0] - vx, v[1] - vy) for k, v in pos.items()}

        return pos

    except Exception as e:
        st.error(f"Layout error: {str(e)}, using spring")
        return nx.spring_layout(G, seed=42)


def create_network_graph(graph_builder, vault_address, layout_type):
    update_address_risks()

    if graph_builder.graph.number_of_nodes() == 0:
        return None

    G = graph_builder.get_subgraph(vault_address, max_hops=3)
    if G.number_of_nodes() == 0:
        return None

    pos = calculate_layout(G, layout_type, vault_address)
    if not pos:
        return None

    edges = list(G.edges())

    # Edge traces
    edge_traces = []
    for u, v in edges:
        if u not in pos or v not in pos:
            continue
        x0, y0 = pos[u]
        x1, y1 = pos[v]

        weight = G[u][v].get("weight", 1)
        width = min(max(weight / 50000, 0.5), 4)

        target_level, _ = get_address_risk(v, vault_address)
        color = (
            "#ef4444"
            if target_level == "high"
            else "#f59e0b" if target_level == "medium" else "#9ca3af"
        )

        edge_traces.append(
            go.Scatter(
                x=[x0, x1, None],
                y=[y0, y1, None],
                mode="lines",
                line=dict(width=width, color=color),
                hoverinfo="text",
                text=f"{weight:.0f} SOL",
                showlegend=False,
            )
        )

    # Node traces
    risk_groups = {"vault": [], "high": [], "medium": [], "low": [], "unknown": []}
    degrees = dict(G.degree())

    for node, (x, y) in pos.items():
        level, score = get_address_risk(node, vault_address)
        is_vault = node == vault_address

        if is_vault:
            size, label = 28, "VAULT"
        elif level == "high":
            size, label = 18, format_address(node, 6)
        elif level == "medium":
            size, label = 14, format_address(node, 4) if len(pos) < 20 else ""
        else:
            size, label = 10, ""

        hover = (
            f"{node if is_vault else format_address(node, 12)}<br>Risk: {level.upper()}"
        )
        if score > 0:
            hover += f" ({score:.2f})"
        hover += f"<br>Connections: {degrees.get(node, 0)}"

        risk_groups[level].append(
            {"x": x, "y": y, "label": label, "size": size, "hover": hover}
        )

    traces = edge_traces
    legend_names = {
        "vault": ("Monitored Vault", "#3b82f6"),
        "high": ("High Risk", "#ef4444"),
        "medium": ("Medium Risk", "#f59e0b"),
        "low": ("Low Risk", "#22c55e"),
        "unknown": ("Unknown", "#6b7280"),
    }

    for level, items in risk_groups.items():
        if not items:
            continue
        x_vals = [i["x"] for i in items]
        y_vals = [i["y"] for i in items]
        labels = [i["label"] for i in items]
        sizes = [i["size"] for i in items]
        hovers = [i["hover"] for i in items]

        traces.append(
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode="markers+text",
                name=legend_names[level][0],
                text=labels,
                textposition="top center",
                textfont=dict(size=9),
                marker=dict(
                    size=sizes, color=get_risk_color(level), line=dict(width=0)
                ),
                hovertemplate="%{hovertext}<extra></extra>",
                hovertext=hovers,
                showlegend=True,
            )
        )

    fig = go.Figure(data=traces)
    high_count = sum(
        1 for n in pos.keys() if get_address_risk(n, vault_address)[0] == "high"
    )

    fig.update_layout(
        title=dict(
            text=f"{layout_type.upper()} Layout | {len(pos)} nodes | {high_count} high-risk",
            font=dict(size=14),
            x=0.5,
        ),
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=-0.12, xanchor="center", x=0.5
        ),
        hovermode="closest",
        margin=dict(b=50, l=20, r=20, t=40),
        xaxis=dict(
            showgrid=False, zeroline=False, showticklabels=False, fixedrange=True
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            fixedrange=True,
            scaleanchor="x",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=600,
        dragmode=False,
    )
    return fig


def main():
    st.title("🛡️ ChainSentinel")
    st.markdown("**Real-time AI Compliance Monitor**")

    init_session_state()
    client, scorer, graph_builder = init_components()

    with st.sidebar:
        st.header("⚙️ Configuration")

        vault_input = st.text_input("Vault Wallet Address", value=VAULT_WALLET)
        vault_address = vault_input.strip()

        demo_mode = st.checkbox("Demo Mode", value=DEMO_MODE)

        st.divider()

        # LAYOUT SELECTOR
        st.subheader("🎨 Graph Layout")

        layout_options = {
            "spring": "Spring (Force-directed)",
            "kamada_kawai": "Kamada-Kawai (Path-length)",
            "circular": "Circular (Circle)",
            "shell": "Shell (Concentric circles)",
            "spectral": "Spectral (Eigenvectors)",
            "random": "Random",
            "spiral": "Spiral",
            "planar": "Planar (No crossings)",
            "multipartite": "Multipartite (Layers)",
            "bfs": "BFS (Tree structure)",
            "bipartite": "Bipartite (Two sides)",
            "arf": "ARF (Attractive/Repulsive)",
            "forceatlas2": "ForceAtlas2 (PyVis-style)",
        }

        selected_layout = st.selectbox(
            "Choose layout algorithm",
            options=list(layout_options.keys()),
            format_func=lambda x: layout_options[x],
            index=(
                list(layout_options.keys()).index(st.session_state.layout_choice)
                if st.session_state.layout_choice in layout_options
                else 0
            ),
        )

        if selected_layout != st.session_state.layout_choice:
            st.session_state.layout_choice = selected_layout
            st.rerun()

        st.caption(f"Current: {layout_options[st.session_state.layout_choice]}")

        st.divider()

        if st.session_state.transactions:
            update_address_risks()
            high = sum(
                1
                for r in st.session_state.address_risk_map.values()
                if r.get("level") == "high"
            )
            if high > 0:
                st.metric("🚨 High Risk", high)

        stats = graph_builder.get_graph_stats()
        st.metric("Volume", f"{stats['total_volume']/1000:.0f}k SOL")
        st.metric("Addresses", stats["total_nodes"])

        col1, col2 = st.columns(2)
        if col1.button("🔄 Refresh"):
            st.rerun()
        if col2.button("🗑️ Reset"):
            st.session_state.clear()
            st.rerun()

        if demo_mode:
            st.success("🎮 Demo Active")
            interval = st.slider("Speed (sec)", 2, 30, 5)
        else:
            auto_refresh = st.checkbox("Auto-refresh", value=True)
            interval = st.slider("Poll (sec)", 10, 60, POLL_INTERVAL_SECONDS)

    if not st.session_state.transactions:
        st.session_state.current_vault = vault_address
        if demo_mode:
            seed_initial_data(vault_address, graph_builder, scorer)

    if st.session_state.current_vault != vault_address:
        st.session_state.graph_builder = NetworkGraphBuilder()
        st.session_state.transactions = []
        st.session_state.risk_dict = {}
        st.session_state.address_risk_map = {}
        st.session_state.demo_addresses = set()
        graph_builder = st.session_state.graph_builder
        st.session_state.current_vault = vault_address
        if demo_mode:
            seed_initial_data(vault_address, graph_builder, scorer)
        st.rerun()

    current_time = time.time()
    if (current_time - st.session_state.last_update) >= interval:
        if demo_mode:
            tx = generate_tx(vault_address)
            st.session_state.transactions.insert(0, tx)
            graph_builder.add_transaction(tx, vault_address)
            risk = scorer.calculate_risk_score(tx, graph_builder, vault_address)
            st.session_state.risk_dict[tx["signature"]] = risk
            update_address_risks()
        else:
            try:
                new_txs = client.get_latest_transactions(
                    vault_address, st.session_state.last_signature
                )
                for tx_raw in new_txs:
                    tx = client.parse_transaction(tx_raw)
                    if tx["signature"] and tx["signature"] not in [
                        t["signature"] for t in st.session_state.transactions
                    ]:
                        graph_builder.add_transaction(tx, vault_address)
                        risk = scorer.calculate_risk_score(
                            tx, graph_builder, vault_address
                        )
                        st.session_state.transactions.insert(0, tx)
                        st.session_state.risk_dict[tx["signature"]] = risk
                if st.session_state.transactions:
                    st.session_state.last_signature = st.session_state.transactions[0][
                        "signature"
                    ]
                update_address_risks()
            except Exception as e:
                st.sidebar.error(f"API Error: {str(e)}")
        st.session_state.last_update = current_time

    risk_lookup = st.session_state.risk_dict

    tab1, tab2, tab3 = st.tabs(["🚨 Live Feed", "🕸️ Network Graph", "⚠️ High Risk"])

    with tab1:
        st.subheader(f"Transactions ({len(st.session_state.transactions)})")
        for tx in st.session_state.transactions[:15]:
            risk = risk_lookup.get(tx["signature"], {})
            score = risk.get("score", 0)
            level = risk.get("level", "low")

            cols = st.columns([2, 1, 4, 1])
            with cols[0]:
                st.markdown(f"**{tx['datetime'].strftime('%H:%M:%S')}**")
                st.caption(format_address(tx["signature"], 8))
            with cols[1]:
                color = get_risk_color(level)
                st.markdown(
                    f"<div style='background-color:{color};padding:4px;border-radius:3px;text-align:center;color:white;font-size:0.75rem;font-weight:bold;'>{level[:1].upper()} {score:.2f}</div>",
                    unsafe_allow_html=True,
                )
            with cols[2]:
                if risk.get("factors"):
                    st.caption(", ".join(risk["factors"][:2]))
                for t in tx.get("native_transfers", [])[:1]:
                    arrow = "⬅️" if t["to"] == vault_address else "➡️"
                    st.caption(
                        f"{arrow} {format_address(t['from'])} → {format_address(t['to'])} | {t['amount']:.0f} SOL"
                    )
            with cols[3]:
                if st.button("🔍", key=f"tr_{tx['signature']}"):
                    st.session_state.selected_tx = tx
                    st.rerun()
            st.divider()

    with tab2:
        st.subheader(f"Network Graph - {st.session_state.layout_choice.upper()}")

        fig = create_network_graph(
            graph_builder, vault_address, st.session_state.layout_choice
        )

        if fig:
            st.plotly_chart(
                fig,
                use_container_width=True,
                config={
                    "displayModeBar": False,
                    "scrollZoom": False,
                    "dragmode": False,
                    "displaylogo": False,
                },
            )
        else:
            st.info("Building network...")

        with st.expander("Layout Descriptions"):
            st.markdown(
                """
            - **Spring**: Standard force-directed (Fruchterman-Reingold) - balanced clusters
            - **Kamada-Kawai**: Minimizes path-length distances - good for chains
            - **Circular**: All nodes on a circle - simple overview
            - **Shell**: Concentric circles (high-risk outer) - risk visualization
            - **Spectral**: Uses graph Laplacian eigenvectors - mathematical layout
            - **Random**: Random scatter - chaos mode
            - **Spiral**: Nodes in spiral pattern - unique view
            - **Planar**: No edge crossings (if possible) - clean routing
            - **Multipartite**: Horizontal layers by hop distance - flow view
            - **BFS**: Breadth-first tree layout - hierarchical
            - **Bipartite**: Two straight lines (if graph is bipartite)
            - **ARF**: Attractive/Repulsive Forces - alternative physics
            - **ForceAtlas2**: PyVis-style physics (requires `pip install forceatlas2`)
            """
            )

    with tab3:
        st.subheader("High Risk Alerts")
        high_risk = [
            (tx, risk_lookup.get(tx["signature"], {}))
            for tx in st.session_state.transactions
            if risk_lookup.get(tx["signature"], {}).get("level") == "high"
            and tx["signature"] not in st.session_state.reviewed_signatures
        ]
        high_risk.sort(key=lambda x: x[1].get("score", 0), reverse=True)

        if not high_risk:
            st.success("No high risk transactions")
        else:
            st.info(f"🚨 {len(high_risk)} alerts")
            for tx, risk in high_risk:
                score = risk.get("score", 0)
                with st.expander(
                    f"🔴 {score:.2f} | {format_address(tx['signature'], 10)}",
                    expanded=True,
                ):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.write(f"Time: {tx['datetime'].strftime('%H:%M')}")
                        for f in risk.get("factors", [])[:3]:
                            st.write(f"- {f}")
                    with c2:
                        for t in tx.get("native_transfers", []):
                            st.write(f"{t['amount']:.0f} SOL")
                            st.caption(
                                f"{format_address(t['from'])} → {format_address(t['to'])}"
                            )
                    cols = st.columns(3)
                    if cols[1].button("✅ Safe", key=f"safe_{tx['signature']}"):
                        st.session_state.reviewed_signatures.add(tx["signature"])
                        st.rerun()
                    if cols[2].button("🚩 Review", key=f"flag_{tx['signature']}"):
                        st.session_state.reviewed_signatures.add(tx["signature"])
                        st.rerun()

    if demo_mode or st.session_state.get("auto_refresh", True):
        time.sleep(0.1)
        if time.time() - st.session_state.last_update >= interval:
            st.rerun()


if __name__ == "__main__":
    main()
