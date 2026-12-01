"""
UniEvents - Reports
All report numbers are calculated here from the existing tables (no extra report table).

Rules (from the report specification):
  Registrations   = registrations that are NOT cancelled
  Attended        = registrations that have a confirmed Attendance row (each registration counted once)
  Attendance rate = Attended / Registrations x 100, for events that have already ended
  Fill rate       = Registrations / Capacity x 100
  Cancellations   = registrations with Status 'Cancelled'
  Average rating  = average of Review.Rating
  New students    = students whose JoinDate is inside the period
  Active students = students with at least one registration inside the period
  If a denominator is 0 the page shows "—" instead of a percentage.

Every function receives `db` (an sqlite3 connection whose rows can be read by column name)
and `f` (the filters dictionary made by parse_filters).
"""
from datetime import date, datetime, timedelta
import io

# ------------------------------------------------------------------ helpers

def pct(part, whole):
    """Percentage with one decimal, or None when the denominator is 0 (shown as —)."""
    return round(part / whole * 100, 1) if whole else None


def avg(total, count):
    return round(total / count, 1) if count else None


def _valid_date(text):
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return text
    except (TypeError, ValueError):
        return ""


def parse_filters(args):
    """Read the filters from the URL (?start=...&end=...). Returns (filters, error message or None)."""
    f = {
        "start": _valid_date(args.get("start", "")),
        "end": _valid_date(args.get("end", "")),
        "event": args.get("event", "") if args.get("event", "").isdigit() else "",
        "type": args.get("type", "") if args.get("type", "").isdigit() else "",
        "university": args.get("university", "") if args.get("university", "").isdigit() else "",
        "region": args.get("region", ""),
    }
    error = None
    if f["start"] and f["end"] and f["start"] > f["end"]:
        error = "The start date is after the end date. Choose a start date on or before the end date."
    return f, error


def event_conditions(f, organizer_id=None, use_place=True):
    """SQL WHERE part that picks the events matching the filters (date range = event date)."""
    where, args = ["e.Status != 'Deleted'"], []
    if organizer_id is not None:                       # organizers only ever see their own events
        where.append("e.UniversityOrganizer_id = ?"); args.append(organizer_id)
    if f.get("start"):
        where.append("e.EventDate >= ?"); args.append(f["start"])
    if f.get("end"):
        where.append("e.EventDate <= ?"); args.append(f["end"])
    if f.get("event"):
        where.append("e.Event_id = ?"); args.append(int(f["event"]))
    if f.get("type"):
        where.append("e.EventType_id = ?"); args.append(int(f["type"]))
    if use_place and f.get("university"):
        where.append("u.University_id = ?"); args.append(int(f["university"]))
    if use_place and f.get("region"):
        where.append("u.Region = ?"); args.append(f["region"])
    return " AND ".join(where), args


EVENT_STATS_SQL = """
SELECT e.Event_id, e.Title, e.EventDate, e.Capacity, t.TypeName, u.University_id, u.ShortName, u.University_Name,
  (SELECT COUNT(*) FROM Registration r WHERE r.Event_id = e.Event_id AND r.Status != 'Cancelled') AS Registered,
  (SELECT COUNT(*) FROM Registration r WHERE r.Event_id = e.Event_id AND r.Status = 'Cancelled') AS Cancelled,
  (SELECT COUNT(DISTINCT a.Registration_id) FROM Attendance a
     JOIN Registration r ON r.Registration_id = a.Registration_id
     WHERE r.Event_id = e.Event_id AND r.Status != 'Cancelled') AS Attended,
  (SELECT COALESCE(SUM(Rating), 0) FROM Review v WHERE v.Event_id = e.Event_id) AS RatingSum,
  (SELECT COUNT(Rating) FROM Review v WHERE v.Event_id = e.Event_id) AS Reviews   -- comments have no rating
FROM Event e
JOIN EventType t ON t.EventType_id = e.EventType_id
JOIN UniversityOrganizer o ON o.UniversityOrganizer_id = e.UniversityOrganizer_id
JOIN University u ON u.University_id = o.University_id
WHERE {where}
ORDER BY e.EventDate DESC
"""


def event_rows(db, f, organizer_id=None, use_place=True):
    """One row per event with all its numbers already calculated."""
    where, args = event_conditions(f, organizer_id, use_place)
    today = date.today().isoformat()
    rows = []
    for r in db.execute(EVENT_STATS_SQL.format(where=where), args).fetchall():
        row = dict(r)
        row["Ended"] = row["EventDate"] < today
        row["AttendanceRate"] = pct(row["Attended"], row["Registered"]) if row["Ended"] else None
        row["FillRate"] = pct(row["Registered"], row["Capacity"])
        row["AvgRating"] = avg(row["RatingSum"], row["Reviews"])
        rows.append(row)
    return rows


def totals(rows):
    """Summary numbers for a list of event rows."""
    ended = [r for r in rows if r["Ended"]]
    return {
        "events": len(rows),
        "registrations": sum(r["Registered"] for r in rows),
        "attended": sum(r["Attended"] for r in rows),
        "cancellations": sum(r["Cancelled"] for r in rows),
        "capacity": sum(r["Capacity"] for r in rows),
        "attendance_rate": pct(sum(r["Attended"] for r in ended), sum(r["Registered"] for r in ended)),
        "fill_rate": pct(sum(r["Registered"] for r in rows), sum(r["Capacity"] for r in rows)),
        "avg_rating": avg(sum(r["RatingSum"] for r in rows), sum(r["Reviews"] for r in rows)),
        "reviews": sum(r["Reviews"] for r in rows),
    }


def group_registrations(db, f, column, organizer_id=None, use_place=True):
    """Registrations (not cancelled) on the filtered events, grouped by a student column
    such as university, major or academic level. Returns [(label, count), ...] biggest first."""
    where, args = event_conditions(f, organizer_id, use_place)
    sql = (f"SELECT COALESCE({column}, 'Not specified') AS label, COUNT(*) AS n FROM Registration r "
           "JOIN Event e ON e.Event_id = r.Event_id "
           "JOIN UniversityOrganizer o ON o.UniversityOrganizer_id = e.UniversityOrganizer_id "
           "JOIN University u ON u.University_id = o.University_id "
           "JOIN Student s ON s.Student_id = r.Student_id "
           "JOIN University su ON su.University_id = s.University_id "
           f"WHERE r.Status != 'Cancelled' AND {where} GROUP BY label ORDER BY n DESC, label")
    return [(r["label"], r["n"]) for r in db.execute(sql, args).fetchall()]


def by_type(rows):
    """Registrations and attendance per event type: [(type, registered, attended), ...]."""
    out = {}
    for r in rows:
        reg, att = out.get(r["TypeName"], (0, 0))
        out[r["TypeName"]] = (reg + r["Registered"], att + r["Attended"])
    return sorted([(k, v[0], v[1]) for k, v in out.items()], key=lambda x: -x[1])


# ------------------------------------------------------------------ organizer report

def organizer_report(db, f, organizer_id):
    rows = event_rows(db, f, organizer_id=organizer_id)
    return {
        "rows": rows,
        "totals": totals(rows),
        "by_type": by_type(rows),
        "by_university": group_registrations(db, f, "su.ShortName", organizer_id),
        "by_major": group_registrations(db, f, "s.Major", organizer_id),
        "by_level": group_registrations(db, f, "s.AcademicLevel", organizer_id),
    }


# ------------------------------------------------------------------ admin report (4 sections)
# Each section returns the same shape, so the web page, Excel and PDF all show identical numbers:
#   {"key", "title", "cards": [(label, value, kind)], "tables": [{"title", "columns": [(name, kind)], "rows": [[...]]}],
#    "series": optional chart data}
# kind is one of: text, int, pct, rating, date

SECTIONS = [
    ("activity", "User activity"),
    ("registrations", "Event registrations"),
    ("universities", "University engagement"),
    ("performance", "Platform performance"),
]


def _student_conditions(f, alias="s"):
    """University / region filters applied to students (used in the user activity section)."""
    where, args = [], []
    if f.get("university"):
        where.append(f"{alias}.University_id = ?"); args.append(int(f["university"]))
    if f.get("region"):
        where.append(f"{alias}.University_id IN (SELECT University_id FROM University WHERE Region = ?)")
        args.append(f["region"])
    return where, args


def _one(db, sql, args=()):
    return db.execute(sql, args).fetchone()[0] or 0


def _buckets(start, end):
    """Split the period into months (or weeks when it is shorter than ~3 months)."""
    s = datetime.strptime(start, "%Y-%m-%d").date()
    e = datetime.strptime(end, "%Y-%m-%d").date()
    out = []
    if (e - s).days <= 92:
        cur = s
        while cur <= e:
            nxt = min(cur + timedelta(days=6), e)
            out.append((cur.isoformat(), nxt.isoformat(), cur.strftime("%d %b")))
            cur = nxt + timedelta(days=1)
    else:
        cur = s.replace(day=1)
        while cur <= e:
            nxt_month = (cur.replace(day=28) + timedelta(days=4)).replace(day=1)
            out.append((max(cur, s).isoformat(), min(nxt_month - timedelta(days=1), e).isoformat(), cur.strftime("%b %Y")))
            cur = nxt_month
    return out


def section_activity(db, f):
    s_where, s_args = _student_conditions(f)
    base = " AND ".join(s_where) if s_where else "1=1"
    end_cond, end_args = ("s.JoinDate <= ?", [f["end"]]) if f.get("end") else ("1=1", [])
    total_students = _one(db, f"SELECT COUNT(*) FROM Student s WHERE {base} AND {end_cond}", s_args + end_args)

    period, p_args = [], []
    if f.get("start"):
        period.append("{col} >= ?"); p_args.append(f["start"])
    if f.get("end"):
        period.append("{col} <= ?"); p_args.append(f["end"] + " 23:59")
    in_period = lambda col: " AND ".join(p.format(col=col) for p in period) or "1=1"

    new_students = _one(db, f"SELECT COUNT(*) FROM Student s WHERE {base} AND {in_period('s.JoinDate')}", s_args + p_args)
    type_cond, t_args = ("e.EventType_id = ?", [int(f["type"])]) if f.get("type") else ("1=1", [])
    active = _one(db, "SELECT COUNT(DISTINCT r.Student_id) FROM Registration r JOIN Student s ON s.Student_id = r.Student_id "
                      "JOIN Event e ON e.Event_id = r.Event_id "
                      f"WHERE r.Status != 'Cancelled' AND e.Status != 'Deleted' AND {base} AND {type_cond} "
                      f"AND {in_period('r.RegistrationDate')}", s_args + t_args + p_args)
    o_where, o_args = _student_conditions(f, alias="o")
    organizers = _one(db, "SELECT COUNT(*) FROM UniversityOrganizer o WHERE IsVerified = 1"
                          + "".join(" AND " + w for w in o_where), o_args)
    ev_where, ev_args = event_conditions({k: v for k, v in f.items() if k not in ("start", "end")})
    reviews = _one(db, "SELECT COUNT(*) FROM Review v JOIN Event e ON e.Event_id = v.Event_id "
                       "JOIN UniversityOrganizer o ON o.UniversityOrganizer_id = e.UniversityOrganizer_id "
                       "JOIN University u ON u.University_id = o.University_id "
                       f"WHERE v.Rating IS NOT NULL AND {ev_where} AND {in_period('v.ReviewDate')}", ev_args + p_args)

    # chart: student sign-ups and event registrations over time
    start = f.get("start") or (db.execute("SELECT MIN(JoinDate) FROM Student").fetchone()[0] or date.today().isoformat())[:10]
    end = f.get("end") or date.today().isoformat()
    series = []
    for b_start, b_end, label in _buckets(start, end):
        signups = _one(db, f"SELECT COUNT(*) FROM Student s WHERE {base} AND s.JoinDate BETWEEN ? AND ?",
                       s_args + [b_start, b_end])
        regs = _one(db, "SELECT COUNT(*) FROM Registration r JOIN Student s ON s.Student_id = r.Student_id "
                        "JOIN Event e ON e.Event_id = r.Event_id "
                        f"WHERE r.Status != 'Cancelled' AND e.Status != 'Deleted' AND {base} AND {type_cond} "
                        "AND r.RegistrationDate BETWEEN ? AND ?", s_args + t_args + [b_start, b_end + " 23:59"])
        series.append((label, signups, regs))
    return {
        "key": "activity", "title": "User activity",
        "cards": [("Total students", total_students, "int"), ("New students", new_students, "int"),
                  ("Active students", active, "int"), ("Organizers", organizers, "int"), ("Reviews", reviews, "int")],
        "tables": [{"title": "Sign-ups and event registrations over time",
                    "columns": [("Period", "text"), ("New students", "int"), ("Event registrations", "int")],
                    "rows": [list(x) for x in series]}],
        "series": series,
    }


def section_registrations(db, f):
    rows = event_rows(db, f)
    t = totals(rows)
    return {
        "key": "registrations", "title": "Event registrations",
        "cards": [("Events", t["events"], "int"), ("Registrations", t["registrations"], "int"),
                  ("Cancellations", t["cancellations"], "int"), ("Attendance rate", t["attendance_rate"], "pct")],
        "tables": [{"title": "Registrations per event",
                    "columns": [("Event", "text"), ("Date", "date"), ("University", "text"), ("Type", "text"),
                                ("Registered", "int"), ("Attended", "int"), ("Cancelled", "int")],
                    "rows": [[r["Title"], r["EventDate"], r["ShortName"], r["TypeName"], r["Registered"],
                              r["Attended"], r["Cancelled"]] for r in rows]}],
    }


def section_universities(db, f):
    unis = "SELECT * FROM University u WHERE 1=1"
    u_args = []
    if f.get("university"):
        unis += " AND u.University_id = ?"; u_args.append(int(f["university"]))
    if f.get("region"):
        unis += " AND u.Region = ?"; u_args.append(f["region"])
    unis += " ORDER BY u.University_Name"
    rows = event_rows(db, f, use_place=False)            # events in the period / type, any university
    by_student_uni = dict(group_registrations(db, f, "su.University_id", use_place=False))
    out, participating, hosting = [], 0, 0
    for u in db.execute(unis, u_args).fetchall():
        hosted = [r for r in rows if r["University_id"] == u["University_id"]]
        ended = [r for r in hosted if r["Ended"]]
        end_cond = " AND JoinDate <= ?" if f.get("end") else ""
        students = _one(db, "SELECT COUNT(*) FROM Student WHERE University_id = ?" + end_cond,
                        [u["University_id"]] + ([f["end"]] if f.get("end") else []))
        regs = by_student_uni.get(u["University_id"], 0)
        if hosted or regs:
            participating += 1
        if hosted:
            hosting += 1
        out.append([u["University_Name"], students, len(hosted), regs,
                    pct(sum(r["Attended"] for r in ended), sum(r["Registered"] for r in ended))])
    out.sort(key=lambda x: (-x[3], x[0]))
    return {
        "key": "universities", "title": "University engagement",
        "cards": [("Participating universities", participating, "int"),
                  ("Universities hosting events", hosting, "int")],
        "tables": [{"title": "Engagement by university",
                    "columns": [("University", "text"), ("Students", "int"), ("Events hosted", "int"),
                                ("Registrations by its students", "int"), ("Attendance rate of hosted events", "pct")],
                    "rows": out}],
    }


def section_performance(db, f):
    rows = event_rows(db, f)
    t = totals(rows)
    types = {}
    for r in rows:
        types.setdefault(r["TypeName"], []).append(r)
    type_rows = []
    for name, rs in sorted(types.items()):
        tt = totals(rs)
        type_rows.append([name, tt["events"], tt["registrations"], tt["capacity"], tt["fill_rate"],
                          tt["attendance_rate"], tt["avg_rating"]])
    top = sorted(rows, key=lambda r: (-(r["FillRate"] or 0), r["Title"]))[:5]
    return {
        "key": "performance", "title": "Platform performance",
        "cards": [("Fill rate", t["fill_rate"], "pct"), ("Average rating", t["avg_rating"], "rating"),
                  ("Attendance rate", t["attendance_rate"], "pct"),
                  ("Avg registrations per event", avg(t["registrations"], t["events"]), "rating")],
        "tables": [{"title": "Performance by event type",
                    "columns": [("Event type", "text"), ("Events", "int"), ("Registrations", "int"), ("Capacity", "int"),
                                ("Fill rate", "pct"), ("Attendance rate", "pct"), ("Average rating", "rating")],
                    "rows": type_rows},
                   {"title": "Top 5 events by fill rate",
                    "columns": [("Event", "text"), ("University", "text"), ("Registered", "int"), ("Capacity", "int"),
                                ("Fill rate", "pct"), ("Average rating", "rating")],
                    "rows": [[r["Title"], r["ShortName"], r["Registered"], r["Capacity"], r["FillRate"], r["AvgRating"]]
                             for r in top]}],
    }


SECTION_FUNCS = {"activity": section_activity, "registrations": section_registrations,
                 "universities": section_universities, "performance": section_performance}


# ------------------------------------------------------------------ formatting + export

def fmt(value, kind):
    """How a value is written on the page / in the PDF."""
    if value is None:
        return "—"
    if kind == "pct":
        return f"{value:g}%"
    if kind == "rating":
        return f"{value:.1f}"
    if kind == "date":
        return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%d %b %Y")
    return str(value)


def filters_text(f, names):
    """One line describing the chosen filters, printed at the top of exports."""
    parts = [(f"From {fmt(f['start'], 'date')}" if f.get("start") else "From the beginning") + " " +
             (f"to {fmt(f['end'], 'date')}" if f.get("end") else "to today")]
    for key, label in (("university", "University"), ("region", "Region"), ("type", "Event type")):
        if f.get(key):
            parts.append(f"{label}: {names.get(key, f[key])}")
    return " · ".join(parts)


def export_excel(section, filter_line):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = section["title"][:31]
    green, sage = PatternFill("solid", fgColor="284A3E"), PatternFill("solid", fgColor="DCE7DF")
    ws["A1"] = f"UniEvents report — {section['title']}"; ws["A1"].font = Font(size=14, bold=True, color="1A332B")
    ws["A2"] = filter_line; ws["A2"].font = Font(italic=True, color="5B6B63")
    ws["A3"] = "Generated " + datetime.now().strftime("%d %b %Y, %H:%M"); ws["A3"].font = Font(color="5B6B63")
    row = 5
    for label, value, kind in section["cards"]:
        ws.cell(row, 1, label).font = Font(bold=True)
        _excel_value(ws.cell(row, 2), value, kind)
        row += 1
    widths = {}
    for table in section["tables"]:
        row += 1
        ws.cell(row, 1, table["title"]).font = Font(size=12, bold=True, color="1A332B")
        row += 1
        for c, (name, _) in enumerate(table["columns"], 1):
            cell = ws.cell(row, c, name)
            cell.font, cell.fill = Font(bold=True, color="FFFFFF"), green
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            widths[c] = max(widths.get(c, 10), min(len(name) + 2, 30))
        for i, values in enumerate(table["rows"]):
            row += 1
            for c, ((_, kind), value) in enumerate(zip(table["columns"], values), 1):
                cell = ws.cell(row, c)
                _excel_value(cell, value, kind)
                if i % 2:
                    cell.fill = sage
                widths[c] = max(widths.get(c, 10), min(len(fmt(value, kind)) + 2, 45))
        if not table["rows"]:
            row += 1
            ws.cell(row, 1, "No data for these filters.")
        row += 1
    widths[1] = max(widths.get(1, 10), 26)
    for c, w in widths.items():
        ws.column_dimensions[get_column_letter(c)].width = w
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _excel_value(cell, value, kind):
    if value is None:
        cell.value = "—"
    elif kind == "pct":
        cell.value = value / 100; cell.number_format = "0.0%"
    elif kind == "rating":
        cell.value = value; cell.number_format = "0.0"
    elif kind == "date":
        cell.value = datetime.strptime(value[:10], "%Y-%m-%d").date(); cell.number_format = "dd mmm yyyy"
    else:
        cell.value = value


def export_pdf(section, filter_line):
    from reportlab.graphics.charts.legends import Legend
    from reportlab.graphics.charts.lineplots import LinePlot
    from reportlab.graphics.shapes import Drawing
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    forest, sage, muted = colors.HexColor("#284A3E"), colors.HexColor("#DCE7DF"), colors.HexColor("#5B6B63")
    h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=23, textColor=colors.HexColor("#1A332B"), spaceAfter=2)
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, textColor=forest, spaceBefore=10, spaceAfter=6)
    small = ParagraphStyle("s", fontName="Helvetica", fontSize=9, leading=12, textColor=muted)
    card_label = ParagraphStyle("cl", fontName="Helvetica", fontSize=8, leading=10, textColor=muted)
    card_value = ParagraphStyle("cv", fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.HexColor("#18261F"))
    cell = ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=10.5)
    head = ParagraphStyle("hd", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)

    buf = io.BytesIO()
    page = landscape(A4)
    doc = SimpleDocTemplate(buf, pagesize=page, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm, title=f"UniEvents report - {section['title']}")
    width = page[0] - 30 * mm
    story = [Paragraph(f"UniEvents report — {section['title']}", h1),
             Paragraph(filter_line + " &nbsp;·&nbsp; Generated " + datetime.now().strftime("%d %b %Y, %H:%M"), small),
             Spacer(1, 8)]

    cards = [[[Paragraph(label, card_label), Spacer(1, 3), Paragraph(fmt(v, k), card_value)]
              for label, v, k in section["cards"]]]
    ct = Table(cards, colWidths=[width / len(section["cards"])] * len(section["cards"]))
    ct.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, sage), ("INNERGRID", (0, 0), (-1, -1), 0.6, sage),
                            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                            ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F3F6F3"))]))
    story.append(ct)

    if section.get("series") and len(section["series"]) > 1:      # line chart for user activity
        story.append(Paragraph("Sign-ups and event registrations over time", h2))
        d = Drawing(width, 170)
        lp = LinePlot()
        lp.x, lp.y, lp.width, lp.height = 30, 25, width - 160, 130
        n = len(section["series"])
        lp.data = [[(i, s[1]) for i, s in enumerate(section["series"])], [(i, s[2]) for i, s in enumerate(section["series"])]]
        lp.lines[0].strokeColor, lp.lines[1].strokeColor = colors.HexColor("#E5A23A"), forest
        lp.lines[0].strokeWidth = lp.lines[1].strokeWidth = 2
        lp.xValueAxis.valueMin, lp.xValueAxis.valueMax = 0, max(n - 1, 1)
        lp.xValueAxis.valueSteps = list(range(n))
        lp.xValueAxis.labelTextFormat = lambda v: section["series"][int(v)][0] if 0 <= int(v) < n else ""
        lp.xValueAxis.labels.fontSize = lp.yValueAxis.labels.fontSize = 7
        lp.yValueAxis.valueMin = 0
        d.add(lp)
        lg = Legend()
        lg.x, lg.y, lg.fontSize, lg.alignment = width - 115, 140, 8, "right"
        lg.colorNamePairs = [(colors.HexColor("#E5A23A"), "New students"), (forest, "Event registrations")]
        d.add(lg)
        story.append(d)

    for table in section["tables"]:
        story.append(Paragraph(table["title"], h2))
        data = [[Paragraph(name, head) for name, _ in table["columns"]]]
        for values in table["rows"]:
            data.append([Paragraph(fmt(v, k).replace("&", "&amp;"), cell) for (_, k), v in zip(table["columns"], values)])
        if not table["rows"]:
            data.append([Paragraph("No data for these filters.", cell)] + [""] * (len(table["columns"]) - 1))
        first = width * (0.32 if len(table["columns"]) > 4 else 0.4)
        rest = (width - first) / (len(table["columns"]) - 1)
        t = Table(data, colWidths=[first] + [rest] * (len(table["columns"]) - 1), repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), forest),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F3")]),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.4, sage), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story.append(t)

    def footer(canvas, _doc):
        canvas.setFont("Helvetica", 8); canvas.setFillColor(muted)
        canvas.drawString(15 * mm, 8 * mm, "UniEvents · Discover, Connect, Experience")
        canvas.drawRightString(page[0] - 15 * mm, 8 * mm, f"Page {canvas.getPageNumber()}")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


# ------------------------------------------------------------------ chart helper for the web page

def line_chart(series, width=720, height=240):
    """Turns [(label, a, b), ...] into SVG coordinates for a simple two-line chart."""
    if not series:
        return None
    pad_l, pad_r, pad_t, pad_b = 36, 12, 14, 34
    top = max(max(s[1], s[2]) for s in series) or 1
    step = 5 if top <= 25 else 10 if top <= 60 else 20 if top <= 120 else 50
    top = ((top + step - 1) // step) * step
    w, h = width - pad_l - pad_r, height - pad_t - pad_b
    n = len(series)
    x = lambda i: pad_l + (w * i / (n - 1) if n > 1 else w / 2)
    y = lambda v: pad_t + h - h * v / top
    every = max(1, (n + 7) // 8)          # show at most ~8 labels on the x axis
    return {
        "width": width, "height": height, "left": pad_l, "right": width - pad_r, "bottom": pad_t + h,
        "grid": [(y(v), v) for v in range(0, top + 1, step)],
        "a": " ".join(f"{x(i):.1f},{y(s[1]):.1f}" for i, s in enumerate(series)),
        "b": " ".join(f"{x(i):.1f},{y(s[2]):.1f}" for i, s in enumerate(series)),
        "points": [(x(i), y(s[1]), y(s[2]), s[0], s[1], s[2], i % every == 0 or i == n - 1) for i, s in enumerate(series)],
    }
