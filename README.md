<h1 align="center">UMS Unofficial API 🤫</h1>

<p align="center">
  <em>"Because checking whether you're safely above 75% attendance shouldn't feel like fighting a Dark Souls boss against Cloudflare."</em> ⚔️
</p>

An ultra-fast, unofficial Python client and REST microservice for LPU students. Say goodbye to browser timeouts, endless captcha puzzles, and portal crashes right before class.

---

## 🎭 Why Does This Exist?

1. **The Web Portal Dilemma:** Trying to log into UMS during peak morning hours means solving Turnstile challenges like you're applying for clearance at NASA.
2. **The Mobile Gateway Discovery:** The mobile app doesn't bother with captchas—it speaks pure AES-256-CBC with the backend. So we brought that magic directly to Python.
3. **Peace of Mind:** Check your attendance, timetable, CA marks, and mess details in 200 milliseconds.

---

## ⚡ Superpowers

- 🏃 **Turnstile-Free:** No Playwright, no headless Chrome, no waiting for captchas to load.
- 🔐 **Built-In Cryptography:** AES-256-CBC envelope encryption implemented natively.
- 📉 **Attendance Tracker:** Track course-by-course deliveries so you know exactly how many bunks you have left.
- 📝 **CA Marks Sleuth:** View your assignment marks the second they get updated (even when marked *"Not yet evaluated"*).
- 🕒 **Sprint Planner (Timetable):** Figure out which floor of Block 28 or Block 34 you need to sprint to in 5 minutes.
- 🛏️ **Hostel & Mess Inspector:** Quick access to your hostel room, mess code, and warden contacts.

---

## 🛠️ Quickstart

### 1. Grab the Code & Install

```bash
git clone https://github.com/navneetyadav-code/lpu-ums-api.git
cd lpu-ums-api
pip install -r requirements.txt
```

### 2. Run in 3 Lines of Python

```python
from lpu_api import LPUClient

# Login with your registration number and UMS password
client = LPUClient("12345678", "YourSuperSecretPassword")

# Check if you're safe from debarment
summary = client.get_dashboard_summary()
print(f"Overall Attendance: {summary['aggregate_attendance']} 🔥")

# Find out what classes you have today
for lecture in summary['today_timetable']:
    print(f"⏰ {lecture['AttendanceTime']} | {lecture['CourseCode']} in Room {lecture['RoomNumber']}")
```

### 3. Dig Into Details

```python
# Detailed course-by-course attendance
for course in client.get_attendance():
    code = course['CourseCode']
    pct = course['Total_Perc']
    attended = course['Total_Attd']
    total = course['Total_Delv']
    print(f"{code}: {pct}% ({attended}/{total} classes attended)")

# CA marks & assignments (homework grading status)
for task in client.get_ca_marks():
    status = task.get('MarksObtained') or task.get('Reason') or 'Pending'
    print(f"[{task['CourseCode']}] {task['AssignmentType']}: {status}")
```

---

## 🚀 Running the Local REST Microservice

Want to power your own Discord bot, smartwatch widget, or VMS dashboard? Fire up the built-in FastAPI server:

```bash
uvicorn server.main:app --reload --port 8000
```

Head over to `http://localhost:8000/docs` to test all routes interactively.

| Endpoint | Method | What it does |
| :--- | :--- | :--- |
| `/api/v1/auth/login` | `POST` | Authenticate and get a shiny session token |
| `/api/v1/student/dashboard` | `GET` | Attendance %, photo, balance, and today's classes |
| `/api/v1/student/profile` | `GET` | Your academic record, hostel info, and emergency contacts |
| `/api/v1/student/attendance` | `GET` | Full course-wise breakdown (duty leaves included) |
| `/api/v1/student/timetable` | `GET` | Complete weekly schedule |
| `/api/v1/student/ca-marks` | `GET` | Continuous assessments and assignment scores |
| `/api/v1/student/results` | `GET` | Term grades and marks distribution |
| `/api/v1/student/messages` | `GET` | Official circulars, announcements, and faculty notices |
| `/api/v1/student/rms` | `GET` | Your Relationship Management grievances and responses |

---

## 🧑‍💻 Author

Crafted with ☕ and curiosity by **Navneet Kumar Yadav** ([@navneetyadav-code](https://github.com/navneetyadav-code)).

---

## 📜 Disclaimer & Legal

> **⚠️ NOTE:** This repository is an independent educational project made for personal automation and dashboards. It is not official, endorsed, or maintained by Lovely Professional University. Use responsibly, don't spam the endpoints, and please attend your classes!

Distributed under the [MIT License](LICENSE).
