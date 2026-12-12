#!/usr/bin/env python3
"""
Makes an INVENTED age-band and gender file keyed by constituent ID, standing in
for the birth date and gender fields Raiser's Edge usually holds. Every value is
made up and random. Nothing is inferred from names. Replace it with a real
export (columns: constituent_id, gender, age_band) only if MCFB's data rules allow.
"""
import csv, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(2026)
BANDS = ["25-34", "35-44", "45-54", "55-64", "65-74", "75-84"]

with open(os.path.join(HERE, "..", "data", "p2_constituents.csv"), newline="") as f:
    cons = list(csv.DictReader(f))

with open(os.path.join(HERE, "sample_demographics_INVENTED.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["constituent_id", "gender", "age_band"])
    for c in cons:
        if c["constituent_type"] != "Individual":
            w.writerow([c["constituent_id"], "", ""])
            continue
        # mail and check givers skew older, online and PayPal givers younger (invented pattern)
        older = c["first_gift_channel"] in ("Check", "Check / ACH", "Stock", "DAF grant")
        weights = [1, 2, 3, 4, 4, 3] if older else [3, 4, 4, 3, 2, 1]
        band = random.choices(BANDS, weights)[0]
        gender = random.choices(["Female", "Male", "Not recorded"], [47, 43, 10])[0]
        w.writerow([c["constituent_id"], gender, band])
print("wrote sample_demographics_INVENTED.csv")
