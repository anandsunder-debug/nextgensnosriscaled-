"""Phase E.1: utilization and workload-redistribution sensitivity study.

Synthetic, static undirected graphs; not a production queueing model.
The redistribution fraction is the fraction of a failed node's current
workload passed to active neighbours. The remainder is explicitly shed.
"""
from __future__ import annotations
import argparse, json, random, statistics
from pathlib import Path
import networkx as nx
import numpy as np
from scipy.stats import spearmanr
from testbed.phase_d2_e_experiments import TRAIN, HELD, make_graph, _edge_scores, _node_scores, cascade_outcome

UTILIZATION_LEVELS=(0.50,0.65,0.75,0.82)
REDISTRIBUTION_FRACTIONS=(0.25,0.50,0.75,1.00)
METHODS=("sri_incident_mean","betweenness","degree")

def _bootstrap(values,seed,iters):
    values=list(values)
    if not values: return {"estimate":None,"ci95":[None,None],"n":0}
    rng=random.Random(seed); n=len(values)
    samples=sorted(statistics.mean(values[rng.randrange(n)] for _ in range(n)) for _ in range(iters))
    return {"estimate":statistics.mean(values),
        "ci95":[samples[int(.025*iters)],samples[min(iters-1,int(.975*iters))]],
        "n":n,"bootstrap_iterations":iters}

def _profile(g,seed,utilization):
    rng=random.Random(seed)
    capacity={v:1.0+0.12*g.degree(v) for v in g.nodes()}
    demand={v:capacity[v]*(utilization+rng.uniform(-0.02,0.02)) for v in g.nodes()}
    return capacity,demand

def cascade(g,initial_failure,capacity,demand,redistribution_fraction):
    """Synchronous overload cascade; shed (1-fraction) of each failed load."""
    if not 0.0<=redistribution_fraction<=1.0:
        raise ValueError("redistribution_fraction must be in [0,1]")
    load=dict(demand); active=set(g.nodes()); active.remove(initial_failure)
    failed={initial_failure}; pending=[initial_failure]; rounds=0
    while pending and rounds<g.number_of_nodes():
        rounds+=1
        for node in pending:
            neighbours=[v for v in g.neighbors(node) if v in active]
            if not neighbours: continue
            transferable=load.get(node,0.0)*redistribution_fraction
            total_capacity=sum(capacity[v] for v in neighbours)
            if total_capacity<=0: continue
            for v in neighbours:
                load[v]+=transferable*capacity[v]/total_capacity
        pending=sorted(v for v in active if load[v]>capacity[v]+1e-12)
        active.difference_update(pending); failed.update(pending)
    return {"cascade_fraction":len(failed)/max(1,g.number_of_nodes()),
        "failed_nodes":len(failed),"cascade_rounds":rounds,
        "surviving_nodes":len(active),
        "shed_load_fraction":1.0-redistribution_fraction}

def _condition_trial(g,seed,utilization,redistribution):
    capacity,demand=_profile(g,seed,utilization)
    edges=_edge_scores(g); nodes=_node_scores(g,edges)
    impacts={node:cascade(g,node,capacity,demand,redistribution)["cascade_fraction"] for node in g.nodes()}
    scores={}
    for method,values in nodes.items():
        rho=spearmanr([values[n] for n in g.nodes()],[impacts[n] for n in g.nodes()]).statistic
        scores[method]=float(rho) if np.isfinite(rho) else 0.0
    outcomes=[cascade(g,node,capacity,demand,redistribution)["cascade_fraction"] for node in g.nodes()]
    return {"mean_cascade_fraction_all_single_node_initiators":statistics.mean(outcomes),
        "max_cascade_fraction":max(outcomes),"no_cascade_fraction":sum(x<=1/len(g) for x in outcomes)/len(outcomes),
        "full_cascade_fraction":sum(x>=1.0-1e-12 for x in outcomes)/len(outcomes),
        "risk_rank_correlation":scores}

def run_sensitivity(trials_per_family=100,seed=20261231,bootstrap_iterations=2000):
    if trials_per_family<2 or bootstrap_iterations<100:
        raise ValueError("trials_per_family >=2 and bootstrap_iterations >=100 required")
    conditions=[]
    for ui,u in enumerate(UTILIZATION_LEVELS):
      for ri,r in enumerate(REDISTRIBUTION_FRACTIONS):
        records=[]
        for fi,family in enumerate(TRAIN+HELD):
          split="train" if family in TRAIN else "held_out"
          for trial in range(trials_per_family):
            trial_seed=seed+fi*100000+trial
            g=make_graph(family,trial_seed,16+(trial%3)*2)
            # Reuse the same per-node jitter realization for this graph in every condition.
            result=_condition_trial(g,trial_seed,u,r)
            records.append({"family":family,"split":split,"trial":trial,
                "graph_seed":trial_seed,**result})
        summaries={}
        for field in ("mean_cascade_fraction_all_single_node_initiators","no_cascade_fraction","full_cascade_fraction"):
          summaries[field]={
            "all_families":_bootstrap([x[field] for x in records],seed+ui*100+ri*10,bootstrap_iterations),
            "held_out_families":_bootstrap([x[field] for x in records if x["split"]=="held_out"],seed+ui*100+ri*10+1,bootstrap_iterations)}
        summaries["by_family"]={
          family_name:{
            field:_bootstrap([x[field] for x in records if x["family"]==family_name],
              seed+ui*100+ri*10+idx+20,bootstrap_iterations)
            for idx,field in enumerate(("mean_cascade_fraction_all_single_node_initiators","no_cascade_fraction","full_cascade_fraction"))
          } for family_name in (TRAIN+HELD)}
        summaries["risk_rank_correlation"]={
          m:{"all_families":_bootstrap([x["risk_rank_correlation"][m] for x in records],seed+ui*100+ri*10+i,bootstrap_iterations),
             "held_out_families":_bootstrap([x["risk_rank_correlation"][m] for x in records if x["split"]=="held_out"],seed+ui*100+ri*10+i+1,bootstrap_iterations)}
          for i,m in enumerate(METHODS)}
        conditions.append({"utilization_target":u,"utilization_jitter":0.02,
          "redistribution_fraction":r,"shed_fraction":1-r,"graph_instances":len(records),
          "summaries":summaries,"raw_trials":records})
    # Paired contrasts against the 50% utilization / 25% redistribution reference.
    # Graph identity (family, trial, graph_seed) is identical in every condition.
    reference=conditions[0]
    paired_contrasts=[]
    for condition_index,condition in enumerate(conditions):
        ref_by={(x["family"],x["trial"]):x for x in reference["raw_trials"]}
        current_by={(x["family"],x["trial"]):x for x in condition["raw_trials"]}
        differences=[current_by[k]["mean_cascade_fraction_all_single_node_initiators"]-
                     ref_by[k]["mean_cascade_fraction_all_single_node_initiators"] for k in ref_by]
        held_differences=[current_by[k]["mean_cascade_fraction_all_single_node_initiators"]-
                          ref_by[k]["mean_cascade_fraction_all_single_node_initiators"]
                          for k in ref_by if current_by[k]["split"]=="held_out"]
        paired_contrasts.append({
          "utilization_target":condition["utilization_target"],
          "redistribution_fraction":condition["redistribution_fraction"],
          "reference":{"utilization_target":0.50,"redistribution_fraction":0.25},
          "all_families_delta":_bootstrap(differences,seed+90000+condition_index,bootstrap_iterations),
          "held_out_delta":_bootstrap(held_differences,seed+91000+condition_index,bootstrap_iterations)})
    return {"experiment":"phase-e1-1-corrected-paired-sensitivity",
      "seed":seed,"trials_per_family":trials_per_family,
      "graph_families":list(TRAIN+HELD),"development_families":list(TRAIN),
      "held_out_families":list(HELD),"bootstrap_iterations":bootstrap_iterations,
      "design":{"utilization_targets":list(UTILIZATION_LEVELS),
        "redistribution_fractions":list(REDISTRIBUTION_FRACTIONS),
        "condition_count":len(conditions),
        "paired_design":"Same graph seeds, generated topologies, and per-node demand-jitter realization across all 16 conditions; utilization level is applied to the shared jitter.",
        "paired_contrasts":"Each condition is compared with 50% utilization / 25% redistribution using graph-matched differences and graph-cluster bootstrap confidence intervals.",
        "family_reporting":"Primary and cascade-state endpoints are summarized separately for each of the seven graph families.",
        "primary_endpoint":"mean fraction of failed nodes averaged over every possible single-node initiating failure in each graph.",
        "secondary_endpoints":["no-cascade fraction","full-cascade fraction","Spearman correlation of frozen node scores with cascade impact"],
        "load_transfer":"At each synchronous round, fraction r of a failed node's accumulated load is redistributed among its active neighbours in proportion to their capacity. Fraction 1-r is shed and is not redistributed.",
        "capacity_model":"capacity(v)=1+0.12*degree(v); demand(v)=capacity(v)*(utilization_target+Uniform[-0.02,+0.02]).",
        "ranking_freeze":"Node scores are computed from the intact graph before any cascade simulation.",
        "uncertainty":"Percentile bootstrap over graph instances, preserving all node initiators within each graph as a cluster."},
      "conditions":conditions,
      "paired_contrasts_vs_reference":paired_contrasts,
      "limitations":["Synthetic undirected unweighted graphs only","No queueing delay, retries, time-varying arrivals, service-time distributions or traffic classes",
        "Load shedding is a simplified abstraction, not a concrete failover policy","Capacity rule is uncalibrated and not inferred from production traces",
        "Correlation within a graph is not a causal or operational predictor",
        "Paired jitter controls random demand realization but does not make the simplified cascade model production-calibrated"]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--trials-per-family",type=int,default=100)
    p.add_argument("--seed",type=int,default=20261231)
    p.add_argument("--bootstrap-iterations",type=int,default=2000)
    p.add_argument("--output",default="artifacts/phase_e1_sensitivity.json")
    a=p.parse_args(); result=run_sensitivity(a.trials_per_family,a.seed,a.bootstrap_iterations)
    path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
