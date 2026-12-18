"""Check the merge_intervals solutions (task 6_code) in answers_*.md files.

Usage: python3 -I check_code.py <results-dir>
This executes model-generated code: read the code blocks before running it.
"""
import copy
import pathlib
import re
import sys

CASES = [
    ([], []),
    ([[5, 6], [1, 3], [2, 4]], [[1, 4], [5, 6]]),
    ([[1, 2], [2, 3]], [[1, 3]]),
    ([[1, 10], [2, 3]], [[1, 10]]),
    ([[1, 3], [2, 6], [8, 9]], [[1, 6], [8, 9]]),
]

for path in sorted(pathlib.Path(sys.argv[1]).glob("answers_*.md")):
    text = path.read_text(encoding="utf-8-sig")
    blocks = re.findall(r"### 6_code.*?```python\r?\n(.*?)```", text, re.S)
    for n, code in enumerate(blocks, 1):
        right = unchanged = 0
        try:
            ns = {}
            exec(code, ns)
            for inp, expected in CASES:
                data = copy.deepcopy(inp)
                right += ns["merge_intervals"](data) == expected
                unchanged += data == inp
        except Exception as exc:
            print(f"{path.stem} run {n}: ERROR {exc!r}")
            continue
        print(f"{path.stem} run {n}: result correct {right}/5, input unchanged {unchanged}/5")
