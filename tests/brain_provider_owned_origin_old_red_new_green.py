#!/usr/bin/env python3
"""Independent real-Fast origin-contamination replay, old RED/new GREEN.

Fast #48347097188 included HTTP 200 on unrelated Apple/Dublin Core pages
which were marked as provider-local current-observation request recipes.
This test uses inert observation shapes, no external HTTP or media playback.
"""
from __future__ import annotations
import importlib.util
import sys
from pathlib import Path
from urllib.parse import urlparse
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/"scripts"))
sys.path.insert(0,str(root/"scripts"/"adaptive_runtime"))
spec=importlib.util.spec_from_file_location("independent_provider_owned_origin",root/"scripts/adaptive_runtime/runtime_repair.py")
assert spec and spec.loader
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def observation(url,stage):
    parsed=urlparse(url)
    return {
        "stage":stage,"host":parsed.hostname,"method":"GET",
        "path_pattern":parsed.path,
        "proof_url":url,"status":200,"ok":True,"infrastructure":False,
        "content_type":"text/html",
    }
candidate={"canonical_id":"controlled-family","metadata":{
    "name":"Controlled","baseUrl":"https://provider.test",
    "supportedTypes":["movie"],
}}
result={"tests":[{"fixture":{
    "title":"Synthetic Movie","label":"Synthetic Movie",
    "mediaType":"movie","tmdbId":"101","year":2020,
},"network_observations":[
    observation("https://provider.test/search?q=Synthetic%20Movie","search"),
    observation("https://support.apple.com/ht204416","player"),
    observation("https://www.dublincore.org/specifications/dublin-core/dcmi-terms/terms/source/","player"),
    observation("https://www.apple.com/fr/watch/","player"),
]}]}
rows=mod.observed_request_recipes(candidate,result)
hosts=[urlparse(row.get("origin") or "").hostname for row in rows]
assert "provider.test" in hosts, ("missing_provider_owned_baseline",hosts)
foreign=[host for host in hosts if host!="provider.test"]
assert not foreign, f"unowned_origin_accepted count={len(foreign)} hosts={sorted(set(foreign))}"
print("FIELD_TESTBENCH_PROVIDER_ORIGIN_OWNERSHIP actual_provider_host_retained=true "
      "unrelated_html_http_200_refused=true external_provider_requests=0 "
      "native_playback=false production_repairs=0")
