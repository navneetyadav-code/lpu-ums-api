# Student Portal API Client

A Python client library and local REST microservice designed for personal student dashboard integrations.

> **Disclaimer:** This project is an independent educational tool for personal dashboards and schedule automation. It is not affiliated with or endorsed by Lovely Professional University.

---

## Features

- **Profile & Academics:** Structured retrieval of student basic information, section, batch, and program.
- **Attendance & Timetable:** Detailed course-wise attendance breakdown and weekly class schedules.
- **Continuous Assessment:** Assignment details, grading status, and academic task scores.
- **Local Microservice:** Built-in FastAPI server for personal dashboards, widgets, and home automation.

---

## Installation

```bash
git clone https://github.com/navneetyadav-code/lpu-ums-api.git
cd lpu-ums-api
pip install -r requirements.txt
```

---

## SDK Usage

```python
from lpu_api import LPUClient

client = LPUClient("YOUR_REGISTRATION_NO", "YOUR_PASSWORD")

# Fetch dashboard overview
summary = client.get_dashboard_summary()
print(f"Attendance: {summary['aggregate_attendance']}")

# Course attendance breakdown
for course in client.get_attendance():
    print(f"{course['CourseCode']}: {course['Total_Perc']}% ({course['Total_Attd']}/{course['Total_Delv']})")

# Weekly timetable
timetable = client.get_timetable()
```

---

## Local REST Service

To run the REST server locally:

```bash
uvicorn server.main:app --reload --port 8000
```

Interactive documentation is available at `http://localhost:8000/docs`.

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/v1/auth/login` | `POST` | Authenticate session |
| `/api/v1/student/dashboard` | `GET` | Attendance, balance, and today's schedule |
| `/api/v1/student/profile` | `GET` | Academic, hostel, and contact details |
| `/api/v1/student/attendance` | `GET` | Course-wise attendance list |
| `/api/v1/student/timetable` | `GET` | Weekly timetable slots |
| `/api/v1/student/ca-marks` | `GET` | Continuous assessment task scores |
| `/api/v1/student/results` | `GET` | Examination marks distribution |
| `/api/v1/student/messages` | `GET` | Notices and circulars |
| `/api/v1/student/rms` | `GET` | Student support inquiries |
| `/api/v1/student/mess` | `GET` | Mess allotment details and meal permissions |
| `/api/v1/student/mess/history` | `GET` | History of availed mess meals |
| `/api/v1/student/mess/scan` | `POST` | Record meal verification against mess counter QR |

---

## License

Distributed under the MIT License.
