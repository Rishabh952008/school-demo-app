"""Free health check-up: the questions, which ones to show for coaching / school, and the instant score.

Each question can carry `score`: points out of 10 for each option (higher = healthier), the `area` it
counts towards, and a `tip` shown when the answer scores low. Questions without `score` are just
information for Rishabh (years in business, courses, etc.).
"""
from __future__ import annotations

AREAS = ["Records and systems", "Fees and collections", "Students and results", "Admissions and growth"]

COACHING, SCHOOL, BOTH, OTHER = "Coaching centre", "School", "School + Coaching", "Other"


def is_coaching(a: dict) -> bool:
    return a.get("type") in (COACHING, BOTH, OTHER)


def is_school(a: dict) -> bool:
    return a.get("type") in (SCHOOL, BOTH)


STEPS = [
    ("About you", "A few basics so the check-up fits your institution."),
    ("Your records", "Where your data lives today."),
    ("Fees", "Money that is due, and how it comes in."),
    ("Students and results", "Attendance, tests and how parents stay informed."),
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
         area="Records and systems",
         score={"Under 1 minute": 10, "5 to 15 minutes": 5, "More than 15 minutes": 2, "We can't answer easily": 0},
         tip="Make every student's fees, attendance and marks findable in one search, from a phone."),
    dict(id="owner_view", step=1, kind="radio", text="Can you see today's key numbers on your phone, without calling the office?",
         options=["Yes", "Partly", "No"], area="Records and systems", score={"Yes": 10, "Partly": 5, "No": 0},
         tip="One phone dashboard for collections, dues, attendance and enquiries, updated daily."),

    # ---- 2. Fees --------------------------------------------------------------------------
    dict(id="dues_known", step=2, kind="radio", text="Can you tell right now how much fee is pending from students as on today?",
         options=["Yes, the exact amount", "Roughly", "No, it would take time to work out"],
         area="Fees and collections",
         score={"Yes, the exact amount": 10, "Roughly": 4, "No, it would take time to work out": 0},
         tip="Know your exact pending fees every morning, split by class or batch and by how old the due is."),
    dict(id="dues_amount", step=2, kind="text", text="Roughly how much is pending today? (₹, optional)", optional=True),
    dict(id="reminders", step=2, kind="radio",
         text="When a fee is due more than 30 days, does your team message the parent or student automatically?",
         options=["Yes, automatic WhatsApp / SMS", "Staff call or message by hand", "Only when they come in", "No reminders"],
         area="Fees and collections",
         score={"Yes, automatic WhatsApp / SMS": 10, "Staff call or message by hand": 5,
                "Only when they come in": 2, "No reminders": 0},
         tip="Send polite WhatsApp reminders automatically at 7, 30 and 60 days overdue. Most dues are just forgotten."),
    dict(id="receipts", step=2, kind="radio", text="How are fee receipts given?",
         options=["Numbered receipts from software", "Handwritten receipt book", "Sometimes no receipt"],
         area="Fees and collections",
         score={"Numbered receipts from software": 10, "Handwritten receipt book": 5, "Sometimes no receipt": 0},
         tip="Numbered receipts for every payment, cash or UPI, so the cash box and the register always match."),
    dict(id="modes", step=2, kind="multi", text="How do parents or students pay? (tick all)",
         options=["Cash", "UPI", "Bank transfer", "Cheque", "EMI / loan partner"]),
    dict(id="upi_match", step=2, kind="radio", text="Are UPI payments matched to the right student the same day?",
         options=["Yes", "Sometimes late", "Often hard to match"], area="Fees and collections",
         score={"Yes": 10, "Sometimes late": 5, "Often hard to match": 1},
         show=lambda a: "UPI" in (a.get("modes") or []),
         tip="Ask for the student ID in the UPI note and match payments daily, so nobody gets a wrong reminder."),

    # ---- 3. Students and results ---------------------------------------------------------
    dict(id="attendance", step=3, kind="radio", text="How is attendance taken?",
         options=["App or biometric", "Register, then typed into the computer", "Paper register only", "Not every day"],
         area="Students and results",
         score={"App or biometric": 10, "Register, then typed into the computer": 6, "Paper register only": 3,
                "Not every day": 0},
         tip="Take attendance on a phone in 2 minutes per class or batch, so it's counted the same day."),
    dict(id="absent_msg", step=3, kind="radio", text="Are parents told the same day when a child is absent?",
         options=["Yes, automatically", "Teachers call sometimes", "No"], area="Students and results",
         score={"Yes, automatically": 10, "Teachers call sometimes": 4, "No": 0},
         tip="An automatic absence message to parents. It cuts repeat absences and builds trust."),
    dict(id="marks", step=3, kind="radio", text="Can you see each student's test marks across the year, side by side?",
         options=["Yes, we see the trend", "Only test by test", "Only on paper", "No"], area="Students and results",
         score={"Yes, we see the trend": 10, "Only test by test": 5, "Only on paper": 2, "No": 0},
         tip="Keep every test's marks per student in one place to spot who is slipping before the big exam."),
    dict(id="weak", step=3, kind="radio", text="Are weak students picked out early with a plan for them?",
         options=["Yes, with a plan", "Teachers know informally", "No"], area="Students and results",
         score={"Yes, with a plan": 10, "Teachers know informally": 4, "No": 0},
         tip="A monthly list of students below 40% or falling, with an extra class or parent call for each."),
    dict(id="mock", step=3, kind="radio",
         text="For entrance exams, do you track mock test ranks or percentile against the real exam?",
         options=["Yes, every mock test", "Sometimes", "No"], area="Students and results",
         score={"Yes, every mock test": 10, "Sometimes": 5, "No": 0},
         show=lambda a: is_coaching(a) and any(c in (a.get("courses") or []) for c in
                                                ["IIT-JEE", "NEET", "EAMCET / state entrance exams"]),
         tip="Track mock test percentile per student and subject, so you know who is on track for a seat."),
    dict(id="report_cards", step=3, kind="radio", text="How are report cards made?",
         options=["From software", "In Excel", "Handwritten"], area="Students and results",
         score={"From software": 10, "In Excel": 6, "Handwritten": 2}, show=is_school,
         tip="Make report cards straight from the marks you already keep, not copied by hand each term."),
    dict(id="dropouts", step=3, kind="radio", text="Do you know how many students left mid-year, and why?",
         options=["Yes", "Roughly", "No"], area="Students and results", score={"Yes": 10, "Roughly": 5, "No": 0},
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
         options=["Regularly", "Sometimes", "Never"], area="Admissions and growth",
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


PRIORITY = ["Fees and collections", "Admissions and growth", "Records and systems", "Students and results"]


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
