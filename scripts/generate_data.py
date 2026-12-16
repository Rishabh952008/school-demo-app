"""Generate every synthetic CSV used by the Rishabh.Data demo app.

Run from the project root:  python scripts/generate_data.py
Uses a fixed random seed (42), so the output is identical on every run.
All names, phone numbers and amounts are made up.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
AS_OF = dt.date(2026, 12, 16)
DATA = Path(__file__).resolve().parent.parent / "data"

rng = np.random.default_rng(SEED)

# ----------------------------------------------------------------------------
# Names and places
# ----------------------------------------------------------------------------
BOY_NAMES = [
    "Sai Charan", "Venkatesh", "Srinivas", "Rakesh", "Mahesh", "Naveen", "Praveen", "Karthik",
    "Rohith", "Vamshi", "Ajay", "Harish", "Nikhil", "Abhiram", "Akhil", "Manikanta", "Sai Kiran",
    "Ravi Teja", "Pavan", "Shiva", "Ganesh", "Raju", "Bharath", "Sathvik", "Rishi", "Varun",
    "Chaitanya", "Siddharth", "Arjun", "Teja", "Yashwanth", "Hemanth", "Dinesh", "Sai Teja",
    "Vinay", "Anil", "Tarun", "Lokesh", "Charan", "Aditya", "Vishnu", "Jashwanth", "Uday",
]
GIRL_NAMES = [
    "Harika", "Sravani", "Sravya", "Keerthana", "Lasya", "Sahithi", "Deepika", "Meghana",
    "Bhavana", "Pranathi", "Akshaya", "Swathi", "Divya", "Anusha", "Sindhu", "Mounika", "Navya",
    "Varshini", "Spandana", "Harshitha", "Tejaswini", "Manasa", "Sneha", "Pooja", "Lavanya",
    "Vaishnavi", "Shreya", "Ramya", "Kavya", "Nandini", "Sai Priya", "Chandana", "Likhitha",
    "Amrutha", "Jyothi", "Bhargavi", "Hasini", "Geethika", "Pallavi", "Sushma",
]
SURNAMES = [
    "Reddy", "Goud", "Rao", "Yadav", "Naidu", "Chary", "Sharma", "Varma", "Mudiraj", "Kumar",
    "Netha", "Raju", "Achari", "Patel", "Chowdary", "Babu", "Rathod", "Gupta", "Shetty",
]
FATHER_NAMES = [
    "Ramesh", "Suresh", "Srinivas", "Venkataiah", "Raju", "Narsimha", "Ravinder", "Ramulu",
    "Shankar", "Prakash", "Mallesh", "Krishna", "Yadagiri", "Sammaiah", "Kumaraswamy", "Rajender",
    "Satyanarayana", "Bhaskar", "Kishan", "Odelu", "Mohan", "Sudhakar", "Chandraiah", "Anjaiah",
]
SCHOOL_AREAS = ["Hanamkonda", "Kazipet", "Subedari", "Nakkalagutta", "Warangal Fort", "Hunter Road", "Kishanpura"]
SCHOOL_AREA_P = [0.25, 0.15, 0.15, 0.13, 0.1, 0.12, 0.1]
COACHING_AREAS = ["Kazipet", "Hanamkonda", "Fathimanagar", "Madikonda", "Somidi", "Subedari", "Warangal"]
COACHING_AREA_P = [0.3, 0.2, 0.12, 0.1, 0.08, 0.1, 0.1]

SOURCES = ["Walk-in", "Parent referral", "Pamphlet", "WhatsApp", "Instagram"]
SOURCE_P = [0.26, 0.22, 0.24, 0.16, 0.12]
# How likely each source is to convert to an admission (referrals work best).
SOURCE_CONV = {"Walk-in": 0.38, "Parent referral": 0.52, "Pamphlet": 0.14, "WhatsApp": 0.28, "Instagram": 0.2}

used_phones: set[str] = set()


def fake_phone() -> str:
    while True:
        p = str(rng.choice([9, 9, 8, 7])) + "".join(str(d) for d in rng.integers(0, 10, 9))
        if p not in used_phones:
            used_phones.add(p)
            return p


def child_name() -> tuple[str, str, str]:
    """Return (name, gender, surname)."""
    surname = str(rng.choice(SURNAMES))
    if rng.random() < 0.52:
        return f"{rng.choice(BOY_NAMES)} {surname}", "Boy", surname
    return f"{rng.choice(GIRL_NAMES)} {surname}", "Girl", surname


def parent_name(surname: str) -> str:
    return f"{rng.choice(FATHER_NAMES)} {surname}"


def rand_date(start: dt.date, end: dt.date) -> dt.date:
    days = (end - start).days
    return start + dt.timedelta(days=int(rng.integers(0, max(days, 0) + 1)))


def daterange(start: dt.date, end: dt.date):
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def pay_mode() -> str:
    return str(rng.choice(["Cash", "UPI", "Cheque"], p=[0.42, 0.48, 0.10]))


# ----------------------------------------------------------------------------
# Enquiries (shared logic)
# ----------------------------------------------------------------------------

def make_enquiries(n: int, start: dt.date, prefix: str, sought_options: list[str], sought_p: list[float],
                   peak_months: dict[int, float], conv_boost: float = 1.0) -> pd.DataFrame:
    # Draw dates with monthly weights so the admission season is busier.
    all_days = list(daterange(start, AS_OF))
    w = np.array([peak_months.get(d.month, 1.0) for d in all_days], dtype=float)
    w /= w.sum()
    idx = np.sort(rng.choice(len(all_days), size=n, p=w))
    rows = []
    for i, k in enumerate(idx):
        d = all_days[k]
        name, gender, surname = child_name()
        source = str(rng.choice(SOURCES, p=SOURCE_P))
        sought = str(rng.choice(sought_options, p=sought_p))
        age = (AS_OF - d).days
        conv = min(SOURCE_CONV[source] * conv_boost, 0.55)
        if age <= 6:
            status = str(rng.choice(["New", "Follow-up", "Visited"], p=[0.6, 0.3, 0.1]))
        elif age <= 25:
            status = str(rng.choice(["New", "Follow-up", "Visited", "Admitted", "Lost"],
                                    p=[0.12, 0.33, 0.2, conv * 0.6, 1 - 0.65 - conv * 0.6]))
        else:
            # Older enquiries are mostly closed (admitted or lost).
            p_adm = min(conv * 1.15, 0.85)
            rest = 1 - p_adm
            status = str(rng.choice(["Admitted", "Lost", "Follow-up", "Visited"],
                                    p=[p_adm, rest * 0.78, rest * 0.12, rest * 0.10]))
        visited = status in ("Visited", "Admitted") or (status == "Lost" and rng.random() < 0.3)
        nxt = ""
        if status in ("New", "Follow-up", "Visited"):
            off = int(rng.choice([-4, -3, -2, -1, 0, 0, 0, 1, 2, 3, 5, 7]))
            nxt = (AS_OF + dt.timedelta(days=off)).isoformat()
        rows.append(dict(
            enquiry_id=f"{prefix}{i + 1:04d}", date=d.isoformat(), child_name=name, gender=gender,
            parent_name=parent_name(surname), phone=fake_phone(), source=source, sought=sought,
            status=status, visited=visited, next_followup=nxt, student_id="",
        ))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Payment simulation (shared)
# ----------------------------------------------------------------------------

def simulate_payments(schedule: pd.DataFrame, behaviour: dict[str, str], stop_from: dt.date | None = None) -> pd.DataFrame:
    """Create receipts for each due item according to family behaviour.

    on_time (70%): pays within a week of the due date.
    late (20%):    pays 20 to 55 days after the due date.
    chronic (10%): pays early items late, then stops paying (dues > 60 days).
                   With stop_from, items due before that date are paid late and the
                   rest are left unpaid (or part-paid); otherwise only the first item is paid.
    """
    rows = []
    for sid, grp in schedule.sort_values("due_date").groupby("student_id", sort=False):
        kind = behaviour[sid]
        for j, r in enumerate(grp.itertuples()):
            due = dt.date.fromisoformat(r.due_date)
            amt = int(r.amount)
            if kind == "on_time":
                delay = int(rng.integers(-5, 8))
                parts = [amt]
            elif kind == "late":
                delay = int(rng.integers(20, 56))
                parts = [amt] if rng.random() < 0.7 else [amt // 2, amt - amt // 2]
            else:
                if stop_from:
                    early = due < stop_from
                    first_late = not early and r.item.startswith("Tuition")
                else:
                    early, first_late = j == 0, j == 1
                if early:
                    delay = int(rng.integers(25, 60))
                    parts = [amt]
                elif first_late and rng.random() < 0.5:
                    delay = int(rng.integers(5, 20))
                    parts = [int(round(amt * 0.4, -2))]  # part payment, rest stays pending
                else:
                    continue
            pay_day = due + dt.timedelta(days=delay)
            for k, p in enumerate(parts):
                d = pay_day + dt.timedelta(days=k * int(rng.integers(15, 30)))
                if d > AS_OF or p <= 0:
                    continue
                rows.append(dict(date=d.isoformat(), student_id=sid, item=r.item, amount=int(p), mode=pay_mode()))
    pay = pd.DataFrame(rows).sort_values(["date", "student_id"]).reset_index(drop=True)
    pay.insert(0, "receipt_no", [f"R{i + 1:05d}" for i in range(len(pay))])
    return pay


def behaviours(ids: list[str]) -> dict[str, str]:
    kinds = rng.choice(["on_time", "late", "chronic"], size=len(ids), p=[0.70, 0.20, 0.10])
    return dict(zip(ids, kinds))


# ----------------------------------------------------------------------------
# SCHOOL: Demo Vidyalaya, Hanamkonda
# ----------------------------------------------------------------------------
CLASSES = ["Nursery", "LKG", "UKG"] + [f"Class {i}" for i in range(1, 11)]
ANNUAL_FEE = dict(zip(CLASSES, [18000, 19500, 21000, 24000, 26100, 27900, 30000, 32400,
                                35100, 37500, 39900, 42600, 45000]))  # divisible by 3
TRANSPORT_MONTHLY = 1200
TERMS = [("Term 1", dt.date(2026, 6, 15)), ("Term 2", dt.date(2026, 10, 15)), ("Term 3", dt.date(2027, 1, 15))]
SCHOOL_START = dt.date(2026, 6, 12)
SCHOOL_HOLIDAYS = {dt.date(2026, 8, 15), dt.date(2026, 9, 14), dt.date(2026, 9, 17), dt.date(2026, 10, 2),
                   dt.date(2026, 11, 9), dt.date(2026, 8, 28)}
SCHOOL_HOLIDAYS |= set(daterange(dt.date(2026, 10, 10), dt.date(2026, 10, 22)))  # Bathukamma + Dasara break


def label_for(cls: str, sec: str) -> str:
    return f"{cls}{sec}" if cls.startswith("Class") else f"{cls} {sec}"


def school_term_for(d: dt.date) -> str:
    name = TERMS[0][0]
    for t, start in TERMS:
        if d >= start:
            name = t
    return name


def build_school():
    p = np.array([0.12, 0.11, 0.09] + [0.068] * 10)
    enq = make_enquiries(250, dt.date(2026, 1, 5), "SE", CLASSES, list(p / p.sum()),
                         {3: 2.2, 4: 2.6, 5: 2.4, 6: 1.8, 1: 0.8, 2: 1.2})
    # Enquiries too recent cannot have converted yet
    enq.loc[(enq.status == "Admitted") & (pd.to_datetime(enq.date) > pd.Timestamp(AS_OF - dt.timedelta(days=4))), "status"] = "Visited"

    students = []
    adm_seq = 1001

    def add_student(name, gender, cls, sec, parent, phone, area, adm_date):
        nonlocal adm_seq
        sid = f"DV{adm_seq}"
        adm_seq += 1
        students.append(dict(student_id=sid, name=name, gender=gender, group=cls, section=sec,
                             label=label_for(cls, sec), group_order=CLASSES.index(cls),
                             parent_name=parent, parent_phone=phone, area=area,
                             admission_date=adm_date.isoformat(),
                             transport="Yes" if rng.random() < 0.38 else "No"))
        return sid

    # Existing students (admitted in earlier years)
    target = {cls: int(rng.integers(42, 49)) for cls in CLASSES}
    admitted = enq[enq.status == "Admitted"]
    new_by_class = admitted.groupby("sought").size().to_dict()
    for gi, cls in enumerate(CLASSES):
        n_old = max(target[cls] - new_by_class.get(cls, 0), 20)
        for _ in range(n_old):
            name, gender, surname = child_name()
            years_back = int(rng.integers(0, gi + 1)) if gi > 0 else 0
            start = dt.date(2026 - years_back, 4, 1) if years_back else dt.date(2026, 3, 1)
            adm = rand_date(start, start + dt.timedelta(days=75 if years_back else 100))
            sec = "A" if rng.random() < 0.5 else "B"
            add_student(name, gender, cls, sec, parent_name(surname), fake_phone(),
                        str(rng.choice(SCHOOL_AREAS, p=SCHOOL_AREA_P)), adm)
    # New admissions that came through this year's enquiries
    for i, r in admitted.iterrows():
        d = dt.date.fromisoformat(r.date)
        adm = min(d + dt.timedelta(days=int(rng.integers(2, 16))), AS_OF)
        sec = "A" if rng.random() < 0.5 else "B"
        surname = r.child_name.split()[-1]
        sid = add_student(r.child_name, r.gender, r.sought, sec, r.parent_name, r.phone,
                          str(rng.choice(SCHOOL_AREAS, p=SCHOOL_AREA_P)), adm)
        enq.at[i, "student_id"] = sid

    stu = pd.DataFrame(students)
    stu = stu.sort_values(["group_order", "section", "name"]).reset_index(drop=True)

    # Fee structure
    fs = pd.DataFrame(dict(group=CLASSES, annual_fee=[ANNUAL_FEE[c] for c in CLASSES],
                           term_fee=[ANNUAL_FEE[c] // 3 for c in CLASSES],
                           terms="June, October, January",
                           transport_monthly=TRANSPORT_MONTHLY))

    # Fee schedule: 3 tuition terms + monthly transport (Jun to Mar, due on the 5th)
    sched = []
    for s in stu.itertuples():
        adm = dt.date.fromisoformat(s.admission_date)
        term_fee = ANNUAL_FEE[s.group] // 3
        for t, due in TERMS:
            next_start = {"Term 1": TERMS[1][1], "Term 2": TERMS[2][1], "Term 3": dt.date(2027, 5, 1)}[t]
            if adm >= next_start:
                continue  # joined after this term
            due_d = max(due, adm)
            sched.append(dict(student_id=s.student_id, item=f"Tuition {t}", period=t,
                              due_date=due_d.isoformat(), amount=term_fee))
        if s.transport == "Yes":
            for m in [6, 7, 8, 9, 10, 11, 12, 1, 2, 3]:
                y = 2026 if m >= 6 else 2027
                due = dt.date(y, m, 5)
                if dt.date(y, m, 28) < adm:
                    continue
                due_d = max(due, adm)
                sched.append(dict(student_id=s.student_id, item=f"Transport {due:%b}", period=school_term_for(due),
                                  due_date=due_d.isoformat(), amount=TRANSPORT_MONTHLY))
    sched = pd.DataFrame(sched)
    pay = simulate_payments(sched[pd.to_datetime(sched.due_date) <= pd.Timestamp(AS_OF)],
                            behaviours(stu.student_id.tolist()), stop_from=dt.date(2026, 10, 1))

    # Attendance
    days = [d for d in daterange(SCHOOL_START, AS_OF) if d.weekday() != 6 and d not in SCHOOL_HOLIDAYS]
    att = simulate_attendance(stu, days, base=0.93, n_slipping=25,
                              weak_groups=["Class 9B", "Class 6A", "UKG B"])

    # Exams (Class 1 to 10)
    exams = simulate_school_exams(stu)
    return stu, fs, sched, pay, att, exams, enq


def simulate_attendance(stu: pd.DataFrame, days: list[dt.date], base: float, n_slipping: int,
                        weak_groups: list[str]) -> pd.DataFrame:
    n = len(stu)
    student_rate = np.clip(rng.normal(base, 0.035, n), 0.78, 0.995)
    slip_idx = rng.choice(n, size=n_slipping, replace=False)
    student_rate[slip_idx] = rng.uniform(0.58, 0.73, n_slipping)
    weak = stu.label.isin(weak_groups).to_numpy()
    adm = pd.to_datetime(stu.admission_date).dt.date.to_numpy()
    rows_d, rows_s, rows_p = [], [], []
    ids = stu.student_id.to_numpy()
    for d in days:
        p = student_rate.copy()
        if d.weekday() == 0:
            p -= 0.03  # Mondays are a little lower
        if d.month == 7:
            p -= 0.025  # monsoon
        if dt.date(2026, 10, 23) <= d <= dt.date(2026, 10, 31):
            p -= 0.05  # slow return after the Dasara break
        if d >= dt.date(2026, 10, 23):
            p = np.where(weak, p - 0.10, p)  # a few classes slipping this term
        present = rng.random(n) < p
        active = adm <= d
        rows_d.extend([d.isoformat()] * int(active.sum()))
        rows_s.extend(ids[active])
        rows_p.extend(present[active].astype(int))
    return pd.DataFrame(dict(date=rows_d, student_id=rows_s, present=rows_p))


SUBJECTS = ["Telugu", "Hindi", "English", "Maths", "Science", "Social"]
EXAMS = [("FA1", dt.date(2026, 7, 24), 50), ("FA2", dt.date(2026, 9, 11), 50), ("SA1", dt.date(2026, 11, 20), 100)]


def simulate_school_exams(stu: pd.DataFrame) -> pd.DataFrame:
    rows = []
    exam_stu = stu[stu.group.str.startswith("Class")]
    ability = dict(zip(exam_stu.student_id, rng.normal(0, 1, len(exam_stu))))
    growth = dict(zip(exam_stu.student_id, rng.normal(1.5, 3.0, len(exam_stu))))
    class_subject = {}
    for cls in CLASSES[3:]:
        weak = rng.choice(SUBJECTS, size=2, replace=False)
        for sub in SUBJECTS:
            class_subject[(cls, sub)] = (-11 if sub in weak else 0) + rng.normal(0, 3)
    for ei, (ex, d, mx) in enumerate(EXAMS):
        for s in exam_stu.itertuples():
            if dt.date.fromisoformat(s.admission_date) > d:
                continue
            for sub in SUBJECTS:
                pct = (70 + 11 * ability[s.student_id] + class_subject[(s.group, sub)]
                       + ei * growth[s.student_id] + (-3 if sub == "Maths" else 0) + rng.normal(0, 6))
                pct = float(np.clip(pct, 12, 99))
                rows.append(dict(exam=ex, exam_date=d.isoformat(), student_id=s.student_id, subject=sub,
                                 marks=int(round(pct * mx / 100)), max_marks=mx))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# COACHING: Demo Coaching Academy, Kazipet
# ----------------------------------------------------------------------------
BATCHES = pd.DataFrame([
    dict(batch="EAMCET MPC", fee=45000, start_date="2026-06-08", timing="6:30 to 9:00 AM",
         subjects="Maths, Physics, Chemistry", group_order=0),
    dict(batch="NEET BiPC", fee=60000, start_date="2026-06-08", timing="6:30 to 9:30 AM",
         subjects="Biology, Physics, Chemistry", group_order=1),
    dict(batch="JEE Mains", fee=55000, start_date="2026-06-15", timing="5:00 to 8:00 PM",
         subjects="Maths, Physics, Chemistry", group_order=2),
    dict(batch="TSPSC Group-2", fee=25000, start_date="2026-06-15", timing="10:00 AM to 1:00 PM",
         subjects="History, Polity, Economy, Telangana Movement", group_order=3),
    dict(batch="Spoken English", fee=9000, start_date="2026-06-08", timing="7:00 to 8:00 PM",
         subjects="Grammar, Speaking", group_order=4),
])
COACHING_HOLIDAYS = {dt.date(2026, 8, 15), dt.date(2026, 9, 14), dt.date(2026, 10, 2), dt.date(2026, 10, 19),
                     dt.date(2026, 10, 20), dt.date(2026, 11, 9)}


def quarter_label(d: dt.date) -> str:
    q = {4: "Apr–Jun", 5: "Apr–Jun", 6: "Apr–Jun", 7: "Jul–Sep", 8: "Jul–Sep", 9: "Jul–Sep",
         10: "Oct–Dec", 11: "Oct–Dec", 12: "Oct–Dec", 1: "Jan–Mar", 2: "Jan–Mar", 3: "Jan–Mar"}[d.month]
    return q


def build_coaching():
    bp = np.array([0.25, 0.22, 0.19, 0.19, 0.15])
    enq = make_enquiries(400, dt.date(2026, 4, 1), "CE", BATCHES.batch.tolist(), list(bp),
                         {4: 1.8, 5: 2.4, 6: 2.0, 7: 1.0}, conv_boost=1.55)
    enq.loc[(enq.status == "Admitted") & (pd.to_datetime(enq.date) > pd.Timestamp(AS_OF - dt.timedelta(days=4))), "status"] = "Visited"
    admitted = enq[enq.status == "Admitted"]
    students = []
    for n, (i, r) in enumerate(admitted.iterrows()):
        b = BATCHES.set_index("batch").loc[r.sought]
        d = dt.date.fromisoformat(r.date)
        start = dt.date.fromisoformat(b.start_date)
        adm = min(max(d + dt.timedelta(days=int(rng.integers(1, 10))), start - dt.timedelta(days=int(rng.integers(0, 6)))), AS_OF)
        sid = f"CA{2001 + n}"
        students.append(dict(student_id=sid, name=r.child_name, gender=r.gender, group=r.sought, section="",
                             label=r.sought, group_order=int(b.group_order), parent_name=r.parent_name,
                             parent_phone=r.phone, area=str(rng.choice(COACHING_AREAS, p=COACHING_AREA_P)),
                             admission_date=adm.isoformat(), transport="No"))
        enq.at[i, "student_id"] = sid
    stu = pd.DataFrame(students).sort_values(["group_order", "name"]).reset_index(drop=True)

    # 3 instalments: 40% on joining, 30% after 45 days, 30% after 90 days
    sched = []
    fee = BATCHES.set_index("batch").fee.to_dict()
    for s in stu.itertuples():
        adm = dt.date.fromisoformat(s.admission_date)
        f = fee[s.group]
        parts = [int(round(f * 0.4, -2)), int(round(f * 0.3, -2))]
        parts.append(f - sum(parts))
        for k, (off, amt) in enumerate(zip([0, 45, 90], parts)):
            due = adm + dt.timedelta(days=off)
            sched.append(dict(student_id=s.student_id, item=f"Instalment {k + 1}", period=quarter_label(due),
                              due_date=due.isoformat(), amount=amt))
    sched = pd.DataFrame(sched)
    pay = simulate_payments(sched[pd.to_datetime(sched.due_date) <= pd.Timestamp(AS_OF)],
                            behaviours(stu.student_id.tolist()))

    # Attendance per batch (Mon to Sat), from each batch's start date
    parts = []
    for b in BATCHES.itertuples():
        bs = stu[stu.group == b.batch]
        days = [d for d in daterange(dt.date.fromisoformat(b.start_date), AS_OF)
                if d.weekday() != 6 and d not in COACHING_HOLIDAYS]
        weak = ["TSPSC Group-2"] if b.batch == "TSPSC Group-2" else []
        parts.append(simulate_attendance(bs.reset_index(drop=True), days, base=0.925,
                                         n_slipping=max(1, len(bs) // 9), weak_groups=weak))
    att = pd.concat(parts).sort_values(["date", "student_id"]).reset_index(drop=True)

    # Weekly tests every Sunday, out of 100
    subj = {b.batch: [x.strip() for x in b.subjects.split(",")] for b in BATCHES.itertuples()}
    trend = {"EAMCET MPC": 0.45, "NEET BiPC": 0.35, "JEE Mains": 0.25, "TSPSC Group-2": 0.55, "Spoken English": 0.6}
    base = {"EAMCET MPC": 52, "NEET BiPC": 50, "JEE Mains": 44, "TSPSC Group-2": 48, "Spoken English": 58}
    ability = dict(zip(stu.student_id, rng.normal(0, 1, len(stu))))
    sub_eff = {(b, x): float(rng.normal(0, 6)) for b, xs in subj.items() for x in xs}
    rows = []
    for b in BATCHES.itertuples():
        bs = stu[stu.group == b.batch]
        start = dt.date.fromisoformat(b.start_date)
        first_sun = start + dt.timedelta(days=(6 - start.weekday()) % 7 + 7)
        suns = [d for d in daterange(first_sun, AS_OF) if d.weekday() == 6]
        for wk, d in enumerate(suns):
            sub = subj[b.batch][wk % len(subj[b.batch])]
            for s in bs.itertuples():
                if dt.date.fromisoformat(s.admission_date) > d - dt.timedelta(days=5):
                    continue
                if rng.random() < 0.07:
                    continue  # absent for the test
                sc = base[b.batch] + sub_eff[(b.batch, sub)] + trend[b.batch] * wk + 13 * ability[s.student_id] + rng.normal(0, 7)
                rows.append(dict(test_no=wk + 1, test_date=d.isoformat(), batch=b.batch, subject=sub,
                                 student_id=s.student_id, score=int(np.clip(round(sc), 5, 99)), max_marks=100))
    tests = pd.DataFrame(rows)
    return stu, sched, pay, att, tests, enq


def main():
    DATA.mkdir(exist_ok=True)
    stu, fs, sched, pay, att, exams, enq = build_school()
    stu.to_csv(DATA / "school_students.csv", index=False)
    fs.to_csv(DATA / "school_fee_structure.csv", index=False)
    sched.to_csv(DATA / "school_fee_schedule.csv", index=False)
    pay.to_csv(DATA / "school_fee_payments.csv", index=False)
    att.to_csv(DATA / "school_attendance.csv", index=False)
    exams.to_csv(DATA / "school_exams.csv", index=False)
    enq.to_csv(DATA / "school_enquiries.csv", index=False)

    cstu, csched, cpay, catt, ctests, cenq = build_coaching()
    cstu.to_csv(DATA / "coaching_students.csv", index=False)
    BATCHES.to_csv(DATA / "coaching_batches.csv", index=False)
    csched.to_csv(DATA / "coaching_fee_schedule.csv", index=False)
    cpay.to_csv(DATA / "coaching_fee_payments.csv", index=False)
    catt.to_csv(DATA / "coaching_attendance.csv", index=False)
    ctests.to_csv(DATA / "coaching_tests.csv", index=False)
    cenq.to_csv(DATA / "coaching_enquiries.csv", index=False)

    print(f"School:   {len(stu)} students, {len(pay)} receipts, {len(att)} attendance rows, "
          f"{len(exams)} exam marks, {len(enq)} enquiries")
    print(f"Coaching: {len(cstu)} students, {len(cpay)} receipts, {len(catt)} attendance rows, "
          f"{len(ctests)} test scores, {len(cenq)} enquiries")


if __name__ == "__main__":
    main()
