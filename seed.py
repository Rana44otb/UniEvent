"""Database schema (follows the UniEvents ERD) and demo data."""
import random
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS Admin (
    Admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    FirstName TEXT NOT NULL, LastName TEXT NOT NULL,
    University_Email TEXT NOT NULL UNIQUE, Password TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS University (
    University_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Admin_id INTEGER NOT NULL REFERENCES Admin(Admin_id),
    University_Name TEXT NOT NULL, ShortName TEXT NOT NULL,
    Region TEXT NOT NULL, City TEXT NOT NULL, Website TEXT, EmailDomain TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS UniversityOrganizer (
    UniversityOrganizer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    University_id INTEGER NOT NULL REFERENCES University(University_id),
    Name TEXT NOT NULL, Email TEXT NOT NULL UNIQUE, Phone TEXT, Password TEXT NOT NULL,
    IsVerified INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS Student (
    Student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    University_id INTEGER NOT NULL REFERENCES University(University_id),
    FirstName TEXT NOT NULL, LastName TEXT NOT NULL,
    University_Email TEXT NOT NULL UNIQUE, Phone TEXT, Region TEXT,
    Password TEXT NOT NULL, JoinDate TEXT NOT NULL,
    Major TEXT, AcademicLevel TEXT);
CREATE TABLE IF NOT EXISTS EventType (
    EventType_id INTEGER PRIMARY KEY AUTOINCREMENT,
    TypeName TEXT NOT NULL UNIQUE, Description TEXT);
CREATE TABLE IF NOT EXISTS Address (
    Address_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Street TEXT, City TEXT NOT NULL, Region TEXT NOT NULL,
    Building TEXT NOT NULL, Room TEXT);
CREATE TABLE IF NOT EXISTS Event (
    Event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    UniversityOrganizer_id INTEGER NOT NULL REFERENCES UniversityOrganizer(UniversityOrganizer_id),
    EventType_id INTEGER NOT NULL REFERENCES EventType(EventType_id),
    Address_id INTEGER NOT NULL REFERENCES Address(Address_id),
    Title TEXT NOT NULL, Description TEXT, EventDate TEXT NOT NULL, EventTime TEXT NOT NULL,
    EndTime TEXT NOT NULL,
    Capacity INTEGER NOT NULL DEFAULT 100, Requirements TEXT,
    Audience TEXT NOT NULL DEFAULT 'Both' CHECK (Audience IN ('Male','Female','Both')),
    Status TEXT NOT NULL DEFAULT 'Active');
CREATE TABLE IF NOT EXISTS Registration (
    Registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_id INTEGER NOT NULL REFERENCES Student(Student_id),
    Event_id INTEGER NOT NULL REFERENCES Event(Event_id),
    RegistrationDate TEXT NOT NULL, Status TEXT NOT NULL DEFAULT 'Registered',
    QRCode TEXT NOT NULL UNIQUE, UNIQUE(Student_id, Event_id));
CREATE TABLE IF NOT EXISTS Attendance (
    Attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Registration_id INTEGER NOT NULL UNIQUE REFERENCES Registration(Registration_id),  -- 0 or 1 attendance per registration
    AttendanceDate TEXT NOT NULL, AttendanceTime TEXT NOT NULL, Status TEXT NOT NULL DEFAULT 'Present');
CREATE TABLE IF NOT EXISTS Review (
    Review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_id INTEGER NOT NULL REFERENCES Student(Student_id),
    Event_id INTEGER NOT NULL REFERENCES Event(Event_id),
    Admin_id INTEGER REFERENCES Admin(Admin_id),
    Rating INTEGER CHECK (Rating IS NULL OR Rating BETWEEN 1 AND 5),   -- NULL = a comment without stars
    Comment TEXT, ReviewDate TEXT NOT NULL);
"""

MAJORS = ["Computer Science", "Information Systems", "Business Administration", "Engineering",
          "Health Sciences", "Sciences", "Arts & Humanities"]
LEVELS = ["Year 1", "Year 2", "Year 3", "Year 4", "Year 5+"]


def seed(con):
    if con.execute("SELECT COUNT(*) FROM Admin").fetchone()[0]:
        return
    h = generate_password_hash
    d = lambda n: (date.today() + timedelta(days=n)).isoformat()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    con.execute("INSERT INTO Admin(FirstName,LastName,University_Email,Password) VALUES(?,?,?,?)",
                ("Platform", "Admin", "admin@unievents.sa", h("admin1234")))

    unis = [
        ("Jubail Industrial College", "JIC", "Eastern", "Jubail", "https://www.jic.edu.sa", "jic.edu.sa"),
        ("King Abdulaziz University", "KAU", "Western", "Jeddah", "https://www.kau.edu.sa", "kau.edu.sa"),
        ("King Saud University", "KSU", "Central", "Riyadh", "https://ksu.edu.sa", "ksu.edu.sa"),
        ("King Fahd University of Petroleum & Minerals", "KFUPM", "Eastern", "Dhahran", "https://www.kfupm.edu.sa", "kfupm.edu.sa"),
        ("Imam Abdulrahman Bin Faisal University", "IAU", "Eastern", "Dammam", "https://www.iau.edu.sa", "iau.edu.sa"),
        ("Taibah University", "Taibah", "Western", "Madinah", "https://www.taibahu.edu.sa", "taibahu.edu.sa"),
        ("King Khalid University", "KKU", "Southern", "Abha", "https://www.kku.edu.sa", "kku.edu.sa"),
        ("University of Tabuk", "UT", "Northern", "Tabuk", "https://www.ut.edu.sa", "ut.edu.sa"),
    ]
    con.executemany("INSERT INTO University(Admin_id,University_Name,ShortName,Region,City,Website,EmailDomain) "
                    "VALUES(1,?,?,?,?,?,?)", unis)

    types = [("Workshop", "Hands-on practical session"), ("Course", "Structured learning over one or more sessions"),
             ("Seminar", "Talk or masterclass followed by discussion"), ("Conference", "Talks, panels and research presentations"),
             ("Exhibition", "Showcase, fair or screening"), ("Competition", "Hackathons, contests and challenges"),
             ("Sports Event", "Tournaments, races and matches"), ("Networking Event", "Meet students, alumni and companies")]
    con.executemany("INSERT INTO EventType(TypeName,Description) VALUES(?,?)", types)

    orgs = [(1, "JIC Student Activities", "activities@jic.edu.sa", "0133400000", 1),
            (2, "KAU Deanship of Student Affairs", "events@kau.edu.sa", "0126400000", 1),
            (3, "KSU Student Clubs", "clubs@ksu.edu.sa", "0114670000", 1),
            (4, "KFUPM Innovation Center", "innovation@kfupm.edu.sa", "0138600000", 1),
            (5, "IAU Community Office", "community@iau.edu.sa", "0133330000", 1),
            (6, "Taibah Cultural Club", "culture@taibahu.edu.sa", "0148618888", 0)]
    con.executemany("INSERT INTO UniversityOrganizer(University_id,Name,Email,Phone,Password,IsVerified) "
                    "VALUES(?,?,?,?,?,?)", [(u, n, e, p, h("organizer123"), v) for u, n, e, p, v in orgs])

    # organizer, type(1 Workshop,2 Course,3 Seminar,4 Conference,5 Exhibition,6 Competition,7 Sports Event,8 Networking Event),
    # title, desc, day offset, start, end, location, cap, req
    events = [
        (1, 6, "Industrial AI Hackathon", "A 24-hour hackathon on predictive maintenance and plant safety using real industrial datasets. Teams of 3–5 build a working prototype and pitch to judges from local industry.", 6, "09:00", "21:00", "JIC Main Hall, Jubail", 120, "Team of 3–5 students. Bring a laptop."),
        (1, 2, "Excel for Business Analytics", "A short course on pivot tables, Power Query and dashboards. Certificate of completion included.", 3, "13:00", "16:00", "JIC Building B, Lab 204", 40, "Laptop with Microsoft Excel installed."),
        (2, 4, "Research Day: Health Sciences", "Graduate and undergraduate researchers present posters and short talks on public health, nursing and pharmacy.", 9, "10:00", "15:00", "KAU Conference Center, Jeddah", 300, "Open to all students. Poster presenters register separately."),
        (2, 5, "Hijazi Heritage Evening", "Traditional music, calligraphy corner and a guided walk through the history of Al-Balad architecture.", 12, "19:30", "22:00", "KAU Cultural Square, Jeddah", 250, "None."),
        (3, 7, "Inter-University Futsal Cup", "Eight universities compete in a two-day futsal knockout. Spectators welcome; teams register through their sports office.", 15, "16:00", "21:00", "KSU Sports Complex, Riyadh", 400, "Spectator registration only."),
        (3, 3, "Public Speaking Masterclass", "Structure a talk, handle Q&A and present with confidence. Led by KSU Toastmasters.", 5, "18:00", "20:00", "KSU College of Business, Hall 3", 80, "None."),
        (4, 4, "Cloud & Cybersecurity Summit", "Talks from Saudi cloud providers and a capture-the-flag challenge for students.", 20, "09:30", "15:30", "KFUPM Building 54, Dhahran", 200, "University ID at the entrance."),
        (4, 1, "3D Printing Bootcamp", "From CAD model to printed part. Small groups, hands-on machine time.", 8, "14:00", "17:00", "KFUPM Innovation Lab", 24, "Basic CAD knowledge helpful."),
        (5, 8, "Young Engineers Networking Night", "Meet engineers from Eastern Province companies, alumni and students from other universities.", 4, "19:00", "22:00", "IAU Conference Hall, Dammam", 150, "Bring your CV or LinkedIn QR code."),
        (5, 5, "Medical Career Fair", "Meet hospitals and health companies hiring interns and graduates.", 18, "10:00", "14:00", "IAU Exhibition Hall, Dammam", 500, "Bring printed CVs."),
        (2, 1, "Mobile App Design Sprint", "Design and prototype an app in Figma in one day with mentors from Jeddah startups.", 24, "09:00", "17:00", "KAU Faculty of Computing", 60, "Laptop with Figma account."),
        (1, 7, "Campus Fun Run 5K", "A 5 km run around the JIC campus. Medals for all finishers.", 27, "06:30", "08:30", "JIC Sports Field", 300, "None."),
        (3, 5, "Saudi Film Night", "Screening of short films by Saudi student filmmakers followed by a director Q&A.", -6, "20:00", "22:30", "KSU Theatre", 200, "None."),
    ]
    unis_city = {r[0]: (r[1], r[2]) for r in con.execute(
        "SELECT o.UniversityOrganizer_id, u.City, u.Region FROM UniversityOrganizer o JOIN University u USING(University_id)")}
    cities = {"Jubail", "Jeddah", "Riyadh", "Dhahran", "Dammam"}
    streets = {1: "King Faisal Road", 2: "Abdullah Al-Sulayman Street", 3: "King Khalid Road", 4: "University Boulevard",
               5: "King Faisal Road", 6: "Prince Naif Road"}

    def address(org, place):
        """Split "JIC Building B, Lab 204" into building / room and add the organizer's city and region."""
        parts = [p.strip() for p in place.split(",")]
        city, region = unis_city[org]
        building, room = parts[0], None
        for extra in parts[1:]:
            if extra in cities:
                city = extra
            else:
                room = extra
        return con.execute("INSERT INTO Address(Street,City,Region,Building,Room) VALUES(?,?,?,?,?)",
                           (streets.get(org), city, region, building, room)).lastrowid

    AUD = ['Both', 'Female', 'Both', 'Male', 'Both', 'Female', 'Both', 'Both', 'Male', 'Both', 'Female', 'Both', 'Both']
    for i, (o, t, ti, de, off, tm, et, lo, ca, rq) in enumerate(events):
        con.execute("INSERT INTO Event(UniversityOrganizer_id,EventType_id,Address_id,Title,Description,EventDate,EventTime,"
                    "EndTime,Capacity,Requirements,Audience) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (o, t, address(o, lo), ti, de, d(off), tm, et, ca, rq, AUD[i % len(AUD)]))
    # past events (ids 14-21) so reports can show attendance rates
    past = [
        (1, 1, "Python for Data Analysis", "Pandas, charts and a mini project with real college data.", -40, "13:00", "16:00", "JIC Building B, Lab 204", 30, "Laptop with Python installed.", "Both"),
        (1, 3, "Cybersecurity Awareness Talk", "How to protect your accounts, phone and data on campus.", -25, "11:00", "12:30", "JIC Main Hall, Jubail", 80, "None.", "Both"),
        (1, 5, "Senior Projects Exhibition", "Graduating students present their capstone projects to industry visitors.", -12, "10:00", "14:00", "JIC Exhibition Hall", 150, "None.", "Both"),
        (2, 4, "Jeddah Tech Conference", "Keynotes and panels on AI, fintech and smart cities.", -55, "09:00", "16:00", "KAU Conference Center, Jeddah", 200, "University ID.", "Both"),
        (3, 6, "Business Case Competition", "Teams solve a real company case and pitch to judges.", -30, "16:00", "21:00", "KSU College of Business", 60, "Teams of 4.", "Female"),
        (4, 1, "Arduino & IoT Workshop", "Build a sensor project with Arduino and send data to the cloud.", -18, "14:00", "17:00", "KFUPM Innovation Lab", 30, "None.", "Male"),
        (5, 2, "First Aid Certification Course", "Hands-on first aid and CPR training with a certificate.", -70, "09:00", "13:00", "IAU College of Medicine", 40, "None.", "Female"),
        (2, 8, "Women in Tech Meetup", "Talks and networking with women working in Saudi tech companies.", -8, "18:00", "21:00", "KAU Faculty of Computing", 100, "None.", "Female"),
    ]
    for o, t, ti, de, off, tm, et, lo, ca, rq, au in past:
        con.execute("INSERT INTO Event(UniversityOrganizer_id,EventType_id,Address_id,Title,Description,EventDate,EventTime,"
                    "EndTime,Capacity,Requirements,Audience) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (o, t, address(o, lo), ti, de, d(off), tm, et, ca, rq, au))

    # university, first, last, email, phone, region, joined (days ago), major, academic level
    students = [(1, "Nora", "Alahmari", "nora@jic.edu.sa", "0551112233", "Eastern", 160, "Information Systems", "Year 4"),
                (1, "Abeer", "Alyami", "abeer@jic.edu.sa", "0552223344", "Eastern", 150, "Information Systems", "Year 4"),
                (2, "Lama", "Alharbi", "lama@kau.edu.sa", "0553334455", "Western", 120, "Computer Science", "Year 3"),
                (3, "Sara", "Alqahtani", "sara@ksu.edu.sa", "0554445566", "Central", 95, "Business Administration", "Year 2"),
                (4, "Yara", "Alzahrani", "yara@kfupm.edu.sa", "0555556677", "Eastern", 70, "Engineering", "Year 3"),
                (5, "Hessa", "Aldossary", "hessa@iau.edu.sa", "0556667788", "Eastern", 40, "Health Sciences", "Year 1")]
    # more demo students so the reports have something to show (same password: student123)
    more = [(1, "Faisal", "Alshehri"), (1, "Rakan", "Alotaibi"), (1, "Reem", "Alshammari"), (1, "Omar", "Alghamdi"),
            (2, "Dana", "Bakr"), (2, "Yousef", "Alsulami"), (2, "Ghada", "Alzahrani"), (2, "Turki", "Almalki"),
            (3, "Nouf", "Alanazi"), (3, "Khalid", "Alsubaie"), (3, "Maha", "Aldosari"), (3, "Saad", "Alrashidi"),
            (4, "Mohammed", "Alqarni"), (4, "Ali", "Alhajri"), (4, "Jana", "Alkhaldi"), (4, "Bader", "Almutairi"),
            (5, "Layan", "Albuainain"), (5, "Hamad", "Aljaber"), (5, "Rawan", "Alnaim"), (5, "Ziyad", "Alkuwaiti"),
            (6, "Asma", "Aljohani"), (6, "Majed", "Alahmadi"), (7, "Shahad", "Alfaifi"), (8, "Nawaf", "Alenezi")]
    unis_info = {r[0]: (r[1], r[2]) for r in con.execute("SELECT University_id, EmailDomain, Region FROM University")}
    rng = random.Random(451)  # fixed seed -> the same demo data every time
    for i, (u, fn, ln) in enumerate(more):
        dom, reg = unis_info[u]
        students.append((u, fn, ln, f"{fn.lower()}@{dom}", f"05{rng.randint(10000000, 99999999)}", reg,
                         rng.randint(3, 175), MAJORS[(i * 3) % len(MAJORS)], LEVELS[(i * 2 + u) % len(LEVELS)]))
    con.executemany("INSERT INTO Student(University_id,FirstName,LastName,University_Email,Phone,Region,Password,"
                    "JoinDate,Major,AcademicLevel) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    [(u, fn, ln, em, ph, rg, h("student123"), d(-days), mj, lv)
                     for u, fn, ln, em, ph, rg, days, mj, lv in students])

    ev_dates = {r[0]: r[1] for r in con.execute("SELECT Event_id, EventDate FROM Event")}
    regs = [(1, 1, "Registered", "UE-7F3A21C4"), (1, 9, "Registered", "UE-1B88D0E2"), (1, 13, "Attended", "UE-55AC90F1"),
            (2, 1, "Registered", "UE-A2C4E6F8"), (3, 1, "Registered", "UE-3D5F7A9B"), (4, 1, "Registered", "UE-C0FFEE01"),
            (5, 1, "Registered", "UE-B16B00B5"), (6, 2, "Registered", "UE-D15EA5E0"), (3, 3, "Registered", "UE-0DDBA11F"),
            (2, 2, "Registered", "UE-FEEDF00D"), (4, 5, "Registered", "UE-BADC0DE1"), (5, 7, "Registered", "UE-ACE0FBA5")]
    con.executemany("INSERT INTO Registration(Student_id,Event_id,RegistrationDate,Status,QRCode) VALUES(?,?,?,?,?)",
                    [(s, e, min(now, ev_dates[e] + " 09:00") if ev_dates[e] > now[:10] else
                      (datetime.strptime(ev_dates[e], "%Y-%m-%d") - timedelta(days=5)).strftime("%Y-%m-%d 10:30"), st, q)
                     for s, e, st, q in regs])
    con.execute("INSERT INTO Attendance(Registration_id,AttendanceDate,AttendanceTime,Status) VALUES(3,?,'20:05','Present')", (d(-6),))

    # ---- extra registrations for the reports (fixed random seed, so the numbers never change)
    taken = {(s, e) for s, e, _, _ in regs}
    n_students = len(students)
    ev_rows = con.execute("SELECT Event_id, EventDate, EventTime, Capacity FROM Event").fetchall()
    plan = {14: 24, 15: 30, 16: 40, 17: 22, 18: 16, 19: 14, 20: 18, 21: 20,   # past events: how many register
            1: 6, 2: 5, 3: 8, 5: 7, 6: 5, 7: 6, 9: 6, 10: 5, 11: 4, 12: 3, 13: 10}
    review_lines = ["Very useful, I learned a lot.", "Well organised and on time.", "Good speakers, the hall was full.",
                    "Nice event, I would attend again.", "Interesting topics but it started late.", "Great networking chance."]
    for ev_id, ev_date, ev_time, cap in ev_rows:
        want = min(plan.get(ev_id, 0), cap)
        pool = [s for s in range(7 if ev_id < 14 else 1, n_students + 1) if (s, ev_id) not in taken]
        rng.shuffle(pool)
        ended = ev_date < date.today().isoformat()
        for sid in pool[:want]:
            taken.add((sid, ev_id))
            reg_day = datetime.strptime(ev_date, "%Y-%m-%d").date() - timedelta(days=rng.randint(1, 20))
            reg_day = min(reg_day, date.today())
            cancelled = rng.random() < 0.12
            attended = ended and not cancelled and rng.random() < 0.78
            status = "Cancelled" if cancelled else ("Attended" if attended else "Registered")
            code = "UE-%08X" % rng.getrandbits(32)
            rid = con.execute("INSERT INTO Registration(Student_id,Event_id,RegistrationDate,Status,QRCode) VALUES(?,?,?,?,?)",
                              (sid, ev_id, reg_day.isoformat() + " 12:00", status, code)).lastrowid
            if attended:
                con.execute("INSERT INTO Attendance(Registration_id,AttendanceDate,AttendanceTime,Status) VALUES(?,?,?,'Present')",
                            (rid, ev_date, ev_time[:3] + "%02d" % rng.randint(0, 25)))
                if rng.random() < 0.4:
                    con.execute("INSERT INTO Review(Student_id,Event_id,Rating,Comment,ReviewDate) VALUES(?,?,?,?,?)",
                                (sid, ev_id, rng.choice([3, 4, 4, 5, 5]), rng.choice(review_lines), ev_date))

    con.executemany("INSERT INTO Review(Student_id,Event_id,Rating,Comment,ReviewDate) VALUES(?,?,?,?,?)", [
        (1, 13, 5, "Great selection of films and the Q&A was the best part. Would go again.", d(-5)),
        (4, 13, 4, "Well organised. The hall got a bit crowded near the end.", d(-5)),
    ])

    # student comments / questions on events = reviews WITHOUT a rating (Student_id, Event_id, text, days ago, time)
    comments = [
        (2, 1, "Can students from different universities be in the same team?", -2, "18:40"),
        (3, 1, "Is food provided during the 24 hours or should we bring our own?", -1, "21:15"),
        (1, 1, "Really excited for this one. Looking for a teammate who knows Python!", 0, "09:05"),
        (6, 2, "Will the course use Excel 365 or is 2019 enough?", -1, "14:20"),
        (2, 2, "Is there a recording for students who miss the second hour?", 0, "10:30"),
        (1, 9, "Is there a dress code for the networking night?", -1, "16:45"),
        (5, 7, "Will the CTF challenge be individual or in teams?", -3, "11:00"),
        (1, 13, "Thank you for organising this, the Q&A with the director was amazing.", -5, "23:10"),
    ]
    con.executemany("INSERT INTO Review(Student_id,Event_id,Rating,Comment,ReviewDate) VALUES(?,?,NULL,?,?)",
                    [(st, ev, tx, d(off) + " " + tm) for st, ev, tx, off, tm in comments])
