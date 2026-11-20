from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lpu_api import LPUClient, LPUAuthError, LPUAPIError

app = FastAPI(
    title="Student Portal API",
    description="REST microservice wrapper for personal student dashboard automation.",
    version="1.0.0"
)

# In-memory session store: token -> LPUClient instance
sessions: Dict[str, LPUClient] = {}

class LoginRequest(BaseModel):
    user_id: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    user_id: str
    user_type: str
    access_token: str
    device_id: str
    authorized_services_count: int

def get_client(
    x_access_token: str = Header(..., description="Access Token returned from /api/v1/auth/login"),
    x_user_id: str = Header(..., description="Student User ID / Registration Number"),
    x_device_id: Optional[str] = Header(None, description="Device UUID")
) -> LPUClient:
    key = f"{x_user_id}:{x_access_token}"
    if key in sessions:
        return sessions[key]
    
    # Instantiate client with pre-existing token
    client = LPUClient(user_id=x_user_id, device_id=x_device_id)
    client.access_token = x_access_token
    sessions[key] = client
    return client

@app.get("/")
def root():
    return {
        "status": "online",
        "service": "Student Portal API",
        "docs": "/docs"
    }

@app.post("/api/v1/auth/login", response_model=LoginResponse)
def login(req: LoginRequest):
    client = LPUClient()
    try:
        res = client.login(req.user_id, req.password)
        key = f"{client.user_id}:{client.access_token}"
        sessions[key] = client
        return res
    except LPUAuthError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/profile")
def profile(client: LPUClient = Depends(get_client)):
    try:
        return client.get_profile()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/dashboard")
def dashboard(client: LPUClient = Depends(get_client)):
    try:
        return client.get_dashboard_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/attendance")
def attendance(client: LPUClient = Depends(get_client)):
    try:
        return client.get_attendance()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/timetable")
def timetable(client: LPUClient = Depends(get_client)):
    try:
        return client.get_timetable()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/ca-marks")
def ca_marks(client: LPUClient = Depends(get_client)):
    try:
        return client.get_ca_marks()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/results")
def results(client: LPUClient = Depends(get_client)):
    try:
        return client.get_results()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/messages")
def messages(client: LPUClient = Depends(get_client)):
    try:
        return client.get_messages()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/rms")
def rms(client: LPUClient = Depends(get_client)):
    try:
        return client.get_rms_tickets()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class MessScanRequest(BaseModel):
    meal_name: str
    mess_name: str

@app.get("/api/v1/student/mess")
def mess_info(client: LPUClient = Depends(get_client)):
    try:
        return client.get_mess_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/student/mess/history")
def mess_history(client: LPUClient = Depends(get_client)):
    try:
        return client.get_mess_history()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/student/mess/scan")
def mess_scan(req: MessScanRequest, client: LPUClient = Depends(get_client)):
    try:
        return client.scan_mess_meal(req.meal_name, req.mess_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
