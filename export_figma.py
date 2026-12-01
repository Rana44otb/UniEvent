"""
Export every prototype screen as a self-contained HTML file (CSS + images inlined)
into ./figma_screens, ready to import into Figma.

    python export_figma.py

Uses a temporary copy of the database, so your real data is untouched.
"""
import base64
from datetime import date, timedelta
import os
import re
import shutil
import tempfile

BASE = os.path.dirname(os.path.abspath(__file__))
TMP_DB = os.path.join(tempfile.mkdtemp(), "export.db")
os.environ["UNIEVENTS_DB"] = TMP_DB

from app import app  # noqa: E402  (import after setting the DB path)

OUT = os.path.join(BASE, "figma_screens")
CSS = open(os.path.join(BASE, "static/css/style.css"), encoding="utf-8").read()


def data_uri(path):
    full = os.path.join(BASE, path.lstrip("/"))
    mime = "image/png" if full.endswith(".png") else "image/svg+xml"
    return f"data:{mime};base64," + base64.b64encode(open(full, "rb").read()).decode()


def standalone(html, modal=None):
    html = re.sub(r'<link rel="stylesheet" href="/static/css/style.css">', f"<style>{CSS}\n.flash,.scan-result{{animation:none}}</style>", html)
    html = re.sub(r'<link rel="icon"[^>]*>', "", html)
    html = re.sub(r'src="(/static/img/[^"]+)"', lambda m: f'src="{data_uri(m.group(1))}"', html)
    html = re.sub(r"<script.*?</script>", "", html, flags=re.S)      # static screens only
    html = html.replace('<div class="flashes"', '<div class="flashes" style="position:absolute"')
    if modal:  # draw a confirmation dialog in its open state
        title, body, ok, danger = modal
        overlay = (f'<div style="position:fixed;inset:0;background:rgba(26,51,43,.55);display:grid;place-items:center;z-index:99">'
                   f'<div style="background:#fff;border-radius:20px;padding:28px;width:440px;box-shadow:0 30px 80px rgba(0,0,0,.25)">'
                   f'<h3 style="margin-bottom:8px">{title}</h3><p style="color:var(--muted);margin-bottom:22px">{body}</p>'
                   f'<div class="actions" style="justify-content:flex-end"><span class="btn btn-ghost">Go back</span>'
                   f'<span class="btn {"btn-danger" if danger else "btn-primary"}">{ok}</span></div></div></div>')
        html = html.replace("</body>", overlay + "</body>")
    return html


def save(name, html, modal=None):
    with open(os.path.join(OUT, name + ".html"), "w", encoding="utf-8") as f:
        f.write(standalone(html, modal))
    print("  ", name + ".html")


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    c = app.test_client()
    page = lambda url: c.get(url).get_data(as_text=True)
    post = lambda url, data=None: c.post(url, data=data or {}, follow_redirects=True).get_data(as_text=True)

    print("Landing page")
    save("00_Landing_Page", page("/"))

    print("Use case 1: Student - Discover and Register for an Event")
    save("UC1_01_Student_Login", page("/login"))
    post("/login", {"email": "nora@jic.edu.sa", "password": "student123"})
    save("UC1_02_Events_Home", page("/events"))
    save("UC1_03_Search_and_Filter", page("/events?q=&region=Eastern&type=4&audience=Both&filters=1"))
    detail = page("/events/7")
    save("UC1_04_Event_Details", detail)
    save("UC1_05_Register_Confirm_Dialog", detail,
         ("Are you sure?", "Register for Cloud &amp; Cybersecurity Summit?", "Confirm registration", False))
    html = post("/events/7/register")
    save("UC1_06_Registration_Successful", html)
    save("UC1_07_My_Registered_Events", page("/my-events"))
    reg_id = re.search(r'/tickets/(\d+)', html).group(1)
    save("UC1_08_QR_Code", page(f"/tickets/{reg_id}"))
    c.get("/logout")

    print("Use case 2: University Organizer - Create and Manage an Event")
    save("UC2_01_Organizer_Login", page("/organizer/login"))
    post("/organizer/login", {"email": "activities@jic.edu.sa", "password": "organizer123"})
    save("UC2_02_Organizer_Dashboard", page("/organizer"))
    save("UC2_03_Add_New_Event", page("/organizer/events/new"))
    save("UC2_04_Event_Published", post("/organizer/events/new", {
        "title": "Data Visualization with Power BI", "type": "1", "end_time": "15:00",
        "description": "Build an interactive dashboard from a real dataset in two hours.",
        "date": (date.today() + timedelta(days=34)).isoformat(), "time": "13:00",
        "building": "JIC Building B", "room": "Lab 204", "street": "King Faisal Road", "city": "Jubail",
        "region": "Eastern", "capacity": "40", "audience": "Female",
        "requirements": "Laptop with Power BI Desktop."}))
    save("UC2_05_Manage_Events", page("/organizer/events"))
    save("UC2_06_Event_Registration_List", page("/organizer/events/1/registrations"))
    save("UC2_06b_Event_Comments", page("/organizer/events/1/comments"))
    save("UC2_10_Organizer_Reports", page("/organizer/reports"))
    save("UC2_07_Scan_QR_Code", page("/organizer/checkin?event=1"))
    save("UC2_08_Attendance_Confirmed", post("/organizer/checkin", {"event": "1", "code": "UE-7F3A21C4"}))
    edit_page = page("/organizer/events/1/edit")
    save("UC2_09_Edit_Event", edit_page)

    print("Extra states (feedback / error handling)")
    save("X_01_Add_Event_Validation_Errors", post("/organizer/events/new", {"title": "", "type": "5", "date": "",
                                                                         "time": "", "building": "", "city": "", "region": "", "capacity": "0", "audience": "Both"}))
    save("X_02_Scan_Already_Checked_In", post("/organizer/checkin", {"event": "1", "code": "UE-7F3A21C4"}))
    save("X_03_Scan_Invalid_Code", post("/organizer/checkin", {"event": "1", "code": "UE-0000ABCD"}))
    ev1 = dict(re.findall(r'name="(title|date|time|building|room|street|city|capacity|requirements)"[^>]*value="([^"]*)"', edit_page))
    ev1["region"] = "Eastern"
    ev1.update(description="A 24-hour hackathon on predictive maintenance and plant safety using real industrial datasets. "
                           "Teams of 3–5 build a working prototype and pitch to judges from local industry.",
               type="6", audience="Both", end_time="21:00")
    save("X_05_Edit_Changes_Saved", post("/organizer/events/1/edit", ev1))
    c.get("/logout")
    post("/login", {"email": "nora@jic.edu.sa", "password": "student123"})
    save("X_04_No_Search_Results", page("/events?q=chess+club"))
    c.get("/logout")
    post("/login", {"email": "admin@unievents.sa", "password": "admin1234"})
    print("Admin reports")
    for i, (key, title) in enumerate([("activity", "User_Activity"), ("registrations", "Event_Registrations"),
                                      ("universities", "University_Engagement"), ("performance", "Platform_Performance")], 1):
        save(f"R_0{i}_Admin_Reports_{title}", page(f"/admin/reports?section={key}"))
    save("R_05_Admin_Reports_Date_Error", page("/admin/reports?section=registrations&start=2026-12-31&end=2026-01-01"))
    save("R_06_Admin_Reports_No_Data", page("/admin/reports?section=registrations&start=2099-01-01&end=2099-02-01"))
    print(f"\nDone. {len(os.listdir(OUT))} screens in {OUT}")


if __name__ == "__main__":
    main()
