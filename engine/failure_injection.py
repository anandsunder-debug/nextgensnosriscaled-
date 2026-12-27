"""Deterministic structural failure and counterfactual experiments."""
from __future__ import annotations
import random
from typing import Any
import networkx as nx
from .metrics import graph_metrics
from .graph_builder import build_graph
from .sri_engine import rank_edges

def _snapshot(graph: nx.Graph) -> dict:
    return graph_metrics(graph)

def inject_edge_failure(graph: nx.Graph, edge: tuple[Any, Any]) -> dict:
    if graph.is_directed(): raise ValueError("Failure experiments require an undirected graph")
    u, v = edge
    if not graph.has_edge(u, v): raise ValueError(f"Edge {edge!r} does not exist")
    before = _snapshot(graph); damaged = graph.copy(); damaged.remove_edge(u, v); after = _snapshot(damaged)
    return {"failure_type":"edge","failed_element":[u,v],"before":before,"after":after,
            "delta":{k:float(after[k])-float(before[k]) for k in ("global_efficiency","algebraic_connectivity")},
            "components_delta":int(after["components"])-int(before["components"])}

def inject_node_failure(graph: nx.Graph, node: Any) -> dict:
    if graph.is_directed(): raise ValueError("Failure experiments require an undirected graph")
    if node not in graph: raise ValueError(f"Node {node!r} does not exist")
    before = _snapshot(graph); damaged = graph.copy(); damaged.remove_node(node); after = _snapshot(damaged)
    return {"failure_type":"node","failed_element":node,"before":before,"after":after,
            "delta":{k:float(after[k])-float(before[k]) for k in ("global_efficiency","algebraic_connectivity")},
            "components_delta":int(after["components"])-int(before["components"])}

def restore_failed_edge(graph: nx.Graph, edge: tuple[Any, Any]) -> dict:
    if graph.is_directed(): raise ValueError("Counterfactual experiments require an undirected graph")
    u,v=edge
    if graph.has_edge(u,v): raise ValueError(f"Cannot restore existing edge {edge!r}")
    before=_snapshot(graph); repaired=graph.copy(); repaired.add_edge(u,v,weight=1.0); after=_snapshot(repaired)
    return {"intervention":"restore_edge","element":[u,v],"before":before,"after":after,
            "delta":{k:float(after[k])-float(before[k]) for k in ("global_efficiency","algebraic_connectivity")},
            "components_delta":int(after["components"])-int(before["components"])}

def run_failure_experiments(seed: int=7, n: int=16) -> dict:
    rng=random.Random(seed)
    report={"seed":seed,"evidence_class":"synthetic_counterfactual_simulation",
            "limitations":["Structural metrics are proxies, not operational SLOs.",
            "Single failures only; no temporal cascade or load model.","No causal or production-safety claim."],"families":{}}
    for family in ("path","cycle","grid","erdos_renyi"):
        graph=build_graph(family,seed=seed,n=n)
        edges=sorted((tuple(sorted((u,v))) for u,v in graph.edges),key=lambda x:(str(x[0]),str(x[1])))
        if not edges: continue
        ranked=rank_edges(graph); target=tuple(sorted((ranked[0]["u"],ranked[0]["v"]))); random_edge=edges[rng.randrange(len(edges))]
        target_result=inject_edge_failure(graph,target); random_result=inject_edge_failure(graph,random_edge)
        node=sorted(graph.nodes,key=str)[0]; node_result=inject_node_failure(graph,node)
        damaged=graph.copy(); damaged.remove_edge(*target); counterfactual=restore_failed_edge(damaged,target)
        report["families"][family]={"baseline":_snapshot(graph),"targeted_edge_failure":target_result,
            "random_edge_failure":random_result,"node_failure":node_result,"counterfactual_restore":counterfactual,
            "targeted_edge":list(target),"random_edge":list(random_edge),"target_selection":"top_effective_resistance_rank"}
    return report
