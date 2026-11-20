import json
import uuid
from typing import Dict, Any, List, Optional
import requests

from .crypto import encrypt_payload
from .exceptions import LPUAuthError, LPUAPIError, LPUNotAuthenticatedError

class LPUClient:
    """
    Python client for university student portal API integration.
    """
    BASE_URL = "https://ums.lpu.in/umswebservice/umswebservice.svc"
    PVR_ENDPOINT = f"{BASE_URL}/PVR"

    DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Accept": "application/json"
    }

    def __init__(self, user_id: Optional[str] = None, password: Optional[str] = None, device_id: Optional[str] = None):
        self.user_id = user_id
        self.password = password
        self.device_id = device_id or str(uuid.uuid4())
        self.access_token: Optional[str] = None
        self.mobile_jwt: Optional[str] = None
        self.user_type: Optional[str] = None
        self.menus: List[Dict[str, Any]] = []
        self.session = requests.Session()
        self.session.headers.update(self.DEFAULT_HEADERS)

        if self.user_id and self.password:
            self.login(self.user_id, self.password)

    def _ensure_authenticated(self):
        if not self.access_token or not self.user_id:
            raise LPUNotAuthenticatedError("Client is not authenticated. Call login() first.")

    def login(self, user_id: Optional[str] = None, password: Optional[str] = None) -> Dict[str, Any]:
        """
        Authenticates against the PVR endpoint using AES-256-CBC encrypted payload.
        Sets access_token, user_type, and returns the authentication summary.
        """
        if user_id:
            self.user_id = user_id
        if password:
            self.password = password

        if not self.user_id or not self.password:
            raise LPUAuthError("Both user_id and password are required to login.")

        body = {
            "UserId": self.user_id,
            "password": self.password,
            "Identity": "aphone",
            "DeviceId": self.device_id,
            "PlayerId": "vbnxvcjhvbvcgghgjhgjhdddddjhgjf"
        }

        encrypted_payload = encrypt_payload(body)
        headers = {**self.DEFAULT_HEADERS, "Content-Type": "application/json"}

        try:
            response = self.session.post(self.PVR_ENDPOINT, json=encrypted_payload, headers=headers, timeout=15)
        except requests.RequestException as e:
            raise LPUAPIError(f"Network error during authentication: {e}")

        if response.status_code != 200:
            raise LPUAuthError(f"Authentication request returned HTTP {response.status_code}: {response.text}")

        try:
            data = response.json()
        except ValueError:
            raise LPUAPIError(f"Invalid JSON returned by auth endpoint: {response.text}")

        if "PVRResult" not in data:
            raise LPUAuthError(f"Unexpected response structure: {data}")

        pvr_list = json.loads(data["PVRResult"])
        if not pvr_list:
            raise LPUAuthError("Authentication returned empty result list.")

        first_item = pvr_list[0]
        token = first_item.get("AccessToken")
        user_type = first_item.get("UserType")
        menu_text = first_item.get("MenuText")

        if not token:
            error_msg = menu_text or "Authentication failed (invalid credentials)."
            raise LPUAuthError(error_msg)

        self.access_token = token
        self.user_type = user_type
        self.menus = pvr_list

        return {
            "success": True,
            "user_id": self.user_id,
            "user_type": self.user_type,
            "access_token": self.access_token,
            "device_id": self.device_id,
            "authorized_services_count": len(self.menus)
        }

    def _get(self, endpoint_path: str) -> Any:
        self._ensure_authenticated()
        url = f"{self.BASE_URL}/{endpoint_path.lstrip('/')}"
        try:
            response = self.session.get(url, timeout=15)
        except requests.RequestException as e:
            raise LPUAPIError(f"Network error querying {endpoint_path}: {e}")

        if response.status_code != 200:
            raise LPUAPIError(f"API endpoint {endpoint_path} returned HTTP {response.status_code}: {response.text}")

        try:
            return response.json()
        except ValueError:
            raise LPUAPIError(f"Endpoint {endpoint_path} returned non-JSON response: {response.text}")

    def get_profile(self) -> Dict[str, Any]:
        """
        Retrieves complete student profile including Personal, Academic, and Hostel details.
        """
        self._ensure_authenticated()
        raw = self._get(f"Profile/{self.access_token}/{self.device_id}/{self.user_id}")
        
        # Organize into structured dictionary
        result: Dict[str, Any] = {"raw": raw}
        for section in raw:
            header = section.get("Header")
            values = {item["Title"]: item["Value"] for item in section.get("Values", []) if "Title" in item}
            if header == "Basic":
                result["personal"] = values
            elif header == "Academic Details":
                result["academic"] = values
            elif header == "Hostel Details":
                result["hostel"] = values
        return result

    def get_dashboard_summary(self) -> Dict[str, Any]:
        """
        Retrieves student dashboard overview: aggregate attendance %, today's lecture schedule,
        pending assignment count, account balance, and base64 student photo.
        """
        self._ensure_authenticated()
        raw = self._get(f"StudentBasicInfoForService/{self.user_id}/{self.access_token}/{self.device_id}/0/0")
        item = raw[0] if isinstance(raw, list) and raw else raw
        return {
            "registration_number": item.get("RegisterationNumber") or self.user_id,
            "name": item.get("Name"),
            "aggregate_attendance": item.get("AggAttendance"),
            "current_balance": item.get("CurrentBalance"),
            "pending_assignments": item.get("AssignmentCount"),
            "messages_count": item.get("MyMessagesCount"),
            "student_status": item.get("StudentStatus"),
            "today_timetable": item.get("TimeTable", []),
            "photo_base64": item.get("Picture"),
            "raw": item
        }

    def get_attendance(self) -> List[Dict[str, Any]]:
        """
        Retrieves detailed course-by-course attendance (delivered, attended, duty leaves, percentage, faculty, room).
        """
        self._ensure_authenticated()
        return self._get(f"StudentAttendanceForServiceNew/{self.user_id}/{self.access_token}/{self.device_id}")

    def get_timetable(self) -> List[Dict[str, Any]]:
        """
        Retrieves full weekly class schedule (days, slots, room numbers, courses).
        """
        self._ensure_authenticated()
        return self._get(f"StudentTimeTableForService/{self.user_id}/{self.access_token}/{self.device_id}")

    def get_ca_marks(self) -> List[Dict[str, Any]]:
        """
        Retrieves Continuous Assessment (CA) task marks, homework assignments, evaluations, and submission guide links.
        """
        self._ensure_authenticated()
        return self._get(f"GetStudentAcademicTaskMarks/{self.access_token}/{self.device_id}/{self.user_id}")

    def get_results(self) -> List[Dict[str, Any]]:
        """
        Retrieves semester examination results, grade distributions, and attendance marks weightage.
        """
        self._ensure_authenticated()
        return self._get(f"StudentResultMarksForService/{self.user_id}/{self.access_token}/{self.device_id}")

    def get_messages(self) -> List[Dict[str, Any]]:
        """
        Retrieves official circulars, messages, and faculty announcements.
        """
        self._ensure_authenticated()
        return self._get(f"StudentMyMessagesForService/{self.user_id}/{self.access_token}/{self.device_id}")

    def get_rms_tickets(self) -> List[Dict[str, Any]]:
        """
        Retrieves Relationship Management System (RMS) student queries, tickets, and resolution updates.
        """
        self._ensure_authenticated()
        return self._get(f"GetRMSViewResponseForService/{self.user_id}/{self.access_token}/{self.device_id}")

    def get_services(self) -> List[Dict[str, Any]]:
        """
        Returns all authorized service routes granted for the student account.
        """
        self._ensure_authenticated()
        return self.menus

    def _get_mobile_jwt(self) -> str:
        if self.mobile_jwt:
            return self.mobile_jwt
        if not self.user_id or not self.password:
            raise LPUAuthError("User ID and password required for mobile services token.")

        url = "https://mobileapi.lpu.in/security/createToken"
        headers = {
            "Origin": "http://localhost",
            "Content-Type": "application/json",
            "User-Agent": self.DEFAULT_HEADERS["User-Agent"]
        }
        body = {"userName": self.user_id, "password": self.password}
        try:
            res = requests.post(url, json=body, headers=headers, timeout=10)
            data = res.json()
            if data.get("status") and "token" in data:
                self.mobile_jwt = data["token"]
                return self.mobile_jwt
            raise LPUAuthError(data.get("message", "Failed to retrieve mobile service token."))
        except requests.RequestException as e:
            raise LPUAPIError(f"Network error retrieving mobile service token: {e}")

    def get_mess_info(self) -> Dict[str, Any]:
        """
        Fetches student mess allotment details, mess name, and meal permissions (BreakFast, Lunch, Tea, Dinner).
        """
        jwt = self._get_mobile_jwt()
        headers = {
            "Authorization": f"Bearer {jwt}",
            "Origin": "http://localhost",
            "Accept": "application/json",
            "User-Agent": self.DEFAULT_HEADERS["User-Agent"]
        }
        url = "https://mobileapi.lpu.in/api/Mess/GetMeals"
        try:
            res = requests.get(url, headers=headers, timeout=10)
        except requests.RequestException as e:
            raise LPUAPIError(f"Network error fetching mess info: {e}")

        if res.status_code != 200:
            raise LPUAPIError(f"Mess info request returned HTTP {res.status_code}: {res.text}")
        return res.json()

    def get_mess_history(self) -> Dict[str, Any]:
        """
        Fetches student history of availed mess meals.
        """
        jwt = self._get_mobile_jwt()
        headers = {
            "Authorization": f"Bearer {jwt}",
            "Origin": "http://localhost",
            "Accept": "application/json",
            "User-Agent": self.DEFAULT_HEADERS["User-Agent"]
        }
        url = "https://mobileapi.lpu.in/api/Mess/Log"
        try:
            res = requests.get(url, headers=headers, timeout=10)
        except requests.RequestException as e:
            raise LPUAPIError(f"Network error fetching mess history: {e}")

        if res.status_code != 200:
            raise LPUAPIError(f"Mess history request returned HTTP {res.status_code}: {res.text}")
        return res.json()

    def scan_mess_meal(self, meal_name: str, mess_name: str) -> Dict[str, Any]:
        """
        Validates and records meal scan against mess counter QR code.
        Args:
            meal_name: One of 'BreakFast', 'Lunch', 'Dinner', 'Tea'
            mess_name: Scanned string from mess counter QR code (e.g. 'Mess BH-3')
        Returns:
            Verification dictionary with meal date, time, status, color code, and verification code.
        """
        jwt = self._get_mobile_jwt()
        headers = {
            "Authorization": f"Bearer {jwt}",
            "Origin": "http://localhost",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": self.DEFAULT_HEADERS["User-Agent"]
        }
        url = "https://mobileapi.lpu.in/api/Mess/MessResponseQR"
        payload = {
            "MealName": meal_name,
            "MessName": mess_name,
            "DeviceId": self.device_id
        }
        try:
            res = requests.post(url, json=payload, headers=headers, timeout=10)
        except requests.RequestException as e:
            raise LPUAPIError(f"Network error submitting mess scan: {e}")

        if res.status_code != 200:
            raise LPUAPIError(f"Mess scan request returned HTTP {res.status_code}: {res.text}")
        return res.json()
