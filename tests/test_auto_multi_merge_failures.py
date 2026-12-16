"""Small fixtures for KAMO-011 and failures observed in NIKUDANGO-024."""
import io
import math
from pathlib import Path
import subprocess
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

pytest.importorskip("libtbx")
from yamtbx.dataproc.auto.command_line import auto_multi_merge as auto
from yamtbx.dataproc.xds import xscalelp
from yamtbx import util
from yamtbx.dataproc.auto.multi_merging import xscale as cycles


@pytest.mark.parametrize("failure", ["input", "output", "launch", "ok"])
def test_cluster_result_stays_in_cluster(tmp_path, monkeypatch, failure):
    # A caught conversion error must not redirect the next relative write.
    cluster = tmp_path / "cluster_0001"
    conversion = cluster / "run_03" / "ccp4"
    conversion.mkdir(parents=True)
    monkeypatch.chdir(cluster)
    (conversion / "data").write_text("example")
    if failure == "launch":
        monkeypatch.setattr(util.subprocess, "Popen", Mock(side_effect=OSError("launch failed")))
    kwargs = dict(cmd="cat data > copied", wdir="run_03/ccp4",
                  expects_in=["missing" if failure == "input" else "data"],
                  expects_out=["CCP4_FI.mtz" if failure == "output" else "copied"])
    if failure == "ok":
        assert util.call(**kwargs)[0] == 0
        assert (conversion / "copied").read_text() == "example"
    else:
        expected = "launch failed" if failure == "launch" else "Expected file"
        with pytest.raises(Exception, match=expected):
            util.call(**kwargs)
    Path("result.pkl").write_bytes(b"placeholder")
    assert (cluster / "result.pkl").is_file() and not (conversion / "result.pkl").exists()
    assert Path.cwd() == cluster


def test_missing_conversion_output_is_visible(tmp_path, monkeypatch, capsys):
    run = tmp_path / "run_01"
    run.mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cycles, "XDS_ASCII", Mock())
    worker = Mock()
    worker.run_for_symm.return_value = {}
    monkeypatch.setattr(cycles, "Pointless", lambda: worker)

    def no_output(dir_name, **kwargs):
        Path(dir_name).mkdir()
        util.call("true", wdir=dir_name, expects_out=["CCP4_FI.mtz"])

    monkeypatch.setattr(cycles.xds2mtz, "xds2mtz", no_output)
    state = NS(out=io.StringIO(), workdir_org=str(tmp_path), reference_file=None,
               run_cycle=Mock(), res_params=NS(estimate=False), space_group=None, ref_mtz=None)
    assert cycles.XscaleCycles.run_cycles(state, ["sample/data"]) == ([], {})
    assert "Expected file(s) not found: CCP4_FI.mtz" in state.out.getvalue()
    assert "xds2mtz failed in" in capsys.readouterr().err
    assert Path.cwd() == tmp_path


def test_xscale_search_does_not_convert(tmp_path, monkeypatch):
    convert = Mock()
    monkeypatch.setattr(cycles.XscaleCycles, "convert_mtz", convert)
    state = NS(out=io.StringIO(), workdir_org=str(tmp_path), reference_file=None,
               run_cycle=Mock(), res_params=NS(estimate=True), get_last_cycle_number=lambda: 1,
               estimate_resolution=Mock(), space_group=None, ref_mtz=None)
    cycles.XscaleCycles.run_cycles(state, ["sample/data"], defer_mtz=True)
    state.estimate_resolution.assert_called_once_with(1)
    convert.assert_not_called()


@pytest.mark.parametrize("program,auto_cut", [("aimless", True), ("xscale", False)])
def test_no_xscale_search_preserves_direct_path(tmp_path, monkeypatch, program, auto_cut):
    run = Mock(side_effect=lambda params: Path(params.workdir).mkdir())
    monkeypatch.setattr(auto.multi_merge, "run", run)
    monkeypatch.setattr(auto, "decide_resolution", Mock(side_effect=[2., 2.]))
    monkeypatch.setattr(auto, "choose_best_result", Mock())
    params = auto.iotbx.phil.parse(auto.gui_phil_str).extract()
    params.merge.program = program
    params.rescut.auto = auto_cut
    assert params.rescut.final_mtz_only is False
    auto._merge_stages(str(tmp_path), params.merge, params.rescut, io.StringIO())
    assert len(run.call_args_list) == (2 if auto_cut else 1)
    assert all(not call.kwargs for call in run.call_args_list)


@pytest.mark.parametrize("cutoffs,expected,mode", [
    (cutoffs, stages, mode)
    for cutoffs, stages in [
        ([1.8], [1.8]),                 # first stage becomes final
        ([2.2, 2.2], [1.8, 2.2]),      # convergence
        ([2.2, 2.6], [1.8, 2.2, 2.6]),
        ([None], [1.8]),
        ([2.2, None], [1.8, 2.2]),
    ]
    for mode in ("default", "final_only")
] + [
    ([], [1.8], "final_only"),         # no automatic cutoff
    ([2.2, 2.6], [1.8, 2.2, 2.6], "cad_failure"),
    ([None], [1.8], "cad_failure"),
    ([2.2, 2.2], [1.8, 2.2], "final_failure"),
    ([2.2, 2.2], [1.8, 2.2], "partial_failure"),
])
@pytest.mark.parametrize("parallel", [True, False])
@pytest.mark.parametrize("method", ["blend", "cc"])
def test_conversion_after_search(tmp_path, monkeypatch, cutoffs, expected, parallel, method, mode, capsys):
    """Real stage selection, summary writer and conversion dispatch. No external jobs."""
    import pickle
    import shlex
    mm = auto.multi_merge
    final_only = mode == "final_only"
    params = auto.iotbx.phil.process_command_line(
        args=["rescut.final_mtz_only=true"] if final_only else [],
        master_string=auto.gui_phil_str).work.extract()
    assert params.rescut.final_mtz_only is final_only
    p = params.merge
    p.clustering = method
    # Exercise both clustering paths without external programs or diffraction data.
    clusters = Mock(files=["a", "b", "c", "d"])
    clusters.show_cluster_summary.return_value = [
        (i, ids, .1, 100., 10., 100., 10., .9, .8)
        for i, ids in [(1, [1, 2]), (2, [1, 2, 3, 4])]]
    monkeypatch.setattr(mm.blend, "run_blend0R", Mock())
    monkeypatch.setattr(mm.blend, "BlendClusters", Mock(return_value=clusters))
    monkeypatch.setattr(mm.cc_clustering, "CCClustering", Mock(return_value=clusters))
    p.batch.engine = "sh"
    p.batch.par_run = ["merging"] if parallel else []
    params.rescut.auto = bool(cutoffs)
    monkeypatch.setattr(mm.util, "read_path_list", lambda *a, **kw: ["a", "b", "c", "d"])
    symm = mm.crystal.symmetry((10, 11, 12, 90, 90, 90), "P 1")
    monkeypatch.setattr(mm, "XDS_ASCII", lambda *a, **kw: NS(symm=symm))
    monkeypatch.setattr(mm.multi_merging.html_report, "HtmlReportMulti", lambda root: Mock(root=root))
    monkeypatch.setattr(cycles, "XDS_ASCII", lambda *a, **kw: NS(symm=symm))
    monkeypatch.setattr(cycles, "Pointless", lambda: NS(run_for_symm=lambda **kw: {}))
    scheduler = Mock()
    monkeypatch.setattr(mm.batchjob, "ExecLocal", lambda **kw: scheduler)
    monkeypatch.setattr(mm.batchjob.Job, "write_script", lambda job, text: setattr(job, "body", text))

    def submit(job):
        # Execute only this test's generated Python command under the same mocks.
        command = shlex.split(job.body.splitlines()[1])
        assert command[1] == "-c"
        with monkeypatch.context() as child:
            child.chdir(job.wdir)
            exec(command[2], {})
        job.returncode = 0

    scheduler.submit.side_effect = submit
    scaled, converted = [], []
    stages = ["%s_%.2fA" % (method, d) for d in expected]
    last = stages[-1]
    failed = bool(cutoffs and cutoffs[-1] is None)
    missing = {"cad_failure": {stages[0]}, "final_failure": {last}}.get(mode, set())

    def merge(params, wd, files, cells, group, defer_mtz=False):
        assert defer_mtz
        scaled.append(params.d_min)
        records = []
        for cycle in (1, 2):
            path = Path(wd) / ("run_%02d" % cycle)
            path.mkdir(parents=True)
            (path / "xscale.hkl").write_text("mock")
            stats = {k: (92., 99., 55.) for k in
                     ("cmpl", "redundancy", "i_over_sigma", "r_meas", "cc_half", "sig_ano", "cc_ano")}
            stats.update(xtriage_log=mm.xtriage.XtriageLogfile(None),
                         aniso=dict(d_min_best=2., d_min_worst=3.), dmin_est=2.2)
            records.append([cycle, str(path), len(files), stats])
        return records

    def convert(xds_file, dir_name, **kwargs):
        assert Path(xds_file).exists()
        stage_name = Path(xds_file).parents[2].name
        converted.append(stage_name)
        ccp4 = Path(dir_name)
        ccp4.mkdir()
        if stage_name in missing or (mode == "partial_failure" and len(converted) == 1):
            raise RuntimeError("CAD failed")
        (ccp4 / "xscale.mtz").write_bytes(b"MTZ ")
        (ccp4 / "logfile.log").write_text("ML estimate of overall B value\n23.75\n")

    values = iter(cutoffs)

    # Keep decide_resolution and choose_best_result real. Stub the reflection
    # arrays and numerical estimators, recording the candidates before conversion.
    candidates, selected = [], []

    def read(path, i_only):
        obs = NS(path=Path(path), sigmas=lambda: 1, select=lambda _: Path(path))
        return NS(i_obs=lambda: obs)

    def candidate(path, *args):
        candidates.append(path)
        return 2., 2.

    def estimate(obs, *args, **kwargs):
        assert not converted
        selected.append(obs.path)
        return NS(d_min=next(values), cc_at_d_min=.5)

    monkeypatch.setattr(mm, "merge_datasets", merge)
    monkeypatch.setattr(cycles.xds2mtz, "xds2mtz", convert)
    monkeypatch.setattr(auto, "XDS_ASCII", read)
    monkeypatch.setattr(auto, "isig_cut_estimate", candidate)
    monkeypatch.setattr(auto, "estimate_resolution_based_on_cc_half", estimate)
    if mode == "final_failure":
        with pytest.raises(auto.FinalMtzError, match="No non-empty MTZ"):
            auto._merge_stages(str(tmp_path), p, params.rescut, io.StringIO())
        assert not list(tmp_path.glob("*_final"))
        assert (tmp_path / stages[0] / "cluster_summary.dat").is_file()
    else:
        auto._merge_stages(str(tmp_path), p, params.rescut, io.StringIO())
    assert scaled == [d for d in expected for _ in range(2)]
    assert candidates == [tmp_path / stage / cluster / "run_02/xscale.hkl"
                          for stage in stages[:len(cutoffs)] for cluster in ("cluster_0001", "cluster_0002")]
    assert selected == candidates[1::2]  # tied estimate, more datasets
    order = ([] if failed else [last]) if final_only else [last] + stages[:-1]
    assert converted == [name for name in order for _ in range(4)]
    if missing or mode == "partial_failure":
        assert "WARNING: xds2mtz failed in " in capsys.readouterr().err
    stage = tmp_path / (last + ("_failed" if failed else "_final"))
    if mode == "final_failure":
        stage = tmp_path / last
    assert stage.is_dir()
    for name in stages:
        directory = stage if name == last else tmp_path / name
        count = 4 if name in order and name not in missing else 0
        if mode == "partial_failure" and name == last:
            count -= 1
        assert len(list(directory.glob("*/*/ccp4/xscale.mtz"))) == count
        summary = directory / "cluster_summary.dat"
        assert summary.read_text().count("23.75") == count
        assert auto.choose_best_result(str(summary), io.StringIO()).endswith("run_02/xscale.hkl")
    if parallel and not failed and mode not in ("final_failure", "partial_failure"):
        with (stage / "cluster_0001" / "result.pkl").open("rb") as f:
            assert pickle.load(f)[-1][-1]["xtriage_log"].wilson_b == 23.75


def test_incomplete_xtriage_log_is_local_to_one_run(tmp_path, monkeypatch, capsys):
    mm = auto.multi_merge
    params = NS(batch=NS(par_run=[]), workdir=str(tmp_path),
                reference=NS(copy_test_flag=True, data="ref.mtz"))
    conversion = Mock()
    monkeypatch.setattr(cycles.XscaleCycles, "convert_mtz", conversion)
    records = []
    for i, value in enumerate(("*****", "23.75"), 1):
        run = tmp_path / ("run_%02d" % i)
        ccp4 = run / "ccp4"
        ccp4.mkdir(parents=True)
        (ccp4 / "xscale.mtz").write_bytes(b"MTZ ")
        (ccp4 / "logfile.log").write_text("ML estimate of overall B value\n%s\n" % value)
        records.append((i, str(run), 2, {}))
    mm._stage_mtz(params, [(str(tmp_path), records)], None, None)
    assert conversion.call_args.args[:3] == (str(tmp_path), None, "ref.mtz")
    assert "cannot read xtriage log" in capsys.readouterr().err
    assert math.isnan(records[0][3]["xtriage_log"].wilson_b)
    assert records[1][3]["xtriage_log"].wilson_b == 23.75


def test_no_mtz_cannot_be_final(tmp_path, monkeypatch):
    mm = auto.multi_merge
    monkeypatch.setattr(mm, "_convert_cluster", Mock())
    params = NS(batch=NS(par_run=[]), workdir=str(tmp_path))
    run = tmp_path / "run_01"
    (run / "ccp4").mkdir(parents=True)
    (run / "ccp4" / "xscale.mtz").write_bytes(b"")
    with pytest.raises(RuntimeError, match="No non-empty MTZ"):
        mm._stage_mtz(params, [(str(tmp_path), [(1, str(run), 2, {})])], None, None)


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
            NS(d_min_start=2, clustering="blend", program="xscale"), NS(auto=True), NS(choice=["cell"]), log)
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


@pytest.mark.parametrize("final_only", [True, False])
def test_direct_conversion_error_keeps_other_samples(tmp_path, monkeypatch, final_only):
    params = auto.libtbx.phil.parse(auto.gui_phil_str).extract()
    params.workdir, params.batch.engine = str(tmp_path), "no"
    params.rescut.final_mtz_only = final_only
    samples = {"bad": ([], {}), "next": ([], {})}
    monkeypatch.setattr(auto, "read_sample_info", lambda *_: samples)
    merge = Mock(side_effect=[auto.FinalMtzError("missing final MTZ"), None])
    monkeypatch.setattr(auto, "auto_merge", merge)
    with pytest.raises(auto.FinalMtzError, match="missing final MTZ"):
        auto.run(params)
    assert merge.call_count == 2


def test_direct_final_conversion_error_propagates(tmp_path, monkeypatch):
    params = auto.libtbx.phil.parse(auto.gui_phil_str).extract()
    params.workdir, params.batch.engine = str(tmp_path), "no"
    params.rescut.final_mtz_only = True
    monkeypatch.setattr(auto, "read_sample_info", lambda *_: {"test": ([str(tmp_path)], {})})
    monkeypatch.setattr(auto, "auto_merge", Mock(side_effect=RuntimeError("conversion failed")))
    with pytest.raises(RuntimeError, match="conversion failed"):
        auto.run(params)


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
