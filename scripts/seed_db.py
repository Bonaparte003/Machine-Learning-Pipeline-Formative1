# Seed SQL DB from processed CSV so API and prediction script have data.
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from api.database_sql import init_db, SessionLocal, Period, Employer, Case

def quarter_to_dates(fiscal_year, quarter):
    y = int(fiscal_year)
    q = str(quarter).upper()
    if q == "Q1": return f"{y-1}-10-01", f"{y-1}-12-31"
    if q == "Q2": return f"{y}-01-01", f"{y}-03-31"
    if q == "Q3": return f"{y}-04-01", f"{y}-06-30"
    if q == "Q4": return f"{y}-07-01", f"{y}-09-30"
    return f"{y}-01-01", f"{y}-03-31"


def main():
    import pandas as pd
    init_db()
    db = SessionLocal()
    data_path = PROJECT_ROOT / "data" / "processed" / "lca_unified.csv"
    if not data_path.exists():
        print("Run preprocess.py first.")
        return
    df = pd.read_csv(data_path, nrows=5000)
    df = df[df["wage"].notna() & (df["wage"] > 0)].copy()
    period_keys = {}
    employer_keys = {}
    for _, row in df.iterrows():
        fy, q = row["fiscal_year"], row["quarter"]
        key_p = (fy, q)
        if key_p not in period_keys:
            start, end = quarter_to_dates(fy, q)
            p = Period(fiscal_year=int(fy), quarter=str(q), start_date=start, end_date=end)
            db.add(p)
            db.flush()
            period_keys[key_p] = p.period_id
        emp_key = (row["employer_name"], row.get("employer_location", "") or "")
        if emp_key not in employer_keys:
            e = Employer(
                employer_name=str(row["employer_name"])[:255],
                employer_location=str(row.get("employer_location", ""))[:255],
                employer_country=str(row.get("employer_country", ""))[:100],
            )
            db.add(e)
            db.flush()
            employer_keys[emp_key] = e.employer_id
        c = Case(
            period_id=period_keys[key_p],
            employer_id=employer_keys[emp_key],
            soc_title=str(row.get("soc_title", ""))[:255],
            visa_class=str(row.get("visa_class", ""))[:50],
            job_title=str(row.get("job_title", ""))[:255],
            full_time_position=str(row.get("full_time_position", "Y"))[:1],
            worksite=str(row.get("worksite", ""))[:255],
            wage=float(row["wage"]),
            unit_of_pay=str(row.get("unit_of_pay", "Year"))[:10],
            case_status=str(row.get("case_status", ""))[:50],
        )
        db.add(c)
    db.commit()
    print("Seeded", len(df), "cases,", len(period_keys), "periods,", len(employer_keys), "employers.")
    db.close()


if __name__ == "__main__":
    main()
