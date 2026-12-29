"""Local ST1507 CA1 regression tests. Run beside main.py with Python 3.9+.

Lists and snapshots below are independent TEST oracles, not route storage.
This file does not modify the submitted implementation or its data files.
"""
import contextlib
import io
import random
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import (
    StationStop, UndoStack, ServiceRoute, load_station_table_from_csv,
    load_route_from_txt, run_demo, run_personal_demo,
)

FOLDER = Path(__file__).resolve().parent
TABLE = {
    'EW1': ('Pasir Ris', 'East-West'),
    'EW2': ('Tampines', 'East-West'),
    'EW3': ('Simei', 'East-West'),
    'EW4': ('Tanah Merah', 'East-West'),
    'NS22': ('Orchard', 'North-South'),
}


class RouteTests(unittest.TestCase):
    def check_route(self, route, expected):
        """expected is a test-only list of (original node, expected code)."""
        self.assertEqual(len(route), len(expected))
        self.assertIs(route.head, expected[0][0] if expected else None)
        self.assertIs(route.tail, expected[-1][0] if expected else None)
        current = route.head
        for i, (node, code) in enumerate(expected):
            self.assertIs(current, node)
            self.assertEqual((node.code, node.name, node.line),
                             (code, *TABLE[code]))
            self.assertIs(node.prev, expected[i-1][0] if i else None)
            self.assertIs(node.next, expected[i+1][0]
                          if i+1 < len(expected) else None)
            current = current.next
        self.assertIsNone(current)
        current = route.tail
        for node, _ in reversed(expected):
            self.assertIs(current, node)
            current = current.prev
        self.assertIsNone(current)
        text = [f'[{code}: {TABLE[code][0]}]' for _, code in expected]
        self.assertEqual(str(route), ' <-> '.join(text) or '(empty)')
        self.assertEqual(route.to_reverse_string(),
                         ' <-> '.join(reversed(text)) or '(empty)')
        for code in TABLE:
            first = next((node for node, c in expected if c == code), None)
            self.assertIs(route.search_first(code), first)
        self.assertIsNone(route.search_first('UNKNOWN'))

    def make_route(self, codes):
        route = ServiceRoute(dict(TABLE), codes)
        expected = []
        current = route.head
        for code in codes:
            self.assertIsNotNone(current)
            expected.append((current, code))
            current = current.next
        self.check_route(route, expected)
        self.assertEqual(len({id(node) for node, _ in expected}), len(codes))
        return route, expected

    def detached(self, node):
        self.assertIsNone(node.prev)
        self.assertIsNone(node.next)

    def test_01_stack_and_station(self):
        node = StationStop('EW1', *TABLE['EW1'])
        self.assertEqual(str(node), '[EW1: Pasir Ris]')
        self.detached(node)
        stack = UndoStack()
        self.assertTrue(stack.is_empty())
        self.assertIsNone(stack.pop())
        a, b = object(), object()
        stack.push(a)
        stack.push(b)
        self.assertFalse(stack.is_empty())
        self.assertIs(stack.pop(), b)
        self.assertIs(stack.pop(), a)
        self.assertTrue(stack.is_empty())
        self.assertIsNone(stack.pop())

    def test_02_initialization_search_display(self):
        for codes in ([], ['EW1'], ['EW1', 'EW2', 'EW1', 'NS22']):
            with self.subTest(codes=codes):
                route, expected = self.make_route(codes)
                self.assertIs(route.undo(), False)
                for code in (None, [], 7, 'ew1', ' EW1 ', 'EW99'):
                    self.assertIsNone(route.search_first(code))
                self.check_route(route, expected)
        self.check_route(ServiceRoute(TABLE), [])
        for code in (None, [], 7, 'ew1', 'EW99', 'EW01'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                ServiceRoute(TABLE, ['EW1', code])

    def test_03_insert_delete_boundaries(self):
        # All insertion positions, including empty, head, middle, tail.
        for size in range(5):
            for pos in range(size+1):
                with self.subTest(size=size, position=pos):
                    route, original = self.make_route(['EW1']*size)
                    anchor = original[pos-1][0] if pos else None
                    self.assertIs(route.insert_after(anchor, 'EW1'), True)
                    node = anchor.next if anchor else route.head
                    self.assertTrue(all(node is not n for n, _ in original))
                    edited = original[:pos]+[(node, 'EW1')]+original[pos:]
                    self.check_route(route, edited)
                    self.assertIs(route.undo(), True)
                    self.detached(node)
                    self.check_route(route, original)
                    self.assertIs(route.undo(), False)
        # All deletion positions and restoration of the exact object.
        for size in range(1, 5):
            for pos in range(size):
                with self.subTest(size=size, position=pos):
                    route, original = self.make_route(['EW2']*size)
                    anchor = original[pos-1][0] if pos else None
                    self.assertIs(route.delete_after(anchor), True)
                    self.detached(original[pos][0])
                    self.check_route(route, original[:pos]+original[pos+1:])
                    self.assertIs(route.undo(), True)
                    self.check_route(route, original)
                    self.assertIs(route.undo(), False)

    def test_04_replace_all_positions(self):
        for pos in range(3):
            with self.subTest(position=pos):
                route, original = self.make_route(['EW1', 'EW1', 'EW2'])
                anchor = original[pos-1][0] if pos else None
                self.assertIs(route.replace_after(anchor, 'NS22'), True)
                edited = original.copy()
                edited[pos] = (original[pos][0], 'NS22')
                self.check_route(route, edited)
                self.assertIs(route.replace_after(anchor, 'NS22'), False)
                self.check_route(route, edited)
                self.assertIs(route.undo(), True)
                self.check_route(route, original)
                self.assertIs(route.undo(), False)

    def test_05_invalid_edits_are_atomic(self):
        route, original = self.make_route(['EW1', 'EW2', 'EW3'])
        self.assertIs(route.insert_after(None, 'EW4'), True)
        inserted = route.head
        edited = [(inserted, 'EW4')]+original
        # Detached and foreign objects, wrong types, and matching codes.
        other = ServiceRoute(TABLE, ['EW1'])
        for anchor in (other.head, StationStop('EW1', *TABLE['EW1']), 'EW1', 0, []):
            for edit in (lambda: route.insert_after(anchor, 'EW1'),
                         lambda: route.delete_after(anchor),
                         lambda: route.replace_after(anchor, 'EW1'),
                         lambda: route.move_block_after(anchor, 1, route.tail),
                         lambda: route.move_block_after(None, 1, anchor)):
                self.assertIs(edit(), False)
                self.check_route(route, edited)
        for code in (None, [], 1, 'ew1', 'EW0', 'EW99'):
            self.assertIs(route.insert_after(None, code), False)
            self.assertIs(route.replace_after(None, code), False)
            self.check_route(route, edited)
        self.assertIs(route.delete_after(route.tail), False)
        self.assertIs(route.replace_after(route.tail, 'EW1'), False)
        for length in (0, -1, True, False, 1.0, '1', None, 99):
            self.assertIs(route.move_block_after(None, length, route.tail), False)
            self.check_route(route, edited)
        self.assertIs(route.undo(), True)
        self.detached(inserted)
        self.check_route(route, original)
        self.assertIs(route.undo(), False)
        # A formerly live node must be rejected when detached.
        self.assertIs(route.delete_after(inserted), False)
        self.assertIs(route.undo(), False)

    def test_06_all_small_block_moves(self):
        # Exhaust all source/destination positions for routes of size 0..7.
        # The test oracle uses list slicing, independent of the linked-list code.
        count = 0
        for n in range(8):
            codes = [['EW1', 'EW2', 'EW3', 'NS22'][i%4] for i in range(n)]
            for src in range(-1, n):
                for dst in range(-1, n):
                    for k in range(n+2):
                        with self.subTest(n=n, source=src, destination=dst, length=k):
                            route, original = self.make_route(codes)
                            source = None if src == -1 else original[src][0]
                            destination = None if dst == -1 else original[dst][0]
                            start, end = src+1, src+1+k
                            valid = k >= 1 and end <= n and dst != src and not start <= dst < end
                            self.assertIs(route.move_block_after(source, k, destination), valid)
                            if valid:
                                block = original[start:end]
                                rest = original[:start]+original[end:]
                                pos = 0 if destination is None else next(i+1 for i, (node, _) in enumerate(rest) if node is destination)
                                self.check_route(route, rest[:pos]+block+rest[pos:])
                                self.assertIs(route.undo(), True)
                            self.check_route(route, original)
                            self.assertIs(route.undo(), False)
                            count += 1
        print(f'\n  Checked {count:,} block movement combinations.')

    def test_07_random_mixed_edits_and_undo(self):
        # Reproducible test-only model. History stores independent expected states.
        rng = random.Random(1507)
        count = 0
        for _ in range(20):
            route, original = self.make_route(['EW1', 'EW2', 'EW1', 'NS22'])
            model = original.copy()
            history = []
            for _ in range(250):
                op = rng.choice(['insert', 'delete', 'replace', 'move', 'undo', 'undo'])
                anchor_idx = rng.randrange(-1, len(model))
                anchor = None if anchor_idx == -1 else model[anchor_idx][0]
                pos = anchor_idx+1
                code = rng.choice(list(TABLE)+['BAD'])
                before = model.copy()
                if op == 'insert':
                    valid = code in TABLE
                    self.assertIs(route.insert_after(anchor, code), valid)
                    if valid:
                        node = route.head if anchor is None else anchor.next
                        self.assertTrue(all(node is not n for n, _ in model))
                        model.insert(pos, (node, code))
                elif op == 'delete':
                    valid = pos < len(model)
                    self.assertIs(route.delete_after(anchor), valid)
                    if valid:
                        node, _ = model.pop(pos)
                        self.detached(node)
                elif op == 'replace':
                    valid = pos < len(model) and code in TABLE and code != model[pos][1]
                    self.assertIs(route.replace_after(anchor, code), valid)
                    if valid:
                        model[pos] = (model[pos][0], code)
                elif op == 'move':
                    dst = rng.randrange(-1, len(model))
                    destination = None if dst == -1 else model[dst][0]
                    k = rng.randrange(0, len(model)+2)
                    end = pos+k
                    valid = k >= 1 and end <= len(model) and dst != anchor_idx and not pos <= dst < end
                    self.assertIs(route.move_block_after(anchor, k, destination), valid)
                    if valid:
                        block = model[pos:end]
                        del model[pos:end]
                        target = 0 if destination is None else next(i+1 for i, (node, _) in enumerate(model) if node is destination)
                        model[target:target] = block
                else:
                    valid = bool(history)
                    self.assertIs(route.undo(), valid)
                    if valid:
                        model = history.pop()
                        for node, _ in before:
                            if all(node is not n for n, _ in model):
                                self.detached(node)
                if op != 'undo' and valid:
                    history.append(before)
                self.check_route(route, model)
                count += 1
            while history:
                self.assertIs(route.undo(), True)
                model = history.pop()
                self.check_route(route, model)
            self.check_route(route, original)
            self.assertIs(route.undo(), False)
        print(f'\n  Checked {count:,} seeded mixed operations plus final undos.')

    def test_08_empty_route_rejections(self):
        route, original = self.make_route([])
        self.assertIs(route.delete_after(None), False)
        self.assertIs(route.replace_after(None, 'EW1'), False)
        self.assertIs(route.move_block_after(None, 1, None), False)
        self.assertIs(route.undo(), False)
        self.check_route(route, original)


class LoaderTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.csv_path = Path(temp.name)/'catalog.csv'
        self.txt_path = Path(temp.name)/'route.txt'

    def test_09_valid_csv_and_alternate_catalog(self):
        self.csv_path.write_text(' code , name , line \n\nEW1,"Station, One",East-West\nCG2,Airport,Changi Airport\nTE12,Example,Thomson-East Coast\nCC5,Circle Stop,Circle\nDT1,Downtown Stop,Downtown\nNS22,Orchard,North-South\nNE1,HarbourFront,North East\n', encoding='utf-8')
        table = load_station_table_from_csv(self.csv_path)
        self.assertEqual(len(table), 7)
        self.assertEqual(table['EW1'], ('Station, One', 'East-West'))
        self.assertEqual(table['CG2'], ('Airport', 'Changi Airport'))

    def test_10_bad_csv(self):
        header = 'code,name,line\n'
        cases = ['', header, 'name,code,line\nEW1,A,East-West\n',
                 header+'\n', header+'EW1,A,East-West\nEW1,B,East-West\n',
                 header+'EW1,A\n', header+'EW1,A,East-West,extra\n',
                 header+'EW1,,East-West\n', header+'EW1,A,Invalid\n',
                 header+'EW1,"unclosed,East-West\n']
        cases += [header+f'{code},A,East-West\n' for code in
                  ('EW0','EW01','ew1','XX1','EW-1','EW1.2','EW１','EW1A','EW')]
        for content in cases:
            with self.subTest(content=content):
                self.csv_path.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    load_station_table_from_csv(self.csv_path)

    def test_11_valid_txt_and_empty(self):
        self.txt_path.write_text(' # comment\n EW1 \n\nEW2\nEW1\n', encoding='utf-8')
        route = load_route_from_txt(self.txt_path, TABLE)
        self.assertEqual(len(route), 3)
        self.assertIsNot(route.head, route.tail)
        self.assertIs(route.search_first('EW1'), route.head)
        self.assertIs(route.undo(), False)
        self.assertEqual(str(route), '[EW1: Pasir Ris] <-> [EW2: Tampines] <-> [EW1: Pasir Ris]')
        for content in ('', '  \n # comment\n'):
            self.txt_path.write_text(content, encoding='utf-8')
            route = load_route_from_txt(self.txt_path, TABLE)
            self.assertEqual(len(route), 0)
            self.assertIsNone(route.head)
            self.assertIsNone(route.tail)
            self.assertIs(route.undo(), False)

    def test_12_bad_txt(self):
        for content in ('EW99','ew1','EW01','EW１','EW1 EW2','EW1 # comment','EW1\nINVALID'):
            with self.subTest(content=content):
                self.txt_path.write_text(content, encoding='utf-8')
                with self.assertRaises(ValueError):
                    load_route_from_txt(self.txt_path, TABLE)

    def test_13_missing_files(self):
        with self.assertRaises(FileNotFoundError):
            load_station_table_from_csv(self.csv_path)
        with self.assertRaises(FileNotFoundError):
            load_route_from_txt(self.txt_path, TABLE)


class DemoTests(unittest.TestCase):
    def test_14_official_demo_exact_text(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run_demo()
        expected = (FOLDER/'expected_demo_output.txt').read_text(encoding='utf-8')
        self.assertEqual(out.getvalue(), expected)

    def test_15_personal_demo(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run_personal_demo()
        lines = out.getvalue().splitlines()
        for expected in ('Distinct Orchard objects: True','Insert at head: True',
                         'Delete Clementi: True','Deleted node detached: True',
                         'Replace HarbourFront: True','Replacement preserves identity: True',
                         'Updated line: East-West','Invalid movement: False','Route unchanged: True',
                         'Move prefix to tail: True','Undo move: True','Undo replace: True',
                         'Original line restored: North East','Undo delete: True',
                         'Same Clementi object: True','Undo insert: True','Forward route restored: True',
                         'Reverse route restored: True','Length restored: True','Inserted node detached: True',
                         'Empty history: False'):
            self.assertIn(expected, lines)


if __name__ == '__main__':
    unittest.main(verbosity=2)
