import webbrowser
from flask import Flask, render_template, request, redirect, url_for
import qrcode
import pandas as pd
from datetime import datetime, timedelta
import random
import string
import subprocess
import re
import atexit
import threading

app = Flask(__name__)

attendance_active = False
FILE = "attendance.xlsx"
DEVICE_LOG = "device_log.csv"

tunnel_process = None
PUBLIC_URL = None

file_lock = threading.Lock()


# -------- START CLOUDFLARE AUTOMATICALLY --------

def start_tunnel():

    global tunnel_process

    tunnel_process = subprocess.Popen(
        ["cloudflared.exe", "tunnel", "--url", "http://localhost:5000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    for line in tunnel_process.stdout:
        url_match = re.search(r"https://[-a-zA-Z0-9]+\.trycloudflare\.com", line)
        if url_match:
            public_url = url_match.group(0)
            print("Cloudflare tunnel running at:", public_url)
            return public_url


def stop_tunnel():
    global tunnel_process
    if tunnel_process:
        tunnel_process.terminate()


atexit.register(stop_tunnel)

PUBLIC_URL = start_tunnel()

# -----------------------------------------------


def generate_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))


attendance_code = generate_code()
start_time = datetime.now()


# -------- ATTENDANCE FUNCTION --------

def mark_attendance(roll):

    today = datetime.now().strftime("%d-%m-%Y")

    with file_lock:

        df = pd.read_excel(FILE)
        df.columns = df.columns.str.strip()

        if today not in df.columns:
            df[today] = 0

        df[today] = df[today].fillna(0)

        roll_list = df["Roll"].astype(str).str.upper()

        if roll not in roll_list.values:
            return "Invalid roll number"

        if df.loc[roll_list == roll, today].values[0] == 1:
            return "Attendance already marked"

        df.loc[roll_list == roll, today] = 1

        df.to_excel(FILE, index=False)

    return "Attendance Marked Successfully"


# -------- START ATTENDANCE --------

@app.route("/start")
def start():

    global attendance_active, start_time, attendance_code

    attendance_active = True
    start_time = datetime.now()

    attendance_code = generate_code()

    return redirect(url_for("dashboard"))


# -------- END ATTENDANCE --------

@app.route("/end")
def end():

    global attendance_active

    attendance_active = False

    return redirect(url_for("dashboard"))


# -------- DASHBOARD --------

@app.route("/")
def dashboard():

    url = PUBLIC_URL + "/attendance"

    img = qrcode.make(url)
    img.save("static/qr.png")

    status = "ACTIVE" if attendance_active else "INACTIVE"

    return render_template(
        "dashboard.html",
        code=attendance_code,
        status=status
    )


# -------- ATTENDANCE PAGE --------

@app.route("/attendance", methods=["GET", "POST"])
def attendance():

    global start_time

    if not attendance_active:
        return "Attendance not started"

    if datetime.now() > start_time + timedelta(minutes=5):
        return "Attendance window closed"

    if request.method == "POST":

        roll = request.form["roll"].strip().upper()
        roll = roll.replace(" ", "")

        code = request.form["code"]

        ip = request.remote_addr
        device = request.headers.get('User-Agent')

        if code != attendance_code:
            return "Wrong attendance code"

        today = datetime.now().strftime("%d-%m-%Y")

        # -------- CHECK IF STUDENT ALREADY MARKED --------

        df = pd.read_excel(FILE)
        df.columns = df.columns.str.strip()

        if today in df.columns:
            roll_list = df["Roll"].astype(str).str.upper()

            if roll in roll_list.values:
                if df.loc[roll_list == roll, today].values[0] == 1:
                    return "Attendance already marked"

        # -------- CHECK PROXY --------

        try:
            device_df = pd.read_csv(DEVICE_LOG)

            if ((device_df["IP"] == ip) &
                (device_df["Device"] == device) &
                (device_df["Date"] == today)).any():

                return "Proxy attempt detected. One device can mark only one attendance today."

        except:
            device_df = pd.DataFrame(columns=["Roll","IP","Device","Date","Time"])

        # -------- MARK ATTENDANCE --------

        result = mark_attendance(roll)

        if result == "Attendance Marked Successfully":

            new_entry = pd.DataFrame({
                "Roll":[roll],
                "IP":[ip],
                "Device":[device],
                "Date":[today],
                "Time":[datetime.now()]
            })

            device_df = pd.concat([device_df,new_entry],ignore_index=True)
            device_df.to_csv(DEVICE_LOG,index=False)

        return result

    return render_template("form.html")

webbrowser.open("http://127.0.0.1:5000")

app.run(debug=False,use_reloader=False)