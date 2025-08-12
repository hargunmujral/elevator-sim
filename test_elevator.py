# NOTE: This is mostly GPT Generated code. Sanity tests for correctness.

import pytest
from elevator import Elevator

# --- Tests ---
def test_single_request_immediate():
    e = Elevator(20)
    t = e.request(0, 10)
    res = e.process_requests_fifo()
    assert res[t].wait_time == 0
    assert res[t].flight_time == 10

def test_on_the_way_pickup():
    e = Elevator(20)
    t1 = e.request(0, 10)
    t2 = e.request(3, 7)  # on the way
    res = e.process_requests_fifo()
    assert res[t1].wait_time == 0
    assert res[t1].flight_time == 10
    assert res[t2].wait_time == 3  # elevator travels 0->3 before pickup
    assert res[t2].flight_time == 4

def test_opposite_direction_waits():
    e = Elevator(20)
    t1 = e.request(0, 10)
    t2 = e.request(12, 2)  # opposite direction
    res = e.process_requests_fifo()
    # First request finishes in 10s, then elevator goes 10->12 (2s), then 12->2 (10s)
    assert res[t1].wait_time == 0
    assert res[t1].flight_time == 10
    assert res[t2].wait_time == 12
    assert res[t2].flight_time == 10

def test_same_floor_request_zero_flight():
    e = Elevator(10)
    t = e.request(5, 5)
    res = e.process_requests_fifo()
    # Elevator must travel from 0->5 (5s) to pick up; flight is 0
    assert res[t].wait_time == 5
    assert res[t].flight_time == 0

def test_out_of_range_raises():
    e = Elevator(5)
    with pytest.raises(ValueError):
        e.request(-1, 3)
    with pytest.raises(ValueError):
        e.request(0, 5)

def test_multiple_nested_on_the_way():
    e = Elevator(30)
    t_main = e.request(0, 20)
    t_a = e.request(2, 5)    # on the way
    t_b = e.request(6, 19)   # on the way
    t_c = e.request(3, 17)   # on the way
    res = e.process_requests_fifo()
    # Main
    assert res[t_main].wait_time == 0
    assert res[t_main].flight_time == 20
    # On-the-way pickups
    assert res[t_a].wait_time == 2 and res[t_a].flight_time == 3
    assert res[t_b].wait_time == 6 and res[t_b].flight_time == 13
    assert res[t_c].wait_time == 3 and res[t_c].flight_time == 14

def test_fifo_preserved_for_non_on_the_way():
    e = Elevator(50)
    t1 = e.request(0, 10)    # processed first
    t2 = e.request(11, 40)   # not on the way during 0->10
    t3 = e.request(5, 8)     # on the way (should be serviced during t1)
    res = e.process_requests_fifo()
    # t3 is on-the-way and should be recorded before handling t2, but t2 waits until after t1 completes
    assert res[t1].wait_time == 0 and res[t1].flight_time == 10
    assert res[t3].wait_time == 5 and res[t3].flight_time == 3
    # After finishing at 10, elevator goes 10->11 (1s), then 11->40 (29s flight)
    assert res[t2].wait_time == 11  # 10s (t1) + 1s reposition
    assert res[t2].flight_time == 29

def test_results_are_mapping_and_types():
    e = Elevator(12)
    ts = [e.request(0, 3), e.request(1, 4), e.request(11, 2)]
    res = e.process_requests_fifo()
    assert set(res.keys()) == set(ts)
    for t in ts:
        et = res[t]
        assert isinstance(et.wait_time, int) and isinstance(et.flight_time, int)
        assert et.flight_time >= 0
