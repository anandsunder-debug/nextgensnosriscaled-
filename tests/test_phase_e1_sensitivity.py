from testbed.phase_e1_sensitivity import cascade, run_sensitivity, _profile

def test_redistribution_fraction_bounds_and_monotonic_load_transfer():
    import networkx as nx
    g=nx.path_graph(3); cap={0:1.0,1:1.0,2:1.0}; demand={0:0.8,1:0.8,2:0.8}
    assert cascade(g,0,cap,demand,0.0)["shed_load_fraction"]==1.0
    assert cascade(g,0,cap,demand,1.0)["shed_load_fraction"]==0.0
    try: cascade(g,0,cap,demand,1.1)
    except ValueError: pass
    else: raise AssertionError("out-of-range redistribution accepted")

def test_sensitivity_is_paired_reproducible_and_complete():
    a=run_sensitivity(2,9876,100); b=run_sensitivity(2,9876,100)
    assert a==b and len(a["conditions"])==16
    assert a["conditions"][0]["graph_instances"]==14
    assert {x["utilization_target"] for x in a["conditions"]}=={0.50,0.65,0.75,0.82}
    assert {x["redistribution_fraction"] for x in a["conditions"]}=={0.25,0.50,0.75,1.0}
    for c in a["conditions"]:
        est=c["summaries"]["mean_cascade_fraction_all_single_node_initiators"]["all_families"]
        assert 0<=est["estimate"]<=1
        assert est["n"]==14
        for metric in c["summaries"]["risk_rank_correlation"].values():
            assert -1<=metric["all_families"]["estimate"]<=1


def test_demand_jitter_is_paired_across_utilization_levels():
    import networkx as nx
    g=nx.path_graph(5)
    cap50,d50=_profile(g,12345,0.50)
    cap82,d82=_profile(g,12345,0.82)
    assert cap50==cap82
    normalized50={v:d50[v]/cap50[v]-0.50 for v in g.nodes()}
    normalized82={v:d82[v]/cap82[v]-0.82 for v in g.nodes()}
    assert all(abs(normalized50[v]-normalized82[v])<1e-12 for v in g.nodes())

def test_paired_contrasts_and_per_family_summaries_present():
    result=run_sensitivity(2,2468,100)
    assert len(result["paired_contrasts_vs_reference"])==16
    for condition in result["conditions"]:
        assert len(condition["summaries"]["by_family"])==7
        assert condition["summaries"]["by_family"]
    for contrast in result["paired_contrasts_vs_reference"]:
        assert contrast["all_families_delta"]["n"]==14
        assert contrast["held_out_delta"]["n"]==6
