#!/usr/bin/env python3
"""Source-pinned real Fast child vs parent replay on two provider families.

Executes exactly the rebuilt published and child JS through the same Node
Deep health harness. This is diagnostic only: a returned URL, HTTP 200 or
fixture playable flag is not native decoding or a certified repair.
Never logs request URLs, headers, cookies, response bodies, or media URLs.
"""
from __future__ import annotations
import hashlib
import json
import os
import copy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[1]
UPSTREAM=ROOT/"sources"/"actual-fast-health"
sys.path.insert(0,str(UPSTREAM/"scripts"))
from restore_fast_player_frontier import restore_exact_fast_player_parent
from adaptive_runtime.runtime_repair import create_repair_candidate, ADAPTIVE_CALL

def reader_response_stage_facts(tests, known_hosts=None):
    """Only bounded response kinds, stage counts and status classes; no URLs."""
    names=("search","content_lookup","episode","player")
    counts={stage:{"seen":0,"html":0,"json":0,"scripts":0,
                   "http_2xx":0,"http_4xx":0,"errors":0,
                   "script_src":0,"inline_import":0,
                   "script_same_origin":0,"script_cross_origin":0,
                   "script_unknown_origin":0,"script_chunk":0,
                   "script_app_entry":0,"script_start_entry":0,
                   "html_2xx_scripts":0,"script_html_no_callsite":0,
                   "script_html_native_callsite":0,"script_html_adaptive_callsite":0,
                   "script_html_other_callsite":0,
                   "script_html_from_req":0,"script_html_from_resolve":0,
                   "script_html_from_recover":0,"script_html_from_recipe":0,
                   "script_html_from_native":0,"script_html_from_replay":0,
                   "script_html_known_host":0,"script_html_foreign_host":0,
                   "script_html_missing_host":0} for stage in names}
    for t in tests:
        if not isinstance(t,dict):
            continue
        for obs in t.get("network_observations") or []:
            if not isinstance(obs,dict) or obs.get("infrastructure") is True:
                continue
            stage=str(obs.get("stage") or "")
            if stage not in counts:
                continue
            row=counts[stage]
            row["seen"]+=1
            shape=obs.get("response_structure")
            if isinstance(shape,dict):
                kind=str(shape.get("kind") or "")
                if kind in {"html","json"}:
                    row[kind]+=1
                resources=shape.get("script_resources")
                if isinstance(resources,list):
                    row["scripts"]+=min(96,len(resources))
                    if kind=="html" and 200<=int(obs.get("status") or 0)<300 and resources:
                        row["html_2xx_scripts"]+=1
                        if known_hosts is not None:
                            host=str(obs.get("host") or "").lower()
                            if not host:row["script_html_missing_host"]+=1
                            elif host in known_hosts:row["script_html_known_host"]+=1
                            else:row["script_html_foreign_host"]+=1
                        functions=[str(v) for v in obs.get("provider_function_names") or []
                                   if isinstance(v,str) and len(v)<=64]
                        functions=set(functions)
                        for name,key in (
                            ("req","script_html_from_req"),
                            ("resolve","script_html_from_resolve"),
                            ("recover","script_html_from_recover"),
                            ("requestRecipe","script_html_from_recipe"),
                            ("observedReaderScriptReplay","script_html_from_replay"),
                            ("getStreams","script_html_from_native"),
                        ):
                            if name in functions:row[key]+=1
                        if not functions:row["script_html_no_callsite"]+=1
                        elif any(v in {"recover","resolve","req","requestRecipe",
                                        "observedReaderScriptReplay",
                                        "externalPlayerScriptBootstrap"} for v in functions):
                            row["script_html_adaptive_callsite"]+=1
                        elif any(v in {"getStreams","getStream","fetch","request",
                                        "direct","search","detail","getEpisodes"} for v in functions):
                            row["script_html_native_callsite"]+=1
                        else:row["script_html_other_callsite"]+=1
                    for resource in resources[:8]:
                        if not isinstance(resource,dict):continue
                        location=str(resource.get("location") or "")
                        origin=str(resource.get("origin") or "")
                        role=str(resource.get("role") or "")
                        if location=="src_attribute":row["script_src"]+=1
                        elif location=="inline_import":row["inline_import"]+=1
                        if origin=="same_origin":row["script_same_origin"]+=1
                        elif origin=="cross_origin":row["script_cross_origin"]+=1
                        else:row["script_unknown_origin"]+=1
                        if role=="chunk":row["script_chunk"]+=1
                        elif role=="app_entry":row["script_app_entry"]+=1
                        elif role=="start_entry":row["script_start_entry"]+=1
            status=obs.get("status")
            try:
                status=int(status) if status is not None else -1
            except (TypeError,ValueError):
                status=-1
            if 200<=status<300:
                row["http_2xx"]+=1
            elif 400<=status<500:
                row["http_4xx"]+=1
            elif status<0:
                row["errors"]+=1
    return counts

def run_health(stage:Path,output:Path, names:tuple[str,...], known_hosts_by_provider=None):
    env=os.environ.copy()
    env.update({
        "NUVIO_STAGE":str(stage),
        "NUVIO_CANDIDATES_PATH":str(stage/"candidates.json"),
        "NUVIO_HEALTH_OUTPUT":str(output),
        "NUVIO_HEALTH_RESULTS_FILENAME":"health-results.json",
        "NUVIO_HEALTH_PROVIDER_FILTER":",".join(names),
        "NUVIO_HEALTH_CONCURRENCY":"2",
    })
    proc=subprocess.run(["node",str(UPSTREAM/"scripts/health_check.mjs"),"--deep"],
         cwd=UPSTREAM,env=env,capture_output=True,text=True,timeout=430)
    if proc.returncode:
        # Diagnostic classification, never raw subprocess stderr.
        raise RuntimeError(f"health_check_failed exit={proc.returncode} source_class=Node_or_network_or_harness")
    report=json.loads((output/"health-results.json").read_text(encoding="utf-8"))
    rows=report.get("results",[])
    assert len(rows)==len(names),("fixture_scope_mismatch",len(rows),len(names))
    selected={}
    for row in rows:
        provider=str(row.get("canonical_id") or "")
        assert provider in names and provider not in selected,provider
        tests=row.get("tests") or []
        evidence=row.get("evidence") or {}
        assert tests and isinstance(tests,list),("no_fixture_execution",provider)
        selected[provider]={
            "status":str(row.get("status") or "unknown")[:36],
            "fixtures":len(tests),
            "returned":sum(max(0,int(t.get("streams_returned") or 0)) for t in tests if isinstance(t,dict)),
            "playable":max(0,int(evidence.get("streams_playable") or 0)),
            "identity_verified":max(0,int(evidence.get("identity_verified_streams") or 0)),
            "identity_contradictions":max(0,int(evidence.get("identity_contradiction_count") or 0)),
            "network_stages":sorted({str(o.get("stage") or "") for t in tests if isinstance(t,dict)
                 for o in t.get("network_observations") or [] if isinstance(o,dict)
                 and str(o.get("stage") or "") in {"search","content_lookup","detail","episode","player","media"}}),
            "reader_response_stage_facts":reader_response_stage_facts(tests,(known_hosts_by_provider or {}).get(provider)),
            "reader_script_events": {
                event: min(256,sum(max(0,int((t.get("brain_causal_events") or {}).get(event) or 0))
                          for t in tests if isinstance(t,dict)))
                for event in (
                    "external_script_candidates_found",
                    "external_script_candidates_empty",
                    "external_script_tags_seen",
                    "external_script_src_missing",
                    "external_script_src_seen",
                    "external_script_url_invalid",
                    "external_script_origin_rejected",
                    "external_script_duplicate",
                    "observed_reader_html_selected",
                    "observed_reader_script_candidates",
                    "observed_reader_script_empty",
                    "observed_reader_bootstrap_docs",
                    "external_script_fetch_attempted",
                    "external_script_response_2xx",
                    "external_script_response_4xx",
                    "external_script_response_5xx",
                    "external_script_fetch_or_parse_error",
                    "external_script_length_rejected",
                    "external_script_type_rejected",
                    "external_script_code_accepted",
                    "external_script_static_requests_empty",
                    "external_script_request_executed",
                    "external_script_request_response_accepted",
                )
            },
        }
    return selected

# The current Repair lane can rewrite the handoff after a new successful
# compilation without altering the immutable historical children under test.
# Never read mutable HEAD handoff for a source-pinned Fast child differential.
HANDOFF_INPUT_SHA="06cf43a68d1c2ac8e84da34d8da4a552e16c6a72"
original_handoff=subprocess.run(
    ["git","show",f"{HANDOFF_INPUT_SHA}:automation/provider-repair-learn-handoff-v1.json"],
    cwd=UPSTREAM,check=True,capture_output=True,timeout=30,
).stdout
handoffs=json.loads(original_handoff.decode("utf-8")).get("providers",{})

names=("67movies","primewire")
with tempfile.TemporaryDirectory(prefix="real-fast-health-") as directory:
    work=Path(directory)
    includes=work/"include.json"
    includes.write_text(json.dumps({"targets":[{"id":x} for x in names]}),encoding="utf-8")
    stage=work/"stage"
    subprocess.run([sys.executable,str(UPSTREAM/"scripts/stage_published.py"),
                    "--stage",str(stage),"--include-file",str(includes)],
                   cwd=UPSTREAM,check=True,capture_output=True,text=True,timeout=100)
    before=run_health(stage,work/"baseline-health",names)
    print(f"FIELD_BRAIN_LIVE_HANDOFF_INPUT source_commit={HANDOFF_INPUT_SHA[:12]} mutable_current_head_ignored=true publication=false",flush=True)
    for name in names:
        hint=handoffs.get(name) or {}
        assert hint.get("sourceFastSha")=="b64287f4dee15cc35a424d60eebfc4694b4a7187"
        result=restore_exact_fast_player_parent(stage,stage/"candidates.json",name,hint)
        assert result.get("status")=="restored_sandbox_only",(
            name,result.get("reason"),str(result.get("observedChildSha256") or "")[:16]
        )
        print(f"FIELD_BRAIN_LIVE_SOURCE exact_child={name} sha={str(result.get('childSha256'))[:16]} sandbox_only=true",flush=True)
    after=run_health(stage,work/"child-health",names)
    for name in names:
        baseline,child=before[name],after[name]
        # No invented "functional" status from a mere media URL.
        identity_regressed=child["identity_contradictions"]>baseline["identity_contradictions"]
        media_gain=child["returned"]>baseline["returned"]
        decoded_certified=False
        print("FIELD_BRAIN_LIVE_CHILD_DIFFERENTIAL "
              f"provider={name} baseline={baseline['status']} child={child['status']} "
              f"fixtures_before={baseline['fixtures']} fixtures_after={child['fixtures']} "
              f"returned_before={baseline['returned']} returned_after={child['returned']} "
              f"playable_before={baseline['playable']} playable_after={child['playable']} "
              f"identity_verified_before={baseline['identity_verified']} identity_verified_after={child['identity_verified']} "
              f"contradictions_before={baseline['identity_contradictions']} contradictions_after={child['identity_contradictions']} "
              f"identity_regressed={str(identity_regressed).lower()} media_gain={str(media_gain).lower()} "
              f"stage_before={','.join(baseline['network_stages']) or 'none'} "
              f"stage_after={','.join(child['network_stages']) or 'none'} "
              "published=false native_decoded=false",flush=True)
    # Source-pinned second-order diagnostic: compile a *generic Brain profile*
    # onto each exact restored child, then execute the SAME Deep fixtures.
    # This is a sandbox oracle, never a provider-specific patch or promotion.
    successor_stage=work/"script-successors"
    shutil.copytree(stage,successor_stage)
    successor_registry_path=successor_stage/"candidates.json"
    successor_registry=json.loads(successor_registry_path.read_text(encoding="utf-8"))
    profile="external_player_script_request_bootstrap_v1"
    known_hosts_by_provider={}
    for name in names:
        matching=[(i,row) for i,row in enumerate(successor_registry["candidates"])
                  if row.get("canonical_id")==name]
        assert len(matching)==1,("successor_scope",name)
        i,original=matching[0]
        child=copy.deepcopy(original)
        parent_sha=str(child.get("sha256") or "")
        assert child.get("learning_exact_fast_parent",{}).get("sourceChildSha256")==parent_sha
        previous=child.get("brain_repair_plan")
        plan=copy.deepcopy(previous if isinstance(previous,dict) else {})
        plan.update({
            "providerId":name,
            "parentArtifactSha256":parent_sha,
            "action":"probe-targeted-repair",
            "allowedProfiles":[profile],
            "failureClass":"media_extraction_gap",
            "experimentVariant":1,
            "experimentGeneration":1,
            "postExhaustionStrategyProfile":profile,
            "postExhaustionSourceFailureClass":"media_extraction_gap",
            "learningPreferredSelected":True,
            "learningPreferredFailureClass":"media_extraction_gap",
        })
        child["brain_repair_plan"]=plan
        generated,reason=create_repair_candidate(successor_stage,child,profile,2)
        assert isinstance(generated,dict),("source_successor_generation",name,str(reason or "")[:64])
        target=(successor_stage/str(generated["local_path"])).resolve()
        target.relative_to((successor_stage/"providers").resolve())
        digest=hashlib.sha256(target.read_bytes()).hexdigest()
        assert digest==str(generated.get("sha256")) and digest!=parent_sha
        assert b'"newStrategyId":"external_player_script_request_bootstrap_v1"' in target.read_bytes(),("missing_strategy",name)
        assert b'"scriptedRequestMining":true' in target.read_bytes(),("disabled_request_miner",name)
        js_source=target.read_text(encoding="utf-8")
        config_start=js_source.rfind(ADAPTIVE_CALL)
        assert config_start>=0,("missing_config",name)
        opts,_=json.JSONDecoder().raw_decode(js_source[config_start+len(ADAPTIVE_CALL):])
        hosts=set()
        for value in [opts.get("baseUrl"),*(opts.get("endpointOrigins") or [])]:
            host=(urlparse(value).hostname or "").lower() if isinstance(value,str) else ""
            if host:hosts.add(host)
        known_hosts_by_provider[name]=hosts
        subprocess.run(["node","--check",str(target)],cwd=UPSTREAM,
                       capture_output=True,text=True,timeout=35,check=True)
        successor_registry["candidates"][i]=generated
        print("FIELD_BRAIN_REAL_FAST_SCRIPT_SUCCESSOR "
              f"provider={name} source_child={parent_sha[:16]} "
              f"generated_sha={digest[:16]} compiled=true "
              "strategy=external_player_script_request_bootstrap_v1 publication=false",flush=True)
    successor_registry_path.write_text(json.dumps(successor_registry,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    successor=run_health(successor_stage,work/"script-successor-health",names,known_hosts_by_provider)
    lost_player_frontier=[]
    for name in names:
        child=after[name]
        next_result=successor[name]
        if "player" in child["network_stages"] and "player" not in next_result["network_stages"]:
            lost_player_frontier.append(name)
        for stage,summary in next_result["reader_response_stage_facts"].items():
            print("FIELD_BRAIN_REAL_READER_RESPONSE "
                  f"provider={name} stage={stage} "
                  f"html_script_callsite_none={summary['script_html_no_callsite']} "
                  f"html_script_callsite_adaptive={summary['script_html_adaptive_callsite']} "
                  f"html_script_from_req={summary['script_html_from_req']} "
                  f"html_script_from_resolve={summary['script_html_from_resolve']} "
                  f"html_script_from_recover={summary['script_html_from_recover']} "
                  f"html_script_from_recipe={summary['script_html_from_recipe']} "
                  f"html_script_from_native={summary['script_html_from_native']} "
                  f"html_script_from_replay={summary['script_html_from_replay']} "
                  f"html_script_callsite_native={summary['script_html_native_callsite']} "
                  f"html_script_callsite_other={summary['script_html_other_callsite']} "
                  f"html_script_host_known={summary['script_html_known_host']} "
                  f"html_script_host_foreign={summary['script_html_foreign_host']} "
                  f"html_script_host_missing={summary['script_html_missing_host']} "
                  f"observed={summary['seen']} html={summary['html']} "
                  f"json={summary['json']} scripts={summary['scripts']} "
                  f"html_2xx_with_scripts={summary['html_2xx_scripts']} "
                  f"script_src={summary['script_src']} "
                  f"inline_import={summary['inline_import']} "
                  f"script_same_origin={summary['script_same_origin']} "
                  f"script_cross_origin={summary['script_cross_origin']} "
                  f"script_unknown_origin={summary['script_unknown_origin']} "
                  f"script_chunk={summary['script_chunk']} "
                  f"script_app_entry={summary['script_app_entry']} "
                  f"script_start_entry={summary['script_start_entry']} "
                  f"status_2xx={summary['http_2xx']} "
                  f"status_4xx={summary['http_4xx']} "
                  f"network_errors={summary['errors']} "
                  "no_raw_urls=true native_playback=false publication=false",
                  flush=True)
        events=next_result["reader_script_events"]
        assert next_result["fixtures"]==child["fixtures"],("fixture_drift",name)
        print("FIELD_BRAIN_REAL_SCRIPT_CAUSAL "
              f"provider={name} fixtures={next_result['fixtures']} "
              f"child_stages={','.join(child['network_stages']) or 'none'} "
              f"successor_stages={','.join(next_result['network_stages']) or 'none'} "
              f"scripts_found={events['external_script_candidates_found']} "
              f"scripts_empty={events['external_script_candidates_empty']} "
              f"external_script_tags_seen={events['external_script_tags_seen']} "
              f"external_script_src_missing={events['external_script_src_missing']} "
              f"external_script_src_seen={events['external_script_src_seen']} "
              f"external_script_url_invalid={events['external_script_url_invalid']} "
              f"external_script_origin_rejected={events['external_script_origin_rejected']} "
              f"external_script_duplicate={events['external_script_duplicate']} "
              f"observed_reader_html_selected={events['observed_reader_html_selected']} "
              f"observed_reader_script_candidates={events['observed_reader_script_candidates']} "
              f"observed_reader_script_empty={events['observed_reader_script_empty']} "
              f"observed_reader_bootstrap_docs={events['observed_reader_bootstrap_docs']} "
              f"script_fetch_attempts={events['external_script_fetch_attempted']} "
              f"script_2xx={events['external_script_response_2xx']} "
              f"script_4xx={events['external_script_response_4xx']} "
              f"script_5xx={events['external_script_response_5xx']} "
              f"script_network_or_parse={events['external_script_fetch_or_parse_error']} "
              f"script_length_rejected={events['external_script_length_rejected']} "
              f"script_type_rejected={events['external_script_type_rejected']} "
              f"code_accepted={events['external_script_code_accepted']} "
              f"static_requests_empty={events['external_script_static_requests_empty']} "
              f"request_executed={events['external_script_request_executed']} "
              f"request_response_accepted={events['external_script_request_response_accepted']} "
              f"media_before={child['returned']} media_after={next_result['returned']} "
              f"identity_regressed={str(next_result['identity_contradictions']>child['identity_contradictions']).lower()} "
              "native_playback=false publication=false",flush=True)
if lost_player_frontier:
    raise SystemExit("FIELD_BRAIN_REAL_SCRIPT_FRONTIER verdict=RED "
                     "lost_player=" + ",".join(lost_player_frontier)
                     + " repairs=0 publication=false native_playback=false")
print("FIELD_BRAIN_REAL_SCRIPT_FRONTIER verdict=GREEN player_frontier_preserved=2/2 "
      "certified_repairs=0 publication=false native_playback=false")
print("FIELD_BRAIN_LIVE_CHILD_REPLAY verdict=executed two_providers=2 exact_child_sha=true real_client=false certified_repairs=0 successor_media_not_authoritative=true")
