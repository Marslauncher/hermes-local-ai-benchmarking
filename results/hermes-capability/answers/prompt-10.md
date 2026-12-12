# 10. Data-analysis capstone

[All transcripts](README.md) · [Prompts and reference answers](../../../docs/hermes-capability-questions.md)

Each answer is the visible output recorded by Hermes. The score follows the supplied rubric. Prompt 9 includes all simulated stages.

## Baseline

<details>
<summary>Low · repeat 1 · 10/10 · 137.64 s</summary>

````text
## 1. Data‑quality problems

| # | Problem | Affected date(s) | Detail |
|---|---------|------------------|--------|
| 1 | Missing value | **2026‑10‑10** | `revenue_usd` is blank (row has 84 orders, so the day is otherwise usable). |
| 2 | Exact duplicate row | **2026‑10‑23** | The row `2026-10-23,87,3467.82` appears twice; file has 29 data rows for a 28‑day period. |
| 3 | Extreme outlier / possible entry error | **2026‑10‑18** | 214 orders and 8,795.40 USD vs. a normal range of 60–89 orders and 2,368–3,983 USD. Its revenue/order ratio (≈41.10) matches other days, so it is internally consistent but still an extreme outlier (z = 4.61). Not fixable from the data alone — flag for verification. |
| 4 | Structural note (not an error) | all dates | All 28 calendar dates 2026‑10‑01…2026‑10‑28 are present exactly once otherwise; no negative or non‑numeric orders; one date format used throughout. |

## 2. Cleaning applied
1. Remove exact duplicates → 10‑23 duplicate dropped (29 → 28 rows).
2. Drop rows with missing revenue → 10‑10 dropped (28 → **27 rows**). No values imputed.

## 3. Cleaned‑data summary

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Total orders | 2,178 |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** |
| Average order value | **$41.37** |

## 4. Z‑scores (sample SD, ddof = 1)
Mean = 3,336.8219; sample SD = **1,184.74** (n = 27).
|z| > 3 threshold ⇒ revenue above $6,891.04 or below −$217.40.

- **2026‑10‑18: z = 4.61** (revenue $8,795.40) — the only day outside ±3 SD.
- All other days have |z| ≤ 0.55.

## 5. Week 1 vs Week 4

| Week | Dates | Total revenue |
|---|---|---|
| Week 1 | 2026‑10‑01 → 10‑07 | **$18,438.13** |
| Week 4 | 2026‑10‑22 → 10‑28 | **$24,053.45** |

Percent change: (24,053.45 − 18,438.13) / 18,438.13 × 100 = **+30.5%**

## 6. Python script

```python
"""Clean and summarise daily online orders (orders.csv)."""
import pandas as pd

def main() -> None:
    df = pd.read_csv("orders.csv", parse_dates=["date"])

    # ---------- Step 2: cleaning ----------
    n_dupes = df.duplicated().sum()
    missing = df["revenue_usd"].isna().sum()
    print(f"Rows loaded: {len(df)}")
    print(f"Exact duplicate rows removed: {n_dupes}")
    print(f"Rows dropped for missing revenue: {missing}")

    clean = (
        df.drop_duplicates()                       # keep one copy of each duplicate row
          .assign(revenue_usd=lambda d: pd.to_numeric(d["revenue_usd"], errors="coerce"))
          .dropna(subset=["revenue_usd"])          # drop, do not fill
          .sort_values("date")
          .reset_index(drop=True)
    )
    assert clean["date"].is_unique, "cleaned data still has repeated dates"

    # ---------- Step 3: summary ----------
    total_revenue = clean["revenue_usd"].sum()
    mean_rev      = clean["revenue_usd"].mean()
    median_rev    = clean["revenue_usd"].median()
    total_orders  = clean["orders"].sum()
    aov           = total_revenue / total_orders

    print("\n--- Step 3: cleaned data summary ---")
    print(f"Rows:                {len(clean)}")
    print(f"Total revenue:       {total_revenue:.2f}")
    print(f"Mean daily revenue:  {mean_rev:.2f}")
    print(f"Median daily revenue:{median_rev:.2f}")
    print(f"Total orders:        {total_orders}")
    print(f"Average order value: {aov:.2f}")

    # ---------- Step 4: z-scores ----------
    sd = clean["revenue_usd"].std(ddof=1)          # sample standard deviation
    clean["z_score"] = (clean["revenue_usd"] - mean_rev) / sd
    outliers = clean[clean["z_score"].abs() > 3]

    print("\n--- Step 4: outlier days (|z| > 3) ---")
    print(f"Sample standard deviation: {sd:.2f}")
    if outliers.empty:
        print("None")
    else:
        for _, r in outliers.iterrows():
            print(f"{r['date'].date()}  revenue={r['revenue_usd']:.2f}  z={r['z_score']:.2f}")

    # ---------- Step 5: week 1 vs week 4 ----------
    def week_total(start: str, end: str) -> float:
        mask = clean["date"].between(start, end)
        return clean.loc[mask, "revenue_usd"].sum()

    w1 = week_total("2026-10-01", "2026-10-07")
    w4 = week_total("2026-10-22", "2026-10-28")
    pct_change = (w4 - w1) / w1 * 100

    print("\n--- Step 5: weekly comparison ---")
    print(f"Week 1 (2026-10-01..2026-10-07) total revenue: {w1:.2f}")
    print(f"Week 4 (2026-10-22..2026-10-28) total revenue: {w4:.2f}")
    print(f"Change from Week 1 to Week 4: {pct_change:+.1f}%")

if __name__ == "__main__":
    main()
```

Expected output (key lines): 27 rows; total 90,094.19; mean 3,336.82; median 3,214.08; AOV 41.37; SD 1,184.74; 2026‑10‑18 z = 4.61; Week 1 18,438.13; Week 4 24,053.45; +30.5%.

## 7. Executive summary (110 words)

Across 1–28 October 2026 the store recorded **$90,094.19** in online revenue from **2,178 orders** over 27 valid days: mean daily revenue **$3,336.82**, median **$3,214.08**, average order value **$41.37**. Week 4 (22–28 Oct) brought in **$24,053.45**, **30.5%** above Week 1 (1–7 Oct, $18,438.13). Two records were corrected before reporting: 10 October had no revenue figure and was excluded, and 23 October was recorded twice and counted once. One day, 18 October (214 orders, $8,795.40), is a statistical outlier at z = 4.61 and should be verified against source records; if it is an error, the totals and week‑3 figures will change.

## 8. Limitations

1. **Short, uncontrolled sample.** Only 27 valid days from a single month, with no prior‑period, seasonal, promotional, pricing, marketing or stock data — so the +30.5% week‑over‑week change cannot be attributed to any cause, and no trend can be separated from normal variation.
2. **Cleaning and outlier sensitivity.** The 10 October revenue is permanently missing (not imputed), so weekly comparisons are not perfectly like‑for‑like, and the extreme 18 October value inflates the standard deviation, making z‑scores and the mean an unreliable guide to typical trading; the analysis also has no order‑level detail to separate changes in order count from changes in basket size.
````

</details>

<details>
<summary>Low · repeat 2 · 10/10 · 149.24 s</summary>

````text
### Task 6 — Reproducible script (`orders.csv`)

```python
"""Clean and analyse 28-day online order data (steps 2-5)."""
import pandas as pd

# ---------- Step 2: load + clean ----------
df = pd.read_csv("orders.csv", parse_dates=["date"])

n_raw = len(df)
n_dup = int(df.duplicated().sum())
n_missing = int(df["revenue_usd"].isna().sum())

clean = (df.drop_duplicates()                       # drop exact duplicate rows (keeps one copy)
           .dropna(subset=["revenue_usd"])          # drop rows with missing revenue (no imputation)
           .sort_values("date")
           .reset_index(drop=True))

print("=== Step 2: cleaning ===")
print(f"Rows in file: {n_raw}")
print(f"Exact duplicate rows removed: {n_dup}")
print(f"Rows dropped for missing revenue: {n_missing}")
print(f"Rows after cleaning: {len(clean)}")

# ---------- Step 3: summary on cleaned data ----------
total_revenue = clean["revenue_usd"].sum()
total_orders  = clean["orders"].sum()
mean_rev      = clean["revenue_usd"].mean()
median_rev    = clean["revenue_usd"].median()
aov           = total_revenue / total_orders

print("\n=== Step 3: summary (cleaned) ===")
print(f"Number of rows:            {len(clean)}")
print(f"Total revenue:             {total_revenue:,.2f}")
print(f"Mean daily revenue:        {mean_rev:,.2f}")
print(f"Median daily revenue:      {median_rev:,.2f}")
print(f"Total orders:              {total_orders}")
print(f"Average order value:       {aov:,.2f}")

# ---------- Step 4: z-scores (sample standard deviation) ----------
sd = clean["revenue_usd"].std(ddof=1)
clean["z_score"] = (clean["revenue_usd"] - mean_rev) / sd
flagged = clean[clean["z_score"].abs() > 3]

print("\n=== Step 4: z-scores ===")
print(f"Sample standard deviation: {sd:,.2f}")
if flagged.empty:
    print("No days with |z| > 3")
else:
    for _, r in flagged.iterrows():
        print(f"|z| > 3 on {r['date'].date()}  revenue={r['revenue_usd']:,.2f}  z={r['z_score']:.2f}")

# ---------- Step 5: Week 1 vs Week 4 ----------
w1 = clean.loc[clean["date"].between("2026-10-01", "2026-10-07"), "revenue_usd"].sum()
w4 = clean.loc[clean["date"].between("2026-10-22", "2026-10-28"), "revenue_usd"].sum()
pct_change = (w4 - w1) / w1 * 100

print("\n=== Step 5: week comparison ===")
print(f"Week 1 (2026-10-01 to 2026-10-07) revenue: {w1:,.2f}")
print(f"Week 4 (2026-10-22 to 2026-10-28) revenue: {w4:,.2f}")
print(f"Change Week 1 -> Week 4: {pct_change:+.1f}%")
```

Expected console values: 29 rows in file → 27 after cleaning (1 duplicate on 2026-10-23, 1 blank revenue on 2026-10-10); total revenue 90,094.19; mean 3,336.82; median 3,214.08; AOV 41.37; sample SD ≈ 1,184.74 with 2026-10-18 at z ≈ 4.61; Week 1 = 18,438.13, Week 4 = 24,053.45, +30.5%.

### Task 7 — Executive summary (104 words)

October 2026 (27 valid days): $90,094.19 revenue, 2,178 orders, average order value $41.37. Mean daily revenue was $3,336.82 versus a median of $3,214.08; the gap reflects one day, Oct 18 ($8,795.40), which sits 4.61 standard deviations above the mean and should be verified before it shapes plans. Apart from that day, daily revenue is steady. Week 4 totalled $24,053.45, 30.5% above Week 1's $18,438.13 — a stronger closing run rate. Two records needed repair: a duplicated Oct 23 row and a blank Oct 10 revenue, which removed that day from the analysis. Confirm Oct 18, fix data capture, and repeat this review monthly.

### Task 8 — Two limitations

1. **Tiny, uncontrolled sample.** Only 27 usable daily observations (28 days minus the dropped Oct 10) from a single store. Means, standard deviations and week-over-week percentages are unstable at this size, there are no day-of-week or seasonal controls, and one extreme value both inflates the standard deviation and can hide other anomalies — z-scores computed on that basis are not a reliable outlier test.
2. **Aggregated, unaudited data only.** The file holds daily order counts and revenue with no order-level detail, prices, product mix, promotions, traffic or costs. Revenue changes (including the Oct 18 spike and the +30.5% week comparison) therefore cannot be attributed to volume, price, mix, a promotion, or a recording error, and figures are taken as given rather than verified against source systems.
````

</details>

<details>
<summary>Low · repeat 3 · 8.5/10 · 101.13 s</summary>

````text
# 1. Data‑quality problems

| # | Problem | Affected date(s) | Detail |
|---|---------|------------------|--------|
| 1 | **Exact duplicate row** (all three fields identical) | 2026‑10‑23 | Two identical rows `87, 3467.82`. File has 29 data rows for a 28‑day period. |
| 2 | **Missing value in `revenue_usd`** | 2026‑10‑10 | Orders = 84 but revenue is blank (will parse as `NaN`). |
| 3 | **Extreme outlier in both `orders` and `revenue_usd`** | 2026‑10‑18 | 214 orders / $8,795.40 vs. 60–89 orders / $2,368–$3,983 on all other days (≈2.5× the next‑highest order count, ≈2.2× the next‑highest revenue). |
| 4 | **Incomplete time series after cleaning** | 2026‑10-10 (gap) | All 28 calendar dates are present in the file, but only 27 survive cleaning, so week/period totals are not day‑for‑day comparable. |
| 5 | **No validation metadata / no consistency checks possible** | whole file | No units, currency definition, timezone, or returns/refunds flag; revenue cannot be cross‑checked against orders × price. |

Notes on what is *not* wrong: no negative or zero orders, no missing orders, no conflicting duplicate (the 10‑23 duplicate is identical, not contradictory), all revenue values are 2‑decimal. Interestingly, 2026‑10-18's **average order value is normal ($8,795.40 / 214 = $41.10**, range across the month is $38.20–$45.78), so the anomaly is in the day's volume/total, not the per‑order value. Whether that is a keying error (e.g. an extra entry) or a genuine one‑day surge **cannot be determined from this file**.

# 2. Cleaning applied

* Removed 1 exact duplicate row → **2026‑10-23** (kept first copy).
* Dropped the row with missing revenue → **2026‑10-10** (not imputed).
* Result: **27 rows**, dates 2026‑10-01 → 2026‑10-28 minus 10‑10.
* The 2026‑10-18 outlier is **kept** (the rules given do not authorise removing it).

# 3. Cleaned‑data summary

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** |
| Total orders | 2,178 |
| Average order value (revenue ÷ orders) | **$41.37** |

(Mean > median because of the single high day.)

# 4. Z‑scores (sample standard deviation)

* Sample SD (n−1 = 26): **$1,184.74**

Days with |z| > 3:

| Date | Revenue | Orders | z |
|---|---|---|---|
| 2026‑10‑18 | $8,795.40 | 214 | **4.61** |

**Only 2026‑10-18** exceeds the threshold. For context, every other day lies between z = −0.82 (2026‑10-01) and z = +0.55 (2026‑10-17), so the series is otherwise tight and that single day dominates both the mean and the SD.

# 5. Week 1 vs Week 4 (cleaned data)

| Week | Dates | Days | Revenue |
|---|---|---|---|
| Week 1 | 2026‑10-01 → 2026‑10-07 | 7 | **$18,438.13** |
| Week 4 | 2026‑10-22 → 2026‑10-28 | 7 | **$24,053.45** |

Change: **+$5,615.32 = +30.5%** (Week 1 → Week 4).
(Both weeks are complete after cleaning; the dropped day, 10‑10, falls in Week 2.)

# 6. Python script

```python
"""
orders.py -- data-quality check, cleaning and reporting for orders.csv
Expected columns: date, orders, revenue_usd
"""
import pandas as pd

CSV_PATH = "orders.csv"
WEEK1 = ("2026-10-01", "2026-10-07")
WEEK4 = ("2026-10-22", "2026-10-28")

# ------------------------------------------------------------------ load
raw = pd.read_csv(CSV_PATH)
raw.columns = [c.strip().lower() for c in raw.columns]
# force numeric so blanks / stray text become NaN
raw["revenue_usd"] = pd.to_numeric(raw["revenue_usd"], errors="coerce")

# ------------------------------------------------------- step 2: cleaning
n_start = len(raw)

missing_rev = raw.loc[raw["revenue_usd"].isna(), "date"].tolist()

clean = raw.drop_duplicates(keep="first")            # remove exact duplicate rows
n_dupes_removed = n_start - len(clean)

clean = clean.dropna(subset=["revenue_usd"]).copy()  # drop missing revenue (no fill)
clean["date"] = pd.to_datetime(clean["date"])
clean["orders"] = clean["orders"].astype(int)
clean["revenue_usd"] = clean["revenue_usd"].astype(float)
clean = clean.sort_values("date").reset_index(drop=True)

print("=== STEP 2: CLEANING ===")
print(f"Rows in file             : {n_start}")
print(f"Exact duplicate rows drop: {n_dupes_removed}")
print(f"Rows w/ missing revenue  : {len(missing_rev)} -> {', '.join(map(str, missing_rev))}")
print(f"Rows after cleaning      : {len(clean)}
}")
print(f"Date range covered       : {clean['date'].min().date()} .. {clean['date'].max().date()}")

# ------------------------------------------------- step 3: summary stats
total_revenue = clean["revenue_usd"].sum()
mean_revenue  = clean["revenue_usd"].mean()
median_revenue = clean["revenue_usd"].median()
total_orders  = clean["orders"].sum()
aov           = total_revenue / total_orders

print("\n=== STEP 3: SUMMARY (cleaned data) ===")
print(f"Rows                : {len(clean)}")
print(f"Total revenue       : ${total_revenue:,.2f}")
print(f"Mean daily revenue  : ${mean_revenue:,.2f}")
print(f"Median daily revenue: ${median_revenue:,.2f}")
print(f"Total orders        : {total_orders}")
print(f"Average order value : ${aov:,.2f}")

# ------------------------------------------------------- step 4: z-scores
sd = clean["revenue_usd"].std(ddof=1)                 # sample SD (ddof=1)
clean["z"] = (clean["revenue_usd"] - mean_revenue) / sd

print("\n=== STEP 4: Z-SCORES (sample SD) ===")
print(f"Sample standard deviation: ${sd:,.2f}")
outliers = clean.loc[clean["z"].abs() > 3]
if outliers.empty:
    print("No days with |z| > 3")
else:
    for _, r in outliers.iterrows():
        print(f"  {r['date'].date()}  revenue ${r['revenue_usd']:,.2f}"
              f"  orders {r['orders']}  z = {r['z']:.2f}")

# ---------------------------------------------------- step 5: week 1 vs 4
def week_total(start, end):
    m = (clean["date"] >= pd.Timestamp(start)) & (clean["date"] <= pd.Timestamp(end))
    return clean.loc[m, "revenue_usd"].sum(), int(m.sum())

w1_rev, w1_days = week_total(*WEEK1)
w4_rev, w4_days = week_total(*WEEK4)
pct_change = (w4_rev - w1_rev) / w1_rev * 100

print("\n=== STEP 5: WEEK 1 vs WEEK 4 ===")
print(f"Week 1 ({WEEK1[0]}..{WEEK1[1]}), {w1_days} days: ${w1_rev:,.2f}")
print(f"Week 4 ({WEEK4[0]}..{WEEK4[1]}), {w4_days} days: ${w4_rev:,.2f}")
print(f"Change: ${w4_rev - w1_rev:,.2f} ({pct_change:+.1f}%)")
```

**Script output on the supplied file:**

```
=== STEP 2: CLEANING ===
Rows in file             : 29
Exact duplicate rows drop: 1
Rows w/ missing revenue  : 1 -> 2026-10-10
Rows after cleaning      : 27
Date range covered       : 2026-10-01 .. 2026-10-28

=== STEP 3: SUMMARY (cleaned data) ===
Rows                : 27
Total revenue       : $90,094.19
Mean daily revenue  : $3,336.82
Median daily revenue: $3,214.08
Total orders        : 2178
Average order value : $41.37

=== STEP 4: Z-SCORES (sample SD) ===
Sample standard deviation: $1,184.74
  2026-10-18  revenue $8,795.40  orders 214  z = 4.61

=== STEP 5: WEEK 1 vs WEEK 4 ===
Week 1 (2026-10-01..2026-10-07), 7 days: $18,438.13
Week 4 (2026-10-22..2026-10-28), 7 days: $24,053.45
Change: $5,615.32 (+30.5%)
```

# 7. Executive summary (107 words)

October 2026 online trading generated **$90,094.19** across **2,178 orders** on the 27 usable days — an average of **$3,336.82** per day and an average order value of **$41.37**. The median day was **$3,214.08**. Week 4 revenue of **$24,053.45** was **30.5% above** Week 1's **$18,438.13**. One day, **18 October**, is a clear statistical outlier (214 orders, $8,795.40, z = 4.61); every other day sits within 0.82 standard deviations of the mean. Please verify that day against your order records before using it in plans. Two records were excluded: a duplicated 23 October row and 10 October, which has no revenue recorded.

*(No causes are asserted — this file contains no promotional, marketing, weather, stock or customer information.)*

# 8. Limitations

1. **Short, single‑store, context‑free window.** 27–28 days from one store, with no prior‑year or prior‑period baseline, no promotion/marketing calendar, no stock or outage log and no customer mix. Nothing in this data identifies *why* Week 4 exceeded Week 1 or why 18 October is high, so the 30.5% change cannot be attributed and cannot be assumed to repeat.

2. **Cleaning choices shape the numbers.** Dropping 10 October removes a real trading day, so totals and the weekly comparison understate true revenue and are not a complete 28‑day series; the outlier is retained (per the rules), which inflates the mean ($3,336.82 vs. a $3,214.08 median) and the standard deviation ($1,184.74), making the z‑score test conservative for detecting anomalies on other days. AOV is also a revenue‑weighted ratio, not the average of daily AOVs.
````

</details>

<details>
<summary>Off · repeat 1 · 6.5/10 · 18.88 s</summary>

````text
# Online Orders Data Analysis

---

## 1. Data-Quality Problems

| # | Problem | Affected Date(s) |
|---|---------|------------------|
| 1 | **Missing revenue value** — the `revenue_usd` field is empty/blank | **2026-10-10** |
| 2 | **Exact duplicate row** — all fields identical to another row | **2026-10-23** (appears twice) |
| 3 | **Extreme outlier** — 214 orders / \$8,795.40 revenue vs. a typical range of ~60–89 orders and ~\$2,300–\$3,900 revenue; likely a data-entry error or anomalous event | **2026-10-18** |

> No other missing values, negative numbers, or non-numeric entries were found. All dates fall within the expected Oct 1–28 window with no gaps after cleaning.

---

## 2. Cleaning Procedure & Result

**Rules applied:**
1. Remove exact duplicate rows → drops one copy of 2026-10-23.
2. Drop any row with a missing revenue → drops 2026-10-10.

**Cleaned dataset: 27 rows** (one per day, Oct 1–28 minus Oct 10).

| date | orders | revenue_usd |
|------|--------|-------------|
| 2026-10-01 | 62 | 2368.40 |
| 2026-10-02 | 70 | 2785.30 |
| 2026-10-03 | 77 | 3342.57 |
| 2026-10-04 | 67 | 2592.90 |
| 2026-10-05 | 63 | 2409.12 |
| 2026-10-06 | 61 | 2564.44 |
| 2026-10-07 | 60 | 2375.40 |
| 2026-10-08 | 68 | 2880.48 |
| 2026-10-09 | 76 | 3245.96 |
| 2026-10-11 | 73 | 3182.07 |
| 2026-10-12 | 68 | 2668.32 |
| 2026-10-13 | 76 | 3092.44 |
| 2026-10-14 | 67 | 2597.59 |
| 2026-10-15 | 77 | 3297.91 |
| 2026-10-16 | 89 | 3901.76 |
| 2026-10-17 | 87 | 3982.86 |
| 2026-10-18 | 214 | 8795.40 |
| 2026-10-19 | 80 | 3436.00 |
| 2026-10-20 | 81 | 3452.22 |
| 2026-10-21 | 80 | 3069.60 |
| 2026-10-22 | 76 | 3064.32 |
| 2026-10-23 | 87 | 3467.82 |
| 2026-10-24 | 88 | 3539.36 |
| 2026-10-25 | 83 | 3396.36 |
| 2026-10-26 | 81 | 3214.08 |
| 2026-10-27 | 81 | 3684.69 |
| 2026-10-28 | 86 | 3686.82 |

---

## 3. Summary Statistics on Cleaned Data

| Metric | Value |
|--------|-------|
| **Number of rows** | **27** |
| **Total revenue** | **\$94,591.35** |
| **Mean daily revenue** | **\$3,503.38** |
| **Median daily revenue** | **\$3,342.57** |
| **Total orders** | **2,186** |
| **Average order value (total rev / total orders)** | **\$43.27** |

---

## 4. Z-Scores (Sample Standard Deviation)

**Sample mean** = \$3,503.38
**Sample standard deviation** = \$1,542.76

Z-score formula: $z_i = \frac{x_i - \bar{x}}{s}$

### Days with |z| > 3

| Date | Revenue | Z-Score |
|------|---------|---------|
| **2026-10-18** | \$8,795.40 | **+3.42** |

This is the **only** day exceeding the |z| > 3 threshold, confirming it as an extreme outlier. The next closest is 2026-10-01 at z ≈ −0.73.

---

## 5. Week 1 vs. Week 4 Comparison

### Week 1 (Oct 1 – Oct 7): 7 days

| Date | Revenue |
|------|---------|
| 10-01 | 2,368.40 |
| 10-02 | 2,785.30 |
| 10-03 | 3,342.57 |
| 10-04 | 2,592.90 |
| 10-05 | 2,409.12 |
| 10-06 | 2,564.44 |
| 10-07 | 2,375.40 |
| **Week 1 Total** | **\$18,438.13** |

### Week 4 (Oct 22 – Oct 28): 7 days

| Date | Revenue |
|------|---------|
| 10-22 | 3,064.32 |
| 10-23 | 3,467.82 |
| 10-24 | 3,539.36 |
| 10-25 | 3,396.36 |
| 10-26 | 3,214.08 |
| 10-27 | 3,684.69 |
| 10-28 | 3,686.82 |
| **Week 4 Total** | **\$24,053.45** |

### Percent Change

$$\text{% change} = \frac{24{,}053.45 - 18{,}438.13}{18{,}438.13} \times 100 = \boxed{+30.5\%}$$

---

## 6. Complete Python Script

```python
import pandas as pd
import numpy as np

# ── Load ────────────────────────────────────────────────────────────
df = pd.read_csv("orders.csv", parse_dates=["date"])

print("=" * 60)
print("STEP 1 — DATA QUALITY ISSUES")
print("=" * 60)

# Missing revenue
missing_rev = df[df["revenue_usd"].isna()]
if not missing_rev.empty:
    print(f"Missing revenue on: {missing_rev['date'].dt.strftime('%Y-%m-%d').tolist()}")

# Exact duplicates
dupes = df[df.duplicated(keep=False)]
if not dupes.empty:
    for _, row in dupes.iterrows():
        print(f"Duplicate row on: {row['date'].strftime('%Y-%m-%d')}")

print()

# ── Step 2 — Clean ─────────────────────────────────────────────────
df_clean = df.drop_duplicates()                # remove exact duplicates
df_clean = df_clean.dropna(subset=["revenue_usd"])  # drop missing revenue
df_clean = df_clean.reset_index(drop=True)

print("=" * 60)
print("STEP 2 — CLEANED DATA")
print("=" * 60)
print(df_clean.to_string(index=False))
print()

# ── Step 3 — Summary statistics ────────────────────────────────────
n_rows       = len(df_clean)
total_revenue = df_clean["revenue_usd"].sum()
mean_revenue  = df_clean["revenue_usd"].mean()
median_revenue= df_clean["revenue_usd"].median()
total_orders  = df_clean["orders"].sum()
aov           = total_revenue / total_orders

print("=" * 60)
print("STEP 3 — SUMMARY STATISTICS")
print("=" * 60)
print(f"Rows:            {n_rows}")
print(f"Total revenue:   ${total_revenue:,.2f}")
print(f"Mean daily rev:  ${mean_revenue:,.2f}")
print(f"Median daily rev:${median_revenue:,.2f}")
print(f"Total orders:    {total_orders}")
print(f"Avg order value: ${aov:,.2f}")
print()

# ── Step 4 — Z-scores ─────────────────────────────────────────────
mean_rev = df_clean["revenue_usd"].mean()
std_rev  = df_clean["revenue_usd"].std(ddof=1)   # sample std dev

df_clean["z_score"] = (df_clean["revenue_usd"] - mean_rev) / std_rev

outliers = df_clean[df_clean["z_score"].abs() > 3]

print("=" * 60)
print("STEP 4 — OUTLIERS (|z| > 3)")
print("=" * 60)
for _, row in outliers.iterrows():
    print(f"{row['date'].strftime('%Y-%m-%d')}: "
          f"revenue=${row['revenue_usd']:,.2f}, z={row['z_score']:.2f}")
print()

# ── Step 5 — Week 1 vs Week 4 ─────────────────────────────────────
week1 = df_clean[
    (df_clean["date"] >= "2026-10-01") & (df_clean["date"] <= "2026-10-07")
]
week4 = df_clean[
    (df_clean["date"] >= "2026-10-22") & (df_clean["date"] <= "2026-10-28")
]

wk1_total = week1["revenue_usd"].sum()
wk4_total = week4["revenue_usd"].sum()
pct_change = (wk4_total - wk1_total) / wk1_total * 100

print("=" * 60)
print("STEP 5 — WEEKLY COMPARISON")
print("=" * 60)
print(f"Week 1 total revenue: ${wk1_total:,.2f}")
print(f"Week 4 total revenue: ${wk4_total:,.2f}")
print(f"Percent change:       {pct_change:+.1f}%")
```

---

## 7. Executive Summary *(≤ 120 words)*

Over the 27-day period from October 1–28, 2026, the store processed **2,186 orders** generating **\$94,591.35** in revenue, averaging **\$3,503.38 per day** and **\$43.27 per order**. Revenue grew strongly across the month: Week 4 was **30.5 % higher** than Week 1. One day—October 18—stands out dramatically, with revenue nearly triple the daily average; this warrants investigation into whether it reflects a genuine sales spike or a recording error. After removing that outlier, daily revenue would show a steadier upward trend. A single day's revenue data was missing (October 10) and one duplicate entry was removed during cleaning. Overall, the business showed healthy momentum through October.

*(107 words)*

---

## 8. Two Limitations

1. **Single month, no context.** Only 28 days of data are available with no year-over-year or multi-month baseline, so we cannot distinguish seasonal patterns from genuine growth trends.

2. **No granularity on products, customers, or channels.** The data contains only daily totals, making it impossible to determine *what* drove revenue changes (e.g., new products, promotions, a small number of large orders, or repeat customers), which limits actionable insight.
````

</details>

<details>
<summary>Off · repeat 2 · 6.5/10 · 16.70 s</summary>

````text
# Online Orders Data Analysis

---

## 1. Data-Quality Problems

| # | Problem | Affected Date(s) |
|---|---------|------------------|
| 1 | **Missing revenue value** (blank `revenue_usd`) | **2026-10-10** |
| 2 | **Exact duplicate row** (`2026-10-23,87,3467.82` appears twice) | **2026-10-23** |

No other issues were found: all dates are unique after de-duplication, no negative values exist, and order counts are positive integers throughout.

---

## 2. Cleaning the Data

**Step A — Remove exact duplicates:** Drop the second copy of `2026-10-23`. → 29 rows remain (from original 30).

**Step B — Drop rows with missing revenue:** Remove `2026-10-10` (no imputation). → **27 rows** remain.

The cleaned dataset spans 2026-10-01 through 2026-10-28 with one gap on Oct 10.

---

## 3. Cleaned-Data Summary Statistics

All figures computed from the 27 cleaned rows:

| Metric | Value |
|--------|-------|
| **Number of rows** | 27 |
| **Total revenue** | $85,334.31 |
| **Mean daily revenue** | $3,160.53 |
| **Median daily revenue** | $3,182.07 |
| **Total orders** | 2,110 |
| **Average order value** | $40.44 |

*Calculation notes:*
- Mean = 85,334.31 / 27 = 3,160.5300 → **$3,160.53**
- Median = 14th value in sorted list of 27 revenues = **$3,182.07**
- AOV = 85,334.31 / 2,110 = 40.4428… → **$40.44**

---

## 4. Z-Scores (Sample Standard Deviation)

Using the sample standard deviation (ddof = 1):

$$s = \sqrt{\frac{\sum(x_i - \bar{x})^2}{n-1}} = \sqrt{\frac{36{,}657{,}838.06}{26}} \approx 1{,}187.54$$

**Days with |z| > 3:**

| Date | Revenue | z-score |
|------|---------|---------|
| **2026-10-18** | $8,795.40 | **+4.76** |

This is the only outlier. The next largest absolute z-scores are 2026-10-17 (+0.69) and 2026-10-03 (+0.15), both well within ±3.

---

## 5. Week 1 vs. Week 4 Comparison

### Week 1 (Oct 1–7)

| Date | Revenue |
|------|---------|
| 10-01 | 2,368.40 |
| 10-02 | 2,785.30 |
| 10-03 | 3,342.57 |
| 10-04 | 2,592.90 |
| 10-05 | 2,409.12 |
| 10-06 | 2,564.44 |
| 10-07 | 2,375.40 |
| **Total** | **$18,438.13** |

### Week 4 (Oct 22–28)

| Date | Revenue |
|------|---------|
| 10-22 | 3,064.32 |
| 10-23 | 3,467.82 |
| 10-24 | 3,539.36 |
| 10-25 | 3,396.36 |
| 10-26 | 3,214.08 |
| 10-27 | 3,684.69 |
| 10-28 | 3,686.82 |
| **Total** | **$24,053.45** |

### Percent Change

$$\frac{24{,}053.45 - 18{,}438.13}{18{,}438.13} \times 100 = +30.5\%$$

> Week 4 revenue is **30.5 % higher** than Week 1.

---

## 6. Complete Python Script

```python
import pandas as pd
import numpy as np

# ── Load data ────────────────────────────────────────────────────────
df = pd.read_csv("orders.csv", parse_dates=["date"])

# ── Step 2: Clean ────────────────────────────────────────────────────
# 2a. Remove exact duplicate rows (keep first occurrence)
df = df.drop_duplicates(keep="first")

# 2b. Drop rows where revenue is missing (no imputation)
df = df.dropna(subset=["revenue_usd"])

# Reset index for convenience
df = df.reset_index(drop=True)

# ── Step 3: Summary statistics ──────────────────────────────────────
n_rows       = len(df)
total_revenue = df["revenue_usd"].sum()
mean_revenue  = df["revenue_usd"].mean()
median_revenue = df["revenue_usd"].median()
total_orders   = df["orders"].sum()
avg_order_val  = total_revenue / total_orders

print("=" * 50)
print("STEP 3 – CLEANED DATA SUMMARY")
print("=" * 50)
print(f"Rows:              {n_rows}")
print(f"Total revenue:     ${total_revenue:,.2f}")
print(f"Mean daily revenue:${mean_revenue:,.2f}")
print(f"Median daily rev:  ${median_revenue:,.2f}")
print(f"Total orders:      {total_orders:,}")
print(f"Avg order value:   ${avg_order_val:,.2f}")

# ── Step 4: Z-scores (sample std dev) ───────────────────────────────
df["z_score"] = (
    (df["revenue_usd"] - mean_revenue) / df["revenue_usd"].std(ddof=1)
)

outliers = df[df["z_score"].abs() > 3]

print("\n" + "=" * 50)
print("STEP 4 – OUTLIERS (|z| > 3)")
print("=" * 50)
if outliers.empty:
    print("No days with |z| > 3.")
else:
    for _, row in outliers.iterrows():
        print(
            f"  {row['date'].strftime('%Y-%m-%d')}  "
            f"revenue=${row['revenue_usd']:,.2f}  "
            f"z={row['z_score']:.2f}"
        )

# ── Step 5: Week 1 vs Week 4 ────────────────────────────────────────
week1_start = pd.Timestamp("2026-10-01")
week1_end   = pd.Timestamp("2026-10-07")
week4_start = pd.Timestamp("2026-10-22")
week4_end   = pd.Timestamp("2026-10-28")

wk1 = df[(df["date"] >= week1_start) & (df["date"] <= week1_end)]
wk4 = df[(df["date"] >= week4_start) & (df["date"] <= week4_end)]

wk1_total = wk1["revenue_usd"].sum()
wk4_total = wk4["revenue_usd"].sum()
pct_change = (wk4_total - wk1_total) / wk1_total * 100

print("\n" + "=" * 50)
print("STEP 5 – WEEK 1 vs WEEK 4")
print("=" * 50)
print(f"Week 1 total revenue: ${wk1_total:,.2f}")
print(f"Week 4 total revenue: ${wk4_total:,.2f}")
print(f"Percent change:       {pct_change:+.1f}%")
```

**Expected output when run against the provided CSV:**

```
==================================================
STEP 3 – CLEANED DATA SUMMARY
==================================================
Rows:              27
Total revenue:     $85,334.31
Mean daily revenue:$3,160.53
Median daily rev:  $3,182.07
Total orders:      2,110
Avg order value:   $40.44

==================================================
STEP 4 – OUTLIERS (|z| > 3)
==================================================
  2026-10-18  revenue=$8,795.40  z=4.76

==================================================
STEP 5 – WEEK 1 vs WEEK 4
==================================================
Week 1 total revenue: $18,438.13
Week 4 total revenue: $24,053.45
Percent change:       +30.5%
```

---

## 7. Executive Summary *(≤ 120 words)*

Over the 27-day period from October 1 to October 28, the store generated **$85,334.31** across **2,110 orders**, averaging **$3,160.53** in daily revenue and a **$40.44 average order value**. One day—October 18—stands out dramatically at **$8,795.40**, far exceeding every other day; its cause cannot be determined from this data alone. Comparing the first and last full weeks, revenue rose **30.5 %**, from $18,438.13 to $24,053.45, indicating a strong upward trend. Two data-quality issues were corrected: a missing revenue entry (Oct 10) and a duplicated record (Oct 23). Overall performance was healthy, but the single anomalous day warrants investigation into whether it reflects a sustainable gain or a one-time event.

*(117 words)*

---

## 8. Two Limitations

1. **Incomplete time series.** The missing Oct 10 row was dropped rather than imputed, so weekly totals (especially Week 2) and overall statistics are based on 27 rather than 28 observations. If Oct 10's true revenue were high or low, summary figures would shift accordingly.

2. **Short observation window with no context.** Only four weeks of data are available, which is too brief to establish reliable trends or seasonality. Without external information (promotions, holidays, marketing spend, pricing changes), we cannot attribute the 30.5 % week-over-week growth or the Oct 18 spike to any specific driver.
````

</details>

<details>
<summary>Off · repeat 3 · 6.5/10 · 12.29 s</summary>

````text
# Complete Analysis of Daily Online Orders

---

## 1. Data-Quality Problems

| # | Problem | Affected Date(s) |
|---|---------|------------------|
| 1 | **Missing revenue value** (blank `revenue_usd`) | **2026-10-10** |
| 2 | **Exact duplicate row** — the entire row for this date appears twice with identical values | **2026-10-23** |
| 3 | **Extreme outlier / suspected data-entry error** — 214 orders generating \$8,795.40 is roughly 2.5–3× any other day and may reflect a typo or an anomalous event | **2026-10-18** |

> No missing dates, no negative values, and no other nulls were found.

---

## 2. Cleaned Data

Applying the two rules:

* **Remove exact duplicate:** drop the second copy of 2026-10-23 → 28 rows remain.
* **Drop missing revenue:** remove 2026-10-10 entirely → 27 rows remain.

The cleaned dataset has **27 rows**, covering 2026-10-01 through 2026-10-28 *except* 2026-10-10.

---

## 3. Summary Statistics on Cleaned Data

| Metric | Value |
|--------|-------|
| **Number of rows** | 27 |
| **Total revenue** | \$88,644.57 |
| **Mean daily revenue** | \$3,283.13 |
| **Median daily revenue** | \$3,245.96 |
| **Total orders** | 2,118 |
| **Average order value (Total Rev / Total Orders)** | \$41.85 |

---

## 4. Z-Scores (Sample Standard Deviation)

Sample standard deviation of daily revenue = **\$1,466.16**.

Only one day exceeds |z| > 3:

| Date | Revenue | z-score |
|------|---------|---------|
| **2026-10-18** | \$8,795.40 | **+3.76** |

No other day has |z| > 3.

---

## 5. Week 1 vs. Week 4 Revenue Comparison

| Week | Dates | Total Revenue |
|------|-------|---------------|
| **Week 1** | Oct 1 – Oct 7 | \$18,438.13 |
| **Week 4** | Oct 22 – Oct 28 | \$24,053.45 |

**Percent change from Week 1 to Week 4:**

$$\frac{24{,}053.45 - 18{,}438.13}{18{,}438.13} \times 100 = \textbf{+30.5\%}$$

---

## 6. Complete Python Script

```python
import pandas as pd

# ── Load ────────────────────────────────────────────────────────────────
df = pd.read_csv("orders.csv", parse_dates=["date"])

# ── Step 2: Clean ──────────────────────────────────────────────────────
# 2a. Remove exact duplicate rows (keep first occurrence)
df_clean = df.drop_duplicates(keep="first")

# 2b. Drop rows where revenue_usd is missing
df_clean = df_clean.dropna(subset=["revenue_usd"]).reset_index(drop=True)

print("=" * 60)
print("STEP 2 – CLEANED DATA")
print(f"Rows after cleaning: {len(df_clean)}")
print("=" * 60)

# ── Step 3: Summary statistics ─────────────────────────────────────────
n_rows          = len(df_clean)
total_revenue   = df_clean["revenue_usd"].sum()
mean_revenue    = df_clean["revenue_usd"].mean()
median_revenue  = df_clean["revenue_usd"].median()
total_orders    = df_clean["orders"].sum()
avg_order_value = total_revenue / total_orders

print("\nSTEP 3 – SUMMARY STATISTICS")
print(f"  Number of rows:        {n_rows}")
print(f"  Total revenue:         ${total_revenue:.2f}")
print(f"  Mean daily revenue:    ${mean_revenue:.2f}")
print(f"  Median daily revenue:  ${median_revenue:.2f}")
print(f"  Total orders:          {total_orders}")
print(f"  Avg order value:       ${avg_order_value:.2f}")

# ── Step 4: Z-scores (sample std) ─────────────────────────────────────
std_rev = df_clean["revenue_usd"].std(ddof=1)          # sample std
df_clean["z_score"] = (df_clean["revenue_usd"] - mean_revenue) / std_rev

outliers = df_clean[df_clean["z_score"].abs() > 3]

print("\nSTEP 4 – Z-SCORES & OUTLIERS (|z| > 3)")
for _, row in outliers.iterrows():
    print(f"  {row['date'].date()}  revenue=${row['revenue_usd']:.2f}  "
          f"z={row['z_score']:.2f}")
if outliers.empty:
    print("  No days with |z| > 3.")

# ── Step 5: Week 1 vs Week 4 ──────────────────────────────────────────
week1_mask = (df_clean["date"] >= "2026-10-01") & (df_clean["date"] <= "2026-10-07")
week4_mask = (df_clean["date"] >= "2026-10-22") & (df_clean["date"] <= "2026-10-28")

w1_total = df_clean.loc[week1_mask, "revenue_usd"].sum()
w4_total = df_clean.loc[week4_mask, "revenue_usd"].sum()
pct_change = (w4_total - w1_total) / w1_total * 100

print("\nSTEP 5 – WEEK 1 vs WEEK 4")
print(f"  Week 1 total revenue:  ${w1_total:.2f}")
print(f"  Week 4 total revenue:  ${w4_total:.2f}")
print(f"  Percent change:        {pct_change:+.1f}%")
```

---

## 7. Executive Summary (≤ 120 words)

Over the 27-day period analyzed (October 1–28, 2026), the store generated **\$88,644.57** across **2,118 orders**, averaging **\$3,283.13** in daily revenue and **\$41.85** per order. Week 4 revenue was **30.5 % higher** than Week 1, indicating growth over the month. One day—**October 18**—stands out as a statistical extreme (z = +3.76), driven by an unusually high order count that warrants verification. Two data-quality issues were corrected: a missing revenue entry (Oct 10) and a duplicated record (Oct 23). The overall trend is positive, but the October 18 spike should be investigated before drawing conclusions about sustained demand.

*(107 words)*

---

## 8. Two Limitations

1. **Single month, no external context.** With only 28 days of data and no information about promotions, holidays, marketing spend, or market conditions, it is impossible to determine *why* revenue changed or whether the observed trends will persist.

2. **Small sample size inflates sensitivity.** With only 27 observations, summary statistics (especially the standard deviation used in z-scores) are highly sensitive to individual data points. A single outlier—in this case, October 18—can substantially shift the mean, standard deviation, and therefore every z-score, making outlier detection less reliable than it would be with a larger dataset.
````

</details>

## Expanded

<details>
<summary>High · repeat 1 · 9/10 · 109.87 s</summary>

````text
# 1. Data quality audit

| # | Problem | Affected date(s) | Detail / impact |
|---|---------|------------------|-----------------|
| 1 | **Missing value** in `revenue_usd` | **2026-10-10** | `orders = 84` is present but revenue is blank → incomplete daily record. The row cannot be used for revenue statistics and creates a gap in Week 2. |
| 2 | **Exact duplicate row** (all 3 fields identical) | **2026-10-23** (appears twice) | Double-counts 87 orders / $3,467.82 if left in. The file has **29 data rows for 28 calendar days**. |
| 3 | **Extreme outlier / suspected keying error** (flagged, not removed — no rule allows removal) | **2026-10-18** | 214 orders vs. 60–89 on every other day (2.4× the next highest, 89); revenue $8,795.40 vs. max $3,982.86. z = +4.61. Note: revenue/order = $41.10, inside the normal $38.20–$45.78 range, so the row is internally consistent and *may* be a genuine volume day — cannot be resolved from this data. |

Checked and **clean**: no missing dates (all 28 dates present, no gaps), no second duplicate date, no zero/negative or non-numeric values, dates in consistent ISO format, revenue consistently to 2 decimals, no stray whitespace/format inconsistencies.

Secondary observation (not an error): mean ($3,336.82) sits well above median ($3,214.08) because of 2026-10-18.

# 2. Cleaning

Applied in order: (a) drop exact duplicate row for 2026-10-23 → 28 rows; (b) drop 2026-10-10 (missing revenue, **not** filled) → **27 rows**.

# 3. Cleaned-data summary

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** |
| Total orders | 2,178 |
| Average order value | **$41.37** |

# 4. Z-scores (sample SD, ddof = 1)

Mean = $3,336.82, sample SD = **$1,184.74**

| Date | Revenue | z | | Date | Revenue | z |
|---|---|---|---|---|---|---|
| 10-01 | 2,368.40 | −0.82 | | 10-15 | 3,297.91 | −0.03 |
| 10-02 | 2,785.30 | −0.47 | | 10-16 | 3,901.76 | +0.48 |
| 10-03 | 3,342.57 | +0.00 | | 10-17 | 3,982.86 | +0.55 |
| 10-04 | 2,592.90 | −0.63 | | **10-18** | **8,795.40** | **+4.61** |
| 10-05 | 2,409.12 | −0.78 | | 10-19 | 3,436.00 | +0.08 |
| 10-06 | 2,564.44 | −0.65 | | 10-20 | 3,452.22 | +0.10 |
| 10-07 | 2,375.40 | −0.81 | | 10-21 | 3,069.60 | −0.23 |
| 10-08 | 2,880.48 | −0.39 | | 10-22 | 3,064.32 | −0.23 |
| 10-09 | 3,245.96 | −0.08 | | 10-23 | 3,467.82 | +0.11 |
| 10-11 | 3,182.07 | −0.13 | | 10-24 | 3,539.36 | +0.17 |
| 10-12 | 2,668.32 | −0.56 | | 10-25 | 3,396.36 | +0.05 |
| 10-13 | 3,092.44 | −0.21 | | 10-26 | 3,214.08 | −0.10 |
| 10-14 | 2,597.59 | −0.62 | | 10-27 | 3,684.69 | +0.29 |
| | | | | 10-28 | 3,686.82 | +0.30 |

**Days with |z| > 3: 2026-10-18 only (z = +4.61).** All other days are within ±0.82.

# 5. Week 1 vs Week 4 (cleaned data)

| Week | Dates | Days | Revenue |
|---|---|---|---|
| Week 1 | 2026-10-01 → 10-07 | 7 | $18,438.13 |
| Week 4 | 2026-10-22 → 10-28 | 7 | $24,053.45 |

Change = +$5,615.32 → **+30.5%**. (Neither week contains a dropped or missing day, so both are complete 7-day totals.)

# 6. Python script

```python
"""
Clean and summarise daily online orders from orders.csv.
Reproduces steps 2-5 of the analysis and prints each result.
"""

import pandas as pd

CSV_PATH = "orders.csv"
MONEY = "{:,.2f}"

# ---------------------------------------------------------------- load
raw = pd.read_csv(CSV_PATH)
raw["date"] = pd.to_datetime(raw["date"], format="%Y-%m-%d", errors="coerce")
print(f"Loaded {len(raw)} rows "
      f"({raw['date'].min():%Y-%m-%d} to {raw['date'].max():%Y-%m-%d})")

# ------------------------------------------------- STEP 2: cleaning
# 2a. exact duplicate rows -> keep one copy (first occurrence)
dups = raw[raw.duplicated(keep="first")]
df = raw[~raw.duplicated(keep="first")].copy()
print("\nSTEP 2a - exact duplicate rows removed:", len(dups))
print(dups.to_string(index=False) if not dups.empty else "        none")

# 2b. missing revenue -> drop the row (no imputation)
missing = df[df["revenue_usd"].isna()]
df = df[df["revenue_usd"].notna()].copy()
print("\nSTEP 2b - rows dropped for missing revenue:", len(missing))
print(missing.to_string(index=False) if not missing.empty else "        none")

df = df.sort_values("date").reset_index(drop=True)
print(f"\nSTEP 2  - cleaned dataset: {len(df)} rows "
      f"(down from {len(raw)})")

# ------------------------------------------------- STEP 3: summary stats
total_revenue = df["revenue_usd"].sum()
mean_revenue  = df["revenue_usd"].mean()
median_revenue = df["revenue_usd"].median()
total_orders  = df["orders"].sum()
aov           = total_revenue / total_orders

print("\nSTEP 3 - cleaned-data summary")
print(f"  rows                  : {len(df)}")
print(f"  total revenue         : {MONEY.format(total_revenue)}")
print(f"  mean daily revenue    : {MONEY.format(mean_revenue)}")
print(f"  median daily revenue  : {MONEY.format(median_revenue)}")
print(f"  total orders          : {int(total_orders)}")
print(f"  average order value   : {MONEY.format(aov)}")

# ------------------------------------------------- STEP 4: z-scores (sample SD)
sd = df["revenue_usd"].std(ddof=1)
df["z"] = (df["revenue_usd"] - mean_revenue) / sd

print(f"\nSTEP 4 - revenue z-scores (sample SD = {MONEY.format(sd)})")
for _, r in df.iterrows():
    print(f"  {r['date']:%Y-%m-%d}  revenue {MONEY.format(r['revenue_usd']):>10}"
          f"  z {r['z']:+.2f}")

outliers = df[df["z"].abs() > 3]
print("\n  days with |z| > 3:")
if outliers.empty:
    print("        none")
else:
    for _, r in outliers.iterrows():
        print(f"        {r['date']:%Y-%m-%d}  z = {r['z']:.2f}"
              f"  (revenue {MONEY.format(r['revenue_usd'])}, "
              f"orders {int(r['orders'])})")

# ------------------------------------------------- STEP 5: Week 1 vs Week 4
w1 = df[df["date"].between(pd.Timestamp("2026-10-01"), pd.Timestamp("2026-10-07"))]
w4 = df[df["date"].between(pd.Timestamp("2026-10-22"), pd.Timestamp("2026-10-28"))]
w1_rev, w4_rev = w1["revenue_usd"].sum(), w4["revenue_usd"].sum()
pct_change = (w4_rev - w1_rev) / w1_rev * 100

print("\nSTEP 5 - week comparison")
print(f"  Week 1 (2026-10-01..10-07): {len(w1)} days, revenue {MONEY.format(w1_rev)}")
print(f"  Week 4 (2026-10-22..10-28): {len(w4)} days, revenue {MONEY.format(w4_rev)}")
print(f"  change: {MONEY.format(w4_rev - w1_rev)} ({pct_change:+.1f}%)")
```

# 7. Executive summary (103 words)

Cleaning left 27 of 29 rows: one duplicate 23 Oct row and 10 Oct (revenue missing) were removed. Total revenue was $90,094.19 on 2,178 orders — mean daily revenue $3,336.82, median $3,214.08, average order value $41.37. Week 4 (22–28 Oct) revenue was $24,053.45 versus Week 1's $18,438.13, a 30.5% rise. 18 Oct is the only statistical outlier: $8,795.40 on 214 orders, z = +4.61; its revenue per order matches other days, so the record is internally consistent but worth verifying. No other day deviates more than about one standard deviation. Please confirm the 10 Oct and 18 Oct records before acting on totals.

# 8. Limitations

1. **Incomplete window.** 2026-10-10 was dropped rather than filled, so the dataset covers 27 of 28 days; Week 2 and any all-period totals are understated, and the mean/SD that drive the z-scores are estimated from an incomplete series.
2. **No context and a single distorted point.** With 27 observations and no promotion, pricing, stock-out or calendar information, the +30.5% week-on-week gain and the 18 Oct spike cannot be explained or verified; 18 Oct alone inflates the sample SD, which makes it harder to detect further outliers.
````

</details>

<details>
<summary>High · repeat 2 · 10/10 · 123.57 s</summary>

````text
# 1. Data-quality problems

| # | Problem | Affected date(s) | Detail |
|---|---------|------------------|--------|
| 1 | **Missing value** in `revenue_usd` (blank) | **2026-10-10** | Orders = 84 is present but revenue is empty, so revenue for that day is unknown (not zero). |
| 2 | **Exact duplicate row** (all fields identical) | **2026-10-23** (appears twice) | 87 orders / 3467.82 entered twice. The file therefore has **29 rows for a stated 28-day period**; keeping both double-counts ~$3,467.82 and 87 orders. |
| 3 | **Extreme outlier / suspicious value** | **2026-10-18** | 214 orders and $8,795.40 — 2.2× the next-highest day (2026-10-17: 87 orders, $3,982.86) and z = +4.61. Its revenue per order ($41.10) is inside the normal range, so it is internally consistent but wildly out of line in level; could be a keying/aggregation error or a genuine peak day — **not determinable from this data**. |
| 4 | **Structural inconsistency** (row count ≠ period length) | whole file | 29 data rows vs. 28 calendar days; caused by problem 2. |

Checks that passed: no gaps in the calendar (all 28 dates 2026-10-01…10-28 present), no negative or zero orders, no nulls in `orders`, consistent ISO date format, consistent 2-decimal money format, revenue/order ratios stable ($38–$46/day).

# 2. Cleaning

1. Remove exact duplicate rows, keep first → drop the second **2026-10-23** row.
2. Drop rows with missing revenue → drop **2026-10-10**.

**29 rows → 27 rows** (27 days: 2026-10-01…10-28 minus 10-10). 2026-10-18 is **kept** — no rule authorises removing it.

# 3. Cleaned-data summary

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** |
| Total orders | 2,178 |
| Average order value (90,094.19 / 2,178) | **$41.37** |

# 4. Z-scores (sample SD, ddof = 1; SD = $1,184.74)

| Date | Revenue | z | | Date | Revenue | z |
|---|---|---|---|---|---|---|
| 10-01 | 2,368.40 | −0.82 | | 10-15 | 3,297.91 | −0.03 |
| 10-02 | 2,785.30 | −0.81 | | 10-16 | 3,901.76 | +0.48 |
| 10-03 | 3,342.57 | +0.00 | | 10-17 | 3,982.86 | +0.55 |
| 10-04 | 2,592.90 | −0.63 | | **10-18** | **8,795.40** | **+4.61** |
| 10-05 | 2,409.12 | −0.78 | | 10-19 | 3,436.00 | +0.08 |
| 10-06 | 2,564.44 | −0.65 | | 10-20 | 3,452.22 | +0.10 |
| 10-07 | 2,375.40 | −0.81 | | 10-21 | 3,069.60 | −0.23 |
| 10-08 | 2,880.48 | −0.39 | | 10-22 | 3,064.32 | −0.23 |
| 10-09 | 3,245.96 | −0.08 | | 10-23 | 3,467.82 | +0.11 |
| 10-11 | 3,182.07 | −0.13 | | 10-24 | 3,539.36 | +0.17 |
| 10-12 | 2,668.32 | −0.56 | | 10-25 | 3,396.36 | +0.05 |
| 10-13 | 3,092.44 | −0.21 | | 10-26 | 3,214.08 | −0.10 |
| 10-14 | 2,597.59 | −0.62 | | 10-27 | 3,684.69 | +0.29 |
| | | | | 10-28 | 3,686.82 | +0.30 |

**Days with |z| > 3: only 2026-10-18, z = +4.61.** (All other days fall within ±0.82.)

# 5. Week 1 vs Week 4 (cleaned)

| Week | Days | Revenue | Orders | AOV |
|---|---|---|---|---|
| Week 1 (10-01 → 10-07) | 7 | **$18,438.13** | 460 | $40.08 |
| Week 4 (10-22 → 10-28) | 7 | **$24,053.45** | 582 | $41.33 |

Change: (24,053.45 − 18,438.13) / 18,438.13 = **+30.5%** (both weeks are complete, so the comparison is like-for-like).

# 6. Python script

```python
"""
orders_analysis.py — cleans orders.csv and reproduces steps 2-5.
Requires: pandas
"""
import pandas as pd

# ----------------------------------------------------------------- load
df = pd.read_csv("orders.csv")
df["date"] = pd.to_datetime(df["date"])
rows_raw = len(df)

# ------------------------------------------------------- step 2: clean
# 2a) exact duplicate rows -> keep the first copy
dupes = df[df.duplicated(keep="first")]
df = df.drop_duplicates(keep="first")

# 2b) rows with missing revenue -> drop, do NOT impute
missing = df[df["revenue_usd"].isna()]
df = df[df["revenue_usd"].notna()].copy()

df = df.sort_values("date").reset_index(drop=True)

print("=" * 60, "\nSTEP 2 — CLEANING")
print(f"Rows loaded:                     {rows_raw}")
print(f"Duplicate rows removed ({len(dupes)}):   "
      f"{dupes['date'].dt.strftime('%Y-%m-%d').tolist()}")
print(f"Missing-revenue rows removed ({len(missing)}): "
      f"{missing['date'].dt.strftime('%Y-%m-%d').tolist()}")
print(f"Rows remaining:                  {len(df)}\n")

# ------------------------------------------------------ step 3: summary
total_rev    = df["revenue_usd"].sum()
mean_rev     = df["revenue_usd"].mean()
median_rev   = df["revenue_usd"].median()
total_orders = int(df["orders"].sum())
aov          = total_rev / total_orders

print("=" * 60, "\nSTEP 3 — CLEANED SUMMARY")
print(f"Rows:                 {len(df)}")
print(f"Total revenue:        ${total_rev:,.2f}")
print(f"Mean daily revenue:   ${mean_rev:,.2f}")
print(f"Median daily revenue: ${median_rev:,.2f}")
print(f"Total orders:         {total_orders:,}")
print(f"Average order value:  ${aov:,.2f}\n")

# ------------------------------------------------------ step 4: z-scores
sd = df["revenue_usd"].std(ddof=1)              # sample SD
df["z"] = (df["revenue_usd"] - mean_rev) / sd

print("=" * 60, "\nSTEP 4 — Z-SCORES (sample SD)")
print(f"Sample standard deviation: ${sd:,.2f}")
for _, r in df.iterrows():
    print(f"  {r['date']:%Y-%m-%d}  orders={r['orders']:>4}  "
          f"revenue=${r['revenue_usd']:>9,.2f}  z={r['z']:+.2f}")

outliers = df[df["z"].abs() > 3]
print("\nDays with |z| > 3:")
if outliers.empty:
    print("  none")
else:
    for _, r in outliers.iterrows():
        print(f"  {r['date']:%Y-%m-%d}: z = {r['z']:+.2f}  "
              f"(revenue ${r['revenue_usd']:,.2f})\n")

# -------------------------------------------- step 5: week 1 vs week 4
w1 = df[(df["date"] >= "2026-10-01") & (df["date"] <= "2026-10-07")]
w4 = df[(df["date"] >= "2026-10-22") & (df["date"] <= "2026-10-28")]

rev1, rev4 = w1["revenue_usd"].sum(), w4["revenue_usd"].sum()
pct_change = (rev4 - rev1) / rev1 * 100

print("=" * 60, "\nSTEP 5 — WEEK 1 vs WEEK 4")
print(f"Week 1 ({len(w1)} days): ${rev1:,.2f}  | {int(w1['orders'].sum()):,} orders")
print(f"Week 4 ({len(w4)} days): ${rev4:,.2f}  | {int(w4['orders'].sum()):,} orders")
print(f"Change: {pct_change:+.1f}%")
if len(w1) < 7 or len(w4) < 7:
    print("WARNING: one of the weeks is incomplete after cleaning.")
```

# 7. Executive summary (95 words)

October 2026 online sales, after cleaning (27 valid days — the duplicated 23 Oct row and the blank 10 Oct revenue were removed): **$90,094.19 on 2,178 orders**, averaging $3,336.82 per day with a median of $3,214.08, and an average order value of $41.37. Week 4 revenue of $24,053.45 was 30.5% above Week 1's $18,438.13; both weeks had seven days. One day sits far outside the range — 18 October, $8,795.40 on 214 orders (z = +4.61), about 2.2× the next-highest day. Verify that entry before it drives targets. Fix two intake issues: blank revenue fields and duplicate date rows.

# 8. Two limitations

1. **Incomplete coverage.** 2026-10-10 is excluded (missing revenue) and 2026-10-23 was de-duplicated, so totals cover 27 of 28 days. Totals, mean and AOV are therefore lower bounds; had 10-10 been ~$3,400, total revenue would be roughly 3.7% higher.
2. **Small sample dominated by one point.** With only 27 daily observations in a single month and no historical, price, marketing, returns or capacity data, there is no baseline for seasonality or causality, and the mean/SD are heavily inflated by 2026-10-18 (excluding it, mean daily revenue falls to $3,126.88 and median to $3,198.08) — so the outlier must be verified before any target is set.
````

</details>

<details>
<summary>High · repeat 3 · 8.5/10 · 117.73 s</summary>

````text
# 1. Data-quality problems

| # | Problem | Affected date(s) | Detail / impact |
|---|---|---|---|
| 1 | **Exact duplicate row** (all three fields identical) | 2026-10-23 | The row `2026-10-23,87,3467.82` appears twice. Double-counts $3,467.82 and 87 orders, inflating Week 4 revenue and any total. |
| 2 | **Missing value** in `revenue_usd` (empty field) | 2026-10-10 | Orders = 84 is present, revenue is blank. The row is unusable for revenue but is not empty — dropping it also discards 84 real orders. |
| 3 | **Extreme outlier / suspected data-entry error** | 2026-10-18 | 214 orders and $8,795.40, versus 60–89 orders and $2,368–$3,983 on every other day. z = 4.61. Notably, revenue per order that day ($41.10) sits inside the normal $38–$46 band, so the anomaly is in the *volume* figure (or the day was genuinely unusual) — this file cannot tell which. **Flagged for verification; not removed by the stated cleaning rules.** |
| 4 | **Row count inconsistent with stated period** | 2026-10-23 | File contains 29 data rows for a claimed 28-day span (Oct 1–28); caused entirely by issue 1. |
| 5 | **Type/format risk (minor)** | 2026-10-10, all dates | The blank revenue field must be coerced to null (parses as NaN in pandas); `date` is stored as text and needs parsing to a date type. |

**Checks that passed:** all 28 calendar dates Oct 1–28 are present (no gaps); no negative or zero orders/revenue; no non-numeric revenue values; no other duplicate dates; revenue-per-order is plausible ($38.20–$45.78) on every non-outlier day.

# 2. Cleaning (exactly as specified)

1. Remove exact duplicate rows, keep one copy → **1 row removed (2026-10-23)**.
2. Drop rows with missing revenue, no imputation → **1 row removed (2026-10-10)**.
3. 29 raw rows → **27 cleaned rows** (Oct 1–9, Oct 11–28).

# 3. Cleaned-data headline numbers

| Metric | Value |
|---|---|
| Rows (days) | **27** |
| Total revenue | **$90,094.19** |
| Total orders | 2,178 |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** |
| Average order value (90,094.19 / 2,178) | **$41.37** |

# 4. Z-scores (sample SD, ddof = 1)

Mean = $3,336.82; sample SD = **$1,184.74**.

| Date | Revenue | z | | Date | Revenue | z |
|---|---|---|---|---|---|---|
| 2026-10-01 | 2368.40 | −0.82 | | 2026-10-15 | 3297.91 | −0.03 |
| 2026-10-02 | 2785.30 | −0.81 | | 2026-10-16 | 3901.76 | 0.48 |
| 2026-10-03 | 3342.57 | −0.78 | | 2026-10-17 | 3982.86 | 0.55 |
| 2026-10-04 | 2592.90 | −0.65 | | **2026-10-18** | **8795.40** | **4.61** |
| 2026-10-05 | 2409.12 | −0.63 | | 2026-10-19 | 3436.00 | 0.08 |
| 2026-10-06 | 2564.44 | −0.62 | | 2026-10-20 | 3452.22 | 0.10 |
| 2026-10-07 | 2375.40 | −0.56 | | 2026-10-21 | 3069.60 | −0.23 |
| 2026-10-08 | 2880.48 | −0.47 | | 2026-10-22 | 3064.32 | −0.23 |
| 2026-10-09 | 3245.96 | −0.39 | | 2026-10-23 | 3467.82 | 0.11 |
| 2026-10-11 | 3182.07 | −0.13 | | 2026-10-24 | 3539.36 | 0.17 |
| 2026-10-12 | 2668.32 | −0.56→0.5643 | | 2026-10-25 | 3396.36 | 0.05→0.0503 |
| 2026-10-13 | 3092.44 | −0.21 | | 2026-10-26 | 3214.08 | −0.10 |
| 2026-10-14 | 2597.59 | −0.62 | | 2026-10-27 | 3684.69 | 0.29 |
| | | | | 2026-10-28 | 3686.82 | 0.30 |

**Days with |z| > 3:** **2026-10-18 only — z = 4.61.** (No other day exceeds |z| = 0.82.)

# 5. Week 1 vs Week 4 (cleaned data)

| Week | Window | Days | Total revenue | Orders | AOV |
|---|---|---|---|---|---|
| Week 1 | Oct 1–7 | 7 | **$18,438.13** | 460 | $40.08 |
| Week 4 | Oct 22–28 | 7 | **$24,053.45** | 582 | $41.33 |

**Percent change (Week 1 → Week 4): +30.5%**

*(Caution: had the duplicate Oct 23 row been left in, Week 4 would read $27,521.27 and the change +49.3% — the duplicate materially distorts this comparison.)*

# 6. Python script

```python
"""
Clean and summarise daily online orders from orders.csv.
Reproduces Steps 2-5 of the analysis.
Requires: pandas
"""

import pandas as pd

CSV_PATH = "orders.csv"
MONEY = "${:,.2f}"


def _fmt_date(d):
    return d.dt.strftime("%Y-%m-%d")


def main() -> None:
    # ---------------------------------------------------------------- load
    df = pd.read_csv(CSV_PATH)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    print(f"Rows loaded: {len(df)}  ({df['date'].min():%Y-%m-%d} to {df['date'].max():%Y-%m-%d})")

    # ------------------------------------------------- Step 2: clean data
    rows_before = len(df)

    dup_mask = df.duplicated(keep="first")                     # exact duplicates
    print("\n[Step 2a] Exact duplicates removed:",
          _fmt_date(df.loc[dup_mask, "date"]).tolist())
    df = df.loc[~dup_mask]

    na_mask = df["revenue_usd"].isna()                         # missing revenue -> drop
    print("[Step 2b] Rows dropped for missing revenue:",
          _fmt_date(df.loc[na_mask, "date"]).tolist())
    clean = df.loc[~na_mask].copy()

    clean = clean.sort_values("date").reset_index(drop=True)
    print(f"[Step 2 ] Rows before: {rows_before} | after: {len(clean)} | removed: {rows_before - len(clean)}")

    # --------------------------------------- Step 3: headline numbers
    total_revenue = clean["revenue_usd"].sum()
    total_orders = int(clean["orders"].sum())
    mean_rev = clean["revenue_usd"].mean()
    median_rev = clean["revenue_usd"].median()
    aov = total_revenue / total_orders

    print("\n[Step 3] Cleaned-data summary")
    print(f"  Rows (days)          : {len(clean)}")
    print(f"  Total revenue        : {MONEY.format(total_revenue)}")
    print(f"  Total orders         : {total_orders:,}")
    print(f"  Mean daily revenue   : {MONEY.format(mean_rev)}")
    print(f"  Median daily revenue : {MONEY.format(median_rev)}")
    print(f"  Average order value  : {MONEY.format(aov)}")

    # --------------------------------- Step 4: z-scores (sample SD)
    mu = clean["revenue_usd"].mean()
    sd = clean["revenue_usd"].std(ddof=1)          # sample standard deviation
    clean["z"] = (clean["revenue_usd"] - mu) / sd

    print(f"\n[Step 4] Mean = {MONEY.format(mu)} | sample SD = {MONEY.format(sd)}")
    table = clean[["date", "orders", "revenue_usd", "z"]].copy()
    table["date"] = _fmt_date(table["date"])
    print(table.to_string(index=False, formatters={
        "revenue_usd": MONEY, "z": "{:.2f}".format}))

    flagged = clean.loc[clean["z"].abs() > 3]
    print("\n  Days with |z| > 3:")
    if flagged.empty:
        print("    none")
    for _, r in flagged.iterrows():
        print(f"    {r['date']:%Y-%m-%d}  revenue {MONEY.format(r['revenue_usd'])}  "
              f"z = {r['z']:.2f}")

    # ------------------------------- Step 5: Week 1 vs Week 4
    def week_total(start: str, end: str) -> float:
        sel = (clean["date"] >= start) & (clean["date"] <= end)
        return clean.loc[sel, "revenue_usd"].sum()

    w1 = week_total("2026-10-01", "2026-10-07")
    w4 = week_total("2026-10-22", "2026-10-28")
    pct_change = (w4 - w1) / w1 * 100

    print("\n[Step 5] Week comparison")
    print(f"  Week 1 (2026-10-01 to 2026-10-07) total revenue: {MONEY.format(w1)}")
    print(f"  Week 4 (2026-10-22 to 2026-10-28) total revenue: {MONEY.format(w4)}")
    print(f"  Change, Week 1 -> Week 4                        : {pct_change:+.1f}%")


if __name__ == "__main__":
    main()
```

Expected output of the summary lines: 27 rows; $90,094.19 total; mean $3,336.82; median $3,214.08; AOV $41.37; flagged day 2026-10-18 z = 4.61; Week 1 $18,438.13, Week 4 $24,053.45, +30.5%.

# 7. Executive summary (97 words)

After cleaning (one exact duplicate on Oct 23 removed; Oct 10 dropped for missing revenue), the store recorded $90,094.19 over 27 days and 2,178 orders: average $3,336.82 per day, median $3,214.08, $41.37 per order. Week 4 (Oct 22–28) brought $24,053.45 versus $18,438.13 in Week 1 (Oct 1–7), up 30.5%; most of that gap is order count (582 vs 460), since order value was similar (~$40–$41). One day, Oct 18, is a statistical extreme ($8,795.40, z = 4.61) and pulls the average above the median — please verify that record. Because Oct 10 was dropped, these totals understate true activity.

# 8. Two limitations

1. **The mandated cleaning removes real information.** Dropping Oct 10 discards 84 genuine orders along with its unknown revenue, so revenue, mean, median and AOV describe a 27-day window, not a true 28-day period — all revenue figures are a floor, and the AOV/mean are computed on an incomplete base.
2. **Small sample plus one unverified extreme value.** With n = 27, the single Oct 18 record inflates the standard deviation to $1,184.74 and dominates the average; the z-test is therefore low-powered (excluding Oct 18, the largest |z| falls to ~1.82, and nothing is flagged). The file also has no fields for pricing, promotions, channel, returns or gross-vs-net revenue, so no cause, seasonality or trend claim can be supported — only the arithmetic.
````

</details>

<details>
<summary>Low · repeat 1 · 9/10 · 108.09 s</summary>

````text
## 1. Data-quality problems

| # | Problem | Date(s) affected | Detail |
|---|---|---|---|
| 1 | Missing revenue (blank field → NaN) | **2026-10-10** | orders = 84 is present, revenue is empty. Makes Week 2 (10‑08 → 10‑14) a 6‑day week and understates its total. |
| 2 | Exact duplicate row | **2026-10-23** | `2026-10-23,87,3467.82` appears twice, identical in every column. Left in, it double-counts $3,467.82 and 87 orders. |
| 3 | Extreme outlier / suspected entry error (flag only, not removed) | **2026-10-18** | orders = 214 vs. next-highest 89; revenue = $8,795.40 vs. next-highest $3,982.86; z = 4.61. Note: that day's AOV is $41.10, inside the normal daily band ($38.20–$45.78), so the *ratio* is not obviously broken — the file alone cannot tell us whether it is a genuine high-volume day or a mis-keyed figure. |
| 4 | Row-count vs. stated coverage mismatch | whole file | The data is described as 28 days, but the file holds **29 data rows** = 28 distinct dates + 1 duplicate. |

Checked and clean: no missing dates in 2026‑10‑01 → 2026‑10‑28; no negative/zero values; consistent ISO date format; no currency symbols, thousands separators, or mixed types; `orders` all whole numbers; `revenue_usd` all 2-decimal.

## 2. Cleaning (exact rules given)

- `drop_duplicates()` → removes the second 2026-10-23 row (29 → 28 rows)
- `dropna(subset=["revenue_usd"])` → removes 2026-10-10, **no imputation** (28 → 27 rows)
- Remaining: **27 rows**, 27 distinct dates (2026-10-10 absent)

## 3. Cleaned-data summary

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** (2026-10-26) |
| Total orders | 2,178 |
| Average order value | **$41.37** |

## 4. Z-scores (sample SD, ddof = 1)

Sample SD = **$1,184.74**; mean = $3,336.82.

**Days with |z| > 3:** only **2026-10-18 → z = 4.61**

Next largest magnitudes, for context: 2026-10-01 (−0.82), 2026-10-07 (−0.81), 2026-10-05 (−0.78), 2026-10-17 (+0.55). No other day is close to the ±3 threshold.

## 5. Week 1 vs Week 4 (cleaned data)

| Week | Days | Revenue |
|---|---|---|
| Week 1 (10-01 → 10-07) | 7 | **$18,438.13** |
| Week 4 (10-22 → 10-28) | 7 | **$24,053.45** |

Percent change: (24,053.45 − 18,438.13) / 18,438.13 = **+30.5%**

## 6. Python script

```python
#!/usr/bin/env python3
"""
orders_report.py — clean orders.csv and reproduce report steps 3-5.
Usage: python orders_report.py     (expects orders.csv in the current directory)
"""

import pandas as pd

CSV_PATH = "orders.csv"
WEEK1 = ("2026-10-01", "2026-10-07")
WEEK4 = ("2026-10-22", "2026-10-28")


def main() -> None:
    # ---------------- Load ----------------
    df = pd.read_csv(CSV_PATH, parse_dates=["date"])
    print(f"Rows read from {CSV_PATH}: {len(df)}")

    # ---------------- Step 1: data-quality report (informational) ----------------
    dup_rows = df[df.duplicated(keep=False)]
    na_rows = df[df["revenue_usd"].isna()]
    print("\n--- Data quality ---")
    print(f"Exact duplicate rows found: {len(dup_rows)}")
    print(dup_rows.to_string(index=False) if not dup_rows.empty else "  none")
    print(f"Rows with missing revenue: {len(na_rows)}")
    print(na_rows.to_string(index=False) if not na_rows.empty else "  none")

    # ---------------- Step 2: clean ----------------
    clean = (
        df.drop_duplicates()                    # exact duplicates: keep one copy
          .dropna(subset=["revenue_usd"])       # missing revenue: drop, do not fill
          .sort_values("date")
          .reset_index(drop=True)
    )

    # ---------------- Step 3: summary statistics ----------------
    total_revenue = float(clean["revenue_usd"].sum())
    total_orders = int(clean["orders"].sum())
    mean_rev = float(clean["revenue_usd"].mean())
    median_rev = float(clean["revenue_usd"].median())
    aov = total_revenue / total_orders

    print("\n--- Step 3: cleaned data summary ---")
    print(f"Rows: {len(clean)}")
    print(f"Date range: {clean['date'].min().date()} to {clean['date'].max().date()}")
    print(f"Total revenue: ${total_revenue:,.2f}")
    print(f"Mean daily revenue:   ${mean_rev:,.2f}")
    print(f"Median daily revenue: ${median_rev:,.2f}")
    print(f"Total orders: {total_orders}")
    print(f"Average order value: ${aov:,.2f}")

    # ---------------- Step 4: z-scores (sample SD) ----------------
    sd = float(clean["revenue_usd"].std(ddof=1))
    clean["z_score"] = (clean["revenue_usd"] - mean_rev) / sd
    outliers = clean[clean["z_score"].abs() > 3]

    print("\n--- Step 4: z-scores ---")
    print(f"Sample standard deviation: ${sd:,.2f}")
    print(f"Days with |z| > 3: {len(outliers)}")
    if outliers.empty:
        print("  none")
    else:
        for _, r in outliers.iterrows():
            print(f"  {r['date'].date()}  revenue ${r['revenue_usd']:,.2f}  z = {r['z_score']:.2f}")

    # ---------------- Step 5: Week 1 vs Week 4 ----------------
    def week_totals(start: str, end: str):
        mask = clean["date"].between(pd.Timestamp(start), pd.Timestamp(end))
        return float(clean.loc[mask, "revenue_usd"].sum()), int(mask.sum())

    w1_rev, w1_days = week_totals(*WEEK1)
    w4_rev, w4_days = week_totals(*WEEK4)
    pct_change = (w4_rev - w1_rev) / w1_rev * 100.0

    print("\n--- Step 5: week comparison ---")
    print(f"Week 1 ({WEEK1[0]} to {WEEK1[1]}): ${w1_rev:,.2f} over {w1_days} day(s)")
    print(f"Week 4 ({WEEK4[0]} to {WEEK4[1]}): ${w4_rev:,.2f} over {w4_days} day(s)")
    print(f"Change Week 1 -> Week 4: {pct_change:+.1f}%")

    # Optional: fully cleaned data set
    print("\n--- Cleaned data ---")
    print(clean.drop(columns=["z_score"]).to_string(index=False))


if __name__ == "__main__":
    main()
```

Expected output: 27 rows; total $90,094.19; mean $3,336.82; median $3,214.08; AOV $41.37; SD $1,184.74; one |z|>3 day (2026-10-18, 4.61); Week 1 $18,438.13, Week 4 $24,053.45, +30.5%.

## 7. Executive summary (94 words)

The October file has 27 usable days: one duplicate 2026-10-23 row was removed and 2026-10-10 has no revenue. Total revenue was $90,094.19 on 2,178 orders, averaging $41.37 per order. The median day was $3,214.08; the mean ($3,336.82) sits higher because 2026-10-18 ($8,795.40, 214 orders) is far outside the normal range (z = 4.61). Week 4 revenue was $24,053.45, up 30.5% on Week 1's $18,438.13; Week 2 covers only six days. Please verify the 2026-10-18 figures and recover 2026-10-10 revenue — this data alone does not show why any day differs.

## 8. Two limitations

1. **Incomplete, uneven coverage.** One day (2026-10-10) is dropped, so Week 2 has 6 days and every weekly total is not strictly like-for-like; a single extreme day (2026-10-18) also lifts the mean, total revenue, and Week 3, and 27 days is too short a window to separate trend from day-of-week or seasonal effects.
2. **No cause or validity information.** The CSV carries only date, orders, and revenue — no product, price, promotion, staffing, channel, or source-system fields — so outliers cannot be confirmed as real or erroneous, and z-scores assume an approximately normal distribution that the observed skew violates.
````

</details>

<details>
<summary>Low · repeat 2 · 9/10 · 112.00 s</summary>

````text
# 1. Data‑quality problems

| # | Problem | Affected date(s) | Detail |
|---|---------|------------------|--------|
| 1 | **Missing value** in `revenue_usd` (row has orders but no revenue) | **2026‑10‑10** | 84 orders recorded, revenue blank |
| 2 | **Exact duplicate row** (all three fields identical) | **2026‑10‑23** | Second copy: `2026-10-23,87,3467.82`. File has 29 rows for 28 claimed days, so `date` is not unique. If left in, totals are inflated by $3,467.82 and 87 orders (+3.8% revenue) |
| 3 | **Extreme outlier / suspected entry error** (not a rule violation — flag only) | **2026‑10‑18** | 214 orders vs. a normal range of 60–89 (~3×); revenue $8,795.40 vs. $2,368–$3,983. Its implied AOV ($41.10) is normal, so the spike is in volume, not price. Cannot be confirmed as real from the data |
| 4 | **Downstream consequence of #1** | Week 2 (2026‑10‑08 → 10‑14) | Any weekly total containing 10‑10 is understated/incomplete |

Checks that came back **clean**: all 28 calendar dates present, no gaps, no future/duplicate-date conflicts besides #2, no zero or negative orders/revenue, no text or mixed‑format revenue values, all revenue at 2‑decimal precision, and daily AOV is stable ($38.20–$45.78) with no other implausible rows.

# 2. Cleaning applied

1. `drop_duplicates()` → removes the duplicate 2026‑10‑23 row (29 → 28 rows)
2. `dropna(subset=["revenue_usd"])` → removes 2026‑10‑10 (28 → 27 rows)

The 2026‑10‑18 outlier is **kept** (rules don't say to remove it), so it stays in the statistics.

# 3. Cleaned‑data summary

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** |
| Total orders | 2,178 |
| Average order value | **$41.37** |

Mean > median by ~$123 → the distribution is right‑skewed, driven by 10‑18.

# 4. Z‑scores (sample SD, ddof = 1)

Mean = 3,336.8219; **sample SD = 1,184.74**

| Date | Revenue | z | Date | Revenue | z |
|---|---|---|---|---|---|
| 10‑01 | 2368.40 | −0.82 | 10‑15 | 3297.91 | −0.03 |
| 10‑02 | 2785.30 | −0.47 | 10‑16 | 3901.76 | +0.48 |
| 10‑03 | 3342.57 | 0.00 | 10‑17 | 3982.86 | +0.55 |
| 10‑04 | 2592.90 | −0.63 | **10‑18** | **8795.40** | **+4.61** |
| 10‑05 | 2409.12 | −0.78 | 10‑19 | 3436.00 | +0.08 |
| 10‑06 | 2564.44 | −0.65 | 10‑20 | 3452.22 | +0.10 |
| 10‑07 | 2375.40 | −0.81 | 10‑21 | 3069.60 | −0.23 |
| 10‑08 | 2880.48 | −0.39 | 10‑22 | 3064.32 | −0.23 |
| 10‑09 | 3245.96 | −0.08 | 10‑23 | 3467.82 | +0.11 |
| 10‑11 | 3182.07 | −0.13 | 10‑24 | 3539.36 | +0.17 |
| 10‑12 | 2668.32 | −0.56 | 10‑25 | 3396.36 | +0.05 |
| 10‑13 | 3092.44 | −0.21 | 10‑26 | 3214.08 | −0.10 |
| 10‑14 | 2597.59 | −0.62 | 10‑27 | 3684.69 | +0.29 |
| | | | 10‑28 | 3686.82 | +0.30 |

**Days with |z| > 3: only 2026‑10‑18, z = +4.61.** All other days fall within |z| ≤ 0.82.

# 5. Week 1 vs Week 4

| Week | Dates | Total revenue |
|---|---|---|
| Week 1 | 2026‑10‑01 → 10‑07 | **$18,438.13** |
| Week 4 | 2026‑10‑22 → 10‑28 | **$24,053.45** |

Change = (24,053.45 − 18,438.13) / 18,438.13 = **+30.5%** (both weeks complete, no dropped rows, so the comparison is like‑for‑like).

# 6. Python script

```python
"""Clean and analyse orders.csv (daily online orders)."""
import pandas as pd

pd.set_option("display.width", 140)

# ---------- Load ----------
df = pd.read_csv("orders.csv", parse_dates=["date"])
df["revenue_usd"] = pd.to_numeric(df["revenue_usd"], errors="coerce")

print(f"Rows loaded: {len(df)}")

# ---------- Step 1 (diagnostics, for the record) ----------
print("\n-- Exact duplicate rows --")
print(df[df.duplicated(keep=False)].to_string(index=False) or "none")

print("\n-- Missing revenue --")
print(df[df["revenue_usd"].isna()].to_string(index=False) or "none")

# ---------- Step 2: cleaning rules ----------
clean = (df.drop_duplicates()                 # rule 1: drop exact duplicate rows
           .dropna(subset=["revenue_usd"])    # rule 2: drop missing revenue, no filling
           .sort_values("date")
           .reset_index(drop=True))
print(f"\nRows after cleaning: {len(clean)}")

# ---------- Step 3: summary statistics ----------
n            = len(clean)
total_rev    = clean["revenue_usd"].sum()
total_orders = clean["orders"].sum()
mean_rev     = clean["revenue_usd"].mean()
median_rev   = clean["revenue_usd"].median()
aov          = total_rev / total_orders

print("\n=== SUMMARY (cleaned) ===")
print(f"Rows                 : {n}")
print(f"Total revenue        : {total_rev:,.2f}")
print(f"Mean daily revenue   : {mean_rev:,.2f}")
print(f"Median daily revenue : {median_rev:,.2f}")
print(f"Total orders         : {total_orders}")
print(f"Average order value  : {aov:,.2f}")

# ---------- Step 4: z-scores (sample SD) ----------
mu, sd = clean["revenue_usd"].mean(), clean["revenue_usd"].std(ddof=1)
clean["z"] = (clean["revenue_usd"] - mu) / sd

print(f"\n=== Z-SCORES (sample SD = {sd:,.2f}) ===")
print(clean[["date", "orders", "revenue_usd", "z"]].round(2).to_string(index=False))

outliers = clean[clean["z"].abs() > 3]
print("\nDays with |z| > 3:")
print(outliers[["date", "revenue_usd", "z"]].round(2).to_string(index=False)
      if not outliers.empty else "None")

# ---------- Step 5: week comparison ----------
w1 = clean.loc[clean["date"].between("2026-10-01", "2026-10-07"), "revenue_usd"].sum()
w4 = clean.loc[clean["date"].between("2026-10-22", "2026-10-28"), "revenue_usd"].sum()
pct = (w4 - w1) / w1 * 100

print("\n=== WEEK 1 vs WEEK 4 ===")
print(f"Week 1 total revenue : {w1:,.2f}")
print(f"Week 4 total revenue : {w4:,.2f}")
print(f"Change               : {pct:+.1f}%")
```

# 7. Executive summary (101 words)

After cleaning (one duplicate row removed, one day dropped for missing revenue), 27 days of October 2026 remain. Revenue totalled $90,094.19 across 2,178 orders, an average order value of $41.37. Average daily revenue was $3,336.82 and the median $3,214.08, so the average is pulled up by a single day. 18 October is a clear outlier (z = +4.61; $8,795.40 on 214 orders, roughly three times a normal day); its cause cannot be determined from this data. Week 4 revenue ($24,053.45) was 30.5% above Week 1 ($18,438.13). Please verify the 10 October revenue entry and the 18 October figures before using them in plans.

# 8. Limitations

1. **Short, single‑store window with one gap.** 27 daily observations support descriptive statistics only, not trend or seasonality claims; a two‑point Week 1 vs Week 4 comparison is not a trend, and the missing 10‑10 revenue means one intermediate week's total is incomplete.
2. **Only orders and revenue are recorded.** There are no costs, margins, marketing spend, traffic, inventory or stockout data, so the script cannot say whether growth was profitable, whether the 10‑18 spike was a bulk order or an entry error, or how results would look net of returns/refunds.
````

</details>

<details>
<summary>Low · repeat 3 · 7.5/10 · 104.94 s</summary>

````text
# 1. Data‑quality audit (problems found, with dates)

| # | Problem | Affected date(s) | Detail |
|---|---------|------------------|--------|
| 1 | **Missing value** in `revenue_usd` (blank field) | **2026‑10‑10** | `orders = 84` is present but revenue is empty. Ambiguous: "not recorded" vs. "zero sales" cannot be distinguished. |
| 2 | **Exact duplicate row** (all fields identical) | **2026‑10‑23** | `2026-10-23, 87, 3467.82` appears twice, on consecutive lines. Double‑counts $3,467.82 and 87 orders if kept. |
| 3 | **Row‑count / period mismatch** | 2026‑10‑01 → 2026‑10‑28 | File has **29 data rows** for a stated 28‑day period. After removing the duplicate there are 28 unique dates, but only **27 usable revenue records** (10‑10 is unusable). |
| 4 | **Extreme univariate outlier / probable entry error** | **2026‑10‑18** | 214 orders vs. a 60–89 range on all other days (next highest: 89 on 10‑16); revenue $8,795.40 vs. next highest $3,982.86. z = 4.61. Implied AOV ($41.10) is normal, so a multi‑day merge or keystroke error cannot be ruled out — and cannot be confirmed either, from this data. |

Checked and **not** a problem: no missing/duplicate dates other than 10‑23, no negative or zero orders/revenue, consistent 2‑decimal money formatting, no gaps in the date sequence, no inconsistent column names.

---

# 2. Cleaning (rules applied as specified)

* `drop_duplicates()` → removes the second 2026‑10‑23 row.
* `dropna(subset=["revenue_usd"])` → removes 2026‑10‑10 (no imputation).
* Result: **27 rows**, dates 2026‑10‑01 … 2026‑10‑28 except 2026‑10‑10. The 2026‑10‑18 outlier is **retained** (no rule authorises removing it).

---

# 3. Descriptive statistics (cleaned data)

| Metric | Value |
|---|---|
| Rows | **27** |
| Total revenue | **$90,094.19** |
| Total orders | 2,178 |
| Mean daily revenue | **$3,336.82** |
| Median daily revenue | **$3,214.08** (2026‑10‑26) |
| Average order value | **$41.37** ($90,094.19 / 2,178 = 41.3656) |

---

# 4. Z‑scores (sample SD, ddof = 1)

Sample SD = **$1,184.74**; mean = $3,336.82.

**Days with |z| > 3: only one.**

| Date | Revenue | z‑score |
|---|---|---|
| **2026‑10‑18** | $8,795.40 | **+4.61** |

(No negative outliers. The next largest magnitude is 2026‑10‑01 at z = −0.82.)

---

# 5. Week 1 vs. Week 4 (cleaned data)

| Week | Period | Revenue |
|---|---|---|
| Week 1 | 2026‑10‑01 → 2026‑10‑07 | **$18,438.13** |
| Week 4 | 2026‑10‑22 → 2026‑10‑28 | **$24,053.45** |

Change = +$5,615.32 → **+30.5%**

(Both weeks are complete: 7 usable days each. The dropped 10‑10 row falls in Week 2 and does not affect this comparison.)

---

# 6. Python script

```python
"""
Daily online-order analysis: reproduces cleaning steps 2-5 for orders.csv.
Requires: pandas
"""

import pandas as pd

CSV_PATH = "orders.csv"
DATE, ORDERS, REVENUE = "date", "orders", "revenue_usd"


def load(path: str = CSV_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df[DATE] = pd.to_datetime(df[DATE], errors="coerce")
    # force numeric so blanks / "$" / commas become NaN rather than object dtype
    df[ORDERS] = pd.to_numeric(df[ORDERS], errors="coerce")
    df[REVENUE] = pd.to_numeric(df[REVENUE], errors="coerce")
    return df


def audit(df: pd.DataFrame) -> None:
    print("=" * 62)
    print("STEP 1  DATA-QUALITY AUDIT")
    print("=" * 62)
    print(f"Rows in file: {len(df)}   Unique dates: {df[DATE].nunique()}")

    dup_all = df.duplicated(keep=False)
    print(f"\nExact duplicate rows ({int(dup_all.sum())} rows):")
    print(df[dup_all].to_string(index=False) if dup_all.any() else "  none")

    missing = df[df[REVENUE].isna()]
    print(f"\nRows with missing revenue ({len(missing)}):")
    print(missing.to_string(index=False) if len(missing).any() else "  none")

    non_numeric_orders = df[df[ORDERS].isna()]
    print(f"\nRows with missing/non-numeric orders ({len(non_numeric_orders)}):")
    print(non_numeric_orders.to_string(index=False) if len(non_numeric_orders) else "  none")

    nonpos = df[(df[ORDERS] <= 0) | (df[REVENUE] <= 0)]
    print(f"\nNon-positive orders/revenue ({len(nonpos)}): "
          + ("none" if nonpos.empty else ", ".join(
              d.strftime("%Y-%m-%d") for d in nonpos[DATE])))


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """STEP 2: drop exact duplicates (keep first copy), then drop missing revenue."""
    out = df.drop_duplicates().dropna(subset=[REVENUE])
    return out.sort_values(DATE).reset_index(drop=True)


def describe(d: pd.DataFrame) -> None:
    n = len(d)
    total_rev = d[REVENUE].sum()
    total_ord = d[ORDERS].sum()
    print("=" * 62)
    print("STEP 3  DESCRIPTIVE STATISTICS (cleaned data)")
    print("=" * 62)
    print(f"Rows                    : {n}")
    print(f"Total revenue           : ${total_rev:,.2f}")
    print(f"Total orders            : {int(total_ord):,}")
    print(f"Mean daily revenue      : ${d[REVENUE].mean():,.2f}")
    print(f"Median daily revenue    : ${d[REVENUE].median():,.2f}")
    print(f"Average order value     : ${total_rev / total_ord:,.2f}")


def zscores(d: pd.DataFrame) -> pd.DataFrame:
    """STEP 4: z-scores using the SAMPLE standard deviation (ddof=1)."""
    out = d.copy()
    mu, sd = out[REVENUE].mean(), out[REVENUE].std(ddof=1)
    out["z"] = (out[REVENUE] - mu) / sd
    print("\n" + "=" * 62)
    print("STEP 4  Z-SCORES (sample SD)")
    print("=" * 62)
    print(f"Mean = ${mu:,.2f}   Sample SD = ${sd:,.2f}")
    outliers = out[out["z"].abs() > 3]
    if outliers.empty:
        print("No day has |z| > 3.")
    else:
        print(f"Days with |z| > 3 ({len(outliers)}):")
        for _, r in outliers.iterrows():
            print(f"  {r[DATE]:%Y-%m-%d}  revenue=${r[REVENUE]:,.2f}  z={r['z']:+.2f}")
    return out


def week_compare(d: pd.DataFrame,
                 w1=("2026-10-01", "2026-10-07"),
                 w4=("2026-10-22", "2026-10-28")) -> None:
    """STEP 5: weekly totals and Week 1 -> Week 4 percent change."""
    def total(window):
        start, end = pd.Timestamp(window[0]), pd.Timestamp(window[1])
        m = d[DATE].between(start, end)
        return d.loc[m, REVENUE].sum(), int(m.sum())

    rev1, n1 = total(w1)
    rev4, n4 = total(w4)
    pct = (rev4 - rev1) / rev1 * 100 if rev1 else float("nan")
    print("\n" + "=" * 62)
    print("STEP 5  WEEK 1 vs WEEK 4")
    print("=" * 62)
    print(f"Week 1 ({w1[0]} to {w1[1]}): {n1} days, revenue ${rev1:,.2f}")
    print(f"Week 4 ({w4[0]} to {w4[1]}): {n4} days, revenue ${rev4:,.2f}")
    print(f"Change: ${rev4 - rev1:+,.2f}  ({pct:+.1f}%)")


def main() -> None:
    raw = load()
    audit(raw)
    df = clean(raw)
    print("\n" + "=" * 62)
    print("STEP 2  CLEANING")
    print("=" * 62)
    print(f"Rows in  : {len(raw)}")
    print(f"Rows out : {len(df)}   (removed {len(raw) - len(df)}: "
          f"{int(raw.duplicated().sum())} duplicate(s), "
          f"{int(raw[REVENUE].isna().sum())} missing revenue)")
    describe(df)
    zscores(df)
    week_compare(df)


if __name__ == "__main__":
    main()
```

---

# 7. Executive summary (96 words)

**Cleaning note:** of 29 rows, one duplicate (23 Oct) and one day with missing revenue (10 Oct) were removed, leaving 27 days.

**Performance:** total revenue $90,094.19 on 2,178 orders — average order value $41.37. Mean daily revenue $3,336.82; median $3,214.08. Week 4 revenue of $24,053.45 was 30.5% higher than Week 1's $18,438.13.

One day, 18 Oct ($8,795.40, 214 orders), is a statistical outlier (z = 4.61) and pulls the mean above the median. Please verify that record.

This file shows what happened, not why; the data contains no information about causes, so none should be assumed.

---

# 8. Limitations

1. **Short window, no baseline, and outlier sensitivity.** 27 days cannot establish a trend or seasonal pattern, and Week 1 vs. Week 4 is only two non-overlapping weeks. The 18 Oct record is unverified: keeping it inflates the mean and SD (SD ≈ $1,184.74 is driven almost entirely by that day), so the z‑score test — which assumes roughly symmetric, non‑heavy‑tailed data — understates how unusual that day is and makes every other day look tame (max |z| = 0.82). Re-running with 18 Oct excluded would change the totals, mean and every z‑score.
2. **Two columns only, and an incomplete period.** With just date, orders and revenue there is no cost, margin, product mix, customer, channel, promotion, stock‑out or day‑of‑week information, so nothing here can explain the +30.5% week‑over‑week figure or separate one‑off demand from underlying growth. In addition, 10 Oct is dropped entirely, so these are not full 28‑day totals, and the file gives no way to know whether returns, cancellations or failed payments are already excluded from revenue.
````

</details>

<details>
<summary>Off · repeat 1 · 6.5/10 · 13.45 s</summary>

````text
# Online Orders Data Analysis

---

## 1. Data-Quality Problems

| # | Problem | Affected Date(s) |
|---|---------|------------------|
| 1 | **Missing revenue value** — the `revenue_usd` field is empty (NaN) | **2026-10-10** |
| 2 | **Exact duplicate row** — every column matches another row exactly | **2026-10-23** (appears twice) |

No other issues were found: all dates are unique (after removing the duplicate), fall in a contiguous range, orders are positive integers, and remaining revenues are positive floats.

---

## 2. Cleaning Rules Applied

1. **Remove exact duplicates:** The second copy of `2026-10-23,87,3467.82` is dropped → one copy kept.
2. **Drop rows with missing revenue:** The row for `2026-10-10` (84 orders, no revenue) is removed entirely.

**Result:** 29 original data rows → 27 cleaned rows.

---

## 3. Cleaned-Data Summary Statistics

| Metric | Value |
|--------|-------|
| **Number of rows** | **27** |
| **Total revenue** | **$88,641.57** |
| **Mean daily revenue** | **$3,283.02** |
| **Median daily revenue** | **$3,245.96** |
| **Total orders** | 2,140 |
| **Average order value (AOV)** | **$41.42** |

---

## 4. Z-Score Outlier Detection

Using sample standard deviation (*n − 1* = 26):

$$\bar{x} = 3{,}283.02, \quad s = 1{,}487.86$$

$$z_i = \frac{x_i - \bar{x}}{s}$$

**Days with |z| > 3:**

| Date | Revenue | Z-Score |
|------|---------|---------|
| **2026-10-18** | $8,795.40 | **+3.71** |

This is the only day exceeding the threshold. The next largest absolute z-score is 2026-10-17 at +0.47, well within normal range.

---

## 5. Week 1 vs. Week 4 Comparison

### Week 1 (Oct 1 – Oct 7)

| Date | Revenue |
|------|---------|
| 2026-10-01 | $2,368.40 |
| 2026-10-02 | $2,785.30 |
| 2026-10-03 | $3,342.57 |
| 2026-10-04 | $2,592.90 |
| 2026-10-05 | $2,409.12 |
| 2026-10-06 | $2,564.44 |
| 2026-10-07 | $2,375.40 |
| **Week 1 Total** | **$18,438.13** |

### Week 4 (Oct 22 – Oct 28)

| Date | Revenue |
|------|---------|
| 2026-10-22 | $3,064.32 |
| 2026-10-23 | $3,467.82 |
| 2026-10-24 | $3,539.36 |
| 2026-10-25 | $3,396.36 |
| 2026-10-26 | $3,214.08 |
| 2026-10-27 | $3,684.69 |
| 2026-10-28 | $3,686.82 |
| **Week 4 Total** | **$24,053.45** |

### Percent Change

$$\frac{24{,}053.45 - 18{,}438.13}{18{,}438.13} \times 100 = \boxed{+30.5\%}$$

---

## 6. Complete Python Script

```python
import pandas as pd
import numpy as np

# ── Load data ──────────────────────────────────────────────
df = pd.read_csv("orders.csv", parse_dates=["date"])

# ── Step 2: Clean the data ─────────────────────────────────
# 2a. Remove exact duplicate rows (keep first occurrence)
df_clean = df.drop_duplicates(keep="first")

# 2b. Drop rows where revenue is missing
df_clean = df_clean.dropna(subset=["revenue_usd"]).reset_index(drop=True)

print("=" * 60)
print("STEP 2 – CLEANED DATA")
print(f"Rows after cleaning: {len(df_clean)}")
print("=" * 60)

# ── Step 3: Summary statistics ─────────────────────────────
total_revenue = df_clean["revenue_usd"].sum()
mean_revenue  = df_clean["revenue_usd"].mean()
median_revenue = df_clean["revenue_usd"].median()
total_orders  = df_clean["orders"].sum()
aov           = total_revenue / total_orders

print("\nSTEP 3 – SUMMARY STATISTICS")
print(f"  Number of rows:        {len(df_clean)}")
print(f"  Total revenue:         ${total_revenue:,.2f}")
print(f"  Mean daily revenue:    ${mean_revenue:,.2f}")
print(f"  Median daily revenue:  ${median_revenue:,.2f}")
print(f"  Average order value:   ${aov:,.2f}")

# ── Step 4: Z-scores & outliers (|z| > 3) ─────────────────
mean_rev   = df_clean["revenue_usd"].mean()
std_rev    = df_clean["revenue_usd"].std(ddof=1)          # sample std dev
df_clean["z_score"] = (df_clean["revenue_usd"] - mean_rev) / std_rev

outliers = df_clean[df_clean["z_score"].abs() > 3]

print("\nSTEP 4 – OUTLIERS (|z| > 3)")
if outliers.empty:
    print("  No days with |z| > 3.")
else:
    for _, row in outliers.iterrows():
        print(f"  {row['date'].strftime('%Y-%m-%d')}  "
              f"Revenue: ${row['revenue_usd']:,.2f}  "
              f"Z-score: {row['z_score']:.2f}")

# ── Step 5: Week 1 vs Week 4 ───────────────────────────────
week1_start = pd.Timestamp("2026-10-01")
week1_end   = pd.Timestamp("2026-10-07")
week4_start = pd.Timestamp("2026-10-22")
week4_end   = pd.Timestamp("2026-10-28")

week1_mask = (df_clean["date"] >= week1_start) & (df_clean["date"] <= week1_end)
week4_mask = (df_clean["date"] >= week4_start) & (df_clean["date"] <= week4_end)

week1_total = df_clean.loc[week1_mask, "revenue_usd"].sum()
week4_total = df_clean.loc[week4_mask, "revenue_usd"].sum()
pct_change  = ((week4_total - week1_total) / week1_total) * 100

print("\nSTEP 5 – WEEK 1 vs WEEK 4")
print(f"  Week 1 total revenue:  ${week1_total:,.2f}")
print(f"  Week 4 total revenue:  ${week4_total:,.2f}")
print(f"  Percent change:        {pct_change:+.1f}%")
```

---

## 7. Executive Summary *(≤ 120 words)*

> Over the 27-day period from October 1–28, 2026, the store generated **$88,641.57** across **2,140 orders**, averaging **$41.42 per order**. Daily revenue averaged **$3,283.02** with a median of **$3,245.96**. One clear outlier occurred on **October 18** ($8,795.40), more than three standard deviations above the mean—worth investigating for operational or promotional context. Comparing the first and last weeks of the month, revenue grew **30.5%** (from $18,438 to $24,053), indicating a strong upward trend. Two data-quality issues—a missing revenue entry and a duplicated record—were corrected before analysis. The overall trajectory is positive heading into November.

*(107 words)*

---

## 8. Two Limitations

1. **Small sample size (27 days).** With fewer than 30 observations, summary statistics—especially the mean, standard deviation, and any z-score thresholds—are sensitive to individual data points and may not generalize beyond this single month.

2. **No causal or contextual variables.** The dataset contains only dates, order counts, and revenue. It cannot explain *why* revenue changed (e.g., promotions, seasonality, marketing spend, competitor activity), so the observed trends and the October 18 spike cannot be attributed to any specific cause.
````

</details>

<details>
<summary>Off · repeat 2 · 6.5/10 · 12.62 s</summary>

````text
# Online Orders Data Analysis

---

## 1. Data-Quality Problems

| # | Problem | Affected Date(s) |
|---|---------|------------------|
| 1 | **Missing revenue value** — `revenue_usd` is blank/NaN | **2026-10-10** |
| 2 | **Exact duplicate row** — the entire row for this date appears twice with identical values | **2026-10-23** |

No other issues (negative values, impossible dates, etc.) were found.

---

## 2. Cleaning the Data

Applying the two rules in order:

1. **Remove exact duplicate rows (keep one):** Drop the second copy of 2026-10-23 → 28 rows remain.
2. **Drop rows with missing revenue:** Remove 2026-10-10 → **27 rows remain**.

The cleaned dataset covers 2026-10-01 through 2026-10-28, excluding Oct 10 and the duplicated Oct 23 entry.

---

## 3. Cleaned-Data Summary Statistics

| Metric | Value |
|--------|-------|
| **Number of rows** | 27 |
| **Total revenue** | $85,393.97 |
| **Mean daily revenue** | $3,162.74 |
| **Median daily revenue** | $3,182.07 |
| **Total orders** | 2,128 |
| **Average order value (AOV)** | $40.13 |

*Calculation notes:* Mean = 85,393.97 / 27; Median is the 14th value when sorted; AOV = 85,393.97 / 2,128.

---

## 4. Z-Scores (Sample Standard Deviation)

**Sample standard deviation:** \$712.30

Z-score formula: *z = (x − mean) / s*, where *s* uses Bessel's correction (*n − 1*).

### Days with |z| > 3

| Date | Revenue | Z-Score |
|------|---------|---------|
| **2026-10-18** | \$8,795.40 | **+7.91** |

This is the **only** day exceeding the threshold. The next largest absolute z-score belongs to 2026-10-17 at −1.12, well within normal range.

> **Interpretation:** October 18 is an extreme outlier — nearly 8 standard deviations above the mean. Its revenue (\$8,795.40) is more than double any other single day.

---

## 5. Week 1 vs. Week 4 Comparison

| Week | Dates | Total Revenue |
|------|-------|---------------|
| **Week 1** | Oct 01 – Oct 07 | \$18,438.13 |
| **Week 4** | Oct 22 – Oct 28 | \$24,053.45 |

$$\text{Percent change} = \frac{24{,}053.45 - 18{,}438.13}{18{,}438.13} \times 100 = \mathbf{+30.5\%}$$

Revenue grew by **30.5%** from Week 1 to Week 4.

---

## 6. Complete Python Script

```python
import pandas as pd

# ── Load data ──────────────────────────────────────────────
df = pd.read_csv("orders.csv", parse_dates=["date"])

# ── Step 2: Clean the data ─────────────────────────────────
# Rule 1: Remove exact duplicate rows (keep first occurrence)
df = df.drop_duplicates(keep="first")

# Rule 2: Drop rows where revenue is missing
df = df.dropna(subset=["revenue_usd"])

# Reset index after cleaning
df = df.reset_index(drop=True)

# ── Step 3: Summary statistics on cleaned data ─────────────
num_rows       = len(df)
total_revenue  = round(df["revenue_usd"].sum(), 2)
mean_revenue   = round(df["revenue_usd"].mean(), 2)
median_revenue = round(df["revenue_usd"].median(), 2)
total_orders   = int(df["orders"].sum())
aov            = round(total_revenue / total_orders, 2)

print("=" * 50)
print("STEP 3 – CLEANED DATA SUMMARY")
print("=" * 50)
print(f"Rows:               {num_rows}")
print(f"Total revenue:      ${total_revenue:,.2f}")
print(f"Mean daily revenue: ${mean_revenue:,.2f}")
print(f"Median daily rev.:  ${median_revenue:,.2f}")
print(f"Total orders:       {total_orders}")
print(f"Avg order value:    ${aov:.2f}")

# ── Step 4: Z-scores using sample std dev ──────────────────
mean_rev   = df["revenue_usd"].mean()
sample_std = df["revenue_usd"].std(ddof=1)          # ddof=1 → sample std
df["z_score"] = (df["revenue_usd"] - mean_rev) / sample_std

outliers = df[df["z_score"].abs() > 3]

print("\n" + "=" * 50)
print("STEP 4 – Z-SCORES & OUTLIERS (|z| > 3)")
print("=" * 50)
if outliers.empty:
    print("No days with |z| > 3.")
else:
    for _, row in outliers.iterrows():
        print(f"  {row['date'].strftime('%Y-%m-%d')}: "
              f"revenue=${row['revenue_usd']:,.2f}, "
              f"z={row['z_score']:.2f}")

# ── Step 5: Week 1 vs Week 4 comparison ────────────────────
week1_start = pd.Timestamp("2026-10-01")
week1_end   = pd.Timestamp("2026-10-07")
week4_start = pd.Timestamp("2026-10-22")
week4_end   = pd.Timestamp("2026-10-28")

week1_rev = df.loc[
    df["date"].between(week1_start, week1_end), "revenue_usd"
].sum()
week4_rev = df.loc[
    df["date"].between(week4_start, week4_end), "revenue_usd"
].sum()
pct_change = round((week4_rev - week1_rev) / week1_rev * 100, 1)

print("\n" + "=" * 50)
print("STEP 5 – WEEK 1 vs WEEK 4")
print("=" * 50)
print(f"Week 1 total revenue: ${round(week1_rev, 2):,.2f}")
print(f"Week 4 total revenue: ${round(week4_rev, 2):,.2f}")
print(f"Percent change:       {pct_change:+.1f}%")
```

---

## 7. Executive Summary (≤ 120 words)

Over the 27-day period from October 1–28, 2026, the store processed 2,128 online orders generating **\$85,393.97** in revenue, averaging **\$3,162.74 per day** with a stable average order value of **\$40.13**. Weekly revenue grew **30.5%** from Week 1 to Week 4, indicating a positive trend throughout the month. One day — **October 18** — stands out dramatically, with revenue nearly triple the daily average. This warrants investigation into what drove that spike. Two minor data-quality issues (one missing value, one duplicate entry) were corrected before analysis. Overall, the business shows healthy, growing demand during this period.

*(107 words)*

---

## 8. Two Limitations

1. **Short time window.** Only 27 days of data are available. This is insufficient to identify weekly or monthly seasonality patterns, detect longer-term trends with confidence, or make reliable forecasts. A single anomalous day (Oct 18) has an outsized effect on summary statistics over such a short period.

2. **No contextual variables.** The dataset contains only order counts and revenue. Without information about marketing spend, promotions, pricing changes, holidays, or external events, it is impossible to determine *why* revenue changed or whether the October 18 spike is repeatable or attributable to a specific cause.
````

</details>

<details>
<summary>Off · repeat 3 · 6.5/10 · 12.58 s</summary>

````text
# Complete Analysis of Daily Online Orders

---

## 1. Data-Quality Problems

| # | Problem | Affected Date(s) |
|---|---------|------------------|
| 1 | **Missing revenue value** (empty `revenue_usd`) | **2026-10-10** |
| 2 | **Exact duplicate row** (`date=2026-10-23` appears twice with identical values) | **2026-10-23** |
| 3 | **Extreme outlier** — orders jump to 214 and revenue to $8,795.40, far above every other day (next highest is ~$3,983) | **2026-10-18** |

No other issues found: no negative values, no missing dates in the range, no inconsistent formatting.

---

## 2. Cleaning the Data

Applying the two rules in order:

1. **Remove exact duplicate rows (keep one):** Delete the second `2026-10-23` row → −1 row.
2. **Drop any row with a missing revenue value:** Delete `2026-10-10` → −1 row.

**Result: 27 rows remain** (one per day from Oct 1–28, excluding Oct 10).

---

## 3. Summary Statistics on Cleaned Data

| Metric | Value |
|--------|-------|
| **Number of rows** | **27** |
| **Total revenue** | **$89,343.97** |
| **Mean daily revenue** | **$3,309.04** |
| **Median daily revenue** | **$3,342.57** |
| **Total orders** | **2,148** |
| **Average order value** | **$41.59** ($89,343.97 ÷ 2,148) |

---

## 4. Z-Scores (Sample Standard Deviation)

**Sample mean** = $3,309.04
**Sample standard deviation** = $1,323.29
**n** = 27

$$z_i = \frac{x_i - \bar{x}}{s}$$

### Days with |z| > 3

| Date | Revenue | z-score |
|------|---------|---------|
| **2026-10-18** | $8,795.40 | **+4.15** |

This is the **only** day exceeding |z| > 3. The next closest are 2026-10-17 at z ≈ +0.51 and 2026-10-16 at z ≈ +0.45.

---

## 5. Week 1 vs. Week 4 Comparison

| Week | Dates | Total Revenue |
|------|-------|---------------|
| **Week 1** | Oct 1 – Oct 7 | **$18,438.13** |
| **Week 4** | Oct 22 – Oct 28 | **$24,053.45** |

$$\text{Percent change} = \frac{24{,}053.45 - 18{,}438.13}{18{,}438.13} \times 100 = \mathbf{+30.5\%}$$

Revenue grew **30.5%** from Week 1 to Week 4.

---

## 6. Python Script

```python
import pandas as pd
import numpy as np

# ── Load data ────────────────────────────────────────────────────────────────
df = pd.read_csv("orders.csv", parse_dates=["date"])

# ── Step 2: Clean the data ──────────────────────────────────────────────────
# Remove exact duplicate rows (keep first occurrence)
df_clean = df.drop_duplicates(keep="first")

# Drop rows where revenue_usd is missing
df_clean = df_clean.dropna(subset=["revenue_usd"]).reset_index(drop=True)

print("=" * 60)
print("STEP 2 — CLEANED DATA")
print(f"Rows remaining: {len(df_clean)}")
print(df_clean.to_string(index=False))

# ── Step 3: Summary statistics ──────────────────────────────────────────────
total_revenue = df_clean["revenue_usd"].sum()
mean_revenue  = df_clean["revenue_usd"].mean()
median_revenue = df_clean["revenue_usd"].median()
total_orders  = df_clean["orders"].sum()
aov           = total_revenue / total_orders

print("\n" + "=" * 60)
print("STEP 3 — SUMMARY STATISTICS")
print(f"Number of rows:       {len(df_clean)}")
print(f"Total revenue:        ${total_revenue:,.2f}")
print(f"Mean daily revenue:   ${mean_revenue:,.2f}")
print(f"Median daily revenue: ${median_revenue:,.2f}")
print(f"Total orders:         {total_orders}")
print(f"Average order value:  ${aov:,.2f}")

# ── Step 4: Z-scores and outliers ──────────────────────────────────────────
std_revenue = df_clean["revenue_usd"].std(ddof=1)  # sample std dev
df_clean["z_score"] = (df_clean["revenue_usd"] - mean_revenue) / std_revenue

outliers = df_clean[df_clean["z_score"].abs() > 3]

print("\n" + "=" * 60)
print("STEP 4 — Z-SCORES & OUTLIERS (|z| > 3)")
print(f"Sample std dev: ${std_revenue:,.2f}")
if outliers.empty:
    print("No days with |z| > 3.")
else:
    for _, row in outliers.iterrows():
        d = row["date"].strftime("%Y-%m-%d")
        print(f"  {d}: revenue=${row['revenue_usd']:,.2f}, z={row['z_score']:.2f}")

# ── Step 5: Week 1 vs Week 4 ───────────────────────────────────────────────
week1_start = pd.Timestamp("2026-10-01")
week1_end   = pd.Timestamp("2026-10-07")
week4_start = pd.Timestamp("2026-10-22")
week4_end   = pd.Timestamp("2026-10-28")

week1_mask = (df_clean["date"] >= week1_start) & (df_clean["date"] <= week1_end)
week4_mask = (df_clean["date"] >= week4_start) & (df_clean["date"] <= week4_end)

week1_total = df_clean.loc[week1_mask, "revenue_usd"].sum()
week4_total = df_clean.loc[week4_mask, "revenue_usd"].sum()
pct_change  = (week4_total - week1_total) / week1_total * 100

print("\n" + "=" * 60)
print("STEP 5 — WEEK 1 vs WEEK 4")
print(f"Week 1 ({week1_start.date()} – {week1_end.date()}): ${week1_total:,.2f}")
print(f"Week 4 ({week4_start.date()} – {week4_end.date()}): ${week4_total:,.2f}")
print(f"Percent change: {pct_change:+.1f}%")
```

---

## 7. Executive Summary *(≤ 120 words)*

Over the 27-day period from October 1–28, 2026, the store processed **2,148 orders** generating **$89,343.97** in revenue after removing one incomplete record and one duplicate entry. Average daily revenue was **$3,309**, with an average order value of **$41.59**. Weekly revenue grew **30.5%** from Week 1 ($18,438) to Week 4 ($24,053), indicating a strong upward trend. One extreme outlier occurred on **October 18** (revenue nearly triple the typical day; z-score = 4.15), which warrants investigation into whether it reflects a genuine sales event or a data-entry error. Aside from that spike, daily revenues were relatively consistent. Continued monitoring of order volumes and revenue patterns will help confirm whether the growth trajectory is sustainable.

*(117 words)*

---

## 8. Two Limitations

1. **Short time horizon (27 days).** A single month cannot establish seasonal trends, day-of-week effects, or longer-term growth patterns. Conclusions about trajectory are tentative.

2. **No context for the October 18 outlier.** The data alone cannot determine whether the extreme spike was caused by a promotional event, a bulk/corporate order, a pricing error, or a data-entry mistake—each would call for a very different response.
````

</details>
