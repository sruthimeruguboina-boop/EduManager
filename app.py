import os
from pathlib import Path
from functools import wraps

import mysql.connector
from mysql.connector import IntegrityError
from dotenv import load_dotenv

from flask import (
    Flask,
    jsonify,
    request,
    session,
    send_from_directory
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ------------------------------------------------
# CONFIGURATION
# ------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

FRONTEND_DIR = (
    BASE_DIR / "src" / "main" / "resources" / "static"
)

load_dotenv(Path(__file__).resolve().parent / ".env")

app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path="/static"
)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing in .env file")


SUBJECTS = ["DBMS", "Java", "DS", "DMS", "Python"]


# ------------------------------------------------
# MYSQL DATABASE CONNECTION
# ------------------------------------------------

def get_db_connection():

    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE", "edumanager")
    )


# ------------------------------------------------
# CREATE DATABASE TABLES
# ------------------------------------------------

def initialize_database():

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(120) NOT NULL,
                username VARCHAR(80) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(50) NOT NULL UNIQUE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                name VARCHAR(150) NOT NULL,
                subject VARCHAR(50) NOT NULL,
                faculty VARCHAR(100),
                type VARCHAR(50),
                marks INT DEFAULT 20,
                deadline DATE NOT NULL,
                submitted_count INT DEFAULT 0,
                total_count INT DEFAULT 40,
                status VARCHAR(20) DEFAULT 'Pending',
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                subject VARCHAR(50) NOT NULL,
                total_classes INT DEFAULT 0,
                attended_classes INT DEFAULT 0,

                UNIQUE(student_id, subject),

                FOREIGN KEY (student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS grades (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                subject VARCHAR(50) NOT NULL,
                marks DECIMAL(6,2) DEFAULT 0,
                total_marks DECIMAL(6,2) DEFAULT 100,
                grade VARCHAR(10),

                UNIQUE(student_id, subject),

                FOREIGN KEY (student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE
            )
        """)

        # Insert the five common subjects only once
        cursor.executemany(
            "INSERT IGNORE INTO subjects (name) VALUES (%s)",
            [(subject,) for subject in SUBJECTS]
        )

        connection.commit()

        print("Database tables created successfully.")
        print("Common subjects initialized successfully.")

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# LOGIN CHECK
# ------------------------------------------------

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "student_id" not in session:
            return jsonify({
                "success": False,
                "message": "Please login first."
            }), 401

        return function(*args, **kwargs)

    return wrapper


# ------------------------------------------------
# HOME PAGE
# ------------------------------------------------

@app.get("/")
def home():

    return send_from_directory(
        FRONTEND_DIR,
        "index.html"
    )


# ------------------------------------------------
# TEST BACKEND
# ------------------------------------------------

@app.get("/api/health")
def health():

    return jsonify({
        "success": True,
        "message": "EduManager Flask Backend is running."
    })


# ------------------------------------------------
# GET COMMON SUBJECTS
# ------------------------------------------------

@app.get("/api/subjects")
def get_subjects():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT id, name
            FROM subjects
            ORDER BY id
        """)

        subjects = cursor.fetchall()

        return jsonify(subjects)

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# STUDENT SIGNUP
# ------------------------------------------------

@app.post("/api/signup")
def signup():

    data = request.get_json(silent=True) or {}

    full_name = data.get("fullName", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not full_name or not username or not password:
        return jsonify({
            "success": False,
            "message": "All fields are required."
        }), 400

    if len(password) < 8:
        return jsonify({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }), 400

    password_hash = generate_password_hash(password)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            INSERT INTO students
            (full_name, username, password_hash)
            VALUES (%s, %s, %s)
        """, (full_name, username, password_hash))

        student_id = cursor.lastrowid

        connection.commit()

        session["student_id"] = student_id
        session["student_name"] = full_name

        return jsonify({
            "success": True,
            "message": "Registration successful.",
            "student": {
                "id": student_id,
                "fullName": full_name,
                "username": username
            }
        }), 201

    except IntegrityError:

        connection.rollback()

        return jsonify({
            "success": False,
            "message": "Username already exists."
        }), 409

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# STUDENT LOGIN
# ------------------------------------------------

@app.post("/api/login")
def login():

    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({
            "success": False,
            "message": "Username and password are required."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT id, full_name, username, password_hash
            FROM students
            WHERE username = %s
        """, (username,))

        student = cursor.fetchone()

        if not student or not check_password_hash(
            student["password_hash"],
            password
        ):

            return jsonify({
                "success": False,
                "message": "Invalid username or password."
            }), 401

        session.clear()

        session["student_id"] = student["id"]
        session["student_name"] = student["full_name"]

        return jsonify({
            "success": True,
            "message": "Login successful.",
            "student": {
                "id": student["id"],
                "fullName": student["full_name"],
                "username": student["username"]
            }
        })

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# STUDENT LOGOUT
# ------------------------------------------------

@app.post("/api/logout")
def logout():

    session.clear()

    return jsonify({
        "success": True,
        "message": "Logout successful."
    })


# ------------------------------------------------
# CURRENT STUDENT
# ------------------------------------------------

@app.get("/api/me")
@login_required
def current_student():

    return jsonify({
        "success": True,
        "student": {
            "id": session["student_id"],
            "fullName": session["student_name"]
        }
    })


# ------------------------------------------------
# GET STUDENT ASSIGNMENTS
# ------------------------------------------------

@app.get("/api/assignments")
@login_required
def get_assignments():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT *
            FROM assignments
            WHERE student_id = %s
            ORDER BY deadline
        """, (session["student_id"],))

        assignments = cursor.fetchall()

        for item in assignments:
            item["deadline"] = str(item["deadline"])

        return jsonify(assignments)

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# ADD NEW ASSIGNMENT
# ------------------------------------------------

@app.post("/api/assignments")
@login_required
def add_assignment():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    subject = data.get("subject", "")
    deadline = data.get("deadline", "")

    if not name or not subject or not deadline:
        return jsonify({
            "success": False,
            "message": "Name, subject and deadline are required."
        }), 400

    if subject not in SUBJECTS:
        return jsonify({
            "success": False,
            "message": "Invalid subject."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            INSERT INTO assignments (
                student_id,
                name,
                subject,
                faculty,
                type,
                marks,
                deadline,
                submitted_count,
                total_count,
                status,
                description
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            session["student_id"],
            name,
            subject,
            data.get("faculty", "Class Teacher"),
            data.get("type", "Document"),
            data.get("marks", 20),
            deadline,
            data.get("submitted", 0),
            data.get("total", 40),
            "Pending",
            data.get("description", "")
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Assignment added successfully.",
            "id": cursor.lastrowid
        }), 201

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# UPDATE ASSIGNMENT
# ------------------------------------------------

@app.put("/api/assignments/<int:assignment_id>")
@login_required
def update_assignment(assignment_id):

    data = request.get_json(silent=True) or {}

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT *
            FROM assignments
            WHERE id = %s AND student_id = %s
        """, (assignment_id, session["student_id"]))

        assignment = cursor.fetchone()

        if not assignment:
            return jsonify({
                "success": False,
                "message": "Assignment not found."
            }), 404

        name = data.get("name", assignment["name"])
        subject = data.get("subject", assignment["subject"])
        description = data.get(
            "description",
            assignment["description"]
        )
        status = data.get("status", assignment["status"])

        if subject not in SUBJECTS:
            return jsonify({
                "success": False,
                "message": "Invalid subject."
            }), 400

        if status not in ("Pending", "Submitted"):
            return jsonify({
                "success": False,
                "message": "Invalid assignment status."
            }), 400

        submitted = (
            assignment["total_count"]
            if status == "Submitted"
            else 0
        )

        cursor.execute("""
            UPDATE assignments
            SET name = %s,
                subject = %s,
                description = %s,
                status = %s,
                submitted_count = %s
            WHERE id = %s AND student_id = %s
        """, (
            name,
            subject,
            description,
            status,
            submitted,
            assignment_id,
            session["student_id"]
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Assignment updated successfully."
        })

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# DELETE ASSIGNMENT
# ------------------------------------------------

@app.delete("/api/assignments/<int:assignment_id>")
@login_required
def delete_assignment(assignment_id):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            DELETE FROM assignments
            WHERE id = %s AND student_id = %s
        """, (assignment_id, session["student_id"]))

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Assignment not found."
            }), 404

        return jsonify({
            "success": True,
            "message": "Assignment deleted successfully."
        })

    finally:
        cursor.close()
        connection.close()


# ------------------------------------------------
# START APPLICATION
# ------------------------------------------------

if __name__ == "__main__":

    initialize_database()

    print("EduManager Flask Backend Started!")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )