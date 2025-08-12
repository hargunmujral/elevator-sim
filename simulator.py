# NOTE: This is partially GPT-Generated code 
# (e.g: pprint, code implementations of metrics)

from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple
import random
import math
from elevator import Elevator, Strategy, STRATEGIES
from collections import defaultdict

@dataclass
class SimulationReport:

    # wait-time stats
    avg_wait: float                  
    max_wait: int                   
    p50_wait: float
    p90_wait: float
    p99_wait: float

    # flight-time stats 
    avg_flight: float
    max_flight: int
    p50_flight: float
    p90_flight: float
    p99_flight: float

    mean_wait_by_floor: Dict[int, float]   
    mse_by_floor: Dict[int, float]         
    total_requests: int

    def __str__(self) -> str:
        lines = []
        lines.append(f"Simulation Report ({self.total_requests} requests)")
        lines.append("-" * 50)
        lines.append("Wait Times (s):")
        lines.append(f"  avg = {self.avg_wait:.2f}  max = {self.max_wait}")
        lines.append(f"  p50 = {self.p50_wait:.2f}  p90 = {self.p90_wait:.2f}  p99 = {self.p99_wait:.2f}")
        lines.append("")
        lines.append("Flight Times (s):")
        lines.append(f"  avg = {self.avg_flight:.2f}  max = {self.max_flight}")
        lines.append(f"  p50 = {self.p50_flight:.2f}  p90 = {self.p90_flight:.2f}  p99 = {self.p99_flight:.2f}")
        lines.append("")
        lines.append("Mean Wait by Floor:")
        for fl in sorted(self.mean_wait_by_floor):
            lines.append(f"  Floor {fl:2d}: {self.mean_wait_by_floor[fl]:.2f}s")
        lines.append("")
        lines.append("MSE by Floor (vs global mean wait):")
        for fl in sorted(self.mse_by_floor):
            lines.append(f"  Floor {fl:2d}: {self.mse_by_floor[fl]:.2f}")
        return "\n".join(lines)


class Simulator:
    def __init__(self, floor_count: int, rng_seed: int | None = None) -> None:
        self.floor_count = floor_count
        self.rng = random.Random(rng_seed)

def time_percentile(times: list[float], p: float) -> float:
    if not times:
        return 0.0
    times = sorted(times)
    k = p * (len(times) - 1)
    i = int(math.floor(k))
    j = min(i + 1, len(times) - 1)
    frac = k - i
    return times[i] * (1 - frac) + times[j] * frac

class SingleTimeSimulator(Simulator):
    """
    Aggregate many calls to the elevator, to measure fairness.

    Objective metrics recorded:
      - Minimum average wait (avg_wait)
      - Minimum maximal wait (max_wait)
      - Smallest mean-square error across floors relative to global mean (mse_by_floor)

    Assumes all requests are enqueued at time 0.
    """

    def gen_request(self) -> Tuple[int, int]:
        """
        Default: bias toward lobby-style traffic.
        ~80% of trips either start at 0 or end at 0; otherwise random distinct floors.
        """
        f = self.floor_count
        # Request from lobby or to lobby 80% of the time, 50% of that in either direction
        if self.rng.random() < 0.8:
            if self.rng.random() < 0.5:
                return (0, self.rng.randrange(1, f))
            else:
                return (self.rng.randrange(1, f), 0)
            
        # General inter-floor trip
        a = self.rng.randrange(0, f)
        b = self.rng.randrange(0, f - 1)
        b += 1 if b >= a else 0 # Sampling to avoid ending up at the same floor
        return a, b

    def run(
        self,
        elevator_factory: Callable[[int], Elevator],
        num_requests: int,
        strategy: Strategy = Strategy.FIFO,
        # Parameter to select algorithm?
    ) -> SimulationReport:
        """
        Build a heavy "backlog" of elevator requests, 
        process with FIFO, and compute fairness metrics.

        elevator_factory: Builds elevator with floor count
        num_requests: number of requests to enqueue at t=0
        """
        elevator = elevator_factory(self.floor_count)

        tickets: List[int] = []
        origins: Dict[int, int] = {}

        for _ in range(num_requests):
            frm, to = self.gen_request()
            t = elevator.request(frm, to)
            tickets.append(t)
            origins[t] = frm

        # Choose strategy for elevator
        runner = STRATEGIES[strategy]
        results = runner(elevator)

        waits: List[int] = [results[t].wait_time for t in tickets]
        flights: List[int] = [results[t].flight_time for t in tickets]

        # Wait-time aggregates
        avg_wait = sum(waits) / len(waits) if waits else 0.0
        max_wait = max(waits) if waits else 0
        p50_wait = time_percentile(waits, 0.50)
        p90_wait = time_percentile(waits, 0.90)
        p99_wait = time_percentile(waits, 0.99)

        # Flight-time aggregates 
        avg_flight = sum(flights) / len(flights) if flights else 0.0
        max_flight = max(flights) if flights else 0
        p50_flight = time_percentile(flights, 0.50)
        p90_flight = time_percentile(flights, 0.90)
        p99_flight = time_percentile(flights, 0.99)


        # Per-floor mean and MSE vs global mean
        by_floor: Dict[int, List[int]] = defaultdict(list)
        for t in tickets:
            frm = origins[t]
            by_floor[frm].append(results[t].wait_time)

        mean_by_floor: Dict[int, float] = {}
        mse_by_floor: Dict[int, float] = {}
        for fl, arrs in by_floor.items():
            m = sum(arrs) / len(arrs)
            mean_by_floor[fl] = m
            mse_by_floor[fl] = sum((w - avg_wait) ** 2 for w in arrs) / len(arrs)

        return SimulationReport(
            avg_wait=avg_wait,
            max_wait=max_wait,
            p50_wait=p50_wait,
            p90_wait=p90_wait,
            p99_wait=p99_wait,
            avg_flight=avg_flight,
            max_flight=max_flight,
            p50_flight=p50_flight,
            p90_flight=p90_flight,
            p99_flight=p99_flight,
            mean_wait_by_floor=mean_by_floor,
            mse_by_floor=mse_by_floor,
            total_requests=len(tickets),
        )

if __name__ == "__main__":
    sim = SingleTimeSimulator(floor_count=50, rng_seed=42)
    report = sim.run(elevator_factory=lambda fc: Elevator(fc), num_requests=1000, strategy=Strategy.FIFO)
    print(report)