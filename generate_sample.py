"""Writes a synthetic CDR CSV with metadata lines and a few deliberately bad rows.
All numbers are fictional (9000000001 etc.)."""
import csv, datetime, os, random

random.seed(7)
os.makedirs("sample_data", exist_ok=True)
TARGET = "9000000001"
others = [f"90000{n:05d}" for n in range(2, 40)]
start = datetime.datetime(2026, 3, 1)
rows = []
for _ in range(180):
    if random.random() < 0.4:
        caller, callee = TARGET, random.choice(others)
    else:
        caller, callee = random.choice(others), TARGET
    hours = [0, 1, 2, 3, 4] if random.random() < 0.15 else list(range(8, 23))
    dt = start + datetime.timedelta(days=random.randint(0, 29),
                                    hours=random.choice(hours), minutes=random.randint(0, 59))
    rows.append([caller, callee, dt.strftime("%Y-%m-%d %H:%M:%S"), random.randint(5, 600),
                 random.choice(["VOICE", "SMS"]), "35" + str(random.randint(10**11, 10**12 - 1)),
                 f"CELL{random.randint(100, 199)}"])
rows += [
    ["", "9000000002", "2026-03-05 10:00:00", "30", "VOICE", "", "CELL101"],   # missing caller
    [TARGET, "", "2026-03-06 10:00:00", "20", "VOICE", "", "CELL102"],          # missing callee
    [TARGET, "9000000003", "31/13/2026 10:00", "20", "VOICE", "", "CELL103"],   # bad date
    [TARGET, "9000000004", "2026-03-07 11:00:00", "abc", "VOICE", "", "CELL104"],  # bad duration
]
with open(os.path.join("sample_data", "cdr_sample.csv"), "w", newline="", encoding="utf-8") as f:
    f.write("Operator: SampleTel (synthetic)\n")
    f.write(f"Subscriber: {TARGET}\n")
    f.write("Report generated: 2026-03-31\n")
    w = csv.writer(f)
    w.writerow(["Caller", "Callee", "Call DateTime", "Duration", "Call Type", "IMEI", "Cell ID"])
    w.writerows(rows)
print("wrote sample_data/cdr_sample.csv with", len(rows), "data rows")
