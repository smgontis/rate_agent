# CFO Rate File Formats

CFO (Chief Financial Officer) rate files contain insurance premium rates organized
by plan, age, gender, band, and underwriting class. There are four sub-formats,
all sharing the same output schema and the same core concept: start with a base
rate, then apply discounts to derive rates for different underwriting classes.

## Output Schema (all CFO sub-formats)

```
Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate
```

- `Rate Type` is the segment code identifying what the rate is for (e.g., `PR`, `DB`, `DV`, and many others). Always preserve it exactly as supplied — never hardcode a value. If the source file does not include a segment code, ask the user which segment applies before producing output.
- `Rate ID` is user-defined — never construct it automatically. Always ask the user what Rate ID to assign before producing output.
- `UW Class` values: `S` (Standard), `N` (Non-smoker), `P` (Preferred), `T` (Tobacco)
- Rates are rounded to 4 decimal places
- Rows where Rate <= 0 are dropped

---

## CFO A100 — Simple Plan Rates

The simplest CFO format. Rates are given directly for Male and Female.

### Raw Layout
```
Plan  | Age | Male    | Female
A100  | 40  | 0.0010  | 0.0009
A100  | 41  | 0.0011  | 0.0010
```

### Detection
Column headers contain `PLAN`, `AGE`, `MALE`, `FEMALE` (case insensitive).

### Transformation Steps
1. Melt the Male/Female columns into separate rows (unpivot)
2. Set Gender = first letter uppercase (`M` or `F`)
3. Set Rate ID = Plan value (e.g., `"A100"`)
4. Set Band = 0, UW Class = `"S"`
5. Drop rows where Rate <= 0 or Rate is null
6. Round Rate to 4 decimal places

---

## CFO C100 — Age/Band with Discount Tiers

Rates are organized by age and premium band, with separate discount columns for
preferred and non-smoker categories.

### Raw Layout
```
Age | Band | Gender | Male Discount 0 | Female Discount 0 | NS-DISC-1 | PFD-DISC-1
40  | 1    | M      | 0.0100          | 0.0090            | 0.0015    | 0.0010
40  | 1    | F      | 0.0100          | 0.0090            | 0.0015    | 0.0010
```

### Detection
Column headers contain `PFD-DISC-1` or `NS-DISC-1`.

### Transformation Steps
1. Determine the base rate per row:
   - If Gender = `M` → use `Male Discount 0`
   - If Gender = `F` → use `Female Discount 0`
2. Calculate four UW class rates:
   ```
   S = base_rate
   N = base_rate - NS-DISC-1
   P = base_rate - PFD-DISC-1 - NS-DISC-1
   T = base_rate - PFD-DISC-1
   ```
3. Clip all rates to minimum 0
4. Melt the four UW classes into separate rows
5. Set Rate ID = `"{Age}_{Band}"` (e.g., `"40_1"`)
6. Round rates to 4 decimal places

---

## CFO B100 — Discount-Based Columns (Positional)

This format uses positional columns rather than named headers. The data rows
start after some header/metadata rows — find the first row where column 0 is
a digit to locate the data start.

### Raw Layout (column positions)
```
Col 0: Plan Code (e.g., "100")
Col 1: Interest Code (e.g., "1")
Col 3: Age
Col 4: Base_M (Male base rate)
Col 5: Base_F (Female base rate)
Col 7: Disc_S (Standard discount — usually 0)
Col 8: Disc_N (Non-smoker discount)
Col 9: Disc_P (Preferred discount)
Col 10: Disc_T (Tobacco discount)
```

### Detection
Column headers contain DISCOUNT/DISC keywords plus BASERATE, PLAN, or ISSUE AGE.

### Transformation Steps
1. Find the data start row: scan down column 0 until you find a row where the
   value is a digit string
2. Rename columns by position (as shown above)
3. Drop rows where Plan Code or Age is null
4. Convert all rate/discount columns to numeric, fill NaN with 0
5. For each gender (M, F) and each UW class (S, N, P, T):
   ```
   Rate = Base_{Gender} - Disc_{UWClass}
   ```
   Clip to minimum 0
6. Set Rate ID = `"{PlanCode}_{InterestCode}"` (e.g., `"100_1"`)
7. This produces 8 rows per age (2 genders x 4 UW classes)
8. Drop rows where Rate <= 0, round to 4 decimals

---

## CFO DB2 — Large Legacy Premium Files

DB2 files come in two sub-sub-formats. Detect which one by checking column names.

### New DB2 Format

**Detection:** Columns `GPPLAN`, `J`, `K`, `L` are present.

**Raw Layout:**
```
GPPlan     | Age | Band | J      | K      | L
B100XXX7   | 40  | 1    | 0.0100 | 0.0015 | 0.0010
B100XXX8   | 40  | 1    | 0.0090 | 0.0012 | 0.0008
```

**Gender encoding:** The last digit of `GPPlan` encodes gender:
- `7` → Male
- `8` → Female
- Anything else → Unknown (`U`)

**Discount calculation:**
```
S = J
N = J - K
P = J - K - L
T = J - L
```
Clip all to minimum 0.

Set Rate ID = GPPlan value. Melt four UW classes into rows.

### Old DB2 Format

**Detection:** Columns `FULLPLAN`, `GP_BASIC_PREM`, `GP_PFD_DISC` are present.

**Raw Layout:**
```
FullPlan | GP_AGE | GP_BAND | GP_BASIC_PREM | GP_PFD_DISC | GP_NS_DISC
B100001  | 40     | 1       | 0.0100        | 0.0010      | 0.0015
```

**Discount calculation:**
```
S = GP_BASIC_PREM
N = GP_BASIC_PREM - GP_NS_DISC
P = GP_BASIC_PREM - GP_PFD_DISC - GP_NS_DISC
T = GP_BASIC_PREM - GP_PFD_DISC
```

Both Male and Female rows are generated for each input row. Clip all rates to
minimum 0. Set Rate ID = FullPlan value. Drop rows where GP_BASIC_PREM <= 0.
