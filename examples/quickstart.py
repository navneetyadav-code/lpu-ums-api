import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lpu_api import LPUClient

def main():
    # Load credentials from environment or fill directly
    user_id = os.getenv("LPU_USER_ID", "YOUR_REGISTRATION_NUMBER")
    password = os.getenv("LPU_PASSWORD", "YOUR_PASSWORD")

    print(f"Connecting to LPU UMS for {user_id}...")
    client = LPUClient()
    
    # 1. Login
    auth = client.login(user_id, password)
    print(f"[✓] Logged in successfully as {auth['user_type']}!")
    print(f"    Token: {auth['access_token']}")

    # 2. Dashboard summary
    summary = client.get_dashboard_summary()
    print(f"\n[✓] Dashboard Overview:")
    print(f"    Aggregate Attendance: {summary['aggregate_attendance']}")
    print(f"    Current Balance:      {summary['current_balance']}")
    print(f"    Pending Assignments:  {summary['pending_assignments']}")
    print(f"    Today's Lectures:     {len(summary['today_timetable'])}")

    # 3. Course Attendance
    attendance = client.get_attendance()
    print(f"\n[✓] Course Attendance Breakdown ({len(attendance)} courses):")
    for c in attendance:
        print(f"    • {c.get('CourseCode')} ({c.get('CourseName')}): {c.get('Total_Perc')}% [{c.get('Total_Attd')}/{c.get('Total_Delv')}]")

    # 4. Continuous Assessment (CA) Marks
    ca_marks = client.get_ca_marks()
    print(f"\n[✓] CA Marks & Assignments ({len(ca_marks)} items):")
    for m in ca_marks[:5]:
        status = m.get('MarksObtained') or m.get('Reason') or 'Pending'
        print(f"    • {m.get('CourseCode').split(':')[0]}: {m.get('AssignmentType')} ({m.get('MaxMarks')} marks) - Status: {status}")

    # 5. Timetable Schedule
    timetable = client.get_timetable()
    print(f"\n[✓] Weekly Timetable Slots: {len(timetable)} slots loaded.")

if __name__ == "__main__":
    main()
