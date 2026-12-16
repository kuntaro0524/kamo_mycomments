"""Small fixtures for KAMO-011 and failures observed in NIKUDANGO-024."""
import io
import math
import subprocess
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

pytest.importorskip("libtbx")
from yamtbx.dataproc.auto.command_line import auto_multi_merge as auto
from yamtbx.dataproc.xds import xscalelp


@pytest.mark.parametrize("remaining", [0, 1, 2])
@pytest.mark.parametrize("has_reference", [False, True])
@pytest.mark.parametrize("operators", [1, 2])
def test_filtered_count_before_reindex(tmp_path, monkeypatch, remaining, has_reference, operators):
    cm = Mock(groups=[1])
    cm.get_group_symmetry_reference_matched.return_value = 1
    monkeypatch.setattr(auto, "CellGraph", lambda: cm)
    inputs = {i: (None, "input%d" % i) for i in range(3)}
    prep = Mock(cell_and_files=inputs)
    prep.prep_merging.return_value = ("ready", list(range(operators)))
    monkeypatch.setattr(auto, "PrepMerging", lambda graph: prep)
    monkeypatch.setattr(auto, "filter_datasets", lambda files, *_: (
        {i: files[i] for i in range(remaining)}, {i: files[i] for i in range(remaining, 3)}))
    ref = NS(size=lambda: 1) if has_reference else None
    reference, breeding = Mock(), Mock()
    for resolver in (reference, breeding):
        resolver.return_value.modify_xds_ascii_files.return_value = ["a", "b"]
    monkeypatch.setattr(auto.resolve_reindex, "ReferenceBased", reference)
    monkeypatch.setattr(auto.resolve_reindex, "KabschSelectiveBreeding", breeding)
    merged = Mock(side_effect=StopIteration)
    monkeypatch.setattr(auto.multi_merge, "run", merged)
    log = io.StringIO()
    args = (str(tmp_path), [str(tmp_path)], "reindex", ref, None,
            NS(d_min_start=2, clustering="blend"), None, NS(choice=["cell"]), log)
    if remaining < 2:
        auto.auto_merge(*args)
        assert "Too few datasets." in log.getvalue()
        assert not merged.called and not reference.called and not breeding.called
        assert not (tmp_path / "formerge_reindexed.lst").exists()
    else:
        with pytest.raises(StopIteration):
            auto.auto_merge(*args)
        assert merged.call_count == 1
        assert reference.called == (operators > 1 and has_reference)
        assert breeding.called == (operators > 1 and not has_reference)
        if operators > 1:
            (reference if has_reference else breeding).return_value.assign_operators.assert_called_once()
    assert len((tmp_path / "formerge.lst").read_text().splitlines()) == remaining


def _stats(tmp_path, r_meas):
    path = tmp_path / "XSCALE.LP"
    row = ("%9s%12d%8d%10d%11s%%%10s%%%9s%%%9d%8s%9s%%%8s %6s %8s%5d"
           % ("total", 100, 50, 100, "50.0", "4.2", "5.2", 90, "6.2", r_meas,
              "99.0*", "3.0", "1.2", 5))
    path.write_text(
        "SUBSET OF INTENSITY DATA WITH SIGNAL/NOISE >= -3.0 AS FUNCTION OF RESOLUTION\n"
        "RESOLUTION     NUMBER OF REFLECTIONS    COMPLETENESS R-FACTOR  R-FACTOR COMPARED I/SIGMA   R-meas  CC(1/2)  Anomal  SigAno   Nano\n"
        "header\n\n" + row + "\n")
    return xscalelp.read_stats_table(str(path))


def test_overflow_is_missing_and_reported(tmp_path):
    with pytest.warns(RuntimeWarning, match="R-meas"):
        stats = _stats(tmp_path, "*********")
    assert math.isnan(stats["r_meas"][0])
    assert stats["cc_half"] == [99.0] and stats["nuniq"] == [50]


def test_other_r_meas_tokens(tmp_path):
    assert _stats(tmp_path, "2.7")["r_meas"] == [2.7]
    with pytest.raises(ValueError):
        _stats(tmp_path, "2.X")


@pytest.mark.parametrize("exit_code", [0, 7])
def test_sh_exit_reaches_parent(tmp_path, monkeypatch, exit_code):
    # Run the generated shell with a stub executable. Never start KAMO or Slurm.
    stub = tmp_path / "stub"
    stub.write_text("#!/bin/sh\nexit %d\n" % exit_code)
    stub.chmod(0o700)
    monkeypatch.setattr(auto.sys, "executable", str(stub))
    monkeypatch.setattr(auto, "read_sample_info", lambda *_: {"test": ([str(tmp_path)], {})})
    params = auto.libtbx.phil.parse(auto.gui_phil_str).extract()
    params.workdir, params.batch.engine = str(tmp_path), "sh"
    manager = Mock()
    monkeypatch.setattr(auto.batchjob, "ExecLocal", lambda **kw: manager)
    original_job = auto.batchjob.Job
    monkeypatch.setattr(auto.batchjob, "Job", lambda *a, **kw: original_job(*a, copy_environ=False, **kw))

    def wait(jobs):
        job, = jobs
        job.returncode = subprocess.call(["/bin/sh", job.script_name], cwd=job.wdir)
        assert job.returncode == exit_code

    manager.wait_all.side_effect = wait
    if exit_code:
        with pytest.raises(RuntimeError, match="multimerge.sh"):
            auto.run(params)
    else:
        auto.run(params)
    manager.wait_all.assert_called_once()
