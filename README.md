# UniEvents — Discover • Connect • Experience

University events platform for Saudi universities (MIS 451 Capstone).
Students discover and register for events at any university and get a QR ticket;
university organizers publish events, follow registrations and scan QR codes to record attendance.

**Stack:** HTML + CSS + JavaScript · Python + Flask · SQLite

---

## How to run

### Option 1 — one click
- **Windows:** double-click `run_windows.bat`
- **Mac / Linux:** run `./run_mac_linux.sh` in a terminal

Then open **http://127.0.0.1:5000** in your browser.

### Option 2 — manually
```bash
pip install -r requirements.txt
python app.py
```

The database file `unievents.db` is created automatically with demo data the first time the app runs.
To reset everything back to the demo data, stop the app, delete `unievents.db` and run it again.

---

## Demo accounts

| Role | Login page | Email | Password |
|---|---|---|---|
| Student | Log in | `nora@jic.edu.sa` | `student123` |
| University organizer | Organizer login | `activities@jic.edu.sa` | `organizer123` |
| Admin | Log in | `admin@unievents.sa` | `admin1234` |

Other demo students: `abeer@jic.edu.sa`, `lama@kau.edu.sa`, `sara@ksu.edu.sa`, `yara@kfupm.edu.sa`, `hessa@iau.edu.sa` (password `student123`).

---

## Main use cases

**Use case 1 — Student: discover and register for an event**
Landing page → Log in → Events → Search & filter (university, region, event type, date, event audience)
→ Event details → Register → Registration successful → My registered events → QR code

**Use case 2 — University organizer: create and manage an event**
Organizer login → Dashboard → Add new event → Event published → Manage events
→ (Edit event / Delete) → View registrations → Scan QR code → Attendance confirmed

## Reports

**Organizer → Reports** (only the organizer's own events)
- Filters: date range, event, event type — everything updates when a filter changes
- Cards: Total events, Registrations, Attended, Attendance rate, Average rating
- Event performance table (click a row → that event's registration list)
- Charts: registrations & attendance by event type, by university, by major, by academic level

**Admin → Reports** (whole platform) — filters: date range, university, region, event type
- User activity: Total / New / Active students, Organizers, Reviews + line chart over time
- Event registrations: Events, Registrations, Cancellations, Attendance rate + table per event
- University engagement: Participating universities + table per university
- Platform performance: Fill rate, Average rating + performance by event type, top 5 events
- **Export** the section you are viewing as **PDF** or **Excel**, with the same filters

How the numbers are calculated (all from the existing tables, see `reports.py`):

| Indicator | Calculation |
|---|---|
| Registrations | registrations that are not cancelled |
| Attended | registrations with a confirmed attendance (each counted once) |
| Attendance rate | Attended ÷ Registrations × 100, ended events only |
| Fill rate | Registrations ÷ Capacity × 100 |
| Cancellations | registrations with status Cancelled |
| Average rating | average of Review.Rating |
| New students | JoinDate inside the period |
| Active students | at least one registration inside the period |

If a denominator is 0 the page shows "—". A start date after the end date shows an error message.

Decisions applied: Registration → Attendance is **zero or one**, Event → Registration is **zero or more**,
Platform performance = **fill rate and rating**.

---

## Other features
- Sign up for students and organizers (university email domain is checked)
- Organizer accounts must be verified by the admin before they can log in
- Event audience: Male / Female / Both (set by the organizer, filter for students)
- Start time and end time for every event
- Event types: Workshop, Course, Seminar, Conference, Exhibition, Competition, Sports Event, Networking Event
- Cancel registration (the seat is released), register again
- Notifications (registration confirmed, cancelled, reminders, thanks for attending) — built on the fly, not stored
- **Event comments**: any student can write a comment or question on an event and read everyone's comments;
  the organizer sees all comments on their events (Manage events → Comments, dashboard "Latest comments")
  and can remove inappropriate ones. Students can delete their own comments.
- Reviews and ratings for attended events, admin can remove reviews
- QR check-in with feedback: confirmed / already checked in / invalid ticket / wrong event
- Camera QR scanning in the browser, or type the ticket code
- Student profile, admin overview (verify organizers, statistics by university)
- Confirmation dialogs for important actions, clear error messages, responsive layout (works on phones)

---

## Database (SQLite) — tables

| Table | Main fields |
|---|---|
| Admin | Admin_id, FirstName, LastName, University_Email, Password |
| University | University_id, Admin_id, University_Name, ShortName, Region, City, Website, EmailDomain |
| UniversityOrganizer | UniversityOrganizer_id, University_id, Name, Email, Phone, Password, IsVerified |
| Student | Student_id, University_id, FirstName, LastName, University_Email, Phone, Region, Password, JoinDate, **Major**, **AcademicLevel** |
| EventType | EventType_id, TypeName, Description |
| Address | Address_id, Street, City, Region, Building, Room |
| Event | Event_id, UniversityOrganizer_id, EventType_id, **Address_id**, Title, Description, EventDate, **StartTime** (column `EventTime`), **EndTime**, Capacity, Requirements, **Audience**, Status |
| Registration | Registration_id, Student_id, Event_id, RegistrationDate, Status, QRCode |
| Attendance | Attendance_id, Registration_id, AttendanceDate, AttendanceTime, Status |
| Review | Review_id, Student_id, Event_id, Admin_id, Rating, Comment, ReviewDate — a row **without a Rating** is a comment |

**Notifications are not stored in the database.** They are built every time from the student's registrations
(registration confirmed, cancelled, reminder in the last week before the event, thanks for attending).

Passwords are stored hashed (Werkzeug).

---

## Project structure
```
app.py               routes and business logic (Flask)
database.sql         the full database as SQL (tables + sample data), for the report / ERD
reports.py           report calculations + PDF / Excel export
seed.py              database schema + demo data
templates/           HTML pages (Jinja); organizer/ = organizer pages
static/css/style.css design (colours, layout, components)
static/js/app.js     filters, confirmation dialogs, tabs, live event preview, comment counter/search
static/img/          UniEvents logo
requirements.txt     Python packages
run_windows.bat      start on Windows
run_mac_linux.sh     start on Mac / Linux
export_figma.py      (optional) exports every screen as a standalone HTML file into figma_screens/
```
