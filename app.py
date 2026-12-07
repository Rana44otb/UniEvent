"""
UniEvents - Discover, Connect, Experience
Flask + SQLite backend. Run:  python app.py   then open http://127.0.0.1:5000
"""
import os
import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from functools import wraps

import qrcode
import qrcode.image.svg
from flask import (Flask, Response, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from markupsafe import Markup
from werkzeug.security import check_password_hash, generate_password_hash

import reports
from seed import GENDERS, LEVELS, MAJORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("UNIEVENTS_DB", os.path.join(BASE_DIR, "unievents.db"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "unievents-dev-key")
app.jinja_env.globals["zip"] = zip   # used by the report tables

REGIONS = ["Central", "Eastern", "Western", "Northern", "Southern"]
AUDIENCES = ["Male", "Female", "Both"]
TYPE_STYLE = {  # card colour per event type
    "Workshop": ("#8A6A1F", "WS"),
    "Course": ("#3C6455", "CO"),
    "Seminar": ("#4B6B2F", "SE"),
    "Conference": ("#1F5C63", "CF"),
    "Exhibition": ("#6B4A86", "EX"),
    "Competition": ("#2F6690", "CP"),
    "Sports Event": ("#A0412D", "SP"),
    "Networking Event": ("#5A6470", "NE"),
}


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=(), one=False):
    rows = get_db().execute(sql, args).fetchall()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


def init_db():
    from seed import SCHEMA, seed
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    seed(con)
    con.commit()
    con.close()


# ---------------------------------------------------------------- auth helpers
def current_user():
    role, uid = session.get("role"), session.get("uid")
    if not role:
        return None
    if role == "student":
        row = query("SELECT s.*, u.University_Name, u.ShortName FROM Student s "
                    "JOIN University u ON u.University_id=s.University_id WHERE Student_id=?", (uid,), True)
        name = f"{row['FirstName']} {row['LastName']}" if row else ""
    elif role == "organizer":
        row = query("SELECT o.*, u.University_Name, u.ShortName, u.City, u.Region FROM UniversityOrganizer o "
                    "JOIN University u ON u.University_id=o.University_id WHERE UniversityOrganizer_id=?", (uid,), True)
        name = row["Name"] if row else ""
    else:
        row = query("SELECT * FROM Admin WHERE Admin_id=?", (uid,), True)
        name = f"{row['FirstName']} {row['LastName']}" if row else ""
    if row is None:
        session.clear()
        return None
    return {"role": role, "id": uid, "name": name, "row": row}


def chosen_major(f):
    """The major from the list, or the student's own major when they picked "Other". None if missing."""
    if f.get("major") == "Other":
        own = f.get("other_major", "").strip()
        return own[:60] if own else None
    return f.get("major") if f.get("major") in MAJORS else None


def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            user = current_user()
            if not user:
                flash("Log in to continue.", "info")
                return redirect(url_for("login", next=request.path))
            if role and user["role"] != role:
                abort(403)
            return fn(*a, **kw)
        return wrapper
    return deco


@app.context_processor
def inject_globals():
    user = current_user()
    unread = 0
    if user and user["role"] == "student":
        seen = session.get("notif_seen", "")
        unread = sum(1 for n in build_notifications(user["id"]) if n["Date"] > seen and n["Recent"])
    return {"user": user, "unread": unread, "type_style": TYPE_STYLE, "today": date.today().isoformat()}


# ---------------------------------------------------------------- template filters
@app.template_filter("day")
def f_day(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%d")


@app.template_filter("mon")
def f_mon(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%b")


@app.template_filter("nicedate")
def f_nicedate(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%A, %d %B %Y")


@app.template_filter("when")
def f_when(d):  # "2026-11-24 09:05" -> "24 Nov 2026, 9:05 AM"
    dt = datetime.strptime(d[:16], "%Y-%m-%d %H:%M")
    return dt.strftime("%d %b %Y, ") + dt.strftime("%I:%M %p").lstrip("0")


@app.template_filter("rfmt")
def f_rfmt(value, kind="int"):  # report values: 78.5 -> "78.5%", None -> "—"
    return reports.fmt(value, kind)


@app.template_filter("shortdate")
def f_shortdate(d):
    return datetime.strptime(d[:10], "%Y-%m-%d").strftime("%d %b %Y")


@app.template_filter("time12")
def f_time12(t):
    return datetime.strptime(t, "%H:%M").strftime("%I:%M %p").lstrip("0")


def qr_svg(data):
    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, border=1)
    svg = img.to_string(encoding="unicode")
    svg = re.sub(r'width="[^"]+" height="[^"]+" ', "", svg, count=1)
    return Markup(svg)


# ---------------------------------------------------------------- shared queries
EVENT_SELECT = """
SELECT e.*, t.TypeName, u.University_id, u.University_Name, u.ShortName, u.City, u.Region, o.Name AS OrganizerName,
       a.Street, a.Building, a.Room, a.City AS AddressCity, a.Region AS AddressRegion,
       a.Building || COALESCE(', ' || NULLIF(a.Room, ''), '') || COALESCE(', ' || NULLIF(a.City, ''), '') AS Location,
       (SELECT COUNT(*) FROM Registration r WHERE r.Event_id=e.Event_id AND r.Status!='Cancelled') AS Registered,
       (SELECT ROUND(AVG(Rating),1) FROM Review v WHERE v.Event_id=e.Event_id) AS AvgRating,
       (SELECT COUNT(*) FROM Review c WHERE c.Event_id=e.Event_id AND c.Rating IS NULL) AS CommentCount
FROM Event e
JOIN Address a ON a.Address_id=e.Address_id
JOIN EventType t ON t.EventType_id=e.EventType_id
JOIN UniversityOrganizer o ON o.UniversityOrganizer_id=e.UniversityOrganizer_id
JOIN University u ON u.University_id=o.University_id
"""


MAX_COMMENT = 500  # longest comment a student can write


# Comments are saved in the Review table as reviews WITHOUT a rating (Rating is NULL).
COMMENT_COLS = "c.Review_id AS Comment_id, c.Student_id, c.Event_id, c.Comment AS Content, c.ReviewDate AS CommentDate"


def get_comments(event_id):
    """All comments on one event, newest first, with the student's name and university."""
    return query(f"SELECT {COMMENT_COLS}, s.FirstName, s.LastName, s.University_Email, u.ShortName FROM Review c "
                 "JOIN Student s ON s.Student_id=c.Student_id JOIN University u ON u.University_id=s.University_id "
                 "WHERE c.Event_id=? AND c.Rating IS NULL ORDER BY c.ReviewDate DESC, c.Review_id DESC", (event_id,))


def get_event(event_id):
    ev = query(EVENT_SELECT + " WHERE e.Event_id=?", (event_id,), True)
    if not ev:
        abort(404)
    return ev


def build_notifications(student_id):
    """Notifications are NOT saved in the database. They are built every time from the
    student's registrations, so they always show the latest event date, time and place."""
    today = date.today()
    rows = query("SELECT r.Registration_id, r.Status AS RegStatus, r.RegistrationDate, ev.* FROM Registration r "
                 "JOIN (" + EVENT_SELECT + ") ev ON ev.Event_id=r.Event_id "
                 "WHERE r.Student_id=? AND ev.Status!='Deleted'", (student_id,))
    reviewed = {r["Event_id"] for r in query("SELECT Event_id FROM Review WHERE Student_id=? AND Rating IS NOT NULL",
                                              (student_id,))}
    items = []
    for r in rows:
        when = f"{f_shortdate(r['EventDate'])}, {f_time12(r['EventTime'])} – {f_time12(r['EndTime'])}"
        if r["RegStatus"] == "Cancelled":
            items.append(("Registration cancelled", f"Your seat at {r['Title']} was released.", r["RegistrationDate"], r))
            continue
        items.append(("Registration confirmed", f"You're registered for {r['Title']} on {when}. Show your QR code at the entrance.",
                      r["RegistrationDate"], r))
        days = (datetime.strptime(r["EventDate"], "%Y-%m-%d").date() - today).days
        if r["RegStatus"] == "Registered" and 0 <= days <= 7:      # reminder during the last week
            items.append(("Event reminder", f"{r['Title']} is {'today' if days == 0 else 'in %d day%s' % (days, 's' if days > 1 else '')}: "
                          f"{when} at {r['Location']}.", (today.isoformat() + " 08:00"), r))
        if r["RegStatus"] == "Attended" and r["Event_id"] not in reviewed:
            items.append(("Thanks for attending", f"How was {r['Title']}? Leave a review to help other students.",
                          r["EventDate"] + " 23:00", r))
    recent = (today - timedelta(days=14)).isoformat()
    out = [{"Title": t, "Message": m, "Date": d, "Event_id": r["Event_id"], "Recent": d >= recent} for t, m, d, r in items]
    return sorted(out, key=lambda n: n["Date"], reverse=True)


# ================================================================ PUBLIC
@app.route("/")
def landing():
    featured = query(EVENT_SELECT + " WHERE e.Status='Active' AND e.EventDate>=? ORDER BY e.EventDate LIMIT 6",
                     (date.today().isoformat(),))
    stats = {
        "events": query("SELECT COUNT(*) c FROM Event WHERE Status='Active' AND EventDate>=?",
                        (date.today().isoformat(),), True)["c"],
        "universities": query("SELECT COUNT(*) c FROM University", one=True)["c"],
        "students": query("SELECT COUNT(*) c FROM Student", one=True)["c"],
    }
    universities = query("SELECT * FROM University ORDER BY University_Name")
    types = query("SELECT * FROM EventType ORDER BY TypeName")
    return render_template("landing.html", featured=featured, stats=stats,
                           universities=universities, types=types)


@app.route("/events")
def browse():
    q = request.args.get("q", "").strip()
    uni = request.args.get("university", "")
    region = request.args.get("region", "")
    etype = request.args.get("type", "")
    when = request.args.get("date", "")
    audience = request.args.get("audience", "")
    sql, args = EVENT_SELECT + " WHERE e.Status='Active' AND e.EventDate>=?", [date.today().isoformat()]
    if q:
        sql += " AND (e.Title LIKE ? OR e.Description LIKE ? OR u.University_Name LIKE ?)"
        args += [f"%{q}%"] * 3
    if uni:
        sql += " AND u.University_id=?"; args.append(uni)
    if region:
        sql += " AND u.Region=?"; args.append(region)
    if etype:
        sql += " AND t.EventType_id=?"; args.append(etype)
    if when:
        sql += " AND e.EventDate=?"; args.append(when)
    if audience in AUDIENCES:
        sql += " AND e.Audience=?"; args.append(audience)
    sql += " ORDER BY e.EventDate, e.EventTime"
    events = query(sql, args)
    filters = {"q": q, "university": uni, "region": region, "type": etype, "date": when, "audience": audience}
    active = sum(1 for k, v in filters.items() if v and k != "q")
    return render_template("events.html", events=events, filters=filters, active=active,
                           universities=query("SELECT * FROM University ORDER BY University_Name"),
                           types=query("SELECT * FROM EventType ORDER BY TypeName"), regions=REGIONS, audiences=AUDIENCES)


@app.route("/events/<int:event_id>")
def event_detail(event_id):
    ev = get_event(event_id)
    reg = None
    user = current_user()
    if user and user["role"] == "student":
        reg = query("SELECT * FROM Registration WHERE Student_id=? AND Event_id=?", (user["id"], event_id), True)
    reviews = query("SELECT v.*, s.FirstName, s.LastName, u.ShortName FROM Review v "
                    "JOIN Student s ON s.Student_id=v.Student_id JOIN University u ON u.University_id=s.University_id "
                    "WHERE v.Event_id=? AND v.Rating IS NOT NULL ORDER BY v.ReviewDate DESC", (event_id,))
    comments = get_comments(event_id)
    seats_left = max(ev["Capacity"] - ev["Registered"], 0)
    return render_template("event_detail.html", ev=ev, reg=reg, reviews=reviews, comments=comments,
                           seats_left=seats_left, max_comment=MAX_COMMENT)


# ================================================================ AUTH
@app.route("/organizer/login", methods=["GET", "POST"])
def organizer_login():
    return login(portal="organizer")


@app.route("/login", methods=["GET", "POST"])
def login(portal="student"):
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        for role, table, idcol, emailcol in [("student", "Student", "Student_id", "University_Email"),
                                             ("organizer", "UniversityOrganizer", "UniversityOrganizer_id", "Email"),
                                             ("admin", "Admin", "Admin_id", "University_Email")]:
            row = query(f"SELECT * FROM {table} WHERE lower({emailcol})=?", (email,), True)
            if row and check_password_hash(row["Password"], pw):
                if role == "organizer" and not row["IsVerified"]:
                    flash("Your organizer account is waiting for admin verification.", "warning")
                    return redirect(request.path)
                session.clear()
                session["role"], session["uid"] = role, row[idcol]
                nxt = request.args.get("next")
                if nxt and nxt.startswith("/"):
                    return redirect(nxt)
                return redirect(url_for({"student": "browse", "organizer": "org_dashboard", "admin": "admin_dashboard"}[role]))
        flash("Email or password is incorrect. Check both and try again.", "error")
    return render_template("login.html", portal=portal)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    role = request.values.get("role", "student")
    universities = query("SELECT * FROM University ORDER BY University_Name")
    if request.method == "POST":
        f = request.form
        email = f.get("email", "").strip().lower()
        uni = query("SELECT * FROM University WHERE University_id=?", (f.get("university"),), True)
        errors = []
        if not uni:
            errors.append("Choose your university.")
        elif not email.endswith("@" + uni["EmailDomain"]):
            errors.append(f"Use your official {uni['ShortName']} email ending in @{uni['EmailDomain']}.")
        if role == "student" and (not chosen_major(f) or f.get("level") not in LEVELS):
            errors.append("Choose your major and academic level. If you pick “Other”, write your major.")
        if role == "student" and f.get("gender") not in GENDERS:
            errors.append("Choose your gender.")
        if len(f.get("password", "")) < 8:
            errors.append("Password needs at least 8 characters.")
        if f.get("password") != f.get("confirm"):
            errors.append("Passwords don't match.")
        taken = query("SELECT 1 FROM Student WHERE lower(University_Email)=? UNION "
                      "SELECT 1 FROM UniversityOrganizer WHERE lower(Email)=?", (email, email), True)
        if taken:
            errors.append("An account with this email already exists. Log in instead.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("signup.html", role=role, universities=universities, form=f,
                                   majors=MAJORS, levels=LEVELS, genders=GENDERS)
        pw = generate_password_hash(f["password"])
        if role == "organizer":
            execute("INSERT INTO UniversityOrganizer(University_id,Name,Email,Phone,Password,IsVerified) "
                    "VALUES(?,?,?,?,?,0)", (uni["University_id"], f.get("name", "").strip(), email, f.get("phone", ""), pw))
            flash("Account created. An admin will verify it before you can publish events.", "success")
            return redirect(url_for("login"))
        sid = execute("INSERT INTO Student(University_id,FirstName,LastName,University_Email,Phone,Region,Password,JoinDate,"
                      "Major,AcademicLevel,Gender) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                      (uni["University_id"], f.get("first", "").strip(), f.get("last", "").strip(), email,
                       f.get("phone", ""), uni["Region"], pw, date.today().isoformat(), chosen_major(f), f["level"], f["gender"]))
        session.clear()
        session["role"], session["uid"] = "student", sid
        flash("Your account is ready. Start exploring events.", "success")
        return redirect(url_for("browse"))
    return render_template("signup.html", role=role, universities=universities, form={}, majors=MAJORS, levels=LEVELS, genders=GENDERS)


@app.route("/logout")
def logout():
    session.clear()
    flash("You're logged out.", "info")
    return redirect(url_for("landing"))


# ================================================================ STUDENT
@app.route("/events/<int:event_id>/register", methods=["POST"])
@login_required("student")
def register_event(event_id):
    ev = get_event(event_id)
    sid = session["uid"]
    existing = query("SELECT * FROM Registration WHERE Student_id=? AND Event_id=?", (sid, event_id), True)
    if existing and existing["Status"] != "Cancelled":
        flash("You're already registered for this event.", "info")
        return redirect(url_for("ticket", reg_id=existing["Registration_id"]))
    if ev["Registered"] >= ev["Capacity"]:
        flash("This event is full. Registration is closed.", "error")
        return redirect(url_for("event_detail", event_id=event_id))
    code = "UE-" + secrets.token_hex(4).upper()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    if existing:
        execute("UPDATE Registration SET Status='Registered', RegistrationDate=?, QRCode=? WHERE Registration_id=?",
                (now, code, existing["Registration_id"]))
        reg_id = existing["Registration_id"]
    else:
        reg_id = execute("INSERT INTO Registration(Student_id,Event_id,RegistrationDate,Status,QRCode) "
                         "VALUES(?,?,?,'Registered',?)", (sid, event_id, now, code))
    return redirect(url_for("registration_confirmed", reg_id=reg_id))


@app.route("/registrations/<int:reg_id>/confirmed")
@login_required("student")
def registration_confirmed(reg_id):
    reg = query("SELECT * FROM Registration WHERE Registration_id=? AND Student_id=?", (reg_id, session["uid"]), True)
    if not reg:
        abort(404)
    return render_template("registration_confirmed.html", reg=reg, ev=get_event(reg["Event_id"]))


@app.route("/tickets/<int:reg_id>")
@login_required("student")
def ticket(reg_id):
    reg = query("SELECT * FROM Registration WHERE Registration_id=? AND Student_id=?", (reg_id, session["uid"]), True)
    if not reg:
        abort(404)
    ev = get_event(reg["Event_id"])
    return render_template("ticket.html", reg=reg, ev=ev, qr=qr_svg(reg["QRCode"]))


@app.route("/my-events")
@login_required("student")
def my_events():
    rows = query("SELECT r.Registration_id, r.Status AS RegStatus, r.QRCode, ev.* FROM Registration r "
                 "JOIN (" + EVENT_SELECT + ") ev ON ev.Event_id=r.Event_id WHERE r.Student_id=? "
                 "ORDER BY ev.EventDate", (session["uid"],))
    t = date.today().isoformat()
    upcoming = [r for r in rows if r["RegStatus"] == "Registered" and r["EventDate"] >= t]
    past = [r for r in rows if r["RegStatus"] == "Attended" or (r["RegStatus"] == "Registered" and r["EventDate"] < t)]
    cancelled = [r for r in rows if r["RegStatus"] == "Cancelled"]
    return render_template("my_events.html", upcoming=upcoming, past=past, cancelled=cancelled)


@app.route("/registrations/<int:reg_id>/cancel", methods=["POST"])
@login_required("student")
def cancel_registration(reg_id):
    reg = query("SELECT * FROM Registration WHERE Registration_id=? AND Student_id=?", (reg_id, session["uid"]), True)
    if not reg or reg["Status"] != "Registered":
        abort(404)
    execute("UPDATE Registration SET Status='Cancelled' WHERE Registration_id=?", (reg_id,))
    ev = get_event(reg["Event_id"])
    flash("Registration cancelled. Your seat was released.", "info")
    return redirect(url_for("my_events"))


@app.route("/events/<int:event_id>/review", methods=["POST"])
@login_required("student")
def write_review(event_id):
    get_event(event_id)
    rating = int(request.form.get("rating", 0) or 0)
    comment = request.form.get("comment", "").strip()
    if not 1 <= rating <= 5 or not comment:
        flash("Pick a rating and write a short comment.", "error")
    else:
        execute("INSERT INTO Review(Student_id,Event_id,Rating,Comment,ReviewDate) VALUES(?,?,?,?,?)",
                (session["uid"], event_id, rating, comment, date.today().isoformat()))
        flash("Review posted.", "success")
    return redirect(url_for("event_detail", event_id=event_id) + "#reviews")


@app.route("/reviews/<int:review_id>/delete", methods=["POST"])
@login_required()
def delete_review(review_id):
    rv = query("SELECT * FROM Review WHERE Review_id=?", (review_id,), True)
    user = current_user()
    if not rv or not (user["role"] == "admin" or (user["role"] == "student" and rv["Student_id"] == user["id"])):
        abort(403)
    if user["role"] == "admin":
        execute("UPDATE Review SET Admin_id=? WHERE Review_id=?", (user["id"], review_id))
    execute("DELETE FROM Review WHERE Review_id=?", (review_id,))
    flash("Review deleted.", "info")
    return redirect(request.referrer or url_for("landing"))


# ---------------------------------------------------------------- comments
@app.route("/events/<int:event_id>/comments", methods=["POST"])
@login_required("student")
def add_comment(event_id):
    ev = get_event(event_id)
    if ev["Status"] == "Deleted":
        abort(404)
    text = request.form.get("content", "").strip()
    if not text:
        flash("Write something before posting your comment.", "error")
    elif len(text) > MAX_COMMENT:
        flash(f"Comments can be up to {MAX_COMMENT} characters.", "error")
    else:
        execute("INSERT INTO Review(Student_id,Event_id,Rating,Comment,ReviewDate) VALUES(?,?,NULL,?,?)",
                (session["uid"], event_id, text, datetime.now().strftime("%Y-%m-%d %H:%M")))
        flash("Comment posted.", "success")
    return redirect(url_for("event_detail", event_id=event_id) + "#comments")


@app.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required()
def delete_comment(comment_id):
    cm = query("SELECT c.*, e.UniversityOrganizer_id FROM Review c JOIN Event e ON e.Event_id=c.Event_id "
               "WHERE c.Review_id=? AND c.Rating IS NULL", (comment_id,), True)
    user = current_user()
    if not cm:
        abort(404)
    allowed = (user["role"] == "admin"
               or (user["role"] == "student" and cm["Student_id"] == user["id"])          # the writer
               or (user["role"] == "organizer" and cm["UniversityOrganizer_id"] == user["id"]))  # event owner
    if not allowed:
        abort(403)
    execute("DELETE FROM Review WHERE Review_id=? AND Rating IS NULL", (comment_id,))
    flash("Comment deleted.", "info")
    return redirect(request.referrer or url_for("event_detail", event_id=cm["Event_id"]))


@app.route("/notifications")
@login_required("student")
def notifications():
    items = build_notifications(session["uid"])
    seen = session.get("notif_seen", "")
    for n in items:
        n["IsRead"] = not (n["Date"] > seen and n["Recent"])
    session["notif_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M")   # remembered in the login session only
    return render_template("notifications.html", items=items)


@app.route("/profile", methods=["GET", "POST"])
@login_required("student")
def profile():
    if request.method == "POST":
        f = request.form
        execute("UPDATE Student SET FirstName=?, LastName=?, Phone=?, Region=?, Major=?, AcademicLevel=?, Gender=? "
                "WHERE Student_id=?",
                (f["first"].strip(), f["last"].strip(), f.get("phone", ""), f.get("region", ""),
                 chosen_major(f),
                 f.get("level") if f.get("level") in LEVELS else None,
                 f.get("gender") if f.get("gender") in GENDERS else None, session["uid"]))
        flash("Profile saved.", "success")
        return redirect(url_for("profile"))
    stats = query("SELECT SUM(Status='Registered') reg, SUM(Status='Attended') att FROM Registration WHERE Student_id=?",
                  (session["uid"],), True)
    return render_template("profile.html", regions=REGIONS, stats=stats, majors=MAJORS, levels=LEVELS, genders=GENDERS)


# ================================================================ ORGANIZER
@app.route("/organizer")
@login_required("organizer")
def org_dashboard():
    oid = session["uid"]
    events = query(EVENT_SELECT + " WHERE e.UniversityOrganizer_id=? ORDER BY e.EventDate", (oid,))
    totals = query("SELECT COUNT(DISTINCT r.Registration_id) regs, "
                   "SUM(r.Status='Attended') att FROM Registration r JOIN Event e ON e.Event_id=r.Event_id "
                   "WHERE e.UniversityOrganizer_id=? AND r.Status!='Cancelled'", (oid,), True)
    events = [e for e in events if e["Status"] != "Deleted"]
    upcoming = [e for e in events if e["EventDate"] >= date.today().isoformat()]
    by_uni = query("SELECT u.ShortName, COUNT(*) n FROM Registration r JOIN Event e ON e.Event_id=r.Event_id "
                   "JOIN Student s ON s.Student_id=r.Student_id JOIN University u ON u.University_id=s.University_id "
                   "WHERE e.UniversityOrganizer_id=? AND r.Status!='Cancelled' GROUP BY u.ShortName ORDER BY n DESC LIMIT 5", (oid,))
    latest = query(f"SELECT {COMMENT_COLS}, s.FirstName, s.LastName, e.Title FROM Review c "
                   "JOIN Student s ON s.Student_id=c.Student_id JOIN Event e ON e.Event_id=c.Event_id "
                   "WHERE e.UniversityOrganizer_id=? AND e.Status!='Deleted' AND c.Rating IS NULL "
                   "ORDER BY c.ReviewDate DESC, c.Review_id DESC LIMIT 4", (oid,))
    return render_template("organizer/dashboard.html", events=events, upcoming=upcoming,
                           totals=totals, by_uni=by_uni, latest=latest)


def event_form_data(f):
    return (f["title"].strip(), f["description"].strip(), f["date"], f["time"], f.get("end_time", ""),
            int(f.get("capacity") or 0), f.get("requirements", "").strip(), int(f["type"]),
            f.get("audience") if f.get("audience") in AUDIENCES else "Both")


def address_form_data(f):
    """Street, City, Region, Building, Room — saved in the Address table."""
    return (f.get("street", "").strip() or None, f["city"].strip(), f["region"], f["building"].strip(),
            f.get("room", "").strip() or None)


def validate_event(f):
    errs = []
    if not f.get("title", "").strip():
        errs.append("Add an event title.")
    if not f.get("date") or f["date"] < date.today().isoformat():
        errs.append("Pick an event date from today onwards.")
    if not f.get("time"):
        errs.append("Add a start time.")
    if not f.get("end_time"):
        errs.append("Add an end time.")
    elif f.get("time") and f["end_time"] <= f["time"]:
        errs.append("End time must be after the start time.")
    if not f.get("building", "").strip():
        errs.append("Add the building or venue name.")
    if not f.get("city", "").strip():
        errs.append("Add the city.")
    if f.get("region") not in REGIONS:
        errs.append("Choose the region.")
    if not (f.get("capacity") or "").isdigit() or int(f["capacity"]) < 1:
        errs.append("Capacity must be at least 1 seat.")
    if f.get("audience") not in AUDIENCES:
        errs.append("Choose who can attend: male students, female students or both.")
    return errs


@app.route("/organizer/events/new", methods=["GET", "POST"])
@login_required("organizer")
def org_add_event():
    types = query("SELECT * FROM EventType ORDER BY TypeName")
    if request.method == "POST":
        errs = validate_event(request.form)
        if errs:
            for e in errs:
                flash(e, "error")
            return render_template("organizer/event_form.html", types=types, form=request.form, ev=None, regions=REGIONS)
        t, d, dt, tm, et, cap, req, typ, aud = event_form_data(request.form)
        addr_id = execute("INSERT INTO Address(Street,City,Region,Building,Room) VALUES(?,?,?,?,?)",
                          address_form_data(request.form))
        eid = execute("INSERT INTO Event(UniversityOrganizer_id,EventType_id,Address_id,Title,Description,EventDate,EventTime,"
                      "EndTime,Capacity,Requirements,Audience,Status) VALUES(?,?,?,?,?,?,?,?,?,?,?,'Active')",
                      (session["uid"], typ, addr_id, t, d, dt, tm, et, cap, req, aud))
        return redirect(url_for("org_published", event_id=eid))
    me = current_user()["row"]
    return render_template("organizer/event_form.html", types=types, ev=None, regions=REGIONS,
                           form={"audience": "Both", "city": me["City"], "region": me["Region"]})


@app.route("/organizer/events/<int:event_id>/published")
@login_required("organizer")
def org_published(event_id):
    return render_template("organizer/published.html", ev=own_event(event_id))


@app.route("/organizer/events")
@login_required("organizer")
def org_manage():
    events = query(EVENT_SELECT + " WHERE e.UniversityOrganizer_id=? AND e.Status!='Deleted' ORDER BY e.EventDate",
                   (session["uid"],))
    return render_template("organizer/manage.html", events=events)


def own_event(event_id):
    ev = get_event(event_id)
    if ev["UniversityOrganizer_id"] != session["uid"]:
        abort(403)
    return ev


@app.route("/organizer/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required("organizer")
def org_edit_event(event_id):
    ev = own_event(event_id)
    types = query("SELECT * FROM EventType ORDER BY TypeName")
    if request.method == "POST":
        errs = validate_event(request.form)
        if errs:
            for e in errs:
                flash(e, "error")
            return render_template("organizer/event_form.html", types=types, form=request.form, ev=ev, regions=REGIONS)
        t, d, dt, tm, et, cap, req, typ, aud = event_form_data(request.form)
        execute("UPDATE Address SET Street=?,City=?,Region=?,Building=?,Room=? WHERE Address_id=?",
                address_form_data(request.form) + (ev["Address_id"],))
        execute("UPDATE Event SET Title=?,Description=?,EventDate=?,EventTime=?,EndTime=?,Capacity=?,"
                "Requirements=?,EventType_id=?,Audience=? WHERE Event_id=?",
                (t, d, dt, tm, et, cap, req, typ, aud, event_id))
        flash("Changes saved. Registered students see the new details in their notifications.", "success")
        return redirect(url_for("org_manage"))
    form = {"title": ev["Title"], "description": ev["Description"], "date": ev["EventDate"], "time": ev["EventTime"], "end_time": ev["EndTime"],
            "building": ev["Building"], "room": ev["Room"] or "", "street": ev["Street"] or "",
            "city": ev["AddressCity"], "region": ev["AddressRegion"], "capacity": ev["Capacity"],
            "requirements": ev["Requirements"], "type": ev["EventType_id"], "audience": ev["Audience"]}
    return render_template("organizer/event_form.html", types=types, form=form, ev=ev, regions=REGIONS)


@app.route("/organizer/events/<int:event_id>/delete", methods=["POST"])
@login_required("organizer")
def org_delete_event(event_id):
    own_event(event_id)
    execute("UPDATE Event SET Status='Deleted' WHERE Event_id=?", (event_id,))
    flash("Event deleted.", "info")
    return redirect(url_for("org_manage"))


@app.route("/organizer/events/<int:event_id>/registrations")
@login_required("organizer")
def org_registrations(event_id):
    ev = own_event(event_id)
    regs = query("SELECT r.*, s.FirstName, s.LastName, s.University_Email, u.ShortName, a.AttendanceTime "
                 "FROM Registration r JOIN Student s ON s.Student_id=r.Student_id "
                 "JOIN University u ON u.University_id=s.University_id "
                 "LEFT JOIN Attendance a ON a.Registration_id=r.Registration_id "
                 "WHERE r.Event_id=? AND r.Status!='Cancelled' ORDER BY r.RegistrationDate", (event_id,))
    attended = sum(1 for r in regs if r["Status"] == "Attended")
    return render_template("organizer/registrations.html", ev=ev, regs=regs, attended=attended)


@app.route("/organizer/events/<int:event_id>/comments")
@login_required("organizer")
def org_comments(event_id):
    ev = own_event(event_id)
    reviews = query("SELECT v.*, s.FirstName, s.LastName, s.University_Email, u.ShortName FROM Review v "
                    "JOIN Student s ON s.Student_id=v.Student_id JOIN University u ON u.University_id=s.University_id "
                    "WHERE v.Event_id=? AND v.Rating IS NOT NULL ORDER BY v.ReviewDate DESC", (event_id,))
    tab = "reviews" if request.args.get("tab") == "reviews" else "comments"
    return render_template("organizer/comments.html", ev=ev, comments=get_comments(event_id), reviews=reviews, tab=tab)


@app.route("/organizer/profile", methods=["GET", "POST"])
@login_required("organizer")
def org_profile():
    oid = session["uid"]
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("The organization name can't be empty.", "error")
        else:
            execute("UPDATE UniversityOrganizer SET Name=?, Phone=? WHERE UniversityOrganizer_id=?",
                    (name, request.form.get("phone", "").strip(), oid))
            flash("Profile saved.", "success")
        return redirect(url_for("org_profile"))
    stats = query("SELECT COUNT(*) events, SUM(e.EventDate>=?) upcoming, "
                  "(SELECT COUNT(*) FROM Registration r JOIN Event x ON x.Event_id=r.Event_id "
                  " WHERE x.UniversityOrganizer_id=? AND x.Status!='Deleted' AND r.Status!='Cancelled') regs, "
                  "(SELECT ROUND(AVG(v.Rating),1) FROM Review v JOIN Event x ON x.Event_id=v.Event_id "
                  " WHERE x.UniversityOrganizer_id=? AND x.Status!='Deleted') rating "
                  "FROM Event e WHERE e.UniversityOrganizer_id=? AND e.Status!='Deleted'",
                  (date.today().isoformat(), oid, oid, oid), True)
    uni = query("SELECT * FROM University WHERE University_id=?", (current_user()["row"]["University_id"],), True)
    return render_template("organizer/profile.html", stats=stats, uni=uni)


# ---------------------------------------------------------------- reports
@app.route("/organizer/reports")
@login_required("organizer")
def org_reports():
    f, error = reports.parse_filters(request.args)
    my_events = query("SELECT Event_id, Title, EventDate FROM Event WHERE UniversityOrganizer_id=? AND Status!='Deleted' "
                      "ORDER BY EventDate DESC", (session["uid"],))
    data = None if error else reports.organizer_report(get_db(), f, session["uid"])
    period = None if error else reports.period_label(get_db(), f, "events", session["uid"])
    return render_template("organizer/reports.html", f=f, error=error, data=data, my_events=my_events, period=period,
                           types=query("SELECT * FROM EventType ORDER BY TypeName"))


@app.route("/organizer/checkin", methods=["GET", "POST"])
@login_required("organizer")
def org_checkin():
    oid = session["uid"]
    events = query(EVENT_SELECT + " WHERE e.UniversityOrganizer_id=? AND e.Status='Active' ORDER BY e.EventDate", (oid,))
    selected = request.values.get("event", type=int) or (events[0]["Event_id"] if events else None)
    result = None
    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        reg = query("SELECT r.*, s.FirstName, s.LastName, s.University_Email, u.University_Name, u.ShortName, e.Title, e.UniversityOrganizer_id "
                    "FROM Registration r JOIN Student s ON s.Student_id=r.Student_id "
                    "JOIN University u ON u.University_id=s.University_id JOIN Event e ON e.Event_id=r.Event_id "
                    "WHERE r.QRCode=?", (code,), True)
        if not reg or reg["UniversityOrganizer_id"] != oid:
            result = {"kind": "error", "title": "Ticket not recognised",
                      "msg": f"No registration matches {code or 'this code'} for your events. Ask the student to open the ticket again."}
        elif reg["Event_id"] != selected:
            result = {"kind": "error", "title": "Wrong event",
                      "msg": f"This ticket is for {reg['Title']}. Switch events above to check this student in."}
        elif reg["Status"] == "Cancelled":
            result = {"kind": "error", "title": "Registration cancelled",
                      "msg": f"{reg['FirstName']} {reg['LastName']} cancelled this registration."}
        elif reg["Status"] == "Attended":
            a = query("SELECT * FROM Attendance WHERE Registration_id=?", (reg["Registration_id"],), True)
            result = {"kind": "warning", "title": "Already checked in", "reg": reg,
                      "msg": f"Checked in at {f_time12(a['AttendanceTime']) if a else 'an earlier time'}."}
        else:
            now = datetime.now()
            execute("INSERT INTO Attendance(Registration_id,AttendanceDate,AttendanceTime,Status) VALUES(?,?,?,'Present')",
                    (reg["Registration_id"], now.strftime("%Y-%m-%d"), now.strftime("%H:%M")))
            execute("UPDATE Registration SET Status='Attended' WHERE Registration_id=?", (reg["Registration_id"],))
            result = {"kind": "success", "title": "Attendance confirmed", "reg": reg,
                      "msg": f"Attendance recorded at {f_time12(now.strftime('%H:%M'))}."}
    counts = None
    if selected:
        counts = query("SELECT SUM(Status!='Cancelled') total, SUM(Status='Attended') att FROM Registration WHERE Event_id=?",
                       (selected,), True)
    return render_template("organizer/checkin.html", events=events, selected=selected, result=result, counts=counts)


# ================================================================ ADMIN
@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    pending = query("SELECT o.*, u.University_Name FROM UniversityOrganizer o JOIN University u "
                    "ON u.University_id=o.University_id WHERE IsVerified=0")
    reviews = query("SELECT v.*, s.FirstName, s.LastName, e.Title FROM Review v JOIN Student s ON s.Student_id=v.Student_id "
                    "JOIN Event e ON e.Event_id=v.Event_id WHERE v.Rating IS NOT NULL ORDER BY v.ReviewDate DESC LIMIT 20")
    stats = {k: query(sql, one=True)["c"] for k, sql in {
        "Students": "SELECT COUNT(*) c FROM Student",
        "Organizers": "SELECT COUNT(*) c FROM UniversityOrganizer WHERE IsVerified=1",
        "Active events": "SELECT COUNT(*) c FROM Event WHERE Status='Active'",
        "Registrations": "SELECT COUNT(*) c FROM Registration WHERE Status!='Cancelled'",
        "Check-ins": "SELECT COUNT(*) c FROM Attendance",
    }.items()}
    by_uni = query("SELECT u.University_Name, COUNT(r.Registration_id) n FROM University u "
                   "LEFT JOIN Student s ON s.University_id=u.University_id "
                   "LEFT JOIN Registration r ON r.Student_id=s.Student_id AND r.Status!='Cancelled' "
                   "GROUP BY u.University_id ORDER BY n DESC")
    return render_template("admin.html", pending=pending, reviews=reviews, stats=stats, by_uni=by_uni)


@app.route("/admin/profile", methods=["GET", "POST"])
@login_required("admin")
def admin_profile():
    if request.method == "POST":
        first, last = request.form.get("first", "").strip(), request.form.get("last", "").strip()
        if not first or not last:
            flash("First and last name can't be empty.", "error")
        else:
            execute("UPDATE Admin SET FirstName=?, LastName=? WHERE Admin_id=?", (first, last, session["uid"]))
            flash("Profile saved.", "success")
        return redirect(url_for("admin_profile"))
    stats = query("SELECT (SELECT COUNT(*) FROM University WHERE Admin_id=?) unis, "
                  "(SELECT COUNT(*) FROM UniversityOrganizer WHERE IsVerified=1) verified, "
                  "(SELECT COUNT(*) FROM UniversityOrganizer WHERE IsVerified=0) pending, "
                  "(SELECT COUNT(*) FROM Review) reviews", (session["uid"],), True)
    return render_template("admin_profile.html", stats=stats)


def admin_report_section(section_key):
    """Shared by the admin reports page and its PDF / Excel export, so they always show the same numbers."""
    if section_key not in reports.SECTION_FUNCS:
        section_key = "activity"
    f, error = reports.parse_filters(request.args)
    section = None if error else reports.SECTION_FUNCS[section_key](get_db(), f)
    return section_key, f, error, section


def filter_names(f):
    names = {"region": f.get("region")}
    if f.get("university"):
        u = query("SELECT University_Name FROM University WHERE University_id=?", (f["university"],), True)
        names["university"] = u["University_Name"] if u else f["university"]
    if f.get("type"):
        t = query("SELECT TypeName FROM EventType WHERE EventType_id=?", (f["type"],), True)
        names["type"] = t["TypeName"] if t else f["type"]
    return names


@app.route("/admin/reports")
@login_required("admin")
def admin_reports():
    key, f, error, section = admin_report_section(request.args.get("section", "activity"))
    chart = reports.line_chart(section["series"]) if section and section.get("series") else None
    period = None if error else reports.period_label(get_db(), f, "activity" if key == "activity" else "events")
    return render_template("admin_reports.html", key=key, f=f, error=error, section=section, chart=chart, period=period,
                           sections=reports.SECTIONS, regions=REGIONS,
                           universities=query("SELECT * FROM University ORDER BY University_Name"),
                           types=query("SELECT * FROM EventType ORDER BY TypeName"))


@app.route("/admin/reports/export")
@login_required("admin")
def admin_reports_export():
    key, f, error, section = admin_report_section(request.args.get("section", "activity"))
    if error:
        flash(error, "error")
        return redirect(url_for("admin_reports", **request.args))
    line = reports.filters_text(f, filter_names(f))
    name = f"UniEvents_{section['title'].replace(' ', '_')}_{date.today().isoformat()}"
    if request.args.get("format") == "excel":
        return Response(reports.export_excel(section, line),
                        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f"attachment; filename={name}.xlsx"})
    return Response(reports.export_pdf(section, line), mimetype="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={name}.pdf"})


@app.route("/admin/organizers/<int:oid>/verify", methods=["POST"])
@login_required("admin")
def admin_verify(oid):
    execute("UPDATE UniversityOrganizer SET IsVerified=1 WHERE UniversityOrganizer_id=?", (oid,))
    flash("Organizer verified. They can now publish events.", "success")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(403)
@app.errorhandler(404)
def http_error(e):
    return render_template("error.html", code=e.code), e.code


if not os.path.exists(DB_PATH):
    with app.app_context():
        init_db()
else:
    from seed import SCHEMA
    _con = sqlite3.connect(DB_PATH)
    _old = "Address_id" not in [r[1] for r in _con.execute("PRAGMA table_info(Event)")]
    if _old:   # database from an older version (no Address table): keep a backup and start fresh
        _con.close()
        os.replace(DB_PATH, DB_PATH.replace(".db", "_old_backup.db"))
        print(" * Old database moved to unievents_old_backup.db — creating the new one.")
        with app.app_context():
            init_db()
        _con = sqlite3.connect(DB_PATH)
    _con.executescript(SCHEMA)
    _cols = [r[1] for r in _con.execute("PRAGMA table_info(Student)")]
    for _col in ("Major", "AcademicLevel", "Gender"):   # columns added after the first version
        if _col not in _cols:
            _con.execute(f"ALTER TABLE Student ADD COLUMN {_col} TEXT")
    _con.commit()
    _con.close()

if __name__ == "__main__":
    app.run(debug=True)
