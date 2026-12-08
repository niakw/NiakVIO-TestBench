#!/usr/bin/env python3
"""Independent old/red, new/green for absent movie duration in TMDB discover rows."""
import importlib.util
import pathlib
import sys
from unittest.mock import patch

old_path, new_path = [pathlib.Path(x).resolve() for x in sys.argv[1:]]
def load(p, name):
    spec=importlib.util.spec_from_file_location(name,p)
    assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
old=load(old_path,"movie_builder_old")
new=load(new_path,"movie_builder_new")
item={"title":"Interstellar","id":157336,"release_date":"2014-11-07"}
def get(path,params):
    assert path=="/movie/157336"
    assert params=={"language":"en-US"}
    return {"id":157336,"release_date":"2014-11-07","runtime":169}
with patch.object(old,"get",side_effect=get):
    prior=old.movie_row(item,2014)
with patch.object(new,"get",side_effect=get):
    current=new.movie_row(item,2014)
assert prior["tmdbId"]=="157336" and "expectedDurationMinutes" not in prior
assert current["tmdbId"]==prior["tmdbId"]
assert current["slug"]==prior["slug"]
assert current["title"]==prior["title"]
assert current["expectedDurationMinutes"]==169
assert current["durationReference"]=="tmdb-movie-details-v3"
with patch.object(new,"get",return_value={
    "id":157336,"release_date":"2014-11-07","runtime":None
}):
    assert new.movie_row(item,2014) is None
with patch.object(new,"get",return_value={
    "id":157337,"release_date":"2014-11-07","runtime":169
}):
    assert new.movie_row(item,2014) is None
with patch.object(new,"get",return_value={
    "id":157336,"release_date":"2013-11-07","runtime":169
}):
    assert new.movie_row(item,2014) is None
with patch.object(new,"get",return_value={
    "id":157336,"release_date":"2014-11-07","runtime":True
}):
    assert new.movie_row(item,2014) is None
print("FIELD_TESTBENCH_MOVIE_RUNTIME_CENSUS old_missing=true new_details_verified=true positive=1 negative=4 independent=true provider_repairs=0 native_playback=false")
