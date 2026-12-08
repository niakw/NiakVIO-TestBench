#!/usr/bin/env python3
"""Independent, read-only work/episode scope micro-oracle on real Brain JS functions.

Never accesses production provider hosts or grants publication/playback authority.
The separately pinned NiakVIO regression exercises complete generated modules.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (
    ROOT / "sources/recipe/scripts/adaptive_runtime/runtime_recovery_generator.py"
).read_text(encoding="utf-8")
functions = (
    "s", "n", "abs", "bad", "episodeMarker", "episodeFilter", "score",
    "addBinding", "collectBindingJson", "bindableName", "bindingChoice",
    "correlatedJson", "correlatedHtml", "correlatedBindings",
    "identityLabelScore", "episodeNumber", "seasonNumber",
    "episodeScopedValue", "responseIdentityLabel", "responseIdentityYear",
    "responseIdentityStrictLabelScore", "responseIdentityScore",
    "responseIdentityPruneNestedAux",
    "responseIdentityScope", "responseMediaAuxKey",
    "responseMediaFieldKey", "responseMediaGenericKey", "responseMediaValue",
    "responseMediaRows", "identityScopedSalvageRows", "jsonUrls",
    "collectRecipeBindings", "recipeCandidates",
)
js_lines = source.splitlines()
body = []
for name in functions:
    matches = [
        line for line in js_lines
        if re.match(r"^function " + re.escape(name) + r"\(", line)
    ]
    assert len(matches) == 1, (name, len(matches))
    body.append(matches[0])
assert "function collectRecipeBindings(doc,bound,m,q)" in source
assert "identityScopedSalvageRows(doc.body,base,m,q)" in source

node = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const compiled = JSON.parse(fs.readFileSync(0,'utf8'));
const context = {
  URL,
  c: { maxPages: 12, baseUrl: 'https://control.example',
       blockedHosts: [], blockedPaths: [] },
  urls: () => []
};
vm.runInNewContext(compiled.join('\n') +
  '\nthis.contract={recipeCandidates,collectRecipeBindings}', context, {timeout:3000});
const {recipeCandidates, collectRecipeBindings} = context.contract;
const test = (name,body,m,q,expectedUrls,expectedBinding) => {
  const doc = {url:'https://control.example/api/search',body}, bound={};
  collectRecipeBindings(doc,bound,m,q);
  const rows=Array.from(recipeCandidates(doc,m,q));
  assert.deepEqual(rows,expectedUrls,name+' URL scope');
  assert.equal(bound.id,expectedBinding,name+' binding scope');
};
const movie={title:'Fixture Movie',year:2020}, movieQ={mediaType:'movie'};
test('multi-work', {results:[
  {title:'Wrong Film',year:2020,id:'bad',source:'https://cdn.example/wrong.m3u8'},
  {title:'Fixture Movie',year:2018,id:'remake',source:'https://cdn.example/remake.m3u8'},
  {title:'Fixture Movie',year:2020,id:'right',source:'https://cdn.example/correct.m3u8',
    poster:'https://cdn.example/poster.jpg', trailer:'https://cdn.example/trailer.m3u8'}
]},movie,movieQ,['https://cdn.example/correct.m3u8'],'right');
test('unrelated-title',{results:[
  {title:'Wrong Film',year:2020,id:'bad',source:'https://cdn.example/wrong.m3u8'}
]},movie,movieQ,[],undefined);
test('wrong-year',{results:[
  {title:'Fixture Movie',year:2018,id:'remake',source:'https://cdn.example/remake.m3u8'}
]},movie,movieQ,[],undefined);
test('unlabelled-source',{source:'https://cdn.example/direct.m3u8'},
  movie,movieQ,['https://cdn.example/direct.m3u8'],undefined);
test('sequel-title',{results:[
  {title:'Fixture Movie 2',year:2020,id:'sequel',source:'https://cdn.example/sequel.m3u8'}
]},movie,movieQ,[],undefined);
test('near-title-subtitle',{results:[
  {title:'Fixture Movie Returns',year:2020,id:'returns',source:'https://cdn.example/returns.m3u8'}
]},movie,movieQ,[],undefined);
test('source-quality-label',{results:[
  {title:'Fixture Movie VF 1080p',year:2020,id:'quality',source:'https://cdn.example/quality.m3u8'}
]},movie,movieQ,['https://cdn.example/quality.m3u8'],'quality');
test('release-year-label',{results:[
  {title:'Fixture Movie (2020)',year:2020,id:'labelYear',source:'https://cdn.example/year.m3u8'}
]},movie,movieQ,['https://cdn.example/year.m3u8'],'labelYear');
test('exact-alias',{results:[
  {title:'Alternative Official Title',year:2020,id:'alias',source:'https://cdn.example/alias.m3u8'}
]},{title:'Fixture Movie',aliases:['Alternative Official Title'],year:2020},movieQ,
  ['https://cdn.example/alias.m3u8'],'alias');
const anime={title:'Fixture Anime',year:2022}, episode={mediaType:'anime',season:1,episode:2};
test('episode-scope',{results:[{title:'Fixture Anime',year:2022,episodes:[
  {season:1,episode:1,id:'ep1',source:'https://cdn.example/s1e1.m3u8'},
  {season:1,episode:2,id:'ep2',source:'https://cdn.example/s1e2.m3u8'}
]}]},anime,episode,['https://cdn.example/s1e2.m3u8'],'ep2');
test('wrong-episode-only',{results:[{title:'Fixture Anime',year:2022,episodes:[
  {season:1,episode:1,id:'ep1',source:'https://cdn.example/s1e1.m3u8'}
]}]},anime,episode,[],undefined);
test('anime-spin-off',{results:[
  {title:'Fixture Anime Film Red',year:2022,id:'spinOff',source:'https://cdn.example/spinoff.m3u8'}
]},anime,episode,[],undefined);
test('root-related-sequel',{title:'Fixture Movie',year:2020,id:'right',
  sources:[{url:'https://cdn.example/correct.m3u8'}],
  related:[{title:'Fixture Movie 2',year:2020,id:'bad',
    stream:'https://cdn.example/wrong.m3u8'}]},movie,movieQ,
  ['https://cdn.example/correct.m3u8'],'right');
test('root-only-recommendations',{title:'Fixture Movie',year:2020,
  recommendations:[{title:'Wrong Film',year:2020,id:'bad',
    source:'https://cdn.example/wrong.m3u8'}]},movie,movieQ,[],undefined);
test('labelled-nested-works',{title:'Fixture Movie',year:2020,streams:[
  {title:'Wrong Film',year:2018,id:'bad',source:'https://cdn.example/wrong.m3u8'},
  {title:'Fixture Movie',year:2020,id:'right',source:'https://cdn.example/correct.m3u8'}
]},movie,movieQ,['https://cdn.example/correct.m3u8'],'right');
test('server-quality-label-is-not-media-url',{title:'Fixture Movie',year:2020,
  streams:[{title:'Server 1',quality:'1080p',source:'https://cdn.example/correct.m3u8'}]},
  movie,movieQ,['https://cdn.example/correct.m3u8'],undefined);
test('nested-movie-and-server-preserved',{title:'Fixture Movie',year:2020,streams:[
  {title:'Unrelated Movie',releaseYear:2018,id:'bad',source:'https://cdn.example/wrong.m3u8'},
  {title:'Server 1',source:'https://cdn.example/correct.m3u8'}]},
  movie,movieQ,['https://cdn.example/correct.m3u8'],undefined);
test('nested-other-anime-blocked',{title:'Fixture Anime',year:2022,episodes:[
  {season:1,episode:2,id:'rightEp',source:'https://cdn.example/s1e2.m3u8'}],
  related:[{title:'Fixture Anime Film Red',year:2022,
    season:1,episode:2,id:'wrongEp',source:'https://cdn.example/spinoff.m3u8'}]},
  anime,episode,['https://cdn.example/s1e2.m3u8'],'rightEp');
test('nested-sequel-no-year',{title:'Fixture Movie',year:2020,streams:[
  {title:'Fixture Movie 2',id:'sequel',source:'https://cdn.example/sequel.m3u8'}
]},movie,movieQ,[],undefined);
test('nested-spin-off-no-year',{title:'Fixture Movie',year:2020,streams:[
  {title:'Fixture Movie Returns',id:'returns',source:'https://cdn.example/returns.m3u8'}
]},movie,movieQ,[],undefined);
test('nested-quality-no-year',{title:'Fixture Movie',year:2020,streams:[
  {title:'Fixture Movie VF 1080p',id:'right',source:'https://cdn.example/correct.m3u8'}
]},movie,movieQ,['https://cdn.example/correct.m3u8'],'right');
const htmlBinding = (name,html,expected) => {
  const b={};collectRecipeBindings({body:html},b,movie,movieQ);
  assert.equal(b.id,expected,name+' HTML id scope');
};
htmlBinding('wrong HTML title','<a data-id="bad42" href="/movie/bad42">Fixture Movie 2</a>',undefined);
htmlBinding('wrong HTML year','<a data-id="bad42" href="/movie/bad42">Fixture Movie (2021)</a>',undefined);
htmlBinding('HTML good and bad titles',
  '<a data-id="bad42" href="/movie/bad42">Fixture Movie 2</a>'+
  '<a data-id="right42" href="/movie/right42">Fixture Movie (2020)</a>','right42');
htmlBinding('HTML without anchors retains fallback','<div data-id="opaque42">Opaque source</div>','opaque42');
console.log('FIELD_TESTBENCH_BRAIN_RECIPE_MICRO_ORACLE scenarios=25 identity_and_episode=true native_playback=false');
"""
p = subprocess.run(
    ["node", "-e", node], input=json.dumps(body), text=True,
    capture_output=True, timeout=15, check=False,
)
assert p.returncode == 0, (p.stdout, p.stderr)
assert "scenarios=25" in p.stdout, p.stdout
print(p.stdout.strip())
