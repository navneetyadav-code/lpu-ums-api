import asyncio
import re
import time
from fastapi import APIRouter, status
from fastapi.responses import HTMLResponse, JSONResponse
from playwright.async_api import async_playwright
from app.Config import settings
from app.services import get_active_cookie, set_active_cookie, format_cookie
from app.scrapers.login_ums import check_auth_status_ums_home

router = APIRouter(tags=["Authentication & Web Login"])

LOGIN_IN_PROGRESS = False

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
            --card-bg: rgba(18, 24, 38, 0.85);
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
            margin-bottom: 28px;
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
            padding: 20px;
            margin-bottom: 24px;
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
            max-height: 380px;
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
                Launches an interactive Chrome window to solve the Cloudflare Turnstile verification. Once logged in, your session cookie is captured automatically.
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
        let isPolling = false;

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
                    desc.textContent = 'Active Cookie: ' + data.cookie.substring(0, 15) + '...';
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
            btn.innerHTML = '<span>⏳</span> Opening Chrome Window...';
            dot.className = 'status-indicator loading';
            title.textContent = 'Login Window Active';
            desc.textContent = 'Chrome is open. Complete the Turnstile verification and login!';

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
                    title.textContent = 'Login Timed Out or Closed';
                    desc.textContent = result.message || 'Window was closed without completion.';
                    btn.disabled = false;
                    btn.innerHTML = '<span>🚀</span> Try Again';
                }
            } catch (err) {
                dot.className = 'status-indicator';
                title.textContent = 'Error launching';
                desc.textContent = err.message;
                btn.disabled = false;
                btn.innerHTML = '<span>🚀</span> Retry Launch';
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
                    body: JSON.stringify({ reg_no: 'auto', password: 'auto', cookie: '' })
                });
                const data = await res.json();

                if (!res.ok) {
                    content.innerHTML = `<p style="color:#f87171;">Error: ${data.detail || 'Could not fetch'}</p>`;
                    return;
                }

                let totalAgg = data.attendance_details ? data.attendance_details.total_agg_attendance : 'N/A';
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

                data.summary.forEach(s => {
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
            } catch (e) {
                content.innerHTML = `<p style="color:#f87171;">Failed: ${e.message}</p>`;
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
                    body: JSON.stringify({ reg_no: 'auto', password: 'auto', cookie: '' })
                });
                const data = await res.json();

                if (!res.ok) {
                    content.innerHTML = `<p style="color:#f87171;">Error: ${data.detail || 'Could not load'}</p>`;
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

@router.post("/api/v1/auth/launch-login")
async def launch_ums_login_flow():
    global LOGIN_IN_PROGRESS
    if LOGIN_IN_PROGRESS:
        return JSONResponse(
            content={"success": False, "message": "Login window is already active."},
            status_code=status.HTTP_400_BAD_REQUEST
        )

    LOGIN_IN_PROGRESS = True
    captured_cookie = None

    try:
        async with async_playwright() as p:
            # Launch system Chrome so Turnstile runs naturally in real Chrome
            browser = await p.chromium.launch(channel="chrome", headless=False)
            context = await browser.new_context(viewport={"width": 1024, "height": 768})
            page = await context.new_page()

            await page.goto("https://ums.lpu.in/lpuums/")

            # Pre-fill registration number if available
            if settings.REG_NO:
                try:
                    await page.wait_for_selector("input#txtU", timeout=5000)
                    await page.fill("input#txtU", settings.REG_NO)
                except Exception:
                    pass

            start_time = time.time()
            # Wait up to 3 minutes for user to enter password, solve captcha, and submit
            while time.time() - start_time < 180:
                cookies = await context.cookies()
                for c in cookies:
                    if c["name"] in ("_ga_B0Z6G6GCD8", "ASP.NET_SessionId"):
                        val = c["value"]
                        # Verify that it's a valid session string
                        if len(val) >= 20 and not val.startswith("GS2."):
                            captured_cookie = val
                            break

                if "StudentDashboard" in page.url or captured_cookie:
                    # Give it a second to store all cookies
                    await asyncio.sleep(1)
                    cookies = await context.cookies()
                    for c in cookies:
                        if c["name"] in ("_ga_B0Z6G6GCD8", "ASP.NET_SessionId"):
                            val = c["value"]
                            if len(val) >= 20 and not val.startswith("GS2."):
                                captured_cookie = val
                                break
                    if captured_cookie:
                        break

                await asyncio.sleep(1)

            try:
                await browser.close()
            except Exception:
                pass

        if captured_cookie:
            set_active_cookie(captured_cookie)
            update_env_file(captured_cookie)
            return {"success": True, "cookie": captured_cookie}
        else:
            return {"success": False, "message": "Login timed out or window was closed before completion."}

    except Exception as e:
        return {"success": False, "message": str(e)}
    finally:
        LOGIN_IN_PROGRESS = False
