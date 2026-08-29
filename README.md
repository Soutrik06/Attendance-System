# QR Attendance System

A lightweight, local Flask web application for tracking student attendance. It generates dynamic QR codes, creates temporary 4-digit verification codes to prevent remote submission, logs device details to detect proxies, and saves data directly to an Excel sheet.

## Features

- **Automated Cloudflare Tunneling**: Automatically runs `cloudflared.exe` on startup to generate a public URL. Students can access the attendance page via the QR code.
- **Dynamic Verification Code**: Generates a random 4-character code that students must enter to submit their attendance.
- **Proxy Prevention**: Matches and records IP addresses, device user-agents, and dates in `device_log.csv`. Only one submission is permitted per device each day.
- **Excel Database**: Marks student attendance as `1` (present) or `0` (absent) in `attendance.xlsx`.
- **Auto-Close Window**: Automatically closes the attendance window 5 minutes after starting.

## Requirements

1. **Python 3.x**
2. **Dependencies**:
   ```bash
   pip install flask pandas openpyxl qrcode Pillow
   ```
3. **Cloudflare Tunnel CLI**:
   - The application relies on `cloudflared.exe` in the root folder to expose the local server.

## Getting Started

1. Ensure your student database is defined in `attendance.xlsx`. It must contain at least the following columns:
   - `Roll` (student roll numbers, e.g. `BT24CSE001`)
   - `Name` (student names)
2. Run the application:
   ```bash
   python app.py
   ```
3. The dashboard will open in your default browser at `http://127.0.0.1:5000`.
4. Click **Start Attendance** to generate a QR code and activation key. Students can scan the QR code and input their roll number along with the shown key to mark attendance.
5. Click **End Attendance** to manually close the session, or let the 5-minute timeout handle it.

## File Structure

- `app.py`: Core Flask application and Cloudflare tunnel runner.
- `attendance.xlsx`: The Excel spreadsheet containing student roll numbers, names, and attendance logs.
- `device_log.csv`: Temporary log of IP and User-Agent details to prevent proxy attendance submissions.
- `cloudflared.exe`: Cloudflare binary for external tunnel routing.
- `templates/`: HTML views for the dashboard and the attendance form.
- `static/`: Stores the generated QR code (`qr.png`).
