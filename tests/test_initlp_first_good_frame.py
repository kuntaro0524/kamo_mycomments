"""KAMO-009: DATA_RANGE must start after the weak frames, in absolute frame numbers.

The frame table of INIT.LP numbers frames from 1 at the first frame of BACKGROUND_RANGE
("FRAME# = running number of the data image"), not by the frame number in the data set.
``check_bad_first_frames`` returns those running numbers.  ``run_all_xds_simple`` used
``first_bad[-1]+1`` as the new start of DATA_RANGE, so a wedge starting at frame 6901
got DATA_RANGE= 2 7000.

The data file is the INIT.LP of the first INIT run of a real wedge (BL32XU_261125_Chugai,
lys-pdms500um-film, multi_00_6901-7000, BACKGROUND_RANGE= 6901 6950) whose first frame is weak.
"""
import os

from yamtbx.dataproc.xds.initlp import InitLp

DATA = os.path.join(os.path.dirname(__file__), "data")
LP = os.path.join(DATA, "init_bad_first_frame_6901-6950.lp")


def test_background_range_is_read_from_the_header():
    assert InitLp(LP).background_range == (6901, 6950)


def test_bad_first_frames_are_running_numbers():
    assert InitLp(LP).check_bad_first_frames() == [1]


def test_data_range_starts_after_the_bad_frames_in_absolute_numbers():
    lp = InitLp(LP)
    assert lp.first_good_frame(lp.check_bad_first_frames(), 6901) == 6902


def test_two_bad_frames():
    assert InitLp(LP).first_good_frame([1, 2], 6901) == 6903


def test_wedge_starting_at_frame_1_is_unchanged():
    # the case that happened to work before the fix
    lp = InitLp(LP)
    lp.background_range = (1, 50)
    assert lp.first_good_frame([1], 1) == 2


def test_without_background_range_the_start_of_data_range_is_used(tmp_path):
    p = tmp_path / "INIT.LP"
    p.write_text("no header here\n")
    assert InitLp(str(p)).first_good_frame([1], 10001) == 10002
