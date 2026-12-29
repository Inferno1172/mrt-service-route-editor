from main import ServiceRoute, StationStop

table = {
    "EW1": ("Pasir Ris", "East-West"),
    "EW2": ("Tampines", "East-West"),
    "EW3": ("Simei", "East-West"),
    "EW8": ("Paya Lebar", "East-West")
}

# PHASE 5: BLOCK MOVEMENT

table["EW4"] = ("Tanah Merah", "East-West")
table["EW5"] = ("Bedok", "East-West")

route = ServiceRoute(
    table, ["EW1", "EW2", "EW3", "EW4", "EW5"]
)

a = route.head
b = a.next
c = b.next
d = c.next
e = route.tail

# Move a middle block to the tail
assert route.move_block_after(a, 2, e) is True

assert a.next is d
assert d.next is e
assert e.next is b
assert b.next is c
assert route.tail is c
assert c.next is None
assert len(route) == 5

print("PASS: Middle block to tail")


# Move a suffix to the head
assert route.move_block_after(e, 2, None) is True

assert route.head is b
assert b.prev is None
assert b.next is c
assert c.next is a
assert a.prev is c
assert route.tail is e

print("PASS: Suffix to head")


# Move a prefix to the middle
assert route.move_block_after(None, 2, d) is True

assert route.head is a
assert a.next is d
assert d.next is b
assert b.next is c
assert c.next is e
assert e.prev is c
assert len(route) == 5

print("PASS: Prefix to middle")


# Move a single node
assert route.move_block_after(d, 1, e) is True

assert d.next is c
assert e.next is b
assert route.tail is b

print("PASS: Single-node movement")


# Test invalid operations on a fresh route
route = ServiceRoute(
    table, ["EW1", "EW2", "EW3", "EW4", "EW5"]
)

a = route.head
b = a.next
c = b.next
e = route.tail

original = str(route)
original_reverse = route.to_reverse_string()

# Destination inside the block
assert route.move_block_after(a, 2, b) is False
assert route.move_block_after(a, 2, c) is False

print("PASS: Destination inside block rejected")


# No-op movement
assert route.move_block_after(a, 2, a) is False
assert route.move_block_after(None, 2, None) is False

print("PASS: No-op movement rejected")


# Insufficient nodes
assert route.move_block_after(a, 10, None) is False
assert route.move_block_after(e, 1, None) is False

print("PASS: Insufficient nodes rejected")


# Invalid lengths
for length in [0, -1, 1.5, "2", True, False, None]:
    assert route.move_block_after(a, length, e) is False

print("PASS: Invalid lengths rejected")


# Foreign anchors
foreign = StationStop("EW1", "Pasir Ris", "East-West")

assert route.move_block_after(foreign, 1, e) is False
assert route.move_block_after(a, 1, foreign) is False

print("PASS: Foreign anchors rejected")


# Confirm invalid operations made no changes
assert str(route) == original
assert route.to_reverse_string() == original_reverse
assert len(route) == 5
assert route._undo_stack.is_empty()

print("PASS: Invalid movements leave state unchanged")


# Empty route
empty = ServiceRoute(table)

assert empty.move_block_after(None, 1, None) is False
assert empty.head is None
assert empty.tail is None
assert empty._undo_stack.is_empty()

print("PASS: Empty route movement rejected")

print("\nAll Phase 5 tests passed!")


# PHASE 6: MULTI-LEVEL UNDO

table["EW22"] = ("Dover", "East-West")

route = ServiceRoute(
    table, ["EW1", "EW2", "EW3", "EW4", "EW5"]
)

original = str(route)
original_reverse = route.to_reverse_string()

a = route.head
b = a.next
c = b.next
d = c.next
e = route.tail


# Perform four successful edits
assert route.insert_after(c, "EW8") is True
inserted = c.next

assert route.delete_after(c) is True

assert route.replace_after(c, "EW22") is True

assert route.move_block_after(a, 2, e) is True

print("PASS: Four successful edits")


# Undo movement
assert route.undo() is True

assert a.next is b
assert b.next is c
assert c.next is d
assert d.next is e
assert route.tail is e

print("PASS: Undo movement")


# Undo replacement
assert route.undo() is True

assert c.next is d
assert d.code == "EW4"
assert d.name == "Tanah Merah"
assert d.line == "East-West"

print("PASS: Undo replacement preserves identity")


# Undo deletion
assert route.undo() is True

assert c.next is inserted
assert inserted.prev is c
assert inserted.next is d
assert d.prev is inserted
assert len(route) == 6

print("PASS: Undo deletion restores original object")


# Undo insertion
assert route.undo() is True

assert c.next is d
assert d.prev is c
assert inserted.prev is None
assert inserted.next is None
assert len(route) == 5

print("PASS: Undo insertion detaches original object")


# Verify complete restoration
assert str(route) == original
assert route.to_reverse_string() == original_reverse

assert route.head is a
assert route.tail is e

assert a.next is b
assert b.next is c
assert c.next is d
assert d.next is e

assert route._undo_stack.is_empty()

print("PASS: Original route and identities restored")


# Undo with empty history
assert route.undo() is False

print("PASS: Empty history rejected")


# Undo insertion into an empty route
empty = ServiceRoute(table)

assert empty.insert_after(None, "EW1") is True
node = empty.head

assert empty.undo() is True

assert empty.head is None
assert empty.tail is None
assert len(empty) == 0
assert node.prev is None
assert node.next is None

print("PASS: Undo insertion into empty route")


# Undo deletion of the only node
single = ServiceRoute(table, ["EW1"])
node = single.head

assert single.delete_after(None) is True
assert len(single) == 0

assert single.undo() is True
assert single.head is node
assert single.tail is node
assert len(single) == 1

print("PASS: Undo single-node deletion")


# Invalid edits must not consume history
route = ServiceRoute(table, ["EW1", "EW2"])

assert route.insert_after(None, "EW3") is True
assert route.insert_after(None, "INVALID") is False
assert route.delete_after(route.tail) is False

assert route.undo() is True
assert route.head.code == "EW1"
assert len(route) == 2
assert route.undo() is False

print("PASS: Invalid edits do not affect undo history")

print("\nAll Phase 6 tests passed!")


# PHASE 7: FILE LOADERS

from pathlib import Path
from tempfile import TemporaryDirectory
from main import (
    ServiceRoute,
    load_station_table_from_csv,
    load_route_from_txt
)


def expect_value_error(function, *args):
    try:
        function(*args)
    except ValueError:
        return

    raise AssertionError("Expected ValueError")


with TemporaryDirectory() as folder:

    csv_path = Path(folder) / "stations.csv"
    txt_path = Path(folder) / "route.txt"

    # Valid CSV with whitespace, quoted fields and blank rows
    csv_path.write_text(
        'code,name,line\n'
        ' EW1 , Pasir Ris , East-West \n'
        '\n'
        'EW2,Tampines,East-West\n'
        'EW3,"Simei",East-West\n',
        encoding="utf-8"
    )

    catalog = load_station_table_from_csv(csv_path)

    assert len(catalog) == 3
    assert catalog["EW1"] == ("Pasir Ris", "East-West")
    assert catalog["EW3"] == ("Simei", "East-West")

    print("PASS: Valid CSV parsing")


    # Invalid CSV inputs
    invalid_csv = [
        "",
        "code,name,line\n",
        "name,code,line\n",
        "code,name,line\nEW01,Pasir Ris,East-West\n",
        "code,name,line\new1,Pasir Ris,East-West\n",
        "code,name,line\nEW0,Pasir Ris,East-West\n",
        "code,name,line\nXX1,Pasir Ris,East-West\n",
        "code,name,line\nEW1,,East-West\n",
        "code,name,line\nEW1,Pasir Ris,Invalid\n",
        "code,name,line\nEW1,Pasir Ris\n",
        "code,name,line\nEW1,Pasir Ris,East-West,Extra\n",
        "code,name,line\nEW1,A,East-West\nEW1,B,East-West\n"
    ]

    for content in invalid_csv:
        csv_path.write_text(content, encoding="utf-8")
        expect_value_error(
            load_station_table_from_csv, csv_path
        )

    print("PASS: Invalid CSV inputs rejected")


    # Valid route with comments, whitespace and repeated codes
    txt_path.write_text(
        "# Test route\n EW1 \n\nEW2\nEW1\n",
        encoding="utf-8"
    )

    route = load_route_from_txt(txt_path, catalog)

    assert isinstance(route, ServiceRoute)
    assert len(route) == 3
    assert route.head.code == "EW1"
    assert route.tail.code == "EW1"
    assert route.head is not route.tail
    assert route.undo() is False

    print("PASS: Valid TXT route")
    print("PASS: Repeated codes have distinct identities")
    print("PASS: Loaded route has empty history")


    # Empty and comments-only route
    for content in ["", "# Comment only\n\n"]:
        txt_path.write_text(content, encoding="utf-8")
        route = load_route_from_txt(txt_path, catalog)

        assert len(route) == 0
        assert route.head is None
        assert route.tail is None
        assert route.undo() is False

    print("PASS: Empty and comments-only routes")


    # Invalid route inputs
    invalid_txt = [
        "EW99\n",
        "ew1\n",
        "EW01\n",
        "EW1 # Inline comment\n",
        "EW1 EW2\n",
        "EW1\nINVALID\n"
    ]

    for content in invalid_txt:
        txt_path.write_text(content, encoding="utf-8")
        expect_value_error(
            load_route_from_txt, txt_path, catalog
        )

    print("PASS: Invalid TXT inputs rejected")


    # File errors must propagate
    missing = Path(folder) / "missing.txt"

    try:
        load_route_from_txt(missing, catalog)
    except FileNotFoundError:
        print("PASS: File errors propagate")
    else:
        raise AssertionError("Expected FileNotFoundError")


print("\nAll Phase 7 tests passed!")