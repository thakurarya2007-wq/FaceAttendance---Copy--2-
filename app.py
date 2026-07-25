from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import cv2
import numpy as np
import os
import base64
import pickle
import csv
import socket
from datetime import datetime

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import tempfile

app = Flask(__name__)


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


# ==========================================================
# Configuration
# ==========================================================

DATASET = "dataset"
TRAINER = "trainer"
ATTENDANCE = "Attendance"
PROFILES = "static/profiles"

MAX_IMAGES = 30

os.makedirs(DATASET, exist_ok=True)
os.makedirs(TRAINER, exist_ok=True)
os.makedirs(ATTENDANCE, exist_ok=True)
os.makedirs(PROFILES, exist_ok=True)

# ==========================================================
# Load Haar Cascade
# ==========================================================

face_detector = cv2.CascadeClassifier(
    "haarcascade_frontalface_default.xml"
)

if face_detector.empty():
    raise Exception(
        "Cannot load haarcascade_frontalface_default.xml"
    )

# ==========================================================
# Load LBPH Model
# ==========================================================

recognizer = cv2.face.LBPHFaceRecognizer_create()

MODEL_PATH = os.path.join(TRAINER, "model.yml")
LABELS_PATH = os.path.join(TRAINER, "labels.pickle")

labels = {}

if os.path.exists(MODEL_PATH):
    recognizer.read(MODEL_PATH)
    print("Face Recognition Model Loaded")
else:
    print("Warning : trainer/model.yml not found")

if os.path.exists(LABELS_PATH):
    with open(LABELS_PATH, "rb") as f:
        labels = pickle.load(f)
    print("Labels Loaded")
else:
    print("Warning : trainer/labels.pickle not found")

# ==========================================================
# Home Page
# ==========================================================

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/register")
def home():
    return render_template("register.html")

# ==========================================================
# Attendance Function
# ==========================================================

def mark_attendance(name, roll):

    today = datetime.now().strftime("%Y-%m-%d")

    current_time = datetime.now().strftime("%H:%M:%S")

    filename = os.path.join(
        ATTENDANCE,
        f"{today}.csv"
    )

    # Create CSV with header if it doesn't exist
    if not os.path.exists(filename):

        with open(filename, "w", newline="") as file:

            writer = csv.writer(file)

            writer.writerow([

                "Name",

                "Roll Number",

                "Date",

                "Time"

            ])

    # Prevent duplicate attendance
    already_marked = False

    with open(filename, "r", newline="") as file:

        reader = csv.reader(file)

        next(reader, None)

        for row in reader:

            if len(row) >= 2:

                if row[1] == roll:

                    already_marked = True

                    break

    if already_marked:

        return "Already Marked"

    with open(filename, "a", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([

            name,

            roll,

            today,

            current_time

        ])

    return "Attendance Marked Successfully"

# ==========================================================
# Recognition Page
# ==========================================================

@app.route("/recognize_page")
def recognize_page():
    return render_template("recognize.html")

# ==========================================================
# Register Student Faces
# ==========================================================

@app.route("/save_face", methods=["POST"])
def save_face():

    try:

        data = request.get_json()

        name = data["name"].strip()

        roll = data["roll"].strip()

        image = data["image"]

        folder = os.path.join(
            DATASET,
            f"{name}_{roll}"
        )

        os.makedirs(folder, exist_ok=True)

        saved = len([
            file
            for file in os.listdir(folder)
            if file.endswith(".jpg")
        ])

        if saved >= MAX_IMAGES:

            return jsonify({

                "count": saved,

                "message": "Registration Completed"

            })

        image = image.split(",")[1]

        image = base64.b64decode(image)

        npimg = np.frombuffer(
            image,
            np.uint8
        )

        frame = cv2.imdecode(
            npimg,
            cv2.IMREAD_COLOR
        )

        if frame is None:

            return jsonify({

                "count": saved,

                "message": "Invalid Image"

            })

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        faces = face_detector.detectMultiScale(

            gray,

            scaleFactor=1.2,

            minNeighbors=6,

            minSize=(80,80)

        )

        if len(faces) == 0:

            return jsonify({

                "count": saved,

                "message": "No Face Detected"

            })

        x, y, w, h = faces[0]

        face = gray[
            y:y+h,
            x:x+w
        ]

        face = cv2.resize(
            face,
            (200,200)
        )

        saved += 1

        filename = os.path.join(
            folder,
            f"{saved}.jpg"
        )

        cv2.imwrite(
            filename,
            face
        )

        return jsonify({

            "count": saved,

            "message": f"Image {saved}/{MAX_IMAGES} Saved"

        })

    except Exception as e:

        return jsonify({

            "count": 0,

            "message": str(e)

        })
# ==========================================================
# Face Recognition
# ==========================================================


@app.route("/recognize", methods=["POST"])
def recognize():

    try:

        if not os.path.exists(MODEL_PATH):
            return jsonify({"message": "Model not trained yet."})

        data = request.get_json()
        image = data["image"].split(",")[1]
        image = base64.b64decode(image)

        npimg = np.frombuffer(image, np.uint8)
        frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({"message": "Invalid Image"})

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_detector.detectMultiScale(
            gray,
            scaleFactor=1.2,
            minNeighbors=6,
            minSize=(80,80)
        )

        if len(faces) == 0:
            return jsonify({"message":"No Face Detected"})

        x, y, w, h = faces[0]
        face = gray[y:y+h, x:x+w]
        face = cv2.resize(face, (200,200))

        try:
            student_id, confidence = recognizer.predict(face)
        except cv2.error:
            return jsonify({"message":"Please train the model first using train.py"})

        if confidence < 60:

            if student_id not in labels:
                return jsonify({"message":"Unknown Face"})

            student = labels[student_id]

            if "_" in student:
                name = "_".join(student.split("_")[:-1])
                roll = student.split("_")[-1]
            else:
                name = student
                roll = ""

            attendance_status = mark_attendance(name, roll)

            return jsonify({
                "message": attendance_status,
                "name": name,
                "roll": roll,
                "confidence": round(confidence,2)
            })

        return jsonify({"message":"Unknown Face"})

    except Exception as e:
        return jsonify({"message": str(e)})


# ==========================================================
# Dashboard Statistics
# ==========================================================

@app.route("/dashboard_stats")
def dashboard_stats():
    total_students = len([d for d in os.listdir(DATASET)
                          if os.path.isdir(os.path.join(DATASET, d))])

    today = datetime.now().strftime("%Y-%m-%d")
    attendance_file = os.path.join(ATTENDANCE, f"{today}.csv")

    present = 0
    if os.path.exists(attendance_file):
        with open(attendance_file, "r", newline="") as f:
            present = max(sum(1 for _ in f) - 1, 0)

    return jsonify({
        "students": total_students,
        "present": present,
        "today": today
    })


# ==========================================================
# Attendance Records
# ==========================================================


# ==========================================================
# Dashboard Analytics
# ==========================================================

@app.route("/dashboard_analytics")
def dashboard_analytics():

    total_students = len([
        d for d in os.listdir(DATASET)
        if os.path.isdir(os.path.join(DATASET, d))
    ])

    files = []
    if os.path.exists(ATTENDANCE):
        files = sorted(
            [f for f in os.listdir(ATTENDANCE) if f.endswith(".csv")]
        )

    weekly = []
    monthly = []
    growth = []
    today_present = 0

    for i, file in enumerate(files):
        with open(os.path.join(ATTENDANCE, file), newline="") as f:
            reader = csv.reader(f)
            present = max(sum(1 for _ in reader) - 1, 0)

        record = {
            "date": file.replace(".csv",""),
            "present": present
        }

        monthly.append(record)
        weekly.append(record)

        growth.append({
            "date": file.replace(".csv",""),
            "students": total_students
        })

        if i == len(files)-1:
            today_present = present

    absent = max(total_students - today_present, 0)
    percentage = round((today_present/total_students)*100,2) if total_students else 0

    return jsonify({
        "students": total_students,
        "present": today_present,
        "absent": absent,
        "percentage": percentage,
        "weekly": weekly[-7:],
        "monthly": monthly[-30:],
        "growth": growth[-30:]
    })


# ==========================================================
# Top Students Leaderboard
# ==========================================================

@app.route("/top_students")
def top_students():

    leaderboard=[]

    if not os.path.exists(DATASET):
        return jsonify([])

    for folder in os.listdir(DATASET):

        if "_" not in folder:
            continue

        name="_".join(folder.split("_")[:-1])
        roll=folder.split("_")[-1]

        total_days=0
        present_days=0

        if os.path.exists(ATTENDANCE):
            files=[f for f in os.listdir(ATTENDANCE) if f.endswith(".csv")]
            total_days=len(files)

            for file in files:
                with open(os.path.join(ATTENDANCE,file),newline="") as csvfile:
                    reader=csv.DictReader(csvfile)
                    for row in reader:
                        if row.get("Roll Number")==roll:
                            present_days+=1
                            break

        percentage=round((present_days/total_days)*100,2) if total_days else 0

        leaderboard.append({
            "name":name,
            "roll":roll,
            "attendance":percentage
        })

    leaderboard.sort(key=lambda x:x["attendance"],reverse=True)
    return jsonify(leaderboard[:5])



# ==========================================================
# Recent Activity API
# ==========================================================

@app.route("/recent_activity")
def recent_activity():
    today=datetime.now().strftime("%Y-%m-%d")
    filename=os.path.join(ATTENDANCE,f"{today}.csv")
    activity=[]
    if os.path.exists(filename):
        with open(filename,newline="") as f:
            for row in list(csv.DictReader(f))[-10:][::-1]:
                activity.append({
                    "name":row.get("Name",""),
                    "roll":row.get("Roll Number",""),
                    "time":row.get("Time",""),
                    "status":"Present"
                })
    return jsonify(activity)


@app.route("/attendance")
def attendance():
    return render_template("attendance.html")


@app.route("/attendance_data")
def attendance_data():

    today = datetime.now().strftime("%Y-%m-%d")
    filename = os.path.join(ATTENDANCE, f"{today}.csv")

    data = []

    if os.path.exists(filename):
        with open(filename, "r", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                data.append(row)

    return jsonify(data)



# ==========================================================
# Student Management
# ==========================================================

@app.route("/students")
def students():
    return render_template("students.html")


@app.route("/students_data")
def students_data():
    students = []

    if os.path.exists(DATASET):
        for folder in sorted(os.listdir(DATASET)):
            folder_path = os.path.join(DATASET, folder)

            if not os.path.isdir(folder_path):
                continue

            parts = folder.split("_")
            if len(parts) >= 2:
                name = "_".join(parts[:-1])
                roll = parts[-1]
            else:
                name = folder
                roll = ""

            images = [f for f in os.listdir(folder_path) if f.lower().endswith(".jpg")]

            profile_path = os.path.join(PROFILES, f"{roll}.jpg")

            if os.path.exists(profile_path):
                profile = f"/static/profiles/{roll}.jpg"
            else:
                profile = (
                    f"https://ui-avatars.com/api/"
                    f"?name={name.replace(' ', '+')}"
                    f"&background=2563eb"
                    f"&color=ffffff"
                    f"&size=200"
                )

            students.append({
                "name": name,
                "roll": roll,
                "images": len(images),
                "photo": profile
            })

    return jsonify(students)




# ==========================================================
# Student Profile
# ==========================================================

@app.route("/student/<roll>")
def student_profile(roll):

    if not os.path.exists(DATASET):
        return jsonify({"success": False})

    for folder in os.listdir(DATASET):

        if not folder.endswith("_" + roll):
            continue

        folder_path = os.path.join(DATASET, folder)
        name = "_".join(folder.split("_")[:-1])

        images = len([
            f for f in os.listdir(folder_path)
            if f.lower().endswith(".jpg")
        ])

        profile_path = os.path.join(PROFILES, f"{roll}.jpg")

        if os.path.exists(profile_path):
            photo = f"/static/profiles/{roll}.jpg"
        else:
            photo = (
                f"https://ui-avatars.com/api/"
                f"?name={name.replace(' ','+')}"
                f"&background=2563eb"
                f"&color=ffffff"
                f"&size=200"
            )

        attendance = []
        total_days = 0
        present_days = 0

        if os.path.exists(ATTENDANCE):

            files = sorted(
                [f for f in os.listdir(ATTENDANCE) if f.endswith(".csv")],
                reverse=True
            )

            total_days = len(files)

            for file in files:

                with open(os.path.join(ATTENDANCE, file), newline="") as csvfile:

                    reader = csv.DictReader(csvfile)
                    found = False

                    for row in reader:

                        if row.get("Roll Number") == roll:

                            found = True

                            attendance.append({
                                "date": row.get("Date"),
                                "time": row.get("Time"),
                                "status": "Present"
                            })

                    if found:
                        present_days += 1

        absent_days = max(total_days - present_days, 0)

        percentage = round((present_days / total_days) * 100, 2) if total_days else 0

        return jsonify({
            "success": True,
            "name": name,
            "roll": roll,
            "images": images,
            "photo": photo,
            "attendance": attendance,
            "present": present_days,
            "absent": absent_days,
            "working_days": total_days,
            "percentage": percentage
        })

    return jsonify({
        "success": False,
        "message": "Student not found"
    })



# ==========================================================
# Student Profile Page
# ==========================================================


# ==========================================================
# Download Student PDF Report
# ==========================================================

@app.route("/download_pdf/<roll>")
def download_pdf(roll):
    response = student_profile(roll)
    data = response.get_json()

    if not data.get("success"):
        return "Student not found",404

    styles=getSampleStyleSheet()
    try:
        pdfmetrics.registerFont(TTFont("Arial","arial.ttf"))
        styles["Heading1"].fontName="Arial"
    except Exception:
        pass

    tmp=tempfile.NamedTemporaryFile(delete=False,suffix=".pdf")
    doc=SimpleDocTemplate(tmp.name)
    items=[]
    items.append(Paragraph("<b>FACE ATTENDANCE MANAGEMENT SYSTEM</b>",styles["Heading1"]))
    items.append(Paragraph(f"<br/><b>Name:</b> {data['name']}<br/><b>Roll:</b> {data['roll']}<br/><b>Images:</b> {data['images']}<br/><b>Working Days:</b> {data['working_days']}<br/><b>Present:</b> {data['present']}<br/><b>Absent:</b> {data['absent']}<br/><b>Attendance:</b> {data['percentage']}%",styles["BodyText"]))
    rows=[["Date","Time","Status"]]
    for a in data["attendance"]:
        rows.append([a["date"],a["time"],a["status"]])
    t=Table(rows)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.darkblue),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),1,colors.black),
        ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("BACKGROUND",(0,1),(-1,-1),colors.beige)
    ]))
    items.append(t)
    items.append(Paragraph(f"<br/>Generated On: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}",styles["BodyText"]))
    doc.build(items)
    return send_file(tmp.name,as_attachment=True,download_name=f"{data['roll']}_Attendance_Report.pdf")

@app.route("/profile/<roll>")
def profile(roll):
    return render_template("profile.html")



# ==========================================================
# Upload Profile Picture
# ==========================================================

@app.route("/upload_profile", methods=["POST"])
def upload_profile():
    if "photo" not in request.files:
        return jsonify({"success": False, "message": "No image selected."})

    photo = request.files["photo"]
    roll = request.form.get("roll","").strip()

    if not roll:
        return jsonify({"success": False, "message": "Roll number missing."})

    filename = secure_filename(f"{roll}.jpg")
    photo.save(os.path.join(PROFILES, filename))

    return jsonify({
        "success": True,
        "message": "Profile picture updated successfully.",
        "photo": f"/static/profiles/{filename}"
    })


@app.route("/delete_student/<roll>", methods=["DELETE"])
def delete_student(roll):
    for folder in os.listdir(DATASET):
        if folder.endswith("_" + roll):
            import shutil
            shutil.rmtree(os.path.join(DATASET, folder), ignore_errors=True)
            break

    profile = os.path.join(PROFILES, f"{roll}.jpg")
    if os.path.exists(profile):
        os.remove(profile)

    return jsonify({"success": True, "message": "Student deleted successfully."})




# ==========================================================
# Edit Student Details
# ==========================================================

@app.route("/edit_student", methods=["POST"])
def edit_student():
    data = request.get_json()

    old_roll = data.get("old_roll","").strip()
    new_name = data.get("name","").strip()
    new_roll = data.get("roll","").strip()

    if not old_roll or not new_name or not new_roll:
        return jsonify({"success":False,"message":"Missing required fields."})

    old_folder = None

    for folder in os.listdir(DATASET):
        if folder.endswith("_" + old_roll):
            old_folder = folder
            break

    if old_folder is None:
        return jsonify({"success":False,"message":"Student not found."})

    for folder in os.listdir(DATASET):
        if folder.endswith("_" + new_roll) and folder != old_folder:
            return jsonify({"success":False,"message":"Roll number already exists."})

    new_folder = f"{new_name}_{new_roll}"

    os.rename(
        os.path.join(DATASET, old_folder),
        os.path.join(DATASET, new_folder)
    )

    old_photo = os.path.join(PROFILES, f"{old_roll}.jpg")
    new_photo = os.path.join(PROFILES, f"{new_roll}.jpg")

    if os.path.exists(old_photo):
        os.rename(old_photo, new_photo)

    return jsonify({
        "success":True,
        "message":"Student details updated successfully."
    })



# ==========================================================
# Train Face Recognition Model
# ==========================================================

@app.route("/train")
def train():
    faces = []
    ids = []
    labels_map = {}
    current_id = 0

    if not os.path.exists(DATASET):
        return jsonify({"success": False, "message": "Dataset not found."})

    for folder in sorted(os.listdir(DATASET)):
        folder_path = os.path.join(DATASET, folder)
        if not os.path.isdir(folder_path):
            continue

        labels_map[current_id] = folder

        for file in os.listdir(folder_path):
            if file.lower().endswith(".jpg"):
                img = cv2.imread(os.path.join(folder_path, file), cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    faces.append(img)
                    ids.append(current_id)

        current_id += 1

    if not faces:
        return jsonify({"success": False, "message": "No training images found."})

    recognizer.train(faces, np.array(ids))
    recognizer.save(MODEL_PATH)

    with open(LABELS_PATH, "wb") as f:
        pickle.dump(labels_map, f)

    global labels
    labels = labels_map

    return jsonify({"success": True, "message": "Model trained successfully."})


# ==========================================================
# Run Flask Application
# ==========================================================

if __name__ == "__main__":

    ip = get_local_ip()

    print("=" * 50)
    print(" Face Attendance Management System")
    print("=" * 50)
    print(f" Registration Page : https://{ip}:5000/")
    print(f" Recognition Page  : https://{ip}:5000/recognize_page")
    print("=" * 50)

    app.run(

        host="0.0.0.0",

        port=5000,

        debug=True,

        ssl_context="adhoc"

    )