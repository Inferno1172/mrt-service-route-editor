# MRT Service Route Editor

A Python program for editing the sequence of stops on an MRT service route. Each visit has its own node, so a route can pass through the same station more than once and still support precise edits and undo operations.

**Technologies:** Python, unittest, CSV

**Academic module:** Data Structures and Algorithms (AI) — Singapore Polytechnic

## Approach

- Load station codes and names from a CSV file and validate the initial route.
- Store stops in a doubly linked list for forward and reverse traversal.
- Insert, delete or replace individual stops and move contiguous blocks by changing links between nodes.
- Record each edit on a stack so undo can restore the affected links without copying the entire route.

## Results

All 15 unit and regression tests passed. The regression suite checked 1,500 block movement combinations and 5,000 seeded mixed operations followed by undo operations.

## Repository structure

- [main.py](main.py) — route editor, undo stack and demonstrations.
- [station_data.csv](station_data.csv) — station catalogue.
- [route_1.txt](route_1.txt) and [personal_route.txt](personal_route.txt) — example routes.
- [test_main.py](test_main.py) and [test_regression.py](test_regression.py) — test suites.
- [expected_demo_output.txt](expected_demo_output.txt) — reference output for regression testing.
- [Report.pdf](Report.pdf) — design decisions and complexity analysis.

## Getting started

Run the demonstration and tests from the repository root. Only the Python standard library is required.

```bash
python3 main.py
python3 -m unittest -v test_main.py test_regression.py
```

Compare the saved demonstration outputs with `diff -u expected_demo_output.txt actual_demo_output.txt`.
