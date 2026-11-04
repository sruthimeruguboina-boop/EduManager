# EduManager – Student Management System

## 📌 About the Project
EduManager is a student management web application designed to help students manage their academic activities in one place. It provides a simple and user-friendly dashboard to track assignments, attendance, grades, study plans, and announcements.

## ✨ Features
- **Student Dashboard:** View academic information and activities.
- **Assignments:** Add, edit, delete, and track assignments.
- **Timetable:** View the weekly class schedule.
- **Attendance:** Monitor attendance details.
- **Study Planner:** Create and manage study goals.
- **Grades & Reports:** View academic performance.
- **Student Profile:** View and update profile details.
- **Announcements:** View important updates.
- **AI Insights:** View predefined study suggestions.

## 🛠️ Technologies Used
- HTML5 – Website structure
- CSS3 – Styling and responsive design
- JavaScript – Functionality and interactivity
- Git – Version control
- GitHub – Source code hosting
- Docker – Containerization using Nginx

## 📂 Project Structure
```text
student-task-management/
│
├── src/
│   └── main/
│       └── resources/
│           └── static/
│               └── index.html
│
├── pom.xml
└── Dockerfile
```

## 🚀 How to Run the Project

### Option 1: Using a Browser
1. Download or clone this repository.
2. Open the project folder.
3. Navigate to `src/main/resources/static/`.
4. Open `index.html` in your browser.

### Option 2: Using Docker
1. Install and start Docker Desktop.
2. Open the project folder in Command Prompt.
3. Build the Docker image:

```bash
docker build -t edumanager .
```

4. Run the container:

```bash
docker run -d -p 8080:80 --name edumanager-container edumanager
```

5. Open `http://localhost:8080` in your browser.

## 🎯 Objective
The main objective of EduManager is to provide students with a simple platform to organize their academic activities and monitor their progress.

## 👩‍💻 Project Type
Student Academic Management Web Application

## 📌 Note
This project currently uses sample/demo data. Login, profile updates, assignments, and other features are implemented on the frontend. A backend database and real AI integration are not currently included.
