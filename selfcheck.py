"""Replay a greedy decision and compare the alternative to exhaustive search."""
import json
from pathlib import Path
from random import Random
from itertools import combinations, product


def sample(r):
    workers = [dict(id=str(i), limit=r.randrange(4)) for i in range(r.randint(1, 3))]
    shifts = []
    for i in range(r.randint(1, 5)):
        start = r.randrange(8)
        shifts.append(dict(id=f's{i}', start=start, end=start+r.randint(1, 4),
                           costs={w['id']: r.randrange(9) for w in workers if r.randrange(3)}))
    return dict(rest=r.randrange(3), workers=workers, shifts=shifts)


def audit(d, plan, greedy):
    assigned = plan['assignments']
    check(set(assigned) == {s['id'] for s in d['shifts']}, 'missing slot')
    history = {w['id']: [] for w in d['workers']}
    total = unfilled = 0
    for s in sorted(d['shifts'], key=lambda x: (x['start'], x['id'])):
        worker = assigned[s['id']]
        eligible = []
        for w in d['workers']:
            k = w['id']
            if (k in s['costs'] and len(history[k]) < w['limit']
                    and all(end + d['rest'] <= s['start'] for end in history[k])):
                eligible.append((s['costs'][k], k))
        if greedy:
            check(worker == min(eligible, default=(0, None))[1], 'cheapest qualified worker')
        if worker is None:
            unfilled += 1
        else:
            check(worker in {k for _, k in eligible}, 'unqualified, over limit or insufficient rest')
            total += s['costs'][worker]
            history[worker].append(s['end'])
    return [unfilled, total]


def oracle(d):
    best = [len(d['shifts']), 0]
    for options in product(*[[None, *s['costs']] for s in d['shifts']]):
        for w in d['workers']:
            work = [s for s, who in zip(d['shifts'], options) if who == w['id']]
            if len(work) > w['limit'] or any(max(a['start'], b['start']) < min(a['end'], b['end']) + d['rest']
                                              for a, b in combinations(work, 2)):
                break
        else:
            best = min(best, [options.count(None), sum(s['costs'].get(who, 0)
                                                       for s, who in zip(d['shifts'], options))])
    return best


def invalid(d):
    return dict(d, shifts=[dict(d['shifts'][0], end=0)])

from project import solve


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def evaluate(data):
    before = json.dumps(data, sort_keys=True)
    result = solve(data)
    check(json.dumps(data, sort_keys=True) == before, 'input was modified')
    best = oracle(data)
    for arm in ('baseline', 'candidate'):
        plan = result[arm]
        check((plan is None) == (best is None), 'wrong feasibility')
        if plan is not None:
            actual = audit(data, plan, arm == 'baseline')
            check(all(type(x) is int for x in plan['objective']) and actual == plan['objective'], 'wrong score')
            if arm == 'candidate':
                check(actual == best, f'{actual} differs from exhaustive {best} for {data}')
    return result, best


def main():
    example = json.loads(Path(__file__).with_name('example.json').read_text('utf-8'))
    result, best = evaluate(example)
    check(best < result['baseline']['objective'], 'example should change the decision')
    control = dict(rest=0, workers=[dict(id='A', limit=2)], shifts=[dict(id='s', start=0, end=1, costs={'A':2}), dict(id='t', start=1, end=2, costs={'A':3})])
    result, best = evaluate(control)
    check(result['baseline']['objective'] == best, 'tie control')
    try:
        solve(invalid(example))
    except ValueError:
        pass
    else:
        raise AssertionError('malformed record accepted')
    rng = Random(613206)
    for _ in range(80):
        evaluate(sample(rng))
    print('OK: example, control, invalid input, 80 exhaustive comparisons')


if __name__ == '__main__':
    main()
