from src.u280_board.timing import (
    CONTROL,
    DATA,
    RESULT,
    Frame,
    control_round_trips_ns,
    final_latency_ns,
    result_rate_gbps,
    split_operations,
)


def test_operations_split_at_long_pauses() -> None:
    frames = [Frame(t, True, 100, DATA) for t in (0, 10, 1_000, 1_010)]
    assert [len(op) for op in split_operations(frames, gap_ns=500)] == [2, 2]


def test_back_to_back_result_frames_run_at_line_rate() -> None:
    # 1476 bytes on the wire take 118.08 ns at 100 Gbit/s.
    frames = [Frame(i * 118.08, False, 1452, RESULT) for i in range(5)]
    assert abs(result_rate_gbps(frames) - 100.0) < 1e-9


def test_latency_and_round_trip() -> None:
    frames = [
        Frame(0, True, 64, CONTROL),
        Frame(900, False, 64, CONTROL),
        Frame(1_000, True, 1500, DATA),
        Frame(2_000, True, 1500, DATA),
        Frame(2_700, False, 1500, RESULT),
    ]
    assert control_round_trips_ns(frames) == [900]
    assert final_latency_ns(frames) == 700
    assert result_rate_gbps(frames) is None
