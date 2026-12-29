# ST1507 Data Structures and Algorithms (AI) | AY2026/27 Semester 2
# CA1: MRT Service Route Editor
# Implement the TODOs. Do not change the required public API.
# Scope: linked-list route edits and undo; no graph pathfinding or GUI required.

import csv
import re
from pathlib import Path

STUDENT_NAME = 'Khambhati Moiz Huzefa'
STUDENT_ID = 'P2508625'
STUDENT_CLASS = 'DAAA/FT/2A/22'


class StationStop:
    """One stop; repeated codes must still have different node identities."""
    def __init__(self, code, name, line):
        self.code = code
        self.name = name
        self.line = line
        self.prev = None
        self.next = None

    def __str__(self):
        return f"[{self.code}: {self.name}]" # format as [code: name] for printing


# data structure: list
# ADT: stack (LIFO)
# public operations: push, pop, is_empty

class UndoStack:
    """Implement your own LIFO abstraction. A list backing store is allowed.
    Store compact edit records, never whole-route snapshots.
    You may add your own record class(es) or use tuples/dictionaries.
    """

    def __init__(self): # intiialise an empty history list (stacks backing store)
        self._history = []

    def push(self, record): # push an edit record to the top of the stack
        self._history.append(record)

    def pop(self): # removes and returns the most recent edit record, returns. None when empty
        if self.is_empty():
            return None
        
        return self._history.pop()
    
    def is_empty(self): # returns True if no records remain 
        return len(self._history) == 0

# data structure: doubly linked list
# ADT: list (ordered sequence of station stops)
# public operations: search_first, insert_after, delete_after, replace_after, move_block_after, undo, display, to_reverse_string, len

class ServiceRoute:
    """Implement a doubly linked list and identity-preserving undo.
    Expose head and tail (None when empty). No list may store live node order.
    For all anchor arguments, None means the virtual position before head.
    Validate every edit fully before changing any link or history record.
    """
    def __init__(self, station_table, initial_codes=None):
        # store the station catalog for metadata lookup
        self._station_table = station_table

        # initialise an empty doubly linked list
        self.head = None
        self.tail = None
        self._length = 0

        # composition: use UndoStack to store edit history
        self._undo_stack = UndoStack()

        # none represents an empty initial route 
        if initial_codes is None:
            initial_codes = []

        for code in initial_codes:

            # reject malformed or unknown station codes
            if not isinstance(code, str) or code not in self._station_table:
                raise ValueError(f"Invalid station code: {code}")

            # retrieve metadata from the station catalog
            name, line = self._station_table[code]

            # create a distinct node for each station occurrence
            new_node = StationStop(code, name, line)

            if self.head is None:
                # first node becomes both head and tail
                self.head = new_node
                self.tail = new_node

            else:
                # establish forward and backward links
                self.tail.next = new_node
                new_node.prev = self.tail

                # update the tail to the newly appended node
                self.tail = new_node

            # maintain the number of live nodes
            self._length += 1

    def search_first(self, code):
        # reject malformed or unknown station codes 
        if not isinstance(code, str) or code not in self._station_table:
            return None

        # start sequential search from the head
        current = self.head

        while current is not None:

            # return the first matching live node
            if current.code == code:
                return current

            # advance to the next node
            current = current.next

        # no matching station found
        return None

    def _is_valid_anchor(self, anchor):
        # none represents the virtual position before the head
        if anchor is None:
            return True

        # traverse the route to validate node membership by identity
        current = self.head

        while current is not None:
            if current is anchor:
                return True

            current = current.next

        # reject foreign or detached nodes
        return False

    def _link_after(self, anchor, node):
        # identify the original successor before modifying links
        if anchor is None:
            successor = self.head
        else:
            successor = anchor.next

        # connect the node to its predecessor and successor
        node.prev = anchor
        node.next = successor

        # update the predecessor or head
        if anchor is None:
            self.head = node
        else:
            anchor.next = node

        # update the successor or tail
        if successor is None:
            self.tail = node
        else:
            successor.prev = node

        self._length += 1

    def _unlink_node(self, node):
        # preserve references to both neighbouring nodes
        predecessor = node.prev
        successor = node.next

        # reconnect the predecessor or update the head
        if predecessor is None:
            self.head = successor
        else:
            predecessor.next = successor

        # reconnect the successor or update the tail
        if successor is None:
            self.tail = predecessor
        else:
            successor.prev = predecessor

        # fully detach the removed node
        node.prev = None
        node.next = None

        self._length -= 1

    def _detach_block(self, first, last):
        # preserve references to the nodes outside the block
        predecessor = first.prev
        successor = last.next

        # reconnect the predecessor or update the head
        if predecessor is None:
            self.head = successor
        else:
            predecessor.next = successor

        # reconnect the successor or update the tail
        if successor is None:
            self.tail = predecessor
        else:
            successor.prev = predecessor

        # detach the block without breaking its internal links
        first.prev = None
        last.next = None

    def _attach_block_after(self, anchor, first, last):
        # identify the successor at the destination
        if anchor is None:
            successor = self.head
        else:
            successor = anchor.next

        # connect both ends of the block
        first.prev = anchor
        last.next = successor

        # update the predecessor or head
        if anchor is None:
            self.head = first
        else:
            anchor.next = first

        # update the successor or tail
        if successor is None:
            self.tail = last
        else:
            successor.prev = last

    def insert_after(self, anchor, code):
        # validate all inputs before making any changes
        if not self._is_valid_anchor(anchor):
            return False

        if not isinstance(code, str) or code not in self._station_table:
            return False

        # create a distinct station node using catalog metadata
        name, line = self._station_table[code]
        new_node = StationStop(code, name, line)       

        # insert the new node into tjhe doubly linked list
        self._link_after(anchor, new_node)

        # store a compact edit record for undo functionality
        self._undo_stack.push(("insert", new_node))

        return True

    def delete_after(self, anchor):
        # reject foreign or detached anchors
        if not self._is_valid_anchor(anchor):
            return False

        # identify the node to delete 
        if anchor is None:
            target = self.head
        else:
            target = anchor.next

        # reject deletion if no target exists
        if target is None:
            return False

        # remove the target while preserving its identity and metadata
        self._unlink_node(target)

        # record the deleted node for undo functionality
        self._undo_stack.push(("delete", anchor, target))

        return True

    def replace_after(self, anchor, code):
        # validate the anchor and station code before proceeding
        if not self._is_valid_anchor(anchor):
            return False

        if not isinstance(code, str) or code not in self._station_table:
            return False

        # identify the node to replace
        if anchor is None:
            target = self.head
        else:
            target = anchor.next

        # reject missing target or no-op if the replacement code matches the target's code
        if target is None or target.code == code:
            return False    

        # preserve the orignal metadata for undo 
        old_metadata = (target.code, target.name, target.line)

        # retrive the replacement metada for undo
        name, line = self._station_table[code]

        # update the existing object without changing its identity
        target.code = code
        target.name = name
        target.line = line

        # record the orignal metadata and affected object
        self._undo_stack.push(("replace", target, old_metadata))

        return True
        
    def move_block_after(self, source_prev, length, destination):
        # validate the requested block length
        if type(length) is not int or length < 1:
            return False

        # validate both anchors against the orignal route
        if not self._is_valid_anchor(source_prev):
            return False

        if not self._is_valid_anchor(destination):
            return False

        # reject movements that leave the route unchanged 
        if destination is source_prev:
            return False

        # identify the first node of the block
        if source_prev is None:
            first = self.head
        else:
            first = source_prev.next

        # locate the last node and validate the entire block
        current = first

        for _ in range(length):
            # reject insufficient nodes
            if current is None:
                return False

            # reject a destination inside the block
            if current is destination:
                return False

            last = current
            current = current.next

        # all validation is complete; relocate the block
        self._detach_block(first, last)
        self._attach_block_after(destination, first, last)

        # record the original position and block boundaries
        self._undo_stack.push(("move", source_prev, first, last))

        return True

    def undo(self):
        # retrieve the most recent successful edit
        record = self._undo_stack.pop()

        # reject undo when no edit history exists
        if record is None:
            return False

        # identify the type of operation to reverse
        operation = record[0]

        if operation == "insert":
            # remove the exact node that was inserted
            _, node = record
            self._unlink_node(node)

        elif operation == "delete":
            # restore the original deleted node at its previous position
            _, anchor, target = record
            self._link_after(anchor, target)

        elif operation == "replace":
            # restore the original metadata without changing identity
            _, target, old_metadata = record
            target.code, target.name, target.line = old_metadata

        elif operation == "move":
            # restore the block to its original position
            _, source_prev, first, last = record
            self._detach_block(first, last)
            self._attach_block_after(source_prev, first, last)

        return True

    def __len__(self):
        # return the maintained node count without tranversal
        return self._length

    def __str__(self):
        # handle an empty route
        if self.head is None:
            return "(empty)"

        # collect formatted station strings for display
        stops = []
        current = self.head

        # travese forward using next references
        while current is not None:
            stops.append(str(current))
            current = current.next

        return " <-> ".join(stops)

    def to_reverse_string(self):
        # handle an empty route
        if self.tail is None:
            return "(empty)"

        # collect formatted station strings for display
        stops = []
        current = self.tail

        # traverse backward using prev references
        while current is not None:
            stops.append(str(current))
            current = current.prev

        return " <-> ".join(stops)

def _is_valid_station_code(code):
    # Validate the MRT prefix and positive integer suffix
    return isinstance(code, str) and re.fullmatch(
        r"(EW|NS|NE|CC|DT|TE|CG)[1-9][0-9]*", code
    ) is not None

def load_station_table_from_csv(path):
    # define the permitted MRT line names 
    valid_lines = {
        "East-West",
        "North-South",
        "North East",
        "Circle",
        "Downtown",
        "Thomson-East Coast",
        "Changi Airport"
    }

    # dictionary for station metadata lookup
    station_table = {}

    try:
        with open(path, "r", encoding="utf-8", newline="") as file:
            reader = csv.reader(file, strict=True)

            # read and validate the CSV header
            header = next(reader, None)

            if header is None:
                raise ValueError("Missing CSV header")

            header = [field.strip() for field in header]

            if header != ["code", "name", "line"]:
                raise ValueError("Invalid CSV header")

            for row in reader:
                # strip surrounding whitespace from each field
                row = [field.strip() for field in row]

                # ignore wholly blank rows
                if not any(row):
                    continue

                # validate the number of fields
                if len(row) != 3:
                    raise ValueError("Expected exactly three fields")

                code, name, line = row

                # validate station metadata
                if not _is_valid_station_code(code):
                    raise ValueError(f"Invalid station code: {code}")

                if not name:
                    raise ValueError("Station name cannot be empty")

                if line not in valid_lines:
                    raise ValueError(f"Invalid MRT line: {line}")

                if code in station_table:
                    raise ValueError(f"Duplicate station code: {code}")

                # store validated metadata as an immutable tuple
                station_table[code] = (name, line)

    except csv.Error as error:
        raise ValueError(f"Invalid CSV format: {error}") from error

    # reject an empty station catalog
    if not station_table:
        raise ValueError("Station catalog cannot be empty")

    return station_table

def load_route_from_txt(path, station_table):
    # Temporarily collect validated initial station codes
    initial_codes = []

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            # Remove surrounding whitespace
            code = line.strip()

            # Ignore blank lines and whole-line comments
            if not code or code.startswith("#"):
                continue

            # Reject malformed or unknown station codes
            if not _is_valid_station_code(code):
                raise ValueError(f"Invalid station code: {code}")

            if code not in station_table:
                raise ValueError(f"Unknown station code: {code}")

            initial_codes.append(code)

    # Construct the route only after all codes are validated
    return ServiceRoute(station_table, initial_codes)

def run_demo():
    # Supplied demonstration, not an implementation or an exhaustive test.
    folder = Path(__file__).resolve().parent
    table = load_station_table_from_csv(folder / 'station_data.csv')
    route = load_route_from_txt(folder / 'route_1.txt', table)
    print('Initial:', route)
    first_simei = route.search_first('EW3')
    pasir_ris = route.search_first('EW1')
    bedok = route.search_first('EW5')
    saved_tanah_merah = first_simei.next
    print('Search:', first_simei)
    print('Insert:', route.insert_after(first_simei, 'EW8'))
    print(route)
    print('Delete:', route.delete_after(first_simei))
    print(route)
    print('Replace:', route.replace_after(first_simei, 'EW22'))
    print(route)
    print('Move:', route.move_block_after(pasir_ris, 2, bedok))
    print(route)
    print('Reverse:', route.to_reverse_string())
    print('Undo move:', route.undo())
    print(route)
    print('Undo replace:', route.undo())
    print(route)
    print('Same Tanah Merah object:',
          first_simei.next is saved_tanah_merah)
    print('Undo delete:', route.undo())
    print(route)
    print('Undo insert:', route.undo())
    print(route)
    print('Empty history:', route.undo())

def run_personal_demo():
    print("\n--- Personal Demonstration ---")

    # Load the personal route using the supplied station catalog
    folder = Path(__file__).resolve().parent
    table = load_station_table_from_csv(folder / "station_data.csv")
    route = load_route_from_txt(folder / "personal_route.txt", table)

    # Preserve the initial representation for restoration checks
    original = str(route)
    original_reverse = route.to_reverse_string()
    original_length = len(route)

    print("Initial:", route)

    # Save references to the original station objects
    first_orchard = route.search_first("NS22")
    saved_clementi = first_orchard.next
    second_orchard = saved_clementi.next
    saved_harbourfront = second_orchard.next

    # Demonstrate distinct identities for repeated station codes
    print("Search:", first_orchard)
    print("Distinct Orchard objects:",
          first_orchard is not second_orchard)

    # Insert a new station at the head
    print("Insert at head:", route.insert_after(None, "EW24"))
    inserted_node = route.head
    print(route)

    # Delete Clementi while preserving its object for undo
    print("Delete Clementi:", route.delete_after(first_orchard))
    print(route)

    print("Deleted node detached:",
          saved_clementi.prev is None and
          saved_clementi.next is None)

    # Replace HarbourFront with Dover, changing its line metadata
    print("Replace HarbourFront:",
          route.replace_after(second_orchard, "EW22"))
    print(route)

    print("Replacement preserves identity:",
          second_orchard.next is saved_harbourfront)

    print("Updated line:", saved_harbourfront.line)

    # Attempt an invalid move with destination inside the block
    before_invalid = str(route)

    print("Invalid movement:",
          route.move_block_after(None, 2, first_orchard))

    print("Route unchanged:", str(route) == before_invalid)

    # Move the first two stops to the end of the route
    print("Move prefix to tail:",
          route.move_block_after(None, 2, route.tail))
    print(route)

    print("Reverse:", route.to_reverse_string())

    # Undo all four successful edits in reverse order
    print("Undo move:", route.undo())
    print(route)

    print("Undo replace:", route.undo())
    print(route)

    print("Original line restored:", saved_harbourfront.line)

    print("Undo delete:", route.undo())
    print(route)

    print("Same Clementi object:",
          first_orchard.next is saved_clementi)

    print("Undo insert:", route.undo())
    print(route)

    # Verify complete restoration of the original route
    print("Forward route restored:", str(route) == original)

    print("Reverse route restored:",
          route.to_reverse_string() == original_reverse)

    print("Length restored:", len(route) == original_length)

    print("Inserted node detached:",
          inserted_node.prev is None and
          inserted_node.next is None)

    print("Empty history:", route.undo())

if __name__ == "__main__":
    run_demo()
    run_personal_demo()