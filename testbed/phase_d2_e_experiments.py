"""Phases D.2, E and G: compound failures, dynamic cascades and intervention tests.

These are synthetic research simulations with a transparent load-transfer model.
They are not production predictions or deployment advice.
"""
from __future__ import annotations
import argparse, json, random, statistics
from pathlib import Path
import networkx as nx
import numpy as np
from scipy.stats import spearmanr
from engine.sri_engine import rank_edges

TRAIN=("path","cycle","grid","erdos_renyi")
HELD=("watts_strogatz","barabasi_albert","random_regular")
EDGE_METHODS=("sri","betweenness","effective_resistance","degree","random")
NODE_METHODS=("sri_incident_mean","betweenness","degree","random")
ENDPOINTS=("global_efficiency_loss","largest_component_loss","algebraic_connectivity_loss")

def _norm(mapping):
    if not mapping: return {}
    vals=list(mapping.values()); lo=min(vals); hi=max(vals)
    if hi-lo<=1e-12: return {k:.5 for k in mapping}
    return {k:(v-lo)/(hi-lo) for k,v in mapping.items()}

def make_graph(family,seed,n):
    if family=="path": g=nx.path_graph(n)
    elif family=="cycle": g=nx.cycle_graph(n)
    elif family=="grid":
        side=max(3,int(round(n**.5))); g=nx.convert_node_labels_to_integers(nx.grid_2d_graph(side,side))
    elif family=="erdos_renyi": g=nx.erdos_renyi_graph(n,min(.35,max(.12,3.5/n)),seed=seed)
    elif family=="watts_strogatz": g=nx.watts_strogatz_graph(n,4,.25,seed=seed)
    elif family=="barabasi_albert": g=nx.barabasi_albert_graph(n,2,seed=seed)
    elif family=="random_regular": g=nx.random_regular_graph(3,n,seed=seed)
    else: raise ValueError(f"unknown graph family: {family}")
    if not nx.is_connected(g):
        parts=[sorted(c) for c in nx.connected_components(g)]
        for left,right in zip(parts,parts[1:]): g.add_edge(left[0],right[0])
    return nx.convert_node_labels_to_integers(g)

def _lambda2(g):
    if g.number_of_nodes()<2: return 0.0
    vals=np.linalg.eigvalsh(nx.laplacian_matrix(g).toarray().astype(float))
    return max(0.0,float(vals[1]))

def _global_efficiency_fixed_n(g,denominator_n):
    """Efficiency with a fixed original-size denominator, so node loss is penalized."""
    if denominator_n<2: return 0.0
    total=0.0
    for source,lengths in nx.all_pairs_shortest_path_length(g):
        total += sum(1.0/distance for target,distance in lengths.items() if target!=source)
    return float(total/(denominator_n*(denominator_n-1)))

def _impact(before,after,original_n):
    largest=max((len(c) for c in nx.connected_components(after)),default=0)
    return {"global_efficiency_loss":_global_efficiency_fixed_n(before,original_n)-_global_efficiency_fixed_n(after,original_n),
        "largest_component_loss":float(1.0-largest/original_n),
        "algebraic_connectivity_loss":float(_lambda2(before)-_lambda2(after))}

def _edge_scores(g):
    rows=rank_edges(g)
    sri={(int(r["u"]),int(r["v"])):float(r["experimental_sri_score"]) for r in rows}
    er={(int(r["u"]),int(r["v"])):float(r["er_baseline_score"]) for r in rows}
    bet={tuple(sorted((int(u),int(v)))):float(v) for (u,v),v in nx.edge_betweenness_centrality(g,normalized=True).items()}
    degree={tuple(sorted((int(u),int(v)))):float(g.degree(u)+g.degree(v)) for u,v in g.edges()}
    return {"sri":sri,"betweenness":_norm(bet),"effective_resistance":er,"degree":_norm(degree)}

def _node_scores(g,edges):
    incident={n:[] for n in g.nodes()}
    for (u,v),score in edges["sri"].items():
        incident[u].append(score); incident[v].append(score)
    sri={n:statistics.mean(v) if v else 0.5 for n,v in incident.items()}
    bet=nx.betweenness_centrality(g,normalized=True)
    return {"sri_incident_mean":_norm(sri),"betweenness":_norm(bet),"degree":_norm(dict(g.degree()))}

def _top(scores,k,seed,exclude=()):
    rng=random.Random(seed); excluded=set(exclude)
    candidates=[(node,score) for node,score in scores.items() if node not in excluded]
    return [node for node,_ in sorted(candidates,key=lambda x:(-x[1],rng.random()))[:k]]

def _bootstrap(values,seed,iters):
    values=list(values)
    if not values:return {"estimate":None,"ci95":[None,None],"n":0}
    rng=random.Random(seed); n=len(values)
    means=sorted(statistics.mean(values[rng.randrange(n)] for _ in range(n)) for _ in range(iters))
    return {"estimate":statistics.mean(values),"ci95":[means[int(.025*iters)],means[min(iters-1,int(.975*iters))]],"n":n,"bootstrap_iterations":iters}

def _summarize(records,container,methods,endpoints,iters,seed,paired_reference=None):
    output={}
    groups=(("all_families",records),("held_out_families",[r for r in records if r["split"]=="held_out"]))
    for group,subset in groups:
        summary={}
        for endpoint in endpoints:
            vals={m:[r[container][m][endpoint] for r in subset] for m in methods}
            paired={}
            if paired_reference:
                for i,m in enumerate(methods):
                    if m!=paired_reference:
                        paired[m+"_minus_"+paired_reference]=_bootstrap([a-b for a,b in zip(vals[m],vals[paired_reference])],seed+500+i+len(summary)*31,iters)
            summary[endpoint]={"methods":{m:_bootstrap(v,seed+len(summary)*31+i,iters) for i,(m,v) in enumerate(vals.items())},
                "paired_differences":paired}
        output[group]=summary
    return output

def _compound_and_node_trial(g,seed):
    n=g.number_of_nodes(); edges=_edge_scores(g); nodes=_node_scores(g,edges)
    edge_count=min(2,g.number_of_edges())
    random_edges=random.Random(seed+10).sample(list(g.edges()),edge_count)
    random_edge_keys=[tuple(sorted(e)) for e in random_edges]
    edge_rows={}
    for method in EDGE_METHODS:
        selected=random_edge_keys if method=="random" else _top(edges[method],edge_count,seed+100+len(method))
        damaged=g.copy(); damaged.remove_edges_from(selected)
        edge_rows[method]=_impact(g,damaged,n)
    node_rows={}
    random_node=random.Random(seed+20).choice(list(g.nodes()))
    for method in NODE_METHODS:
        selected=random_node if method=="random" else _top(nodes[method],1,seed+200+len(method))[0]
        damaged=g.copy(); damaged.remove_node(selected)
        node_rows[method]=_impact(g,damaged,n)
    return edge_rows,node_rows,edges,nodes

def _workload_profile(g,seed):
    rng=random.Random(seed)
    capacity={v:1.0+0.12*g.degree(v) for v in g.nodes()}
    demand={v:capacity[v]*(0.82+rng.uniform(-0.02,0.02)) for v in g.nodes()}
    return capacity,demand

def cascade_outcome(g,initial_failure,capacity,demand,capacity_bonus=None):
    """Failed-node workload is redistributed to active neighbours; overloads fail synchronously."""
    caps=dict(capacity)
    for node,bonus in (capacity_bonus or {}).items(): caps[node]=caps.get(node,0.0)+float(bonus)
    load=dict(demand); active=set(g.nodes()); failed={initial_failure}; active.remove(initial_failure)
    pending=[initial_failure]; rounds=0
    while pending and rounds<g.number_of_nodes():
        rounds+=1
        for failed_node in pending:
            neighbours=[v for v in g.neighbors(failed_node) if v in active]
            if not neighbours: continue
            total=sum(caps[v] for v in neighbours); failed_load=load.get(failed_node,0.0)
            for neighbour in neighbours: load[neighbour]+=failed_load*caps[neighbour]/total
        pending=sorted(v for v in active if load[v]>caps[v]+1e-12)
        active.difference_update(pending); failed.update(pending)
    return {"failed_nodes":len(failed),"cascade_fraction":len(failed)/max(1,g.number_of_nodes()),
        "cascade_rounds":rounds,"surviving_nodes":len(active),
        "peak_survivor_utilization":max((load[v]/caps[v] for v in active),default=0.0)}

def _tie_aware_topk(scores,impacts,k):
    top=max(impacts.values()); truth={n for n,v in impacts.items() if abs(v-top)<=1e-12}
    ordered=sorted(scores.items(),key=lambda x:-x[1]); hits=0.0; i=0
    while i<len(ordered):
        j=i+1
        while j<len(ordered) and abs(ordered[j][1]-ordered[i][1])<=1e-12: j+=1
        group=[n for n,_ in ordered[i:j]]
        hits+=max(0,min(k-i,len(group)))*sum(n in truth for n in group)/len(group)
        i=j
    return hits/max(1,len(truth))

def _dynamic_trial(g,seed,nodes):
    capacity,demand=_workload_profile(g,seed+30000)
    impacts={node:cascade_outcome(g,node,capacity,demand)["cascade_fraction"] for node in g.nodes()}
    quality={}
    for method,score in nodes.items():
        rho=spearmanr(list(score.values()),[impacts[n] for n in score]).statistic
        quality[method]={"spearman_vs_cascade_fraction":float(rho) if np.isfinite(rho) else 0.0,
            "top1_cascade_recall":_tie_aware_topk(score,impacts,1),
            "top3_cascade_recall":_tie_aware_topk(score,impacts,3)}
    trigger=random.Random(seed+40000).choice(list(g.nodes()))
    baseline=cascade_outcome(g,trigger,capacity,demand)
    methods=("sri_incident_mean","betweenness","degree","random")
    intervention={}; total_budget=0.08*sum(capacity.values())
    for index,method in enumerate(methods):
        chosen=random.Random(seed+50000+index).sample([n for n in g.nodes() if n!=trigger],min(2,g.number_of_nodes()-1)) if method=="random" else _top(nodes[method],2,seed+50000+index,exclude=(trigger,))
        bonus={n:total_budget/len(chosen) for n in chosen} if chosen else {}
        outcome=cascade_outcome(g,trigger,capacity,demand,bonus)
        intervention[method]={**outcome,"protected_nodes":chosen,"capacity_budget":sum(bonus.values()),
            "cascade_fraction_reduction_vs_no_intervention":baseline["cascade_fraction"]-outcome["cascade_fraction"]}
    return {"baseline":baseline,"node_risk_impacts":impacts,"risk_ranking":quality,"interventions":intervention,
        "intervention_trigger_node":trigger,"equal_added_capacity_budget":total_budget}

def _intervention_summary(records,methods,seed,iters):
    vals={m:[r["dynamic"]["interventions"][m]["cascade_fraction"] for r in records] for m in methods}
    reductions={m:[r["dynamic"]["baseline"]["cascade_fraction"]-r["dynamic"]["interventions"][m]["cascade_fraction"] for r in records] for m in methods}
    return {"cascade_fraction_after_intervention":{m:_bootstrap(v,seed+i,iters) for i,(m,v) in enumerate(vals.items())},
        "cascade_fraction_reduction_vs_no_intervention":{m:_bootstrap(v,seed+100+i,iters) for i,(m,v) in enumerate(reductions.items())}}

def run_programme(trials_per_family=100,seed=20261230,bootstrap_iterations=2000):
    if trials_per_family<2 or bootstrap_iterations<100: raise ValueError("trials_per_family >=2 and bootstrap_iterations >=100 required")
    records=[]
    for fi,family in enumerate(TRAIN+HELD):
        split="train" if family in TRAIN else "held_out"
        for trial in range(trials_per_family):
            trial_seed=seed+fi*100000+trial; n=16+(trial%3)*2
            g=make_graph(family,trial_seed,n)
            edge_rows,node_rows,edges,nodes=_compound_and_node_trial(g,trial_seed)
            dynamic=_dynamic_trial(g,trial_seed,nodes)
            records.append({"family":family,"split":split,"trial":trial,"seed":trial_seed,
                "node_count":g.number_of_nodes(),"edge_count":g.number_of_edges(),
                "compound_edge_failures":edge_rows,"single_node_failures":node_rows,"dynamic":dynamic})
    edge_summary=_summarize(records,"compound_edge_failures",EDGE_METHODS,ENDPOINTS,bootstrap_iterations,seed+600000,"betweenness")
    node_summary=_summarize(records,"single_node_failures",NODE_METHODS,ENDPOINTS,bootstrap_iterations,seed+700000,"betweenness")
    dynamic_methods=("sri_incident_mean","betweenness","degree")
    risk_summary={metric:{"methods":{m:_bootstrap([r["dynamic"]["risk_ranking"][m][metric] for r in records],seed+800000+i,bootstrap_iterations) for i,m in enumerate(dynamic_methods)}}
        for metric in ("spearman_vs_cascade_fraction","top1_cascade_recall","top3_cascade_recall")}
    intervention_methods=("sri_incident_mean","betweenness","degree","random")
    intervention_summary=_intervention_summary(records,intervention_methods,seed+900000,bootstrap_iterations)
    return {"experiment":"phase-d2-e-dynamic-resilience-and-intervention-programme","seed":seed,
      "trials_per_family":trials_per_family,"graph_instances":len(records),"bootstrap_iterations":bootstrap_iterations,
      "development_families":list(TRAIN),"held_out_families":list(HELD),
      "phase_d2_compound_edge_failures":{"compound_size":2,"methods":list(EDGE_METHODS),"endpoints":list(ENDPOINTS),
        "summaries":edge_summary,"protocol":"Freeze structural scores, remove the top two scored edges simultaneously, compare with paired random two-edge removal on the same graph.",
        "limitations":["Synthetic unweighted static graphs","Two-edge simultaneous removals only","Structural proxy endpoints, not application impact"]},
      "phase_d2_node_failures":{"methods":list(NODE_METHODS),"endpoints":list(ENDPOINTS),"summaries":node_summary,
        "protocol":"Freeze node scores; SRI node proxy is mean incident-edge SRI; remove top node and compare with a random node.",
        "limitations":["Incident-edge aggregation is exploratory, not a derived node-SRI theory","Single-node removals only"]},
      "phase_e_dynamic_cascades":{"model":"Initial workload is 82% ± 2% of capacity. Failed service load is redistributed to active adjacent services in proportion to their capacity. Services exceeding capacity fail synchronously in the next round.",
        "primary_endpoint":"fraction of services failed after one initial service failure","risk_ranking_summary":risk_summary,
        "limitations":["Synthetic undirected dependency graphs and simplified load-transfer rules","No time-varying arrivals, queueing, retries, traffic classes, or calibrated service rates","No production traces; model sensitivity is required"]},
      "phase_g_equal_budget_intervention":{"protocol":"One seeded initial failure per graph. Each policy adds the same total capacity budget (8% of base network capacity) to two selected services; initial failed service is excluded.",
        "methods":list(intervention_methods),"summary":intervention_summary,
        "limitations":["Simulated capacity addition is not an operational recommendation","One initiating failure per graph per trial","No cost, delay, or collateral-effect model"]},
      "raw_trials":records}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--trials-per-family",type=int,default=100); p.add_argument("--seed",type=int,default=20261230)
    p.add_argument("--bootstrap-iterations",type=int,default=2000); p.add_argument("--output",default="artifacts/phase_d2_e_dynamic_resilience.json")
    a=p.parse_args(); result=run_programme(a.trials_per_family,a.seed,a.bootstrap_iterations)
    path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
