"""Cover chronological shifts with qualified workers, rest and workload limits."""
from functools import cache
import argparse
import json
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def count(value, minimum=0):
    return type(value) is int and value >= minimum


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def solve(data):
    workers, shifts, rest = data['workers'], data['shifts'], data['rest']
    require(count(rest) and isinstance(workers, list) and isinstance(shifts, list), 'rest/workers/shifts')
    index, initial = {}, []
    for worker in workers:
        name, limit = worker['id'], worker['limit']
        require(identifier(name) and name not in index and count(limit), 'duplicate worker or invalid limit')
        index[name] = len(index)
        initial.append((0, limit))
    slots = set()
    for shift in shifts:
        name, start, end, costs = shift['id'], shift['start'], shift['end'], shift['costs']
        require(identifier(name) and name not in slots and count(start) and count(end, start + 1), 'invalid shift')
        require(isinstance(costs, dict) and all(k in index and count(v) for k, v in costs.items()), 'invalid costs')
        slots.add(name)
    ordered = sorted(shifts, key=lambda s: (s['start'], s['id']))
    offers = [sorted((cost, name) for name, cost in s['costs'].items()) for s in ordered]

    def options(i, state):
        slot = ordered[i]
        for cost, name in offers[i]:
            j = index[name]
            ready, left = state[j]
            if left and ready <= slot['start']:
                update = (slot['end'] + rest, left - 1)
                yield name, cost, state[:j] + (update,) + state[j+1:]
        yield None, 0, state

    @cache
    def optimum(i, state):
        if i == len(ordered):
            return (0, 0), None
        best = None
        for name, cost, changed in options(i, state):
            (missed, total), _ = optimum(i + 1, changed)
            score = missed + (name is None), total + cost
            if best is None or score < best[0]:
                best = score, name
        return best

    def plan(exact):
        state, assignments, total = tuple(initial), {}, 0
        for i, slot in enumerate(ordered):
            choices = options(i, state)
            if exact:
                desired = optimum(i, state)[1]
                choices = (c for c in choices if c[0] == desired)
            name, price, state = next(choices)
            assignments[slot['id']] = name
            total += price
        return dict(assignments=assignments, objective=[sum(v is None for v in assignments.values()), total])

    result = dict(baseline=plan(False), candidate=plan(True))
    optimum.cache_clear()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='UTF-8 JSON file')
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding='utf-8-sig'))
        require(isinstance(data, dict), 'expected an input object')
        result = solve(data)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(f'invalid input: {exc}')
    print(json.dumps(result, indent=2))
