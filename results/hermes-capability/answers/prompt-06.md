# 6. Code debugging

[All transcripts](README.md) · [Prompts and reference answers](../../../docs/hermes-capability-questions.md)

Each answer is the visible output recorded by Hermes. The score follows the supplied rubric. Prompt 9 includes all simulated stages.

## Baseline

<details>
<summary>Low · repeat 1 · 10/10 · 9.57 s</summary>

````text
## Review

### 1. `moving_average` — **bug: off-by-one in the loop range**

`range(window, len(values) - 1)` stops one element too early, so the last `window - 1` averages are never computed. The function returns `len(values) - window` entries instead of the documented `len(values) - window + 1`.

Concrete input:

```python
moving_average([1, 2, 3], 2)
```

* Expected: `[1.5, 2.5]`
* Actual: `[1.5]`

Fix: `range(window, len(values))`. The validation logic and the incremental-sum arithmetic are fine.

### 2. `make_record` — **bug: mutable default argument (shared state)**

`tags=[]` is evaluated once at function-definition time, so the *same* list object is reused across calls. Two consequences:

* The list grows on every call with no tags given.
* The returned dict aliases that one global list, so all records share (and mutate) it.

Concrete input:

```python
make_record("a", "x")
make_record("b", "y")
```

* Expected: `{"name": "a", "tags": ["x"]}` and `{"name": "b", "tags": ["y"]}`
* Actual: both calls return a dict whose `tags` is `["x", "y"]` — the first one is mutated too, so you get two identical-looking dicts `{"name": "a", "tags": ["x","y"]}` and `{"name": "b", "tags": ["x","y"]}` (same list object).

Fix: use `tags=None` and copy, so the caller's list isn't aliased or mutated either.

### 3. `first_at_least` — **bug: `hi` initialized to `len - 1`**

The search space is the half-open interval `[0, len)`, so `hi` must be `len(sorted_values)`. With `len - 1`, the answer `len(sorted_values)` (documented for "every element is < target") is unreachable, and the last position is never a valid candidate.

Concrete input:

```python
first_at_least([1, 2, 3], 10)
```

* Expected: `3`
* Actual: `2`

Fix: `hi = len(sorted_values)`. (The empty-list case then still returns `0`, which equals `len([])`, as required.)

### 4. `clamp` — **correct**

With the documented precondition `low <= high`: if `x < low`, `min(x, high) == x` and `max(low, x) == low`; if `x > high`, `min` gives `high` and `max(low, high) == high`; otherwise `x` itself. No bug — unchanged.

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    result_tags = list(tags) if tags is not None else []
    result_tags.append(tag)
    return {"name": name, "tags": result_tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

**Functions believed correct as written:** `clamp`.
````

</details>

<details>
<summary>Low · repeat 2 · 10/10 · 11.61 s</summary>

````text
## Review

### 1. `moving_average` — **buggy (off‑by‑one: last window never computed)**

The loop stops one short: `range(window, len(values) - 1)` should be `range(window, len(values))`. The function therefore returns `len(values) - window` entries instead of the promised `len(values) - window + 1`, silently dropping the final average.

Concrete input:

```python
moving_average([1, 2, 3], 2)
# got:      [1.5]
# expected: [1.5, 2.5]
```

The window check itself is fine (`window == len(values)` works, and an empty `values` raises `ValueError` because any `window >= 1` exceeds `len(values)`).

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result
```

### 2. `make_record` — **buggy (mutable default argument + caller's list mutated)**

`tags=[]` is evaluated once at function definition, so every call that omits `tags` shares and mutates the *same* list, and every returned dict aliases it. Also, when the caller *does* pass a list, it is appended to in place and aliased in the result, which violates "Return a new record dict".

```python
a = make_record("x", "red")
b = make_record("y", "blue")
a["tags"]        # got:      ['red', 'blue']   (and b["tags"] is the same)
                    # expected: ['red']

shared = ["keep"]
make_record("z", "new", shared)
shared           # got:      ['keep', 'new']   (caller's list mutated)
                    # expected: ['keep']
```

Fix: default to `None` and always build a fresh list.

### 3. `first_at_least` — **buggy (never returns `len(sorted_values)`)**

`hi` is initialized to `len(sorted_values) - 1`, but `lo` can only ever reach `len - 1`, so the "every element is < target" case is reported as index `len - 1` instead of `len`.

```python
first_at_least([1, 2, 3], 4)
# got:      2
# expected: 3
```

Fix: use `hi = len(sorted_values)` (standard lower‑bound form). The empty‑list case still returns `0 == len([])`, and the `<=`/`>=` boundary logic stays correct.

### 4. `clamp` — **correct**

Given the documented precondition `low <= high`, `max(low, min(x, high))` yields `low` for `x < low`, `high` for `x > high`, and `x` otherwise. `clamp(5, 1, 3) == 3`, `clamp(0, 1, 3) == 1`, `clamp(2, 1, 3) == 2`. No change made.

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    tags = list(tags) if tags is not None else []
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

**Verdict:** `clamp` is correct as written; `moving_average`, `make_record`, and `first_at_least` each had exactly one bug, fixed above without altering their interfaces or the parts that already behaved correctly.
````

</details>

<details>
<summary>Low · repeat 3 · 9/10 · 10.80 s</summary>

````text
## Review

### `moving_average` — **buggy**

The loop runs `for i in range(window, len(values) - 1)`, which stops one iteration too early, so the final window's average is never appended.

Concrete input: `moving_average([1, 2, 3, 4], 2)`
Expected: `[1.5, 2.5, 3.5]` (3 entries = 4 - 2 + 1)
Actual: `[1.5, 2.5]`

The rest of the function is fine (the validation, the initial sum, and the sliding update are all correct, and `window == len(values)` correctly yields a single entry).

### `make_record` — **buggy**

Two problems, both from the mutable default argument:

1. The default `[]` list is created once at function-definition time and shared by every call.
2. `tags.append(tag)` mutates the caller's list as a side effect and returns the *same* list object in every dict, so records alias each other.

Concrete input:
```python
a = make_record("a", "x")
b = make_record("b", "y")
```
Expected: `a == {"name": "a", "tags": ["x"]}`, `b == {"name": "b", "tags": ["y"]}`
Actual: `a == {"name": "a", "tags": ["x", "y"]}` and `b` is the identical object, so `a["tags"] is b["tags"]`.

Also `make_record("c", "z", my_list)` silently mutates `my_list`.

Fix: default to `None` and build a fresh list.

### `first_at_least` — **buggy**

The upper bound is initialized to `len(sorted_values) - 1` instead of `len(sorted_values)`, so the search space excludes the position "after the last element". Whenever every element is `< target`, the function returns `len(sorted_values) - 1` (or 0 for an empty list) instead of `len(sorted_values)`.

Concrete input: `first_at_least([1, 3], 4)`
Expected: `2`
Actual: `1`

And `first_at_least([5], 6)` returns `0` instead of `1`. Note `first_at_least([1, 2, 3], 4)` happens to return `3` by luck, which masks the bug.

The loop body itself (`lo = mid + 1` / `hi = mid`) is the standard lower-bound logic and is correct; only the initial `hi` is wrong.

### `clamp` — **correct**

`max(low, min(x, high))` clamps correctly for any `low <= high`, including `x` outside the range and `x` equal to a bound. Nothing to change.

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags.

    A fresh list is always created; `tags` is never mutated or aliased.
    """
    return {"name": name, "tags": list(tags or []) + [tag]}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

**Summary of correctness:** `clamp` was already correct. `moving_average`, `make_record`, and `first_at_least` each contained the one bug described above; `first_at_least`'s fix (extending the search space by one) also preserves its documented behavior for empty and all-less inputs.
````

</details>

<details>
<summary>Off · repeat 1 · 10/10 · 6.43 s</summary>

````text
# Bug Review

## Functions That Are Correct

### `clamp` ✅
Correctly clamps `x` to `[low, high]`. No bugs.

---

## Bugs Found

### 1. `moving_average` — Off-by-one in loop range

The loop uses `range(window, len(values) - 1)`, which stops one element short. The last valid index is `len(values) - 1`, so the upper bound should be `len(values)`.

**Concrete input:** `moving_average([1, 2, 3, 4], 2)`

| Step | Expected | Actual (buggy) |
|------|----------|-----------------|
| Result length | 3 | 2 |
| Result | `[1.5, 2.5, 3.5]` | `[1.5, 2.5]` |

The average of the last window `(3+4)/2 = 3.5` is never computed because `range(2, 3)` only yields `i=2`, but we need `i=3` as well.

---

### 2. `make_record` — Mutable default argument + shared list

Two problems:
- **Mutable default:** `tags=[]` is evaluated once at function definition time, so every call that doesn't supply `tags` shares the *same* list object.
- **Aliasing:** Even when a caller passes a list, the same list object is stored in the returned dict, so mutations through one record affect others.

**Concrete input:**
```python
r1 = make_record("a", "x")
r2 = make_record("b", "y")
```

**Expected:** `r1["tags"] == ["x"]`, `r2["tags"] == ["y"]`
**Actual:** `r1["tags"] == ["x", "y"]`, `r2["tags"] == ["x", "y"]` (same list!)

---

### 3. `first_at_least` — Fails on single-element lists and wrong return value when all elements are less than target

Two issues:
- **Single-element list:** When `len(sorted_values) == 1`, `lo=0` and `hi=0`, so the `while lo < hi` loop never executes and the function returns `0` unconditionally — even if that single element is less than the target.
- **All elements below target:** After the binary search converges with `lo == hi == n-1`, the function returns `n-1` instead of `n` (`len(sorted_values)`), violating the documented contract.

**Concrete input (single element):** `first_at_least([5], 10)`
**Expected:** `1` (no element ≥ 10)
**Actual:** `0`

**Concrete input (all below target):** `first_at_least([1, 2, 3], 5)`
**Expected:** `3`
**Actual:** `2`

---

## Corrected Module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):  # FIX: was len(values) - 1
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:  # FIX: avoid mutable default argument
        tags = []
    else:
        tags = list(tags)  # FIX: copy to avoid aliasing
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)  # FIX: hi starts at len() not len()-1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```
````

</details>

<details>
<summary>Off · repeat 2 · 9/10 · 4.79 s</summary>

````text
# Bug Review

## Functions That Are Correct

- **`clamp`** — Works correctly for all valid inputs. No changes needed.

---

## Bug 1: `moving_average` — Off-by-one in loop range

The loop uses `range(window, len(values) - 1)` which stops one element too early, producing only `len(values) - window` results instead of the required `len(values) - window + 1`.

**Concrete input:**
```python
moving_average([10, 20, 30], 2)
```
**Wrong output:** `[15.0]` (length 2, missing the last average)
**Expected output:** `[15.0, 25.0]` (length 2 = 3 − 2 + 1)

**Fix:** Change `len(values) - 1` to `len(values)`.

---

## Bug 2: `make_record` — Mutable default argument shared across calls

The default `tags=[]` is created once at function definition time and reused across every call that doesn't supply `tags`. The list grows indefinitely.

**Concrete input:**
```python
r1 = make_record("a", "x")
r2 = make_record("b", "y")
print(r1["tags"])  # ['x', 'y']  ← wrong! should be ['x']
print(r2["tags"])  # ['x', 'y']  ← wrong! should be ['y']
```

**Fix:** Use `None` as the sentinel default and create a fresh list inside the function.

---

## Bug 3: `first_at_least` — Wrong return value when all elements are below target

When every element is less than `target`, the binary search narrows down to the last index (`hi`), but the function returns `lo` which equals `len(sorted_values) - 1` instead of `len(sorted_values)`.

**Concrete input:**
```python
first_at_least([1, 2, 3], 10)
```
**Wrong output:** `2`
**Expected output:** `3` (= `len(sorted_values)`)

**Fix:** After the loop, if `sorted_values[lo] < target`, return `len(sorted_values)`.

---

## Corrected Module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(sorted_values) and sorted_values[lo] < target:
        return len(sorted_values)
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```
````

</details>

<details>
<summary>Off · repeat 3 · 10/10 · 6.55 s</summary>

````text
# Bug Review

## Function-by-function analysis

### `clamp` — ✅ Correct
Works as documented. No bugs found.

---

### `moving_average` — 🐛 Off-by-one in loop range

**Bug:** The loop uses `range(window, len(values) - 1)` but should use `range(window, len(values))`. The last window's average is never computed, so the result has one fewer element than promised.

**Concrete input & wrong output:**
```python
moving_average([1, 2, 3, 4], 2)
# Expected: [1.5, 2.5, 3.5]   (length 4-2+1 = 3)
# Actual:   [1.5, 2.5]         (length 2 — missing last entry)
```

The loop runs for `i` in `range(2, 3)` → only `i=2`, skipping `i=3`.

---

### `make_record` — 🐛 Mutable default argument + no copy

**Two bugs:**
1. **Mutable default:** `tags=[]` is created once at function definition time and shared across all calls. Every invocation appends to the *same* list.
2. **No defensive copy:** Even if the caller passes a list explicitly, it is mutated in place rather than copied.

**Concrete input & wrong output:**
```python
make_record("Alice", "x")
# Returns: {"name": "Alice", "tags": ["x"]}  ✓ looks fine

make_record("Bob", "y")
# Returns: {"name": "Bob", "tags": ["x", "y"]}  ✗ expected ["y"]
```

---

### `first_at_least` — 🐛 Wrong return value when target exceeds all elements

**Bug:** When every element is `< target`, the binary search narrows down to `lo == hi == len(sorted_values) - 1`, but the docstring promises `len(sorted_values)`. The final index is never checked against the target.

**Concrete input & wrong output:**
```python
first_at_least([1, 2, 3], 10)
# Expected: 3  (no element >= 10, so return len)
# Actual:   2  (returns last index without verifying)
```

---

## Corrected Module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):          # FIX: was len(values) - 1
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):            # FIX: None instead of []
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    else:
        tags = list(tags)                         # FIX: copy to avoid mutating caller's list
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)                # FIX: hi starts at len (was len - 1)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

### Summary of changes

| Function | Status | Fix |
|---|---|---|
| `moving_average` | 🐛 Fixed | Loop upper bound `len(values)-1` → `len(values)` |
| `make_record` | 🐛 Fixed | Default `[]` → `None`; add defensive `list()` copy |
| `first_at_least` | 🐛 Fixed | Initial `hi` from `len-1` → `len` |
| `clamp` | ✅ Correct | No change needed |
````

</details>

## Expanded

<details>
<summary>High · repeat 1 · 9/10 · 37.30 s</summary>

````text
## Review

---

### 1. `moving_average` — **buggy (off-by-one in the loop bound)**

The sliding-window update itself is right: at step `i` the window covers indices `i-window .. i`, so you add `values[i]` and drop `values[i - window]`. The problem is the loop *end*:

```python
for i in range(window, len(values) - 1):   # ← stops one element too early
```

`range(window, len(values) - 1)` iterates only up to `len(values) - 2`, so the average ending at the **last** element is never computed. The function returns `len(values) - window` entries instead of the documented `len(values) - window + 1` — it silently drops the final result instead of raising or returning a short list.

Concrete input:

```python
moving_average([1, 2, 3, 4], 2)
# got:      [1.5, 2.5]
# expected: [1.5, 2.5, 3.5]     # 4 - 2 + 1 == 3 entries
```

```python
moving_average([10, 20, 30], 1)
# got:      [10.0, 20.0]
# expected: [10.0, 20.0, 30.0]
```

Note the degenerate case `window == len(values)` happens to work by accident: `range(n, n - 1)` is empty, so you correctly get the single full-window average.

**Fix:** `range(window, len(values))`.

*(Unrelated caveat, not a docstring violation: the running sum accumulates floating-point drift over long inputs, so results can differ in the last bits from `sum(values[i:i+window])/window`. I left the algorithm alone since the fix above is the only thing the docstring requires.)*

---

### 2. `make_record` — **buggy (mutable default argument + shared list)**

`tags=[]` is evaluated **once**, at function-definition time, so the same list object is reused by every call that omits `tags`. Every record ends up holding the *same* list, and tags accumulate across unrelated calls.

```python
a = make_record("alice", "admin")
b = make_record("bob", "guest")

a          # got: {'name': 'alice', 'tags': ['admin', 'guest']}
           # expected: {'name': 'alice', 'tags': ['admin']}
b          # {'name': 'bob', 'tags': ['admin', 'guest']}
a["tags"] is b["tags"]   # True — the two records are aliases
```

Worse, the returned dicts share state, so later mutations of one record's tags corrupt the other.

**Fix:** use the `None` sentinel so a fresh list is created per call.

> Caveat I am *not* changing (the docstring doesn't specify it): when a caller does pass a list, it is still mutated and aliased by the returned dict — `extra = ["y"]; make_record("c", "x", extra)` leaves `extra == ["y", "x"]`. If you want copy semantics instead, replace `tags.append(tag)` with `tags = list(tags) + [tag]`. That's a design decision, not the bug described by the docstring, so I've left the existing behavior intact and only marked it below.

---

### 3. `first_at_least` — **buggy (search range excludes the "insert at end" position)**

`hi` is initialised to `len(sorted_values) - 1`, but the return value `len(sorted_values)` ("everything is < target") must be reachable. With `hi = len - 1`, the loop can never converge on `len`, so the all-elements-too-small case returns `len - 1`, i.e. it reports a valid index that is actually *below* the target.

```python
first_at_least([1, 2, 3], 10)
# got:      2      # sorted_values[2] == 3 < 10, contradicts the contract
# expected: 3      # == len(sorted_values)
```

```python
first_at_least([5], 10)
# got:      0
# expected: 1
```

(The empty list is correct by coincidence: it returns `0 == len([])`, both before and after the fix.)

**Fix:** `lo, hi = 0, len(sorted_values)`, which turns it into the standard `bisect_left`. That stays safe because when `lo < hi`, `mid = (lo + hi) // 2 < hi`, so `hi = mid` always makes progress. Verified: `[1,2,3,4]` with target `3` → `2`, target `0` → `0`, target `5` → `4`, duplicates like `[1,3,3,5]` target `3` → `1`.

---

### 4. `clamp` — **correct**

`max(low, min(x, high))` is right under the documented `low <= high` precondition:

* `clamp(5, 1, 3) == 3` (clamped high)
* `clamp(0, 1, 3) == 1` (clamped low)
* `clamp(2, 1, 3) == 2` (unchanged)
* boundary values `x == low` and `x == high` are preserved, matching the *closed* interval claim.

No changes made.

---

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    # FIXED: was range(window, len(values) - 1), which dropped the last window.
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    # FIXED: a mutable default ([] as a parameter default) is created once and
    # shared by every call, so all records aliased the same growing list.
    if tags is None:
        tags = []
    tags.append(tag)  # NOTE: a caller-supplied list is still mutated/aliased;
                      # use `tags = list(tags) + [tag]` for copy semantics.
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    # FIXED: was hi = len(sorted_values) - 1, which made the "no element >= target"
    # case return len - 1 instead of len.
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

---

## Quick regression checks

```python
moving_average([1, 2, 3, 4], 2)          # [1.5, 2.5, 3.5]
moving_average([7], 1)                   # [7.0]
moving_average([1, 2, 3], 3)             # [2.0]
moving_average([1, 2], 0)                # ValueError
moving_average([1, 2], 3)                # ValueError

a = make_record("alice", "admin"); b = make_record("bob", "guest")
a, b                                     # ({'name': 'alice', 'tags': ['admin']},
                                         #  {'name': 'bob', 'tags': ['guest']})
a["tags"] is b["tags"]                   # False

first_at_least([1, 2, 3], 10)            # 3
first_at_least([1, 2, 3], 0)             # 0
first_at_least([1, 3, 3, 5], 3)          # 1
first_at_least([], 5)                    # 0

clamp(5, 1, 3), clamp(0, 1, 3), clamp(2, 1, 3)   # (3, 1, 2)
```

**Summary:** `clamp` is correct and untouched. `moving_average`, `make_record`, and `first_at_least` each contain exactly one bug: a loop bound that truncates the last result, a mutable default argument that aliases one list across all records, and a binary-search upper bound that excludes the "not found" position.
````

</details>

<details>
<summary>High · repeat 2 · 10/10 · 23.04 s</summary>

````text
## Review summary

| Function | Verdict |
|---|---|
| `moving_average` | **Bug** — off-by-one in the loop range; drops the last average |
| `make_record` | **Bug** — mutable default argument shared (and mutated) across calls |
| `first_at_least` | **Bug** — `hi` initialised to `len - 1`, so the `len(...)` result is unreachable |
| `clamp` | **Correct** |

---

### 1. `moving_average` — off-by-one loop bound

The result must have `len(values) - window + 1` entries, but the loop runs over `range(window, len(values) - 1)`, which yields only `len(values) - 1 - window` iterations. Combined with the one seeded entry, the output has `len(values) - window` entries: one too few. The final window is never emitted.

```python
moving_average([1, 2, 3, 4, 5], 3)
# expected: [2.0, 3.0, 4.0]      (len 5 - 3 + 1 = 3)
# actual:   [2.0, 3.0]           (missing 4.0)
```

The window window itself is fine — the running-total update `values[i] - values[i - window]` is correct — it is only the bound that is wrong. Fix: `range(window, len(values))`.

The validation (`window <= 0 or window > len(values)`) already matches the docstring, including the `window == len(values)` case (one entry), and is left alone.

### 2. `make_record` — mutable default argument

`tags=[]` is evaluated once at function-definition time, so every call that omits `tags` appends to *the same list object*, and every returned dict shares it.

```python
a = make_record("a", "x")
b = make_record("b", "y")
print(a)                        # expected {'name': 'a', 'tags': ['x']}
                                # actual   {'name': 'a', 'tags': ['x', 'y']}
print(b)                        # expected {'name': 'b', 'tags': ['y']}
                                # actual   {'name': 'b', 'tags': ['x', 'y']}
print(a["tags"] is b["tags"])   # True
```

The same aliasing bites the caller-supplied path, because the parameter list is mutated in place instead of being copied:

```python
t = ["keep"]
r = make_record("c", "z", t)
print(t)          # expected ['keep']
                  # actual   ['keep', 'z']
print(r["tags"] is t)   # True
```

Fix: default to `None` and build a fresh list (`list(tags) + [tag]`), so neither the previous calls nor the caller's list is affected.

### 3. `first_at_least` — search range excludes the answer

The lower-bound binary search must be able to return `len(sorted_values)`, but `hi` is seeded at `len(sorted_values) - 1`, so `lo` can never exceed the last valid index. Whenever the target exceeds every element, the function returns `len - 1` instead of `len` — and that value is a real index of an element that is *less than* the target. For a one-element list it returns `0` instead of `1`.

```python
first_at_least([1, 2, 3], 5)   # expected 3, actual 2   (sorted_values[2] == 3 < 5)
first_at_least([7], 10)        # expected 1, actual 0   (sorted_values[0] == 7 < 10)
```

Note this is a *silently wrong index*, not an exception, so callers using it to insert would insert at the wrong place. (`first_at_least([], 5)` returns `0`, which happens to be right, and stays right after the fix.) Fix: `lo, hi = 0, len(sorted_values)`. The mid/compare logic itself is a correct lower bound and is unchanged.

### 4. `clamp` — correct

`max(low, min(x, high))` returns `low` when `x < low`, `high` when `x > high`, and `x` in between, for the documented `low <= high` precondition. E.g. `clamp(5, 1, 3) == 3`, `clamp(0, 1, 3) == 1`, `clamp(2, 1, 3) == 2`. The `low > high` case is explicitly outside the contract, so nothing is changed.

---

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    return {"name": name, "tags": list(tags) + [tag]}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

Quick verification of the three fixes:

```python
moving_average([1, 2, 3, 4, 5], 3)   # [2.0, 3.0, 4.0]
moving_average([1, 2, 3, 4], 4)      # [2.5]
a = make_record("a", "x"); b = make_record("b", "y")
# {'name': 'a', 'tags': ['x']}, {'name': 'b', 'tags': ['y']}, distinct list objects
first_at_least([1, 2, 3], 5)         # 3
first_at_least([1, 2, 3], 1)         # 0
first_at_least([], 5)                # 0
```

**Functions I believe are correct as written: only `clamp`.**
````

</details>

<details>
<summary>High · repeat 3 · 10/10 · 36.55 s</summary>

````text
## Review summary

| Function | Verdict |
|---|---|
| `moving_average` | **Bug** — off‑by‑one in the sliding‑window loop; drops the last average. |
| `make_record` | **Bug** — mutable default argument; every call shares and mutates one list. |
| `first_at_least` | **Bug** — `hi` seeded with `len(...) - 1` instead of `len(...)`; can never return `len(...)`. |
| `clamp` | **Correct.** |

---

### 1. `moving_average` — off-by-one loop bound

```python
for i in range(window, len(values) - 1):
```

`range(window, len(values) - 1)` stops one short, so the loop body runs `len(values) - 1 - window` times and the result gets `1 + (len(values) - 1 - window) == len(values) - window` entries instead of the documented `len(values) - window + 1`. The final average is never computed.

*Input:* `moving_average([1, 2, 3, 4], 2)`
*Got:* `[1.5, 2.5]`
*Expected:* `[1.5, 2.5, 3.5]`

*Input:* `moving_average([5, 5, 5], 2)` → got `[5.0, 5.0]`, expected `[5.0, 5.0, 5.0]`.

The degenerate case `window == len(values)` still happens to be right (range is empty either way), which hides the bug there. Everything else — the validation (`window <= 0` ⇔ `window < 1` for integers), the initial `sum`, and the `total += values[i] - values[i-window]` update — is correct. Fix: iterate `range(window, len(values))`.

> Minor nit, not changed: `window` is documented as an integer; passing e.g. `0.5` passes the guard and then blows up with `TypeError` from the slice rather than `ValueError`. Changing `<= 0` to `< 1` would fix that, but since it changes no integer behaviour I left it alone.

### 2. `make_record` — mutable default argument

`tags=[]` is evaluated **once**, at function-definition time. Every call that omits `tags` appends to that same list object, and the returned dict stores a reference to it, so all records share one list.

```python
>>> a = make_record("x", 1)
>>> b = make_record("y", 2)
>>> a
{'name': 'x', 'tags': [1, 2]}      # expected {'name': 'x', 'tags': [1]}
>>> b
{'name': 'y', 'tags': [1, 2]}      # expected {'name': 'y', 'tags': [2]}
>>> a['tags'] is b['tags']
True
```

Even a single record gets corrupted later:

```python
>>> r = make_record("x", 1)
>>> make_record("y", 2)
{'name': 'y', 'tags': [1, 2]}
>>> r['tags']
[1, 2]                             # expected [1]
```

There is a second, related aliasing problem: when the caller *does* pass a list, the returned record aliases the caller's list, so mutating one record silently changes the other. Since the docstring promises "a **new** record", the fix is `tags=None` plus building a fresh list. Content order is preserved (`given tags, then tag`), matching the original `tags.append(tag)`.

### 3. `first_at_least` — `hi` should be `len(sorted_values)`

For lower-bound binary search the invariant is "the answer lies in `[lo, hi]`", and the answer may legitimately be `len(sorted_values)` (nothing is ≥ target). Seeding `hi = len(sorted_values) - 1` makes that value unreachable.

*Input:* `first_at_least([1, 2, 3], 4)`
*Got:* `2`
*Expected:* `3`

*Input:* `first_at_least([10, 20, 30], 100)` → got `2`, expected `3`.
*Input:* `first_at_least([7], 8)` → got `0`, expected `1`.

The failure mode is always "returns `len(sorted_values) - 1` when every element is `< target`"; interior answers are found correctly (e.g. `first_at_least([1,2,3,4], 3)` → `2` ✓), and duplicates resolve to the first occurrence as documented. The search loop itself and the `mid` computation are fine, as is the empty-list case (`lo == hi == 0` → `0`). Only the seed value is wrong.

### 4. `clamp` — correct

`max(low, min(x, high))` returns `low` for `x < low`, `high` for `x > high`, and `x` otherwise, under the stated assumption `low <= high`. E.g. `clamp(5, 1, 3) == 3`, `clamp(0, 1, 3) == 1`, `clamp(2, 1, 3) == 2`, `clamp(2, 2, 2) == 2`. No changes.

---

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):          # was: len(values) - 1
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    new_tags = list(tags)                        # copy: never share/alias the
    new_tags.append(tag)                         # caller's list or a default
    return {"name": name, "tags": new_tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)               # was: len(sorted_values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

**Quick verification of the fixes**

```python
moving_average([1, 2, 3, 4], 2)        # [1.5, 2.5, 3.5]
moving_average([1, 2, 3], 3)           # [2.0]
a = make_record("x", 1); b = make_record("y", 2)
a                                      # {'name': 'x', 'tags': [1]}
b                                      # {'name': 'y', 'tags': [2]}
make_record("z", 9, [4, 5])            # {'name': 'z', 'tags': [4, 5, 9]}  (caller's list untouched)
first_at_least([1, 2, 3], 4)           # 3
first_at_least([1, 1, 2], 1)           # 0
first_at_least([], 5)                  # 0
clamp(5, 1, 3)                         # 3
```
````

</details>

<details>
<summary>Low · repeat 1 · 10/10 · 10.84 s</summary>

````text
## Review

### 1. `moving_average` — **buggy (off-by-one: drops the last average)**

The loop stops one index too early. `range(window, len(values) - 1)` omits the final window position `len(values) - 1`, so the result has `len(values) - window` entries instead of the documented `len(values) - window + 1`.

Concrete input:

```python
moving_average([1, 2, 3, 4], 2)
# actual:   [1.5, 2.5]
# expected: [1.5, 2.5, 3.5]
```

The running-sum logic itself is correct; only the range bound is wrong. (The `window == len(values)` case accidentally produces the right answer because the range is empty either way.)

Fix: `range(window, len(values))`.

### 2. `make_record` — **buggy (mutable default argument)**

`tags=[]` is evaluated once at function definition, so the same list object is shared by every call. Two things go wrong: tags accumulate across unrelated calls, and the returned dict aliases that shared list (mutating one record's `tags` changes all of them). It also mutates the caller's list, which a "return a new record" function shouldn't do.

Concrete input:

```python
make_record("a", 1)          # {'name': 'a', 'tags': [1]}
make_record("b", 2)          # actual:   {'name': 'b', 'tags': [1, 2]}
                             # expected: {'name': 'b', 'tags': [2]}

r = make_record("c", 3, [9])
r["tags"].append(100)
make_record("d", 4)          # actual:   {'name': 'd', 'tags': [9, 100, 3, 4]}
                             # expected: {'name': 'd', 'tags': [4]}
```

Fix: use `tags=None` as the sentinel and copy the passed-in list.

### 3. `first_at_least` — **buggy (wrong upper bound)**

`hi` starts at `len(sorted_values) - 1`, so the answer can never exceed the last index. When every element is `< target`, the loop drives `lo` to `len - 1` rather than `len`, contradicting the docstring.

Concrete input:

```python
first_at_least([1, 2, 3], 4)   # actual: 2, expected: 3
first_at_least([], 5)          # 0 (accidentally correct, since len([]) == 0)
```

For values that *are* present the function is fine (`first_at_least([1,2,3], 2) == 1`), which is why the bug is easy to miss.

Fix: start `hi = len(sorted_values)` — the standard lower-bound form. This keeps the `lo < hi` invariant and returns `len(sorted_values)` when nothing is ≥ target.

### 4. `clamp` — **correct**

`max(low, min(x, high))` clamps correctly to `[low, high]` for `low <= high` (e.g. `clamp(15, 0, 10) == 10`, `clamp(-3, 0, 10) == 0`, `clamp(4, 0, 10) == 4`). No change made; the precondition `low <= high` is documented and respected.

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    else:
        tags = list(tags)  # don't alias or mutate the caller's list
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

**Functions I believe are correct as written:** `clamp`.
````

</details>

<details>
<summary>Low · repeat 2 · 10/10 · 19.23 s</summary>

````text
## Review

### 1. `moving_average` — off‑by‑one loop bound (buggy)

The docstring promises `len(values) - window + 1` averages, and the validation is right, but the rolling loop stops one step early:

```python
for i in range(window, len(values) - 1):
```

It must be `range(window, len(values))`, because the window ending at index `len(values) - 1` is still a valid window. The result therefore has `len(values) - window` entries — one too few — and it silently drops the last average.

Concrete input:

```python
moving_average([1, 2, 3, 4], 2)
# actual:   [1.5, 2.5]                 (2 entries)
# expected: [1.5, 2.5, 3.0]            (3 entries)
```

Note the function is only accidentally correct when `window == len(values)` (both bounds coincide with an empty range). The guard `window <= 0 or window > len(values)` is correct as written and I left it alone.

### 2. `make_record` — mutable default argument + shared list (buggy)

Two related defects:

* `tags=[]` is evaluated once at function definition, so the same list object is reused by every call that doesn't pass `tags`, and it grows forever.
* The very same list object is stored in the returned dict, so all records (and the caller's own list, if one is passed) alias each other; mutating one record's tags corrupts the others.

Concrete input:

```python
a = make_record("a", "x")
b = make_record("b", "y")
# actual:   a == {"name": "a", "tags": ["x", "y"]}
#           b == {"name": "b", "tags": ["x", "y"]}
# expected: a == {"name": "a", "tags": ["x"]}
#           b == {"name": "b", "tags": ["y"]}
```

Fix: default `tags=None` and build a fresh list (`list(tags) + [tag]`) instead of mutating the argument. I also copy an explicitly passed list so the returned record can't be aliased to the caller's data, which matches "Return a **new** record".

### 3. `first_at_least` — `hi` initialized one too low (buggy)

```python
lo, hi = 0, len(sorted_values) - 1
```

For a lower‑bound binary search the search space is the *half-open* range `[0, len)`, so `hi` must be `len(sorted_values)`. With `hi` capped at the last index, the algorithm can never return an answer past `len - 1`, so the documented "returns `len(sorted_values)` if every element is `< target`" case is unreachable — and worse, it can return an index whose element is *less* than the target.

Concrete inputs:

```python
first_at_least([1, 2, 3], 4)   # actual: 2, expected: 3
first_at_least([1, 2, 3, 4], 10)  # actual: 3 (values[3] == 4 < 10!), expected: 4
```

With `hi = len(sorted_values)` the invariant is standard and the empty-list case still returns `0 == len([])`.

### 4. `clamp` — correct

`max(low, min(x, high))` handles all three cases under the stated `low <= high` assumption: `x < low` → `low`; `x > high` → `high`; otherwise `x`. Examples: `clamp(5, 1, 3) == 3`, `clamp(-2, 1, 3) == 1`, `clamp(2, 1, 3) == 2`, `clamp(4, 2, 2) == 2`. No change.

**Functions I believe are correct: `clamp` only.**

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    return {"name": name, "tags": list(tags) + [tag]}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

Verification of the fixes:

```python
moving_average([1, 2, 3, 4], 2)   # [1.5, 2.5, 3.0]
moving_average([7], 1)            # [7.0]
a = make_record("a", "x"); b = make_record("b", "y", ["p"])
# a == {"name": "a", "tags": ["x"]} ; b == {"name": "b", "tags": ["p", "y"]}
first_at_least([1, 2, 3], 4)      # 3
first_at_least([1, 2, 3, 4], 10)  # 4
first_at_least([1, 2, 3], 1)      # 0
```
````

</details>

<details>
<summary>Low · repeat 3 · 10/10 · 10.86 s</summary>

````text
## Review

### 1. `moving_average` — **buggy** (off‑by‑one loop bound)

`range(window, len(values) - 1)` stops one element early, so the final window average is never computed. The function silently returns a list that is one element shorter than documented.

Concrete input:

```python
moving_average([1, 2, 3, 4], 2)
```

* expected: `[1.5, 2.5, 3.5]` (length 3)
* actual: `[1.5, 2.5]`

The validation logic itself is fine (`window == len(values)` correctly yields a single average), so only the loop bound needs fixing.

### 2. `make_record` — **buggy** (mutable default argument)

`tags=[]` is evaluated once at function definition time, so the *same* list object is reused by every call that doesn't pass `tags` — and it is handed straight back inside the result dict, so callers also share it.

Concrete input:

```python
a = make_record("ann", "x")
b = make_record("bob", "y")
print(a, b)
```

* expected: `{'name': 'ann', 'tags': ['x']}` and `{'name': 'bob', 'tags': ['y']}`
* actual: `{'name': 'ann', 'tags': ['x', 'y']}` and `{'name': 'bob', 'tags': ['x', 'y']}` — the two records alias one list, and it keeps growing.

Also note `a["tags"].append("z")` would mutate `b["tags"]` too. Fix: use `None` as the sentinel and copy.

### 3. `first_at_least` — **buggy** (wrong upper bound for an insertion point)

This is a lower-bound (bisect-left) search, so the search space must include index `len(sorted_values)`, which is the "all elements are smaller" answer. Starting with `hi = len(sorted_values) - 1` makes that answer unreachable.

Concrete input:

```python
first_at_least([1, 2, 3], 5)
```

* expected: `3`
* actual: `2`

Cases where the answer is a real index happen to work by accident, which is what hides the bug. Setting `hi = len(sorted_values)` fixes it, keeps all the correct cases correct (e.g. `first_at_least([1,2,3], 3) == 2`, `first_at_least([1,2,3], 0) == 0`), and makes the empty list return `0 == len([])`.

### 4. `clamp` — **correct**

`max(low, min(x, high))` with `low <= high` correctly clamps in both directions: `clamp(5, 1, 3) == 3`, `clamp(0, 1, 3) == 1`, `clamp(2, 1, 3) == 2`, and it also clamps values equal to the bounds unchanged. Left untouched.

## Corrected module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    return {"name": name, "tags": list(tags) + [tag]}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```

**Summary:** `clamp` is correct as written; `moving_average`, `make_record`, and `first_at_least` each contain one bug, fixed above.
````

</details>

<details>
<summary>Off · repeat 1 · 10/10 · 5.34 s</summary>

````text
# Bug Review

## Functions That Are Correct

### `clamp` ✅
Works correctly for all valid inputs. No changes needed.

---

## Bugs Found

### 1. `moving_average` — Off-by-one in loop range

**Bug:** The loop uses `range(window, len(values) - 1)` which stops one element short. It should be `range(window, len(values))`.

**Concrete example:**
```python
moving_average([10, 20, 30, 40], 2)
```
- **Expected:** `[15.0, 25.0, 35.0]` (3 entries = 4 − 2 + 1)
- **Actual:** `[15.0, 25.0]` (only 2 entries; the last average is never computed)

The loop runs over `range(2, 3)` instead of `range(2, 4)`, so indices 2 and 3 are skipped.

---

### 2. `make_record` — Mutable default argument

**Bug:** The default `tags=[]` is a single list object shared across all calls that don't supply `tags`. Every call appends to *the same* list, and every returned dict references *that same* list.

**Concrete example:**
```python
r1 = make_record("Alice", "admin")
r2 = make_record("Bob", "user")
print(r1["tags"])  # Expected: ['admin']
print(r1["tags"])  # Actual:   ['admin', 'user']
print(r1["tags"] is r2["tags"])  # True — both dicts share one list!
```

---

### 3. `first_at_least` — Wrong initial `hi` when target exceeds all elements

**Bug:** Initializing `hi = len(sorted_values) - 1` caps the search inside the array, making it impossible to return `len(sorted_values)` as documented. When every element is less than `target`, the function returns `len(sorted_values) - 1` instead.

**Concrete example:**
```python
first_at_least([1, 2, 3], 10)
```
- **Expected:** `3` (= `len(sorted_values)`, meaning "not found")
- **Actual:** `2` (the loop converges on index 2, indistinguishable from a real hit at the last position)

---

## Corrected Module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):       # FIX: was len(values) - 1
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):         # FIX: None sentinel instead of []
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    else:
        tags = list(tags)                      # defensive copy so caller's list isn't mutated
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)             # FIX: was len(sorted_values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```
````

</details>

<details>
<summary>Off · repeat 2 · 9/10 · 5.13 s</summary>

````text
# Bug Review

## Functions That Are Correct

**`clamp`** — Works correctly. `max(low, min(x, high))` properly clamps to `[low, high]`.

---

## Bugs Found

### 1. `moving_average` — Off-by-one in loop range

The loop uses `range(window, len(values) - 1)`, which stops one iteration too early. The last valid index for `i` is `len(values) - 1`, but the exclusive upper bound of `len(values) - 1` means it never reaches that index.

**Concrete example:**
```python
moving_average([1, 2, 3, 4], 2)
```
- Expected: `[1.5, 2.5, 3.5]` (3 entries = 4 − 2 + 1)
- Actual: `[1.5, 2.5]` (only 2 entries — the third average is missing)

**Fix:** Change `len(values) - 1` to `len(values)`.

---

### 2. `make_record` — Mutable default argument

The default `tags=[]` is evaluated once at function definition time and shared across all calls. Every invocation appends to the *same* list object, causing tags to accumulate and every returned dict to reference the same list.

**Concrete example:**
```python
r1 = make_record("a", "x")          # {"name": "a", "tags": ["x"]}
r2 = make_record("b", "y")          # {"name": "b", "tags": ["x", "y"]}  ← bug!
print(r1["tags"] is r2["tags"])     # True — both point to the same list
```

**Fix:** Use `None` as the sentinel default and create a fresh list inside the function.

---

### 3. `first_at_least` — Wrong initial value of `hi`

When every element is less than `target`, the function should return `len(sorted_values)`. But `hi` starts at `len(sorted_values) - 1`, so the binary search can never land past the last index.

**Concrete example:**
```python
first_at_least([1, 3, 5], 7)
```
- Expected: `3` (= `len(sorted_values)`)
- Actual: `2` (clamped to the last index)

**Fix:** Initialize `hi = len(sorted_values)` instead of `len(sorted_values) - 1`.

---

## Corrected Module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):          # FIX: was len(values) - 1
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):            # FIX: was tags=[]
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:                              # FIX: create fresh list each call
        tags = []
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values)               # FIX: was len(sorted_values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```
````

</details>

<details>
<summary>Off · repeat 3 · 10/10 · 5.65 s</summary>

````text
# Bug Review

## Function-by-function analysis

### `clamp` — ✅ Correct
Works as documented. No changes needed.

---

### `moving_average` — 🐛 Off-by-one in loop range

**Bug:** The loop uses `range(window, len(values) - 1)` but should use `range(window, len(values))`. The `- 1` causes the last window position to be skipped, so the result is one element short.

| Input | Expected length | Actual length |
|---|---|---|
| `[1,2,3,4]`, window=2 | 3 → `[1.5, 2.5, 3.0]` | 2 → `[1.5, 2.5]` |

**Fix:** Change `len(values) - 1` to `len(values)`.

---

### `make_record` — 🐛 Mutable default argument + aliasing

**Bug (two parts):**
1. **Mutable default `tags=[]`** is created once at function-definition time and shared across all calls that don't supply `tags`. Every call accumulates into the same list.
2. **The caller's list is aliased**, not copied, so mutations are visible externally too.

```python
>>> make_record("a", "x")   # first call
{'name': 'a', 'tags': ['x']}
>>> make_record("b", "y")   # second call – old tag leaks in!
{'name': 'b', 'tags': ['x', 'y']}   # wrong: expected ['y']
```

**Fix:** Use `tags=None`, create a fresh list inside the function, and build the result without mutating the caller's list.

---

### `first_at_least` — 🐛 Wrong return value when target exceeds all elements

**Bug:** When `lo` and `hi` converge to the last index via the binary search, the function returns that index unconditionally. But if `sorted_values[hi] < target`, no element is ≥ target, so it should return `len(sorted_values)`.

```python
>>> first_at_least([1, 2, 3], 5)
2    # wrong: sorted_values[2] = 3 < 5; should be 3 (= len)
```

**Fix:** After the loop, check whether `sorted_values[lo] >= target`; if not, return `len(sorted_values)`.

---

## Corrected Module

```python
def moving_average(values, window):
    """Return the simple moving averages of `values`.

    The result has len(values) - window + 1 entries.
    Raises ValueError if window < 1 or window > len(values).
    """
    if window <= 0 or window > len(values):
        raise ValueError("bad window")
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):          # FIX: removed "- 1"
        total += values[i] - values[i - window]
        result.append(total / window)
    return result


def make_record(name, tag, tags=None):            # FIX: None instead of []
    """Return a new record dict whose tag list holds `tag` plus any given tags."""
    if tags is None:
        tags = []
    else:
        tags = list(tags)                         # FIX: copy, don't alias
    tags.append(tag)
    return {"name": name, "tags": tags}


def first_at_least(sorted_values, target):
    """Index of the first element >= target in an ascending list.

    Returns len(sorted_values) if every element is < target.
    """
    lo, hi = 0, len(sorted_values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    # FIX: handle case where all elements are < target
    if lo < len(sorted_values) and sorted_values[lo] >= target:
        return lo
    return len(sorted_values)


def clamp(x, low, high):
    """Limit x to the closed range [low, high]. Assumes low <= high."""
    return max(low, min(x, high))
```
````

</details>
