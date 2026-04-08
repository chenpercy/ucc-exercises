from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Set


@dataclass(frozen=True)
class ScheduleProblem:
    days: List[str]
    availability: Dict[str, Set[str]]
    max_shifts_per_employee: int = 2


def _build_flow_network(problem: ScheduleProblem):
    """Build the residual network for employee-day max-flow matching."""
    source = "S"
    sink = "T"
    graph = defaultdict(dict)

    employees = sorted(problem.availability.keys())
    days = problem.days

    for employee in employees:
        graph[source][f"E:{employee}"] = problem.max_shifts_per_employee
        graph[f"E:{employee}"][source] = 0

    for employee in employees:
        for day in sorted(problem.availability[employee]):
            if day in days:
                graph[f"E:{employee}"][f"D:{day}"] = 1
                graph[f"D:{day}"][f"E:{employee}"] = 0

    for day in days:
        graph[f"D:{day}"][sink] = 1
        graph[sink][f"D:{day}"] = 0

    return source, sink, graph


def _edmonds_karp(source: str, sink: str, graph) -> int:
    """Compute max flow in the residual graph using BFS augmenting paths."""
    max_flow = 0
    while True:
        parent = {source: None}
        q = deque([source])
        while q and sink not in parent:
            u = q.popleft()
            for v, cap in graph[u].items():
                if cap > 0 and v not in parent:
                    parent[v] = u
                    q.append(v)
                    if v == sink:
                        break
        if sink not in parent:
            break

        path_flow = float("inf")
        v = sink
        while v != source:
            u = parent[v]
            path_flow = min(path_flow, graph[u][v])
            v = u

        v = sink
        while v != source:
            u = parent[v]
            graph[u][v] -= path_flow
            graph[v][u] += path_flow
            v = u

        max_flow += int(path_flow)
    return max_flow


def build_schedule(problem: ScheduleProblem) -> Optional[Dict[str, str]]:
    """Return a day->employee assignment, or None if no full schedule exists."""
    source, sink, graph = _build_flow_network(problem)
    flow = _edmonds_karp(source, sink, graph)
    if flow != len(problem.days):
        return None

    assignment = {}
    for employee in problem.availability:
        node_e = f"E:{employee}"
        for day in problem.days:
            node_d = f"D:{day}"
            if node_d in graph[node_e] and graph[node_d][node_e] == 1:
                assignment[day] = employee
    return assignment


def reassign_after_unavailable(
    problem: ScheduleProblem,
    current_schedule: Dict[str, str],
    employee: str,
    day: str,
) -> Optional[Dict[str, str]]:
    """Rebuild the schedule after removing one employee-day availability."""
    if day not in problem.availability.get(employee, set()):
        return current_schedule

    new_availability = {e: set(days) for e, days in problem.availability.items()}
    new_availability[employee].discard(day)
    new_problem = ScheduleProblem(
        days=problem.days,
        availability=new_availability,
        max_shifts_per_employee=problem.max_shifts_per_employee,
    )
    return build_schedule(new_problem)


def demo() -> None:
    """Run a small example of schedule creation and reassignment."""
    problem = ScheduleProblem(
        days=["Mon", "Tue", "Wed", "Thu", "Fri"],
        availability={
            "A": {"Mon", "Tue", "Wed"},
            "B": {"Mon", "Thu", "Fri"},
            "C": {"Tue", "Wed", "Thu"},
            "D": {"Tue", "Fri"},
        },
    )
    schedule = build_schedule(problem)
    print("[Q1]")
    print("Initial schedule ->", schedule)

    updated = reassign_after_unavailable(
        problem, schedule or {}, employee="B", day="Thu"
    )
    print("B cannot work Thu ->", updated)


if __name__ == "__main__":
    demo()
