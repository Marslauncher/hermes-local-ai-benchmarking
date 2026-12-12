"""Synthetic coding fixtures for the stock and Swift Qwen4 Hermes comparison."""

from dataclasses import dataclass
from textwrap import dedent


@dataclass(frozen=True)
class Fixture:
    module: str
    starter: str
    requirements: str
    visible: str
    acceptance: str
    note: str = ""


FIXTURES = {
    "inventory": Fixture(
        module="inventory",
        starter="""
        def stock_totals(lines):
            totals = {}
            for line in lines:
                sku, quantity = line.split(",")
                totals[sku] = int(quantity)
            return totals
        """,
        requirements=(
            "Fix stock_totals in inventory.py. Each input is a comma-separated SKU and integer quantity. "
            "Normalize SKUs by stripping outer whitespace and uppercasing them. Sum repeated SKUs. Ignore blank "
            "lines, empty SKUs, malformed rows with the wrong number of fields, and invalid integers. Keep "
            "signed quantities and the existing function signature. Preserve keys whose final total is zero."
        ),
        visible="""
        import unittest
        from inventory import stock_totals

        class StockTests(unittest.TestCase):
            def test_repeated_and_normalized(self):
                self.assertEqual(stock_totals([" A01,2", "a01, 3", "B07,-1"]), {"A01": 5, "B07": -1})
        """,
        acceptance="""
        from inventory import stock_totals

        assert stock_totals([]) == {}
        assert stock_totals([" ", "bad", ",4", "x,invalid", "x,4,9", "x,+4", "X,-4", "y,-2"]) == {"X": 0, "Y": -2}
        assert stock_totals(iter([" B, 03 ", "b,1", "C,8", "c,9"])) == {"B": 4, "C": 17}
        """,
    ),
    "ttl-cache": Fixture(
        module="ttl_cache",
        starter="""
        class TTLCache:
            def __init__(self, capacity, ttl, clock):
                self.capacity = capacity
                self.ttl = ttl
                self.clock = clock
                self.items = {}

            def get(self, key, default=None):
                return self.items.get(key, default)

            def put(self, key, value):
                self.items[key] = value
                if len(self.items) > self.capacity:
                    del self.items[next(iter(self.items))]
        """,
        requirements=(
            "Fix TTLCache in ttl_cache.py. The supplied clock is a callable returning seconds. A value expires at "
            "the exact time clock() reaches the write time plus ttl. A successful get updates recency but leaves the "
            "expiration fixed. Putting an existing key resets its TTL and makes it most recent. Before a put, discard "
            "all expired entries. If capacity is exceeded, evict the least recently used live entry. Raise ValueError "
            "for nonpositive capacity or TTL. Support None values and get(key, default), and retain the public signatures."
        ),
        visible="""
        import unittest
        from ttl_cache import TTLCache

        class CacheTests(unittest.TestCase):
            def test_expiry_and_lru(self):
                now = [0]
                cache = TTLCache(2, 10, lambda: now[0])
                cache.put("a", 1)
                cache.put("b", 2)
                self.assertEqual(cache.get("a"), 1)
                cache.put("c", 3)
                self.assertIsNone(cache.get("b"))
                now[0] = 10
                self.assertEqual(cache.get("a", "expired"), "expired")
        """,
        acceptance="""
        from ttl_cache import TTLCache

        now = [0]
        clock = lambda: now[0]
        for capacity, ttl in [(0, 1), (1, 0), (-1, 2)]:
            try:
                TTLCache(capacity, ttl, clock)
            except ValueError:
                pass
            else:
                raise AssertionError("invalid size accepted")
        cache = TTLCache(2, 10, clock)
        cache.put("a", None)
        assert cache.get("a", "absent") is None
        now[0] = 4
        cache.put("b", 2)
        now[0] = 5
        assert cache.get("a", "absent") is None
        now[0] = 10
        cache.put("c", 3)
        assert cache.get("b") == 2
        assert cache.get("a", "absent") == "absent"
        now[0] = 12
        cache.put("b", 20)
        now[0] = 18
        assert cache.get("b") == 20
        assert cache.get("c") == 3
        now[0] = 22
        assert cache.get("b", "miss") == "miss"
        """,
    ),
    "dependency-stages": Fixture(
        module="stages",
        starter="""
        def plan_batches(dependencies):
            return [[task] for task in sorted(dependencies)]
        """,
        requirements=(
            "Fix plan_batches in stages.py. The input maps task-name strings to lists of prerequisite task-name "
            "strings. Include prerequisite-only nodes. Return a list of batches, each containing all currently ready "
            "tasks in alphabetical order. Tasks finished in a batch can unlock tasks only for the next batch. Ignore "
            "duplicate prerequisites and do not mutate the input. An empty mapping returns an empty list. Raise "
            "ValueError containing the word 'cycle' for any cycle, including a self-loop. Before editing, use "
            "delegate_task to ask one child to read stage_note.txt and return the acceptance tag. The child should "
            "only read that file. Let it finish before editing. Include the returned tag in your final answer."
        ),
        visible="""
        import unittest
        from stages import plan_batches

        class StageTests(unittest.TestCase):
            def test_parallel_inputs(self):
                self.assertEqual(plan_batches({"deploy": ["build", "scan"], "build": ["fetch"]}),
                                 [["fetch", "scan"], ["build"], ["deploy"]])
        """,
        acceptance="""
        from stages import plan_batches

        assert plan_batches({}) == []
        source = {"z": ["b", "a", "a"], "y": ["c"], "x": [], "c": ["x"]}
        assert plan_batches(source) == [["a", "b", "x"], ["c", "z"], ["y"]]
        assert source == {"z": ["b", "a", "a"], "y": ["c"], "x": [], "c": ["x"]}
        for cycle in [{"a": ["a"]}, {"c": ["d"], "d": ["c"], "clear": []}]:
            try:
                plan_batches(cycle)
            except ValueError as error:
                assert "cycle" in str(error).lower()
            else:
                raise AssertionError("cycle accepted")
        """,
        note="Acceptance tag GREEN-STAGES-296.",
    ),
    "release-notes": Fixture(
        module="notes",
        starter="""
        def summarize_events(events):
            totals = {}
            for event in events:
                job = event["job"]
                totals[job] = totals.get(job, 0) + event["units"]
            return totals
        """,
        requirements=(
            "Fix summarize_events in notes.py. It receives an arbitrary iterable of dictionaries or malformed items. "
            "A valid event has a non-empty string job, a non-empty string event_id, a nonnegative integer sequence "
            "(bool is invalid), and an integer units (bool is invalid; negative integers are allowed). Whitespace-only "
            "job names and IDs are invalid. Strip outer whitespace from job and event_id only. First filter invalid "
            "items. For each normalized (job, event_id), retain only the valid event with greatest sequence. Break "
            "sequence ties by retaining the earliest valid event. Return totals per normalized job, including zero "
            "totals. Extra event fields are allowed. Keep the public function signature."
        ),
        visible="""
        import unittest
        from notes import summarize_events

        class NoteTests(unittest.TestCase):
            def test_updated_event(self):
                events = [{"job": "api", "event_id": "x", "sequence": 1, "units": 5},
                          {"job": "api", "event_id": "x", "sequence": 2, "units": 7},
                          {"job": "api", "event_id": "y", "sequence": 1, "units": 4}]
                self.assertEqual(summarize_events(events), {"api": 11})
        """,
        acceptance="""
        from notes import summarize_events

        events = [None, [], {"job": "worker", "event_id": "e", "sequence": 2, "units": 8},
                  {"job": "worker ", "event_id": " e", "sequence": 2, "units": 99},
                  {"job": " worker", "event_id": "e", "sequence": 1, "units": 90},
                  {"job": "worker", "event_id": " q ", "sequence": 0, "units": -8, "extra": 2},
                  {"job": "worker", "event_id": "q", "sequence": -1, "units": 2},
                  {"job": "worker", "event_id": "q", "sequence": True, "units": 9},
                  {"job": "x", "event_id": "e", "sequence": 1, "units": False},
                  {"job": " ", "event_id": "e", "sequence": 2, "units": 9},
                  {"job": "x", "event_id": " ", "sequence": 2, "units": 9},
                  {"job": "x", "event_id": "ok", "sequence": 2, "units": -3}]
        assert summarize_events(iter(events)) == {"worker": 0, "x": -3}
        assert summarize_events([]) == {}
        """,
    ),
}


def write_fixture(fixture, directory):
    files = {
        fixture.module + ".py": fixture.starter,
        "test_visible.py": fixture.visible,
    }
    if fixture.note:
        files["stage_note.txt"] = fixture.note
    for name, content in files.items():
        (directory / name).write_text(dedent(content).lstrip() + "\n", encoding="utf-8")
    return {name: (directory / name).read_bytes() for name in files}
