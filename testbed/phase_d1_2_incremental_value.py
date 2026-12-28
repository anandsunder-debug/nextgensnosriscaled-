"""Phase D.1.2: incremental-value and held-out graph-generator validation."""
from __future__ import annotations
import json, random, statistics
from pathlib import Path
import networkx as nx
import numpy as np
from scipy.stats import spearmanr
from engine.sri_engine import rank_edges

TRAIN=("path","cycle","grid","erdos_renyi")
HELD=("watts_strogatz","barabasi_albert","random_regular")
METHODS=("effective_resistance","degree","sri","betweenness","betweenness_plus_sri")

def key(u,v):
    return tuple(sorted((str(u),str(v))))

def norm(xs):
    a=np.asarray(xs,dtype=float)
    if not a.size: return a
    lo,hi=float(a.min()),float(a.max())
    return np.full(a.shape,.5) if hi-lo<=1e-12 else (a-lo)/(hi-lo)

def make_graph(family,seed,n):
    if family=="path": g=nx.path_graph(n)
    elif family=="cycle": g=nx.cycle_graph(n)
    elif family=="grid":
        side=max(3,int(round(n**.5))); g=nx.convert_node_labels_to_integers(nx.grid_2d_graph(side,side))
    elif family=="erdos_renyi": g=nx.erdos_renyi_graph(n,min(.35,max(.12,3.5/n)),seed=seed)
    elif family=="watts_strogatz": g=nx.watts_strogatz_graph(n,4 if n>=8 else 2,.25,seed=seed)
    elif family=="barabasi_albert": g=nx.barabasi_albert_graph(n,2,seed=seed)
    elif family=="random_regular": g=nx.random_regular_graph(3 if n%2==0 else 4,n,seed=seed)
    else: raise ValueError(family)
    if not nx.is_connected(g):
        cs=[sorted(c) for c in nx.connected_components(g)]
        for a,b in zip(cs,cs[1:]): g.add_edge(a[0],b[0])
    return nx.convert_node_labels_to_integers(g)

def score_graph(g):
    rows=rank_edges(g)
    er={key(r["u"],r["v"]):float(r["er_baseline_score"]) for r in rows}
    sri={key(r["u"],r["v"]):float(r["experimental_sri_score"]) for r in rows}
    ks=list(er)
    dr={key(u,v):float(g.degree(u)+g.degree(v)) for u,v in g.edges()}
    br={key(u,v):float(x) for (u,v),x in nx.edge_betweenness_centrality(g,normalized=True).items()}
    degree=dict(zip(ks,norm([dr[k] for k in ks])))
    between=dict(zip(ks,norm([br[k] for k in ks])))
    fusion={k:.5*sri[k]+.5*between[k] for k in ks}
    return {"effective_resistance":er,"degree":degree,"sri":sri,"betweenness":between,"betweenness_plus_sri":fusion}

def _tie_aware_topk_recall(scores,truth,k):
    """Expected recall over uniform random permutations inside equal-score groups."""
    ordered=sorted(scores.items(),key=lambda item:-item[1])
    expected_hits=0.0
    i=0
    while i<len(ordered):
        j=i+1
        while j<len(ordered) and abs(ordered[j][1]-ordered[i][1])<=1e-12:
            j+=1
        group=[edge for edge,_ in ordered[i:j]]
        slots=max(0,min(k-i,len(group)))
        hits=sum(edge in truth for edge in group)
        expected_hits += slots*hits/len(group)
        i=j
    return expected_hits/max(1,len(truth))

def measure(scores,impacts,k=3):
    mx=max(impacts.values())
    truth={e for e,x in impacts.items() if abs(x-mx)<=1e-12}
    out={}
    for method,method_scores in scores.items():
        rho=spearmanr([method_scores[e] for e in impacts],[impacts[e] for e in impacts]).statistic
        out[method]={
            "top1_impact_recall":_tie_aware_topk_recall(method_scores,truth,1),
            "top3_impact_recall":_tie_aware_topk_recall(method_scores,truth,k),
            "spearman_score_vs_impact":float(rho) if np.isfinite(rho) else 0.0,
            "top_impact_edge_count":len(truth),
            "tie_policy":"expected fractional credit over uniform within-score-group permutations",
        }
    return out

def boot(xs,seed,iters):
    xs=list(xs)
    if not xs:return {"estimate":None,"ci95":[None,None],"n":0}
    rng=random.Random(seed); n=len(xs)
    means=sorted(statistics.mean(xs[rng.randrange(n)] for _ in range(n)) for _ in range(iters))
    return {"estimate":statistics.mean(xs),"ci95":[means[int(.025*iters)],means[min(iters-1,int(.975*iters))]],"n":n,"bootstrap_iterations":iters}

def summarize(rows,iters,seed):
    metrics=("top1_impact_recall","top3_impact_recall","spearman_score_vs_impact")
    groups=[(f,[r for r in rows if r["family"]==f]) for f in TRAIN+HELD]
    groups += [("train_families",[r for r in rows if r["split"]=="train"]),
               ("held_out_families",[r for r in rows if r["split"]=="held_out"]),("all_families",rows)]
    result=[]
    for gi,(group,subset) in enumerate(groups):
      for mi,metric in enumerate(metrics):
        vals={m:[r["metrics"][m][metric] for r in subset] for m in METHODS}
        diffs={}
        for ci,c in enumerate(("effective_resistance","degree","betweenness")):
            diffs["sri_minus_"+c]=boot([a-b for a,b in zip(vals["sri"],vals[c])],seed+gi*100+mi*10+ci,iters)
        diffs["betweenness_plus_sri_minus_betweenness"]=boot([a-b for a,b in zip(vals["betweenness_plus_sri"],vals["betweenness"])],seed+gi*100+mi*10+9,iters)
        result.append({"group":group,"metric":metric,
          "methods":{m:boot(v,seed+gi*1000+mi*20+j,iters) for j,(m,v) in enumerate(vals.items())},
          "paired_differences":diffs})
    return result

def run_experiment(trials_per_family=100,seed=20261229,bootstrap_iterations=4000):
    if trials_per_family<2 or bootstrap_iterations<100: raise ValueError("trials_per_family >=2 and bootstrap_iterations >=100 required")
    rows=[]
    for fi,family in enumerate(TRAIN+HELD):
      split="train" if family in TRAIN else "held_out"
      for trial in range(trials_per_family):
        trial_seed=seed+fi*100000+trial; n=16+(trial%5)*2
        g=make_graph(family,trial_seed,n)
        scores=score_graph(g)
        baseline=nx.global_efficiency(g); impacts={}
        for u,v in g.edges():
          damaged=g.copy(); damaged.remove_edge(u,v)
          impacts[key(u,v)]=baseline-nx.global_efficiency(damaged)
        rows.append({"family":family,"split":split,"trial":trial,"seed":trial_seed,
          "nodes":g.number_of_nodes(),"edges":g.number_of_edges(),"metrics":measure(scores,impacts)})
    return {"experiment":"phase-d1.2.1-tie-aware-incremental-value-and-held-out-generalization",
      "seed":seed,"trials_per_family":trials_per_family,"bootstrap_iterations":bootstrap_iterations,
      "train_families":list(TRAIN),"held_out_families":list(HELD),"methods":list(METHODS),
      "protocol":{"primary_endpoint":"global_efficiency_loss_after_single_edge_removal",
       "ranking_frozen_before_counterfactual_evaluation":True,
       "tie_policy":"fractional expected Top-1/Top-3 recall over all uniform within-tie permutations",
       "sri_definition":"0.5 normalized effective-resistance score + 0.5 normalized endpoint-degree score",
       "fusion_definition":"exploratory equal-weight mean of normalized SRI and betweenness; no fitted parameters",
       "held_out_policy":"No fitting or tuning; held-out graph generators reported separately as transfer check.",
       "uncertainty":"paired percentile bootstrap over graph trial units",
       "limitations":["Synthetic unweighted static graphs only","Single-edge removals; no cascades, node or temporal failures",
        "Held-out generators test synthetic generator transfer, not external validity","Global efficiency is one structural impact endpoint, not application-level impact"]},
      "summaries":summarize(rows,bootstrap_iterations,seed+700000),"raw_trials":rows}

def main():
 import argparse
 p=argparse.ArgumentParser(); p.add_argument("--trials-per-family",type=int,default=100)
 p.add_argument("--seed",type=int,default=20261229); p.add_argument("--bootstrap-iterations",type=int,default=4000)
 p.add_argument("--output",default="artifacts/phase_d1_2_1_tie_aware.json"); a=p.parse_args()
 result=run_experiment(a.trials_per_family,a.seed,a.bootstrap_iterations)
 path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(result,indent=2)+"\n")
 print(json.dumps(result,indent=2))
if __name__=="__main__": main()
