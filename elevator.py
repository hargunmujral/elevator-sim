from collections import deque
from dataclasses import dataclass
from typing import Dict, Callable
from enum import Enum, auto

"""
Thoughts:

 - Should all people be serviced uniformly? Or do we prioritize people at the bottom of the elevator?

 - Going between floors is a lot less common than going from floor one to other floors or vice versa

 - How to simulate time? Let's call it moving between one floor is one second. So, 0->30 is 30s, 2-5 is 3s
 
 - Assuming stopping at a floor is instantaneous (no extra time). Can correct for this later

 - Flight time for those in higher floors is necessarily longer. Should we compensate for that by shorter wait times??
"""


@dataclass
class ElevatorTime:
    wait_time: int # Time until the elevator arrives
    flight_time: int # Time you are in the elevator

@dataclass
class ElevatorRequest:
    from_floor: int 
    to_floor: int 
    request_ticket: int
    request_time: int
    

class Elevator:
    def __init__(self, floor_count: int) -> None:
        self.floor_count = floor_count
        self.floor = 0
        self.request_queue: deque[ElevatorRequest] = deque()
        self.requests: Dict[int, ElevatorRequest] = {}
        self.request_ticket = 0
        self.time = 0
        self.results: Dict[int, ElevatorTime] = {}
    
    def get_ticket(self) -> int:
        self.request_ticket += 1
        return self.request_ticket

    def request(self, from_floor: int, to_floor: int) -> int: 
        """ Returns a ticket for the elevator request """
        if not (0 <= from_floor < self.floor_count and 0 <= to_floor < self.floor_count):
            raise ValueError("Floor out of range")
        
        request_ticket = self.get_ticket()
        elevator_request = ElevatorRequest(
            from_floor=from_floor, 
            to_floor=to_floor, 
            request_ticket=request_ticket,
            request_time = self.time
        )
        self.request_queue.append(elevator_request)
        self.requests[request_ticket] = elevator_request
        return request_ticket
    

    @staticmethod
    def _on_the_way(request: ElevatorRequest, from_floor: int, to_floor: int) -> bool:
        return (
            (from_floor <= request.from_floor <= request.to_floor <= to_floor) or 
            (from_floor >= request.from_floor >= request.to_floor >= to_floor)
        )

    def _intermediate_time(self, request: ElevatorRequest, from_floor: int, to_floor: int) -> ElevatorTime:
        wait = self.time + abs(request.from_floor - from_floor) - request.request_time
        flight = abs(request.to_floor - request.from_floor)
        return ElevatorTime(wait_time=wait, flight_time=flight)
    
    def go_to_floor(self, floor: int) -> None:
        self.time += abs(floor - self.floor)
        self.floor = floor

    def process_requests_fifo(self) -> Dict[int, ElevatorTime]:
        while self.request_queue:
            # Process front of queue first
            current_request = self.request_queue.popleft()
            from_floor, to_floor = current_request.from_floor, current_request.to_floor 
            self.go_to_floor(from_floor)
            wait_time = self.time - current_request.request_time

            # If any intermediate requests can be serviced (between floors), add to it.
            intermediates = [req for req in list(self.request_queue) if self._on_the_way(req, from_floor, to_floor)]
            for request in intermediates:
                self.request_queue.remove(request)
                self.results[request.request_ticket] = self._intermediate_time(request, from_floor, to_floor)

            self.go_to_floor(to_floor)
            flight_time = self.time - wait_time
            self.results[current_request.request_ticket] = ElevatorTime(wait_time=wait_time, flight_time=flight_time)
        return self.results

    def process_requests_scan(self) -> Dict[int, ElevatorTime]:
        raise NotImplementedError

class Strategy(Enum):
    FIFO = auto()
    SCAN = auto() 

# Strategy takes an Elevator and returns request_ticket->ElevatorTime
StrategyFn = Callable[[Elevator], Dict[int, ElevatorTime]]

STRATEGIES: Dict[Strategy, StrategyFn] = {
    Strategy.FIFO: lambda e: e.process_requests_fifo(),
    Strategy.SCAN: lambda e: e.process_requests_scan(),  # will implement later
}        
