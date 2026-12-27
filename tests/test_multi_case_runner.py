"""The batch runner with a fake model: resuming, records, and what the model is given."""
import json
import sys

import numpy as np
import pytest
import xarray

from experiments import cases
from graphcast_engine import forecast

sys.path.insert(0, str(cases.ROOT / "scripts"))
import run_multi_case  # noqa: E402


@pytest.fixture
def runner(tmp_path, monkeypatch):
    monkeypatch.setattr(cases, "FORECASTS", tmp_path)
    monkeypatch.setattr(run_multi_case.model, "load_checkpoint", lambda: None)
    monkeypatch.setattr(run_multi_case.model, "load_stats", lambda: None)
    monkeypatch.setattr(run_multi_case.model, "build_predictor_fn", lambda *a: None)
    monkeypatch.setattr(run_multi_case.weatherbench, "pad_future", lambda two, steps: two)
    monkeypatch.setattr(run_multi_case, "load_inputs", lambda init: xarray.Dataset({"x": ("t", np.array([1.0, 2.0]))}))
    calls = []

    def fake_run(predictor, ckpt, era5, steps, out, keep):
        calls.append(out.stem)
        if runner_fail and len(calls) == runner_fail[0]:
            raise RuntimeError("power cut")
        return {"initialization_time": "x", "steps": steps}

    runner_fail = []
    monkeypatch.setattr(forecast, "run", fake_run)

    def go(*args, fail_at=None):
        runner_fail[:] = [fail_at] if fail_at else []
        calls.clear()
        monkeypatch.setattr(sys, "argv", ["run_multi_case.py", *args])
        run_multi_case.main()
        return list(calls)

    go.calls = calls
    return go


def test_interrupted_batch_continues_where_it_stopped(runner, tmp_path):
    ids = [c["id"] for c in cases.load()["cases"][:4]]
    with pytest.raises(RuntimeError):
        runner("--limit", "4", fail_at=3)
    assert sorted(p.stem for p in tmp_path.glob("*.json")) == sorted(ids[:2])  # the broken case left no record
    assert runner("--limit", "4") == ids[2:]
    assert runner("--limit", "4") == []


def test_record_ties_the_forecast_to_inputs_and_manifest(runner, tmp_path):
    runner("--init", "2022-01-01T06", "--name", "repeat-1")
    record = json.loads((tmp_path / "repeat-1.json").read_text())
    assert record["manifest_sha256"] == cases.load()["sha256"]
    assert record["inputs_sha256"] == cases.content_hash(run_multi_case.load_inputs(None))
    assert record["steps"] == cases.STEPS


def test_input_hash_changes_with_the_data():
    a = xarray.Dataset({"x": ("t", np.array([1.0, 2.0]))})
    assert cases.content_hash(a) == cases.content_hash(a.copy(deep=True))
    assert cases.content_hash(a) != cases.content_hash(a + 1e-12)
