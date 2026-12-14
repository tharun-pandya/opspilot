"""CP-SAT scheduling model with optional machine intervals and frozen work."""

from collections import defaultdict

from ortools.sat.python import cp_model

from opspilot.core.types import Downtime, Job, Machine, Op, ScheduledOp
from opspilot.scheduling.jobs import duration_on_machine

Frozen = dict[tuple[str, int], tuple[str, int]]


def solve(
    jobs: list[Job],
    machines: list[Machine],
    downtimes: list[Downtime],
    time_limit_seconds: float = 10,
    num_workers: int = 4,
    random_seed: int = 42,
    frozen: Frozen | None = None,
    not_before: int = 0,
) -> dict:
    """Solve the job shop and return a schedule with solver information."""
    if not jobs:
        return {"schedule": [], "solver_status": "EMPTY", "objective": 0.0,
                "optimal": True}
    frozen = frozen or {}
    model, op_vars, choices, machine_groups = build_problem(
        jobs, machines, downtimes, frozen, not_before
    )
    status, solver = run_solver(model, time_limit_seconds, num_workers, random_seed)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"schedule": [], "solver_status": solver.StatusName(status),
                "objective": None, "optimal": False}
    schedule = read_solution(solver, op_vars, choices, machine_groups, jobs)
    return {
        "schedule": schedule,
        "solver_status": solver.StatusName(status),
        "objective": solver.ObjectiveValue(),
        "optimal": status == cp_model.OPTIMAL,
    }


def build_problem(
    jobs: list[Job],
    machines: list[Machine],
    downtimes: list[Downtime],
    frozen: Frozen,
    not_before: int,
) -> tuple[object, dict, dict, dict]:
    """Create all variables, constraints and the objective."""
    model = cp_model.CpModel()
    horizon = planning_horizon(jobs, machines)
    machine_groups = group_machines(machines)
    intervals = defaultdict(list)
    op_vars = {}
    choices = {}
    tardiness = []
    ends = []
    for job in jobs:
        previous_end = None
        for op in job.ops:
            key = (job.order_id, op.op_index)
            start, end = add_op_vars(model, key, horizon, frozen, not_before)
            choices[key] = add_machine_choices(
                model, op, machine_groups, intervals, start, end, frozen, key
            )
            if previous_end is not None:
                model.Add(previous_end <= start)
            previous_end = end
            ends.append(end)
            op_vars[key] = (start, end)
        tardiness.append(add_tardiness(model, previous_end, job.due_min, horizon))
    for machine in machines:
        add_no_overlap(model, intervals[machine.machine_id], machine.machine_id,
                       downtimes, horizon)
    makespan = model.NewIntVar(0, horizon, "makespan")
    model.AddMaxEquality(makespan, ends)
    weighted = sum(job.weight * value for job, value in zip(jobs, tardiness))
    model.Minimize(1000 * weighted + makespan)
    return model, op_vars, choices, machine_groups


def planning_horizon(jobs: list[Job], machines: list[Machine]) -> int:
    """Return a generous upper bound for all time variables."""
    total = 0
    for job in jobs:
        for op in job.ops:
            total += max(duration_on_machine(op, machine) for machine in machines
                         if machine.machine_type == op.op_type)
    return total + max(job.due_min for job in jobs) + 480


def group_machines(machines: list[Machine]) -> dict[str, list[Machine]]:
    """Group machines by their type."""
    groups = defaultdict(list)
    for machine in machines:
        groups[machine.machine_type].append(machine)
    return groups


def add_op_vars(
    model: cp_model.CpModel,
    key: tuple[str, int],
    horizon: int,
    frozen: Frozen,
    not_before: int,
) -> tuple[object, object]:
    """Create the shared start and end variables of one operation."""
    lower = not_before
    if key in frozen:
        lower = min(not_before, frozen[key][1])
    start = model.NewIntVar(lower, horizon, f"start_{key[0]}_{key[1]}")
    end = model.NewIntVar(0, horizon, f"end_{key[0]}_{key[1]}")
    return start, end


def add_machine_choices(
    model: cp_model.CpModel,
    op: Op,
    machine_groups: dict[str, list[Machine]],
    intervals: dict[str, list[object]],
    start: object,
    end: object,
    frozen: Frozen,
    key: tuple[str, int],
) -> dict[str, object]:
    """Create one optional interval per eligible machine."""
    literals = {}
    for machine in machine_groups[op.op_type]:
        duration = duration_on_machine(op, machine)
        literal = model.NewBoolVar(f"use_{key[0]}_{key[1]}_{machine.machine_id}")
        interval = model.NewOptionalIntervalVar(
            start, duration, end, literal,
            f"interval_{key[0]}_{key[1]}_{machine.machine_id}",
        )
        intervals[machine.machine_id].append(interval)
        literals[machine.machine_id] = literal
        if key in frozen and frozen[key][0] == machine.machine_id:
            model.Add(literal == 1)
            model.Add(start == frozen[key][1])
    model.AddExactlyOne(list(literals.values()))
    return literals


def add_tardiness(
    model: cp_model.CpModel, last_end: object, due_min: int, horizon: int
) -> object:
    """Create a non-negative tardiness variable for one job."""
    late = model.NewIntVar(-horizon, horizon, "late")
    model.Add(late == last_end - due_min)
    tardy = model.NewIntVar(0, horizon, "tardy")
    model.AddMaxEquality(tardy, [0, late])
    return tardy


def add_no_overlap(
    model: cp_model.CpModel,
    intervals: list[object],
    machine_id: str,
    downtimes: list[Downtime],
    horizon: int,
) -> None:
    """Add no overlap for optional operations and fixed downtime windows."""
    fixed = []
    for item in downtimes:
        if item.machine_id == machine_id:
            size = min(item.end_min, horizon) - item.start_min
            if size > 0:
                fixed.append(model.NewFixedSizeIntervalVar(
                    item.start_min, size, f"downtime_{machine_id}_{item.start_min}"
                ))
    model.AddNoOverlap(intervals + fixed)


def run_solver(
    model: cp_model.CpModel, time_limit: float, workers: int, seed: int
) -> tuple[object, object]:
    """Run CP-SAT with fixed parameters so runs repeat."""
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit)
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = seed
    return solver.Solve(model), solver


def read_solution(
    solver: object,
    op_vars: dict,
    choices: dict,
    machine_groups: dict[str, list[Machine]],
    jobs: list[Job],
) -> list[ScheduledOp]:
    """Turn solver variables into scheduled operations."""
    schedule = []
    for job in jobs:
        for op in job.ops:
            key = (job.order_id, op.op_index)
            start, _ = op_vars[key]
            for machine in machine_groups[op.op_type]:
                if solver.Value(choices[key][machine.machine_id]) == 1:
                    start_min = solver.Value(start)
                    duration = duration_on_machine(op, machine)
                    schedule.append(ScheduledOp(
                        job.order_id, op.op_index, op.op_type, machine.machine_id,
                        start_min, start_min + duration,
                    ))
                    break
    return sorted(schedule, key=lambda item: (item.start_min, item.order_id, item.op_index))
