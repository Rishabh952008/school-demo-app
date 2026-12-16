"""Free health check-up: the questions, which ones to show for coaching / school, and the instant score.

Each question can carry `score`: points out of 10 for each option (higher = healthier), the `area` it
counts towards, and a `tip` shown when the answer scores low. Questions without `score` are just
information for Rishabh (years in business, courses, etc.).
"""
from __future__ import annotations

AREAS = ["Fee collection", "Admissions and growth", "Student results", "Parent connect", "Records and systems"]

COACHING, SCHOOL, BOTH, OTHER = "Coaching centre", "School", "School + Coaching", "Other"


def is_coaching(a: dict) -> bool:
    return a.get("type") in (COACHING, BOTH, OTHER)


def is_school(a: dict) -> bool:
    return a.get("type") in (SCHOOL, BOTH)


STEPS = [
    ("About you", "A few basics so the check-up fits your institution."),
    ("Your records", "Where your data lives today."),
    ("Fees", "Money that is due, and how it comes in."),
    ("Student results", "Attendance, tests and how parents stay informed."),
    ("Growth", "Enquiries, admissions and plans to grow."),
    ("Your details", "Where to send your result."),
]

Q = [
    # ---- 0. About you -------------------------------------------------------------------
    dict(id="type", step=0, kind="radio", text="What kind of institution do you run?",
         options=[COACHING, SCHOOL, BOTH, OTHER]),
    dict(id="type_other", step=0, kind="text", text="Tell us what kind", optional=True,
         show=lambda a: a.get("type") == OTHER),
    dict(id="name", step=0, kind="text", text="Name of your institution"),
    dict(id="city", step=0, kind="text", text="Area or city", optional=True),
    dict(id="years", step=0, kind="radio", text="How many years have you been running it?",
         options=["Less than 2", "2 to 5", "5 to 10", "More than 10"]),
    dict(id="students", step=0, kind="radio", text="How many students do you have now?",
         options=["Under 100", "100 to 300", "300 to 700", "More than 700"]),
    dict(id="branches", step=0, kind="radio", text="How many branches or centres?",
         options=["1", "2 to 3", "4 or more"]),
    dict(id="courses", step=0, kind="multi", text="Which courses are your top priority?",
         options=["IIT-JEE", "NEET", "EAMCET / state entrance exams", "Foundation (Class 6 to 10)",
                  "Board exam tuition", "Government job exams", "Spoken English / skills", "Other"],
         show=is_coaching),
    dict(id="board", step=0, kind="radio", text="Which board does your school follow?",
         options=["State board", "CBSE", "ICSE", "Other"], show=is_school),
    dict(id="classes", step=0, kind="radio", text="Classes up to",
         options=["Up to Class 5", "Up to Class 10", "Up to Class 12"], show=is_school),

    # ---- 1. Records ---------------------------------------------------------------------
    dict(id="records", step=1, kind="radio", text="Where do you keep student, fee and attendance records?",
         options=["Paper registers only", "Excel only", "Both registers and Excel",
                  "Software for school / coaching", "Cloud (Google Sheets or an online app)"],
         area="Records and systems",
         score={"Paper registers only": 2, "Excel only": 5, "Both registers and Excel": 4,
                "Software for school / coaching": 8, "Cloud (Google Sheets or an online app)": 7},
         tip="Move the registers into one shared digital place, so the same number isn't kept in three books."),
    dict(id="software", step=1, kind="text", text="Which software or app? (name)", optional=True,
         show=lambda a: a.get("records") in ("Software for school / coaching", "Cloud (Google Sheets or an online app)")),
    dict(id="keeper", step=1, kind="radio", text="Who keeps the records up to date?",
         options=["One office person", "A small team, each with their part", "I do it myself", "Nobody fixed"],
         area="Records and systems",
         score={"One office person": 5, "A small team, each with their part": 8, "I do it myself": 4, "Nobody fixed": 1},
         tip="Give each record one owner and a daily 15-minute update time, so nothing depends on one person's memory."),
    dict(id="backup", step=1, kind="radio", text="Is there a backup copy if a register is lost or a computer fails?",
         options=["Yes, every week", "Sometimes", "No / not sure"], area="Records and systems",
         score={"Yes, every week": 10, "Sometimes": 5, "No / not sure": 0},
         tip="Start an automatic weekly backup. Losing one fee register can mean lakhs you can't prove are due."),
    dict(id="find_time", step=1, kind="radio",
         text="A parent asks for their child's full fee and attendance history. How long does it take to answer?",
         options=["Under 1 minute", "5 to 15 minutes", "More than 15 minutes", "We can't answer easily"],
         area="Parent connect",
         score={"Under 1 minute": 10, "5 to 15 minutes": 5, "More than 15 minutes": 2, "We can't answer easily": 0},
         tip="Make every student's fees, attendance and marks findable in one search, from a phone."),
    dict(id="owner_view", step=1, kind="radio", text="Can you see today's key numbers on your phone, without calling the office?",
         options=["Yes", "Partly", "No"], area="Records and systems", score={"Yes": 10, "Partly": 5, "No": 0},
         tip="One phone dashboard for collections, dues, attendance and enquiries, updated daily."),

    # ---- 2. Fees --------------------------------------------------------------------------
    dict(id="dues_known", step=2, kind="radio", text="Can you tell right now how much fee is pending from students as on today?",
         options=["Yes, the exact amount", "Roughly", "No, it would take time to work out"],
         area="Fee collection",
         score={"Yes, the exact amount": 10, "Roughly": 4, "No, it would take time to work out": 0},
         tip="Know your exact pending fees every morning, split by class or batch and by how old the due is."),
    dict(id="dues_amount", step=2, kind="text", text="Roughly how much is pending today? (₹, optional)", optional=True),
    dict(id="reminders", step=2, kind="radio",
         text="When a fee is due more than 30 days, does your team message the parent or student automatically?",
         options=["Yes, automatic WhatsApp / SMS", "Staff call or message by hand", "Only when they come in", "No reminders"],
         area="Fee collection",
         score={"Yes, automatic WhatsApp / SMS": 10, "Staff call or message by hand": 5,
                "Only when they come in": 2, "No reminders": 0},
         tip="Send polite WhatsApp reminders automatically at 7, 30 and 60 days overdue. Most dues are just forgotten."),
    dict(id="receipts", step=2, kind="radio", text="How are fee receipts given?",
         options=["Numbered receipts from software", "Handwritten receipt book", "Sometimes no receipt"],
         area="Fee collection",
         score={"Numbered receipts from software": 10, "Handwritten receipt book": 5, "Sometimes no receipt": 0},
         tip="Numbered receipts for every payment, cash or UPI, so the cash box and the register always match."),
    dict(id="modes", step=2, kind="multi", text="How do parents or students pay? (tick all)",
         options=["Cash", "UPI", "Bank transfer", "Cheque", "EMI / loan partner"]),
    dict(id="upi_match", step=2, kind="radio", text="Are UPI payments matched to the right student the same day?",
         options=["Yes", "Sometimes late", "Often hard to match"], area="Fee collection",
         score={"Yes": 10, "Sometimes late": 5, "Often hard to match": 1},
         show=lambda a: "UPI" in (a.get("modes") or []),
         tip="Ask for the student ID in the UPI note and match payments daily, so nobody gets a wrong reminder."),

    # ---- 3. Students and results ---------------------------------------------------------
    dict(id="attendance", step=3, kind="radio", text="How is attendance taken?",
         options=["App or biometric", "Register, then typed into the computer", "Paper register only", "Not every day"],
         area="Student results",
         score={"App or biometric": 10, "Register, then typed into the computer": 6, "Paper register only": 3,
                "Not every day": 0},
         tip="Take attendance on a phone in 2 minutes per class or batch, so it's counted the same day."),
    dict(id="absent_msg", step=3, kind="radio", text="Are parents told the same day when a child is absent?",
         options=["Yes, automatically", "Teachers call sometimes", "No"], area="Parent connect",
         score={"Yes, automatically": 10, "Teachers call sometimes": 4, "No": 0},
         tip="An automatic absence message to parents. It cuts repeat absences and builds trust."),
    dict(id="marks", step=3, kind="radio", text="Can you see each student's test marks across the year, side by side?",
         options=["Yes, we see the trend", "Only test by test", "Only on paper", "No"], area="Student results",
         score={"Yes, we see the trend": 10, "Only test by test": 5, "Only on paper": 2, "No": 0},
         tip="Keep every test's marks per student in one place to spot who is slipping before the big exam."),
    dict(id="weak", step=3, kind="radio", text="Are weak students picked out early with a plan for them?",
         options=["Yes, with a plan", "Teachers know informally", "No"], area="Student results",
         score={"Yes, with a plan": 10, "Teachers know informally": 4, "No": 0},
         tip="A monthly list of students below 40% or falling, with an extra class or parent call for each."),
    dict(id="mock", step=3, kind="radio",
         text="For entrance exams, do you track mock test ranks or percentile against the real exam?",
         options=["Yes, every mock test", "Sometimes", "No"], area="Student results",
         score={"Yes, every mock test": 10, "Sometimes": 5, "No": 0},
         show=lambda a: is_coaching(a) and any(c in (a.get("courses") or []) for c in
                                                ["IIT-JEE", "NEET", "EAMCET / state entrance exams"]),
         tip="Track mock test percentile per student and subject, so you know who is on track for a seat."),
    dict(id="report_cards", step=3, kind="radio", text="How are report cards made?",
         options=["From software", "In Excel", "Handwritten"], area="Student results",
         score={"From software": 10, "In Excel": 6, "Handwritten": 2}, show=is_school,
         tip="Make report cards straight from the marks you already keep, not copied by hand each term."),
    dict(id="dropouts", step=3, kind="radio", text="Do you know how many students left mid-year, and why?",
         options=["Yes", "Roughly", "No"], area="Student results", score={"Yes": 10, "Roughly": 5, "No": 0},
         tip="Note every student who leaves and the reason. Each one is a lost fee and often a fixable cause."),

    # ---- 4. Growth ------------------------------------------------------------------------
    dict(id="enquiries", step=4, kind="radio", text="Is every enquiry written down with phone number and how they heard of you?",
         options=["Yes, every enquiry", "Some of them", "No"], area="Admissions and growth",
         score={"Yes, every enquiry": 10, "Some of them": 4, "No": 0},
         tip="Record every enquiry with phone and source. It's the cheapest way to more admissions."),
    dict(id="followup", step=4, kind="radio", text="Do enquiries get a follow-up call on a fixed day?",
         options=["Yes, fixed follow-up dates", "When we remember", "No"], area="Admissions and growth",
         score={"Yes, fixed follow-up dates": 10, "When we remember": 4, "No": 0},
         tip="A follow-up list for each day. Many parents who don't join simply never got a second call."),
    dict(id="best_source", step=4, kind="radio", text="Do you know which source brings the most admissions? (referrals, pamphlets, Instagram…)",
         options=["Yes, with numbers", "A rough idea", "No"], area="Admissions and growth",
         score={"Yes, with numbers": 10, "A rough idea": 4, "No": 0},
         tip="Count admissions by source and move your marketing money to what actually works."),
    dict(id="plan", step=4, kind="radio",
         text=lambda a: ("Do you have a plan to grow your coaching and take a bigger share of students in your area?"
                         if is_coaching(a) and not is_school(a) else
                         "Do you have a plan to grow admissions and take a bigger share of families in your area?"),
         options=["Yes, written with targets", "Ideas, but not written", "No plan yet"], area="Admissions and growth",
         score={"Yes, written with targets": 10, "Ideas, but not written": 4, "No plan yet": 0},
         tip="A one-page growth plan with monthly targets for enquiries, admissions and collections, checked every month."),
    dict(id="expand", step=4, kind="multi", text="What would you like to do in the next year?",
         options=["New batch or course", "New branch", "Online or hybrid classes", "Tie-ups with schools",
                  "Better results / ranks", "Not planning to expand"], show=is_coaching),
    dict(id="results_shared", step=4, kind="radio", text="Do you share your results and toppers (banners, social media, parents)?",
         options=["Yes, every year with numbers", "Sometimes", "No"], area="Admissions and growth",
         score={"Yes, every year with numbers": 10, "Sometimes": 5, "No": 0}, show=is_coaching,
         tip="Publish results with real numbers (selections, average improvement). Parents choose coaching on proof."),
    dict(id="attract", step=4, kind="multi", text="How are you making more parents interested in your school? (tick all)",
         options=["Parent referrals", "Social media", "Open house / events", "Newspaper / pamphlets",
                  "Google listing / website", "Nothing specific yet"], show=is_school),
    dict(id="feedback", step=4, kind="radio", text="Do you collect feedback from parents?",
         options=["Regularly", "Sometimes", "Never"], area="Parent connect",
         score={"Regularly": 10, "Sometimes": 5, "Never": 0}, show=is_school,
         tip="A 3-question parent feedback form each term. Happy parents are your best referral source."),
    dict(id="google", step=4, kind="radio", text="Is your institution on Google Maps with reviews?",
         options=["Yes, with many reviews", "Listed, few reviews", "Not listed / not sure"], area="Admissions and growth",
         score={"Yes, with many reviews": 10, "Listed, few reviews": 5, "Not listed / not sure": 0},
         tip="Claim your Google listing and ask happy parents for reviews. Most families search there first."),

    # ---- 5. Contact -----------------------------------------------------------------------
    dict(id="person", step=5, kind="text", text="Your name"),
    dict(id="role", step=5, kind="radio", text="Your role", options=["Owner", "Principal / Director", "Admin", "Other"]),
    dict(id="phone", step=5, kind="phone", text="Phone / WhatsApp number"),
    dict(id="slot", step=5, kind="radio", text="Best time for a free 30-minute visit",
         options=["Weekday morning", "Weekday afternoon", "Saturday", "Any time"]),
]


def text_of(q: dict, a: dict) -> str:
    return q["text"](a) if callable(q["text"]) else q["text"]


def visible(step: int, a: dict) -> list[dict]:
    return [q for q in Q if q["step"] == step and q.get("show", lambda _: True)(a)]


PRIORITY = AREAS


def result(a: dict) -> dict:
    """Score out of 100 per area and overall, plus the lowest-scoring answers as quick wins."""
    areas: dict[str, list[float]] = {k: [] for k in AREAS}
    gaps = []
    for n, q in enumerate(Q):
        if "score" not in q or not q.get("show", lambda _: True)(a) or a.get(q["id"]) not in q["score"]:
            continue
        pts = q["score"][a[q["id"]]]
        areas[q["area"]].append(pts)
        if pts <= 5:
            gaps.append((pts, PRIORITY.index(q["area"]), n, q["area"], q["tip"]))
    area_score = {k: round(sum(v) / len(v) * 10) for k, v in areas.items() if v}
    overall = round(sum(area_score.values()) / len(area_score)) if area_score else 0
    gaps = [(g[0], g[2], g[3], g[4]) for g in sorted(gaps)]  # (points, order, area, tip)
    return dict(overall=overall, areas=area_score, gaps=gaps)


def grade(x: int) -> str:
    return "Healthy" if x >= 80 else "Needs attention" if x >= 55 else "At risk"


def summary_lines(a: dict) -> list[str]:
    """Every answered question as 'Question: answer', for WhatsApp and for saving."""
    out = []
    for q in Q:
        if not q.get("show", lambda _: True)(a):
            continue
        v = a.get(q["id"])
        if v in (None, "", []):
            continue
        out.append(f"{text_of(q, a)} {', '.join(v) if isinstance(v, list) else v}")
    return out


# What a low answer means (the gap) and why it hurts the business. Shown with each question's tip.
DETAIL = {
    "records": ("Records are spread across registers and files",
                "The same student's details live in several places, so totals don't match and every report takes hours."),
    "keeper": ("No clear owner for keeping records up to date",
               "When that person is busy or leaves, entries pile up and the numbers stop being trusted."),
    "backup": ("No regular backup",
               "One lost register or failed computer can wipe out the proof of fees due and a year of marks."),
    "find_time": ("Slow to answer a parent's question",
                  "Parents judge you by how quickly you answer. Slow answers on fees cause disputes and lost goodwill."),
    "owner_view": ("You can't see the key numbers yourself",
                   "Decisions wait for someone to prepare figures, so problems like rising dues are seen late."),
    "dues_known": ("Pending fees are not known exactly",
                   "What you can't see, you can't collect. Old dues are the hardest to recover and quietly eat into profit."),
    "reminders": ("Fee reminders depend on staff remembering",
                  "Most late fees are simply forgotten. Without timely reminders, 60-day-old dues become bad debt."),
    "receipts": ("Receipts are not system-numbered",
                 "Cash can't be matched to receipts, which invites leakage and disputes with parents."),
    "upi_match": ("UPI payments are hard to match to students",
                  "Unmatched payments lead to wrong reminders to parents who already paid, which hurts trust."),
    "attendance": ("Attendance is not captured digitally",
                   "Absence patterns are invisible until marks drop or a student quietly leaves."),
    "absent_msg": ("Parents don't hear about absence the same day",
                   "Parents value this more than almost anything. It's a top reason they trust, and recommend, an institution."),
    "marks": ("Marks are not tracked across tests",
              "You can't show parents progress, or catch a student who is slipping before the big exam."),
    "weak": ("Weak students are not picked out early",
             "Results decide your reputation and next year's admissions. Late help means lower results."),
    "mock": ("Mock test ranks are not tracked against the real exam",
             "You can't tell parents who is on track for a seat, or prove your coaching works."),
    "report_cards": ("Report cards are made by hand",
                     "Teachers lose days every term copying marks, and mistakes reach parents."),
    "dropouts": ("Students who leave are not tracked",
                 "Every student who leaves is a full year's fee lost, often for a reason you could have fixed."),
    "enquiries": ("Not every enquiry is recorded",
                  "Each unrecorded enquiry is a family you paid to attract and then lost track of."),
    "followup": ("No fixed follow-up for enquiries",
                 "Many parents who don't join simply never got a second call. Competitors who call back win them."),
    "best_source": ("You don't know which marketing works",
                    "Money goes into pamphlets or ads without knowing which ones bring admissions."),
    "plan": ("No written growth plan",
             "Without targets for enquiries, admissions and collections, growth depends on luck and the season."),
    "results_shared": ("Results are not shown publicly",
                       "Parents choose coaching on proof. Unshared results are your best advertising left unused."),
    "feedback": ("No regular parent feedback",
                 "Unhappy parents leave silently and talk to others. Happy ones are never asked for referrals."),
    "google": ("Weak presence on Google",
               "Most families search online first. Few reviews means they pick the institution next door."),
}

AREA_GROWTH = {
    "Records and systems": "One clean, shared record per student is the base for everything else: faster answers, "
                           "trusted numbers, and less work for the office.",
    "Fee collection": "Better fee tracking is usually the fastest money you can find: it brings in fees you "
                            "have already earned.",
    "Student results": "Results drive your reputation, and reputation drives next year's admissions.",
    "Parent connect": "Parents who hear from you quickly and often stay longer, pay on time and refer other families.",
    "Admissions and growth": "Recording and following up every enquiry, and spending only on sources that work, "
                             "grows admissions without a bigger budget.",
}


def strengths(a: dict) -> list[str]:
    out = []
    for q in Q:
        if "score" in q and q.get("show", lambda _: True)(a) and q["score"].get(a.get(q["id"]), 0) >= 8:
            out.append(f"{text_of(q, a).rstrip('?')}: {a[q['id']]}")
    return out


def lagging(a: dict) -> dict[str, list[dict]]:
    """Weak answers grouped by area, worst first: gap, why it matters, how to improve."""
    out: dict[str, list[dict]] = {k: [] for k in AREAS}
    for n, q in enumerate(Q):
        if "score" not in q or not q.get("show", lambda _: True)(a) or a.get(q["id"]) not in q["score"]:
            continue
        pts = q["score"][a[q["id"]]]
        if pts <= 5:
            gap, why = DETAIL[q["id"]]
            out[q["area"]].append(dict(pts=pts, n=n, gap=gap, why=why, fix=q["tip"], answer=a[q["id"]]))
    for v in out.values():
        v.sort(key=lambda x: (x["pts"], x["n"]))
    return out


# The numbers an institution should watch every week. Rishabh.Data sets these up from their own records.
# when: which answers make this metric urgent for them (question id -> answers that count as weak)
METRICS = [
    dict(id="collection", area="Fee collection", name="Fee collection rate",
         what="Of the fees that fell due this month, how much has come in.",
         aim="90% or more collected within the month",
         help="A daily phone dashboard of collections against what is due, by class or batch.",
         when={"dues_known": 5, "owner_view": 5}),
    dict(id="ageing", area="Fee collection", name="Overdue fees by age",
         what="Pending fees split into 0 to 30, 31 to 60 and over 60 days, with the list of students in each.",
         aim="Almost nothing older than 60 days",
         help="Automatic WhatsApp reminders at 7, 30 and 60 days, and a call list for the oldest dues.",
         when={"reminders": 5, "dues_known": 5, "receipts": 5, "upi_match": 5}),
    dict(id="conversion", area="Admissions and growth", name="Enquiry to admission rate, by source",
         what="Out of every 100 enquiries, how many join, split by referrals, walk-ins, pamphlets, Instagram and others.",
         aim="Know it every month, and move money to the best source",
         help="A simple enquiry register on the phone with source and follow-up date, and a monthly funnel.",
         when={"enquiries": 5, "best_source": 5, "plan": 5}),
    dict(id="followups", area="Admissions and growth", name="Follow-ups done on time",
         what="How many enquiry follow-up calls due this week were actually made.",
         aim="Every follow-up done on its day",
         help="A daily follow-up list for the front office, with parents who visited first.",
         when={"followup": 5, "enquiries": 5}),
    dict(id="attendance", area="Parent connect", name="Attendance %, and students below 75%",
         what="Daily attendance by class or batch, and the students who keep missing.",
         aim="Above 90% daily, and every student below 75% followed up",
         help="Attendance on a phone in two minutes, with same-day absence messages to parents.",
         when={"attendance": 6, "absent_msg": 4}),
    dict(id="progress", area="Student results", name="Students slipping in tests",
         what="Students whose marks dropped 10 points or more since the last test, and weak subjects by class or batch.",
         aim="Every slipping student has a plan within a week",
         help="Marks from every test in one place, with a monthly list of who needs extra help.",
         when={"marks": 5, "weak": 4, "report_cards": 6}),
    dict(id="mock", area="Student results", name="Mock test percentile vs target exam",
         what="Each student's mock percentile and rank trend for JEE, NEET or EAMCET, by subject.",
         aim="Every student knows where they stand after each mock",
         help="Mock results tracked per student, with simple progress reports to share with parents.",
         when={"mock": 5}),
    dict(id="retention", area="Student results", name="Students who left, and why",
         what="How many students left each month, and the reasons.",
         aim="Under 2 or 3 in 100 a year, with every reason noted",
         help="A leaving record with reasons, linked to attendance and fees, to catch warning signs early.",
         when={"dropouts": 5}),
    dict(id="parent_response", area="Parent connect", name="Parent reply time and satisfaction",
         what="How quickly a parent's question on fees or progress is answered, and a short feedback score each term.",
         aim="Answers in under a minute, feedback every term",
         help="Every student's record searchable from a phone, and a 3-question feedback form.",
         when={"find_time": 5, "feedback": 5, "results_shared": 5, "google": 5}),
    dict(id="data_quality", area="Records and systems", name="Records complete and correct",
         what="Share of students with a valid parent mobile, correct class or batch and no duplicates.",
         aim="Every student with a working parent number",
         help="A one-time clean-up of your registers and Excel, then one shared record with backups.",
         when={"records": 5, "keeper": 5, "backup": 5}),
]


def key_metrics(a: dict, n: int = 5) -> list[dict]:
    """Pick the n metrics that matter most for this institution, at most 2 from one area."""
    r = result(a)
    scored = []
    for m in METRICS:
        if m["id"] == "mock" and not any(q["id"] == "mock" and q.get("show", lambda _: True)(a) for q in Q):
            continue
        weak = []
        for qid, limit in m["when"].items():
            q = next(q for q in Q if q["id"] == qid)
            if q.get("show", lambda _: True)(a) and a.get(qid) in q["score"] and q["score"][a[qid]] <= limit:
                weak.append(DETAIL[qid][0])
        area_score = r["areas"].get(m["area"], 100)
        scored.append((-len(weak), area_score, METRICS.index(m), m, weak))
    scored.sort(key=lambda x: x[:3])
    out, per_area = [], {}
    for *_, m, weak in scored:
        if per_area.get(m["area"], 0) >= 2:
            continue
        out.append(m | {"because": weak[:1]})
        per_area[m["area"]] = per_area.get(m["area"], 0) + 1
        if len(out) == n:
            break
    return out
