import asyncio
import re
import time
from fastapi import APIRouter, status
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from app.Config import settings
from app.services import get_active_cookie, set_active_cookie, format_cookie
from app.scrapers.login_ums import check_auth_status_ums_home

router = APIRouter(tags=["Authentication & Web Login"])

LOGIN_IN_PROGRESS = False

class ManualCookieRequest(BaseModel):
    cookie: str

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>UMS Authenticator & Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #090d16;
            --card-bg: rgba(18, 24, 38, 0.88);
            --border: rgba(255, 255, 255, 0.08);
            --primary: #3b82f6;
            --primary-glow: rgba(59, 130, 246, 0.35);
            --success: #10b981;
            --success-glow: rgba(16, 185, 129, 0.25);
            --warning: #f59e0b;
            --text-main: #f3f4f6;
            --text-muted: #9ca3af;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: 'Plus Jakarta Sans', sans-serif;
            background: radial-gradient(circle at 50% 0%, #1e293b 0%, var(--bg) 75%);
            color: var(--text-main);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 24px;
        }

        .container {
            width: 100%;
            max-width: 680px;
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 20px;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5), 0 0 40px var(--primary-glow);
            backdrop-filter: blur(16px);
            padding: 36px;
            animation: fadeIn 0.4s ease-out;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(12px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .header {
            text-align: center;
            margin-bottom: 26px;
        }

        .badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 14px;
            background: rgba(59, 130, 246, 0.12);
            border: 1px solid rgba(59, 130, 246, 0.3);
            border-radius: 9999px;
            font-size: 13px;
            font-weight: 600;
            color: #60a5fa;
            margin-bottom: 12px;
        }

        h1 {
            font-size: 28px;
            font-weight: 800;
            letter-spacing: -0.5px;
            background: linear-gradient(135deg, #ffffff 30%, #93c5fd 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 8px;
        }

        p.subtitle {
            color: var(--text-muted);
            font-size: 14px;
            line-height: 1.5;
        }

        .status-box {
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 18px 20px;
            margin-bottom: 22px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
        }

        .status-info {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: var(--warning);
            box-shadow: 0 0 12px var(--warning);
            transition: all 0.3s;
        }

        .status-indicator.active {
            background: var(--success);
            box-shadow: 0 0 16px var(--success);
        }

        .status-indicator.loading {
            background: #3b82f6;
            box-shadow: 0 0 16px #3b82f6;
            animation: pulse 1.2s infinite;
        }

        @keyframes pulse {
            0%, 100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.3); opacity: 0.6; }
        }

        .status-text h4 {
            font-size: 15px;
            font-weight: 600;
        }

        .status-text p {
            font-size: 13px;
            color: var(--text-muted);
            font-family: 'JetBrains Mono', monospace;
            margin-top: 3px;
        }

        .btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 14px 24px;
            border-radius: 12px;
            font-size: 15px;
            font-weight: 700;
            font-family: inherit;
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            border: none;
            text-decoration: none;
        }

        .btn-primary {
            background: linear-gradient(135deg, #2563eb, #1d4ed8);
            color: white;
            box-shadow: 0 4px 16px var(--primary-glow);
            width: 100%;
        }

        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 24px rgba(37, 99, 235, 0.5);
        }

        .btn-primary:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }

        .divider {
            display: flex;
            align-items: center;
            text-align: center;
            margin: 20px 0;
            color: var(--text-muted);
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        .divider::before, .divider::after {
            content: '';
            flex: 1;
            border-bottom: 1px solid var(--border);
        }

        .divider span {
            padding: 0 12px;
        }

        .manual-box {
            background: rgba(15, 23, 42, 0.4);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 20px;
        }

        .manual-input-group {
            display: flex;
            gap: 10px;
            margin-top: 8px;
        }

        .input-text {
            flex: 1;
            background: #0d1117;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 10px 14px;
            color: #fff;
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
            outline: none;
        }

        .input-text:focus {
            border-color: #3b82f6;
            box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.2);
        }

        .actions {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 12px;
            margin-top: 20px;
        }

        .btn-secondary {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 12px 16px;
            font-size: 13px;
        }

        .btn-secondary:hover {
            background: rgba(255, 255, 255, 0.1);
            border-color: rgba(255, 255, 255, 0.2);
            transform: translateY(-1px);
        }

        .output-box {
            margin-top: 24px;
            background: #0d1117;
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 18px;
            display: none;
            max-height: 420px;
            overflow-y: auto;
            animation: fadeIn 0.3s;
        }

        .output-box h3 {
            font-size: 15px;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
            text-align: left;
        }

        th, td {
            padding: 10px 12px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        }

        th {
            color: var(--text-muted);
            font-weight: 600;
        }

        .percentage-badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 12px;
        }

        .pct-green { background: rgba(16, 185, 129, 0.15); color: #34d399; }
        .pct-yellow { background: rgba(245, 158, 11, 0.15); color: #fbbf24; }
        .pct-red { background: rgba(239, 68, 68, 0.15); color: #f87171; }

        .footer {
            margin-top: 24px;
            text-align: center;
            font-size: 12px;
            color: var(--text-muted);
        }

        .footer a {
            color: #60a5fa;
            text-decoration: none;
        }

        .footer a:hover {
            text-decoration: underline;
        }
    </style>
</head>
<body>

    <div class="container">
        <div class="header">
            <div class="badge">
                <span>🔐</span> Real-Time Turnstile Solver & Cookie Capture
            </div>
            <h1>UMS Live Authenticator</h1>
            <p class="subtitle">
                Opens an interactive Chrome window to solve Cloudflare Turnstile. As soon as you log in, your session cookie is captured automatically.
            </p>
        </div>

        <div class="status-box">
            <div class="status-info">
                <div class="status-indicator" id="statusDot"></div>
                <div class="status-text">
                    <h4 id="statusTitle">Checking session...</h4>
                    <p id="statusDesc">Fetching current state...</p>
                </div>
            </div>
            <button class="btn btn-secondary" onclick="checkSession()" style="padding: 8px 12px; font-size: 12px;">Refresh</button>
        </div>

        <button class="btn btn-primary" id="launchBtn" onclick="launchLogin()">
            <span>🚀</span> Launch UMS Login Window
        </button>

        <div class="divider">
            <span>or paste cookie manually</span>
        </div>

        <div class="manual-box">
            <label style="font-size: 12px; color: var(--text-muted);">Paste Session Cookie (from DevTools _ga_B0Z6G6GCD8 or ASP.NET_SessionId):</label>
            <div class="manual-input-group">
                <input type="text" id="manualCookieInput" class="input-text" placeholder="e.g. gkv4aar3mapgmhxgygjtgabo">
                <button class="btn btn-secondary" onclick="saveManualCookie()" style="padding: 10px 16px;">Save & Test</button>
            </div>
        </div>

        <div class="actions" id="actionButtons" style="display: none;">
            <button class="btn btn-secondary" onclick="loadAttendance()">📊 View Attendance</button>
            <button class="btn btn-secondary" onclick="loadProfile()">👤 View Profile</button>
            <a class="btn btn-secondary" href="/docs" target="_blank">📖 Swagger Docs</a>
        </div>

        <div class="output-box" id="outputBox">
            <h3 id="outputTitle">Results</h3>
            <div id="outputContent"></div>
        </div>

        <div class="footer">
            UMS-API Server is running on port 8009 • <a href="/docs">View REST API Documentation</a>
        </div>
    </div>

    <script>
        async function checkSession() {
            try {
                const res = await fetch('/api/v1/auth/session');
                const data = await res.json();
                const dot = document.getElementById('statusDot');
                const title = document.getElementById('statusTitle');
                const desc = document.getElementById('statusDesc');
                const actions = document.getElementById('actionButtons');

                if (data.authenticated) {
                    dot.className = 'status-indicator active';
                    title.textContent = 'Authenticated & Ready';
                    desc.textContent = 'Active Cookie: ' + data.cookie.substring(0, 16) + '...';
                    actions.style.display = 'grid';
                    document.getElementById('launchBtn').textContent = '🔄 Re-authenticate in Chrome';
                } else if (data.in_progress) {
                    dot.className = 'status-indicator loading';
                    title.textContent = 'Login Window Open';
                    desc.textContent = 'Please solve CAPTCHA & log in in the popup window...';
                } else {
                    dot.className = 'status-indicator';
                    title.textContent = 'No Active Session';
                    desc.textContent = 'Click below to open Chrome and log in.';
                    actions.style.display = 'none';
                }
            } catch (e) {
                console.error(e);
            }
        }

        async function launchLogin() {
            const btn = document.getElementById('launchBtn');
            const dot = document.getElementById('statusDot');
            const title = document.getElementById('statusTitle');
            const desc = document.getElementById('statusDesc');

            btn.disabled = true;
            btn.innerHTML = '<span>⏳</span> Chrome is open... Please log in in the window!';
            dot.className = 'status-indicator loading';
            title.textContent = 'Login Window Active';
            desc.textContent = 'A Chrome window opened. Solve Turnstile checkbox & click Login!';

            try {
                const res = await fetch('/api/v1/auth/launch-login', { method: 'POST' });
                const result = await res.json();

                if (result.success) {
                    dot.className = 'status-indicator active';
                    title.textContent = 'Login Successful!';
                    desc.textContent = 'Captured Cookie: ' + result.cookie.substring(0, 16) + '...';
                    btn.disabled = false;
                    btn.innerHTML = '<span>✅</span> Successfully Logged In';
                    document.getElementById('actionButtons').style.display = 'grid';
                    loadAttendance();
                } else {
                    dot.className = 'status-indicator';
                    title.textContent = 'Login Incomplete';
                    desc.textContent = result.message || 'Window was closed without login.';
                    btn.disabled = false;
                    btn.innerHTML = '<span>🚀</span> Launch UMS Login Window';
                }
            } catch (err) {
                dot.className = 'status-indicator';
                title.textContent = 'Error launching';
                desc.textContent = err.message;
                btn.disabled = false;
                btn.innerHTML = '<span>🚀</span> Retry Launch';
            }
        }

        async function saveManualCookie() {
            const input = document.getElementById('manualCookieInput');
            const val = input.value.trim();
            if (!val) {
                alert('Please enter a cookie value.');
                return;
            }

            const dot = document.getElementById('statusDot');
            const title = document.getElementById('statusTitle');
            const desc = document.getElementById('statusDesc');

            title.textContent = 'Verifying cookie...';
            desc.textContent = 'Checking against UMS servers...';
            dot.className = 'status-indicator loading';

            try {
                const res = await fetch('/api/v1/auth/set-cookie', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ cookie: val })
                });
                const data = await res.json();

                if (data.success) {
                    dot.className = 'status-indicator active';
                    title.textContent = 'Cookie Verified!';
                    desc.textContent = 'Active Cookie: ' + val.substring(0, 16) + '...';
                    document.getElementById('actionButtons').style.display = 'grid';
                    loadAttendance();
                } else {
                    dot.className = 'status-indicator';
                    title.textContent = 'Cookie Verification Failed';
                    desc.textContent = data.message || 'Cookie was rejected by UMS.';
                }
            } catch (err) {
                alert('Error verifying cookie: ' + err.message);
            }
        }

        async function loadAttendance() {
            const box = document.getElementById('outputBox');
            const content = document.getElementById('outputContent');
            const title = document.getElementById('outputTitle');

            box.style.display = 'block';
            title.textContent = '📊 Your Live Attendance';
            content.innerHTML = '<p style="color:#9ca3af; padding: 12px 0;">Fetching attendance from UMS...</p>';

            try {
                const res = await fetch('/api/v1/user/attendance', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ reg_no: '', password: '', cookie: '' })
                });
                const data = await res.json();

                if (!res.ok) {
                    content.innerHTML = `<p style="color:#f87171;">Error: ${data.detail || 'Could not fetch attendance.'}</p>`;
                    return;
                }

                let totalAgg = data.attendance_details ? data.attendance_details.total_agg_attendance : (data.total_agg_attendance || 'N/A');
                let html = `
                    <div style="margin-bottom: 14px; font-weight: 700; font-size: 16px; color: #34d399;">
                        Total Aggregate Attendance: ${totalAgg}%
                    </div>
                    <table>
                        <thead>
                            <tr>
                                <th>Code</th>
                                <th>Subject</th>
                                <th>Attended/Delivered</th>
                                <th>Percentage</th>
                            </tr>
                        </thead>
                        <tbody>
                `;

                (data.summary || []).forEach(s => {
                    const pct = parseInt(s.agg_attendance) || 0;
                    let badgeClass = 'pct-green';
                    if (pct < 75) badgeClass = 'pct-red';
                    else if (pct < 85) badgeClass = 'pct-yellow';

                    html += `
                        <tr>
                            <td><strong>${s.subject_code}</strong></td>
                            <td>${s.subject_name}</td>
                            <td>${s.total_attended} / ${s.total_delivered}</td>
                            <td><span class="percentage-badge ${badgeClass}">${s.agg_attendance}%</span></td>
                        </tr>
                    `;
                });

                html += '</tbody></table>';
                content.innerHTML = html;
            } catch (err) {
                content.innerHTML = `<p style="color:#f87171;">Failed to fetch: ${err.message}</p>`;
            }
        }

        async function loadProfile() {
            const box = document.getElementById('outputBox');
            const content = document.getElementById('outputContent');
            const title = document.getElementById('outputTitle');

            box.style.display = 'block';
            title.textContent = '👤 Student Profile';
            content.innerHTML = '<p style="color:#9ca3af; padding: 12px 0;">Loading profile...</p>';

            try {
                const res = await fetch('/api/v1/user/me', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ reg_no: '', password: '', cookie: '' })
                });
                const data = await res.json();

                if (!res.ok) {
                    content.innerHTML = `<p style="color:#f87171;">Error: ${data.detail || 'Could not load profile.'}</p>`;
                    return;
                }

                content.innerHTML = `
                    <table style="width:100%;">
                        <tr><th>Name</th><td><strong>${data.name}</strong></td></tr>
                        <tr><th>Reg. No</th><td>${data.registration_number}</td></tr>
                        <tr><th>Roll No</th><td>${data.roll_number}</td></tr>
                        <tr><th>Program</th><td>${data.program}</td></tr>
                        <tr><th>Section</th><td>${data.section}</td></tr>
                        <tr><th>CGPA</th><td>${data.cgpa}</td></tr>
                        <tr><th>Overall Attendance</th><td>${data.agg_attendance}%</td></tr>
                    </table>
                `;
            } catch (e) {
                content.innerHTML = `<p style="color:#f87171;">Failed: ${e.message}</p>`;
            }
        }

        checkSession();
    </script>
</body>
</html>
"""

def update_env_file(cookie: str):
    try:
        with open(".env", "r", encoding="utf-8") as f:
            content = f.read()
        if "ACTIVE_SESSION_COOKIE=" in content:
            new_content = re.sub(r"ACTIVE_SESSION_COOKIE=.*", f"ACTIVE_SESSION_COOKIE={cookie}", content)
        else:
            new_content = content.strip() + f"\nACTIVE_SESSION_COOKIE={cookie}\n"
        with open(".env", "w", encoding="utf-8") as f:
            f.write(new_content)
    except Exception as e:
        print(f"Could not update .env: {e}")

def _run_sync_login_worker() -> dict:
    from playwright.sync_api import sync_playwright
    captured_cookie = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="chrome",
                headless=False,
                args=["--window-size=1120,860", "--window-position=140,80"]
            )
            context = browser.new_context(viewport={"width": 1080, "height": 800})
            page = context.new_page()

            try:
                page.goto("https://ums.lpu.in/lpuums/", wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass

            # Pre-fill registration number and password if available in settings
            try:
                if settings.REG_NO:
                    page.wait_for_selector("input#txtU", timeout=4000)
                    page.fill("input#txtU", str(settings.REG_NO))
                if settings.PASSWORD:
                    pwd_el = page.query_selector("input[type='password']")
                    if pwd_el:
                        pwd_el.fill(str(settings.PASSWORD))
            except Exception:
                pass

            start_time = time.time()
            # Wait up to 300 seconds for user to solve Turnstile and log in
            while time.time() - start_time < 300:
                if page.is_closed():
                    break

                try:
                    current_url = page.url.lower()
                except Exception:
                    break

                # Login is complete once redirected to StudentDashboard or any internal page
                if "studentdashboard" in current_url:
                    time.sleep(1.5)
                    cookies = context.cookies()
                    for c in cookies:
                        if c.get("name") in ("_ga_B0Z6G6GCD8", "ASP.NET_SessionId"):
                            val = c.get("value", "")
                            if len(val) >= 20 and not val.startswith("GS2."):
                                captured_cookie = val
                                break
                    if captured_cookie:
                        break

                time.sleep(0.5)

            try:
                browser.close()
            except Exception:
                pass

        if captured_cookie:
            set_active_cookie(captured_cookie)
            update_env_file(captured_cookie)
            return {"success": True, "cookie": captured_cookie}
        else:
            return {
                "success": False,
                "message": "Login was cancelled or the browser window was closed before landing on Student Dashboard."
            }
    except Exception as ex:
        return {"success": False, "message": f"Browser launch error: {ex}"}


@router.get("/login", response_class=HTMLResponse)
async def login_page():
    return HTMLResponse(content=HTML_PAGE, status_code=status.HTTP_200_OK)


@router.get("/api/v1/auth/session")
async def get_session_info():
    cookie = get_active_cookie()
    is_valid = False
    if cookie:
        is_valid = await check_auth_status_ums_home(cookie)
    return {
        "authenticated": is_valid,
        "cookie": cookie if is_valid else "",
        "in_progress": LOGIN_IN_PROGRESS
    }


@router.post("/api/v1/auth/set-cookie")
async def set_cookie_manually(payload: ManualCookieRequest):
    raw_val = payload.cookie.strip()
    if not raw_val:
        return JSONResponse(
            content={"success": False, "message": "Cookie string cannot be empty."},
            status_code=status.HTTP_400_BAD_REQUEST
        )

    # Check validity against UMS
    is_valid = await check_auth_status_ums_home(raw_val)
    if not is_valid:
        return JSONResponse(
            content={
                "success": False,
                "message": "Cookie verification failed. This session cookie is expired or invalid on UMS."
            },
            status_code=status.HTTP_400_BAD_REQUEST
        )

    set_active_cookie(raw_val)
    update_env_file(raw_val)
    return {"success": True, "cookie": raw_val, "message": "Cookie verified and saved!"}


@router.post("/api/v1/auth/launch-login")
async def launch_ums_login_flow():
    global LOGIN_IN_PROGRESS
    if LOGIN_IN_PROGRESS:
        return JSONResponse(
            content={"success": False, "message": "Login window is already active. Please complete login in Chrome."},
            status_code=status.HTTP_400_BAD_REQUEST
        )

    LOGIN_IN_PROGRESS = True
    try:
        # Run synchronous playwright worker in a background thread to prevent Windows event loop subprocess issues
        result = await asyncio.to_thread(_run_sync_login_worker)
        status_code = status.HTTP_200_OK if result.get("success") else status.HTTP_400_BAD_REQUEST
        return JSONResponse(content=result, status_code=status_code)
    finally:
        LOGIN_IN_PROGRESS = False
