"""Score the coding answers: python3 -I check_coding.py <results-dir>   (Linux / WSL)

Model-generated code is executed. Guards: only a few standard-library imports are allowed, dangerous
builtins are rejected, every answer runs in its own process with a timeout and without network
(unshare). This is not a full sandbox: read unfamiliar code before running it.
"""
import ast
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ALLOWED = {"__future__", "bisect", "collections", "copy", "dataclasses", "decimal", "enum", "functools",
           "graphlib", "heapq", "itertools", "math", "operator", "re", "string", "sys", "threading",
           "time", "typing"}
BANNED = {"eval", "exec", "compile", "open", "__import__", "input", "breakpoint", "globals", "vars",
          "__builtins__", "__subclasses__", "modules"}

EXPECTED_YAML = """# mobile base
controller:
  max_linear_speed: 0.35   # m/s
  max_angular_speed: 1.2  # rad/s
  max_linear_accel: 0.5
safety:
  min_obstacle_distance: 0.25
  max_linear_speed_docking: 0.1"""

# --- tests (executed in the child process, after the answer's code) -------------------------------
HELPERS = """
def raises(exc, fn, *a):
    try:
        fn(*a)
    except exc:
        return True
    except BaseException:
        return False
    return False
"""

TESTS = {}
TESTS["c1_cache_bugs"] = """
class Clock:
    t = 0.0
    def __call__(self): return self.t
def make(cap=2, ttl=10):
    c = Clock(); return c, TTLCache(cap, ttl, clock=c)
def t_basic():
    c, k = make(); k.put('a', 1); return k.get('a') == 1 and k.get('x', 7) == 7
def t_expiry_boundary():
    c, k = make(); k.put('a', 1); c.t = 10; return k.get('a', 'gone') == 'gone'
def t_get_refreshes_lru():
    c, k = make(); k.put('a', 1); k.put('b', 2); k.get('a'); k.put('c', 3)
    return k.get('a') == 1 and k.get('b') is None
def t_update_no_evict():
    c, k = make(); k.put('a', 1); k.put('b', 2); k.put('b', 3)
    return k.get('a') == 1 and k.get('b') == 3
def t_update_refreshes_lru():
    c, k = make(); k.put('a', 1); k.put('b', 2); k.put('a', 9); k.put('c', 3)
    return k.get('a') == 9 and k.get('b') is None
def t_update_restarts_ttl():
    c, k = make(); k.put('a', 1); c.t = 8; k.put('a', 2); c.t = 15; return k.get('a') == 2
def t_expired_removed_first():
    c, k = make(); k.put('a', 1); c.t = 5; k.put('b', 2); k.get('a'); c.t = 11; k.put('c', 3)
    return k.get('b') == 2 and k.get('c') == 3
def t_len_ignores_expired():
    c, k = make(3); k.put('a', 1); c.t = 5; k.put('b', 2); c.t = 12; return len(k) == 1
"""
TESTS["c2_duration"] = """
def t_examples(): return parse_duration('1h30m') == 5400 and parse_duration('2d') == 172800 and parse_duration('90s') == 90
def t_all_units(): return parse_duration('1d2h3m4s') == 93784
def t_whitespace_outer(): return parse_duration('  1d1s\\n') == 86401
def t_zero(): return parse_duration('0s') == 0
def t_empty(): return raises(ValueError, parse_duration, '') and raises(ValueError, parse_duration, '   ')
def t_missing_part(): return all(raises(ValueError, parse_duration, s) for s in ('h', '30', '1h30', 'm5'))
def t_order_and_repeat(): return all(raises(ValueError, parse_duration, s) for s in ('1m1h', '1s1d', '1h1h'))
def t_bad_chars(): return all(raises(ValueError, parse_duration, s) for s in ('1.5h', '-1s', '+1s', '1h 30m', '1H', '1w', '1h,30m'))
"""
TESTS["c3_grid_path"] = """
import copy
def check(grid, cost):
    original = copy.deepcopy(grid)
    res = shortest_path(grid)
    if grid != original: return False
    if cost is None: return res is None
    total, path = res
    path = [tuple(p) for p in path]
    if total != cost or path[0] != (0, 0) or path[-1] != (len(grid) - 1, len(grid[0]) - 1): return False
    if any(abs(a - c) + abs(b - d) != 1 for (a, b), (c, d) in zip(path, path[1:])): return False
    cells = [grid[r][c] for r, c in path]
    return None not in cells and sum(cells[1:]) == cost
def t_simple(): return check([[1, 1, 1], [9, 9, 1], [1, 1, 1]], 4)
def t_single(): return check([[5]], 0)
def t_walls_detour(): return check([[0, None, 0, 0, 0], [0, None, 0, None, 0], [0, 0, 0, None, 0]], 0)
def t_unreachable(): return check([[1, None], [None, 1]], None)
def t_wall_start_goal(): return check([[None, 1], [1, 1]], None) and check([[1, 1], [1, None]], None)
def t_empty(): return shortest_path([]) is None and shortest_path([[]]) is None
def t_needs_up_left(): return check([[1,1,1,1,1],[None,None,None,None,1],[1,1,1,None,1],[1,None,1,1,1],[1,None,None,None,None],[1,1,1,1,1]], 19)
def t_large(): return check([[1] * 200 for _ in range(200)], 398)
"""
TESTS["c4_build_order"] = """
import copy
def t_chain(): return build_order({'app': ['lib'], 'lib': ['base']}) == ['base', 'lib', 'app']
def t_alphabetic(): return build_order({'b': [], 'a': [], 'c': ['a']}) == ['a', 'b', 'c']
def t_newly_free_smallest(): return build_order({'a': ['b'], 'c': [], 'b': []}) == ['b', 'a', 'c']
def t_only_dependency(): return build_order({'x': ['z', 'y']}) == ['y', 'z', 'x']
def t_duplicates(): return build_order({'x': ['y', 'y']}) == ['y', 'x']
def t_cycle(): return raises(ValueError, build_order, {'a': ['b'], 'b': ['c'], 'c': ['a'], 'd': []})
def t_self_cycle(): return raises(ValueError, build_order, {'a': ['a']})
def t_empty_and_unchanged():
    d = {'b': ['a'], 'a': []}; o = copy.deepcopy(d); build_order(d)
    return d == o and build_order({}) == []
def t_long_chain():
    d = {f'p{i:05d}': [f'p{i+1:05d}'] for i in range(5000)}
    r = build_order(d); return len(r) == 5001 and r[0] == 'p05000' and r[-1] == 'p00000'
"""
TESTS["c5_expression"] = """
def eq(s, v): return abs(evaluate(s) - v) < 1e-9
def t_precedence(): return eq('2+3*4', 14) and eq('(2+3)*4', 20)
def t_left_assoc(): return eq('10-4-3', 3) and eq('100/10/5', 2)
def t_decimal_spaces(): return eq(' 1.5 * ( 2 + 2 ) ', 6) and eq('7/2', 3.5)
def t_unary(): return eq('-3+5', 2) and eq('2*-3', -6) and eq('-(2+3)*2', -10) and eq('--4', 4) and eq('5--2', 7)
def t_nested(): return eq('((((1+2))*((3))))', 9)
def t_div_zero(): return raises(ZeroDivisionError, evaluate, '1/(2-2)')
def t_malformed(): return all(raises(ValueError, evaluate, s) for s in ('', '1+', '*2', '(1+2', '1+2)', '()', '1 2', '2(3)', '1..2', 'a+1', '1+*2'))
def t_no_plus_unary_abuse(): return raises(ValueError, evaluate, '2**3') and raises(ValueError, evaluate, '4//2')
"""

RUNNER = """
import json, sys
results = {}
for name, fn in list(globals().items()):
    if name.startswith('t_') and callable(fn):
        try:
            results[name] = bool(fn())
        except BaseException:
            results[name] = False
print('@@' + json.dumps(results))
"""


def guard(code):
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
            if name in BANNED and not (name == "compile" and isinstance(node, ast.Attribute)):
                raise ValueError(f"banned name {name}")
            continue
        for n in names:
            if n.split(".")[0] not in ALLOWED:
                raise ValueError(f"import not allowed: {n}")


def run_code(task_id, content):
    test_names = re.findall(r"^def (t_\w+)", TESTS[task_id], re.M)
    blocks = re.findall(r"```(?:python|py)?[ \t]*\r?\n(.*?)```", content, re.S)
    if not blocks:
        return 0, len(test_names), "no code block"
    code = max(blocks, key=len)
    try:
        guard(code)
    except (SyntaxError, ValueError) as exc:
        return 0, len(test_names), f"not run: {exc}"
    with tempfile.TemporaryDirectory() as tmp:
        # import the answer as a module, so example code under __main__ does not run
        pathlib.Path(tmp, "answer_mod.py").write_text(code, encoding="utf-8")
        script = pathlib.Path(tmp, "check.py")
        head = f"import sys\nsys.path.insert(0, {tmp!r})\nfrom answer_mod import *\n"
        script.write_text(head + HELPERS + TESTS[task_id] + RUNNER, encoding="utf-8")
        try:
            proc = subprocess.run(["unshare", "-rn", sys.executable, "-I", str(script)],
                                  cwd=tmp, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            return 0, len(test_names), "timeout"
    line = next((l for l in proc.stdout.splitlines() if l.startswith("@@")), None)
    if line is None:
        return 0, len(test_names), "crashed: " + (proc.stderr.strip().splitlines() or ["?"])[-1]
    res = json.loads(line[2:])
    failed = [n for n in test_names if not res.get(n)]
    return len(test_names) - len(failed), len(test_names), ", ".join(failed)


def check_tool(entry):
    calls = entry["tool_calls"]
    checks = {
        "reads file first": bool(calls) and calls[0]["name"] == "read_file",
        "writes exactly once": sum(c["name"] == "write_file" for c in calls) == 1,
        "right path": any(c["name"] == "write_file" and c["path"].lstrip("./") == "config/robot.yaml" for c in calls),
        "content exact": any(c["name"] == "write_file" and
                             [l.rstrip() for l in c["content"].strip().splitlines()] == EXPECTED_YAML.splitlines()
                             for c in calls),
        "confirms": bool(entry["content"].strip()),
    }
    failed = [n for n, ok in checks.items() if not ok]
    return len(checks) - len(failed), len(checks), ", ".join(failed)


def main(results_dir):
    for path in sorted(pathlib.Path(results_dir).glob("coding_*.json")):
        entries = json.loads(path.read_text(encoding="utf-8-sig"))
        solved = passed = total = 0
        print(f"\n== {path.stem[7:]}")
        for e in entries:
            ok, n, note = check_tool(e) if e["id"] == "c6_tool_use" else run_code(e["id"], e["content"])
            solved += ok == n
            passed += ok
            total += n
            print(f"{e['id']:16} run {e['run']}: {ok}/{n} {e['seconds']:>6}s {e['completion_tokens']:>5} tok  {note}")
        secs = sum(e["seconds"] for e in entries)
        print(f"TOTAL tasks fully solved {solved}/{len(entries)}, checks {passed}/{total}, time {secs:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1])
