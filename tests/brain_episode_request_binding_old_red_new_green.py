#!/usr/bin/env python3
"""Independent source-pinned S/E request-binding replay, not media proof.

Witness: actual Fast 48363153894 showed that observed S01E01 episode=1
was abstracted as episode={season}, silently making S02E05 request E02.
"""
from __future__ import annotations
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def load(which: str):
    src = ROOT / "sources" / which
    sys.path.insert(0, str(src / "scripts" / "adaptive_runtime"))
    sys.path.insert(1, str(src / "scripts"))
    path = src / "scripts" / "adaptive_runtime" / "runtime_repair.py"
    spec = importlib.util.spec_from_file_location(which.replace("-", "_") + "_episode_binding", path)
    assert spec and spec.loader
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    return runtime

def check(runtime):
    fixture = runtime._fixture_context({"fixture": {
        "title": "Synthetic Series", "mediaType": "tv", "tmdbId": "12345",
        "season": 1, "episode": 1,
    }})
    route, origin = runtime._observed_route({
        "proof_url": "https://owned.example/?tmdbId=12345&season=1&episode=1&page=1",
        "host": "owned.example",
    }, fixture)
    assert origin == "https://owned.example", origin
    return route, fixture

old = load("old-episode")
new = load("new-episode")
old_route, fixture = check(old)
new_route, _ = check(new)
assert old_route is not None, old_route
assert "episode={season}" in old_route, old_route
assert "page={season}" in old_route, old_route
assert new_route == "/?tmdbId={tmdbId}&season={season}&episode={episode}&page=1", new_route
assert old_route.replace("{season}", "2").replace("{episode}", "5").endswith("episode=2&page=2"), old_route
assert new_route.replace("{season}", "2").replace("{episode}", "5").endswith("episode=5&page=1"), new_route
for season, episode in ((1,1),(2,5)):
    ctx = new._fixture_context({"fixture":{
        "title":"Synthetic Series","mediaType":"tv",
        "season":season,"episode":episode,
    }})
    route, _ = new._observed_route({
        "proof_url":f"https://owned.example/season/{season}/episode/{episode}",
        "host":"owned.example",
    },ctx)
    assert route == "/season/{season}/episode/{episode}",route
    if season == episode:
        route, _ = new._observed_route({
            "proof_url":f"https://owned.example/watch/{season}/{episode}",
            "host":"owned.example",
        },ctx)
        assert route is None,route
    assert new._abstract_observed_value("episode",str(episode),ctx,allow_constant=True)=="{episode}"
    assert new._abstract_observed_value("season",str(season),ctx,allow_constant=True)=="{season}"
ctx = new._fixture_context({"fixture":{
    "title":"Synthetic Series","mediaType":"tv","season":2,"episode":5,
}})
assert new._abstract_observed_value("episode","2",ctx,allow_constant=True) is None
assert new._abstract_observed_value("season","5",ctx,allow_constant=True) is None
for season,episode in ((0,1),(0,0)):
    context=new._fixture_context({"fixture":{
        "title":"Synthetic Specials","mediaType":"tv",
        "season":season,"episode":episode,
    }})
    assert context["season"]=="0",context
    assert context["episode"]==str(episode),context
    route,_=new._observed_route({
        "proof_url":f"https://owned.example/?season={season}&episode={episode}",
        "host":"owned.example",
    },context)
    assert route=="/?season={season}&episode={episode}",route
    path,_=new._observed_route({
        "proof_url":f"https://owned.example/season/{season}/episode/{episode}",
        "host":"owned.example",
    },context)
    assert path=="/season/{season}/episode/{episode}",path
print("FIELD_TESTBENCH_EPISODE_RECIPE old_wrong_E02=true new_correct_E05=true pagination_constant=true S01E01=true S02E05=true S00E01=true S00E00=true ambiguous_path_refused=true real_media=false native_decode=false repairs=0")
