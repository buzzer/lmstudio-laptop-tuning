"""Writes reference answers in the results format, to validate the tests themselves."""
import json
import pathlib
import sys

SOL = {}
SOL["c1_cache_bugs"] = '''
import time
from collections import OrderedDict
class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        self.capacity, self.ttl, self._clock, self._data = capacity, ttl, clock, OrderedDict()
    def _purge(self):
        now = self._clock()
        for k in [k for k, (_, e) in self._data.items() if now >= e]:
            del self._data[k]
    def get(self, key, default=None):
        self._purge()
        if key not in self._data:
            return default
        self._data.move_to_end(key)
        return self._data[key][0]
    def put(self, key, value):
        self._purge()
        if key not in self._data and len(self._data) >= self.capacity:
            self._data.popitem(last=False)
        self._data[key] = (value, self._clock() + self.ttl)
        self._data.move_to_end(key)
    def __len__(self):
        self._purge()
        return len(self._data)
'''
SOL["c2_duration"] = r'''
import re
def parse_duration(text):
    m = re.fullmatch(r"(?:([0-9]+)d)?(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?", text.strip())
    if not m or not any(m.groups()):
        raise ValueError(text)
    return sum(int(g or 0) * f for g, f in zip(m.groups(), (86400, 3600, 60, 1)))
'''
SOL["c3_grid_path"] = '''
import heapq
def shortest_path(grid):
    if not grid or not grid[0] or grid[0][0] is None or grid[-1][-1] is None:
        return None
    h, w = len(grid), len(grid[0])
    best, prev, q = {(0, 0): 0}, {}, [(0, (0, 0))]
    while q:
        d, (r, c) = heapq.heappop(q)
        if (r, c) == (h - 1, w - 1):
            path = [(r, c)]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return d, path[::-1]
        if d > best[(r, c)]:
            continue
        for a, b in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
            if 0 <= a < h and 0 <= b < w and grid[a][b] is not None and d + grid[a][b] < best.get((a, b), float("inf")):
                best[(a, b)] = d + grid[a][b]
                prev[(a, b)] = (r, c)
                heapq.heappush(q, (best[(a, b)], (a, b)))
    return None
'''
SOL["c4_build_order"] = '''
import heapq
def build_order(deps):
    need = {}
    for p, ds in deps.items():
        need.setdefault(p, set()).update(ds)
        for d in ds:
            need.setdefault(d, set())
    users = {p: [] for p in need}
    for p, ds in need.items():
        for d in ds:
            users[d].append(p)
    left = {p: len(ds) for p, ds in need.items()}
    q = [p for p, n in left.items() if n == 0]
    heapq.heapify(q)
    out = []
    while q:
        p = heapq.heappop(q)
        out.append(p)
        for u in users[p]:
            left[u] -= 1
            if left[u] == 0:
                heapq.heappush(q, u)
    if len(out) != len(need):
        raise ValueError("cycle")
    return out
'''
SOL["c5_expression"] = r'''
import re
def evaluate(expression):
    tokens = re.findall(r"\s*([0-9]+(?:\.[0-9]+)?|[-+*/()]|\S)", expression)
    pos = 0
    def peek():
        return tokens[pos] if pos < len(tokens) else None
    def take():
        nonlocal pos
        pos += 1
        return tokens[pos - 1]
    def factor():
        t = peek()
        if t == "-":
            take()
            return -factor()
        if t == "(":
            take()
            v = expr()
            if peek() != ")":
                raise ValueError("paren")
            take()
            return v
        if t is None or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", t):
            raise ValueError("number expected")
        return float(take())
    def term():
        v = factor()
        while peek() in ("*", "/"):
            v = v * factor() if take() == "*" else v / factor()
        return v
    def expr():
        v = term()
        while peek() in ("+", "-"):
            v = v + term() if take() == "+" else v - term()
        return v
    result = expr()
    if pos != len(tokens):
        raise ValueError("trailing")
    return result
'''

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
rows = [{"id": k, "run": 1, "temperature": 0, "finish": "stop", "seconds": 0, "completion_tokens": 0,
         "content": "```python" + v + "```", "tool_calls": []} for k, v in SOL.items()]
yaml = """# mobile base
controller:
  max_linear_speed: 0.35   # m/s
  max_angular_speed: 1.2  # rad/s
  max_linear_accel: 0.5
safety:
  min_obstacle_distance: 0.25
  max_linear_speed_docking: 0.1
"""
rows.append({"id": "c6_tool_use", "run": 1, "temperature": 0, "finish": "stop", "seconds": 0, "completion_tokens": 0,
             "content": "done", "tool_calls": [{"name": "read_file", "path": "config/robot.yaml", "content": ""},
                                               {"name": "write_file", "path": "config/robot.yaml", "content": yaml}]})
(out / "coding_reference.json").write_text(json.dumps(rows), encoding="utf-8")
