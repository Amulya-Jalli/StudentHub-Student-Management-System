
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import sqlite3

from database import get_connection, create_table

app = FastAPI()

# Create database table
create_table()

# Static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# =====================================
# 1. WELCOME PAGE
# =====================================

@app.get("/", response_class=HTMLResponse)
def welcome(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="welcome.html",
        context={}
    )


# =====================================
# 2. DASHBOARD
# =====================================

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    search: str = "",
    course: str = ""
):
    conn = get_connection()

    # Get all courses
    courses = conn.execute(
        "SELECT DISTINCT course FROM students ORDER BY course"
    ).fetchall()

    # Build student search query
    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR email LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if course:
        query += " AND course = ?"
        params.append(course)

    query += " ORDER BY id DESC"

    students = conn.execute(query, params).fetchall()

    # Dashboard statistics
    total_students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    total_courses = conn.execute(
        "SELECT COUNT(DISTINCT course) FROM students"
    ).fetchone()[0]

    conn.close()

    # Success message after adding a student
    success = request.query_params.get("success")

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "students": students,
            "courses": [row["course"] for row in courses],
            "search": search,
            "selected_course": course,
            "total_students": total_students,
            "total_courses": total_courses,
            "success": success
        }
    )


# =====================================
# 3. ADD STUDENT - GET
# =====================================

@app.get("/add-student", response_class=HTMLResponse)
def add_student_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="add_student.html",
        context={"error": None}
    )


# =====================================
# 4. ADD STUDENT - POST
# =====================================

@app.post("/add-student")
def add_student(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    age: int = Form(...),
    course: str = Form(...)
):
    name = name.strip()
    email = email.strip()
    course = course.strip()

    if age <= 0:
        return templates.TemplateResponse(
            request=request,
            name="add_student.html",
            context={"error": "Please enter a valid age."}
        )

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO students (name, email, age, course)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, age, course)
        )

        conn.commit()
        conn.close()

        # Redirect to dashboard with success message
        return RedirectResponse(
            url="/dashboard?success=added",
            status_code=303
        )

    except sqlite3.IntegrityError:
        conn.close()

        return templates.TemplateResponse(
            request=request,
            name="add_student.html",
            context={"error": "This email address already exists."}
        )


# =====================================
# 5. VIEW STUDENT
# =====================================

@app.get("/student/{student_id}", response_class=HTMLResponse)
def view_student(request: Request, student_id: int):
    conn = get_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    if student is None:
        return RedirectResponse(
            url="/dashboard",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="view_student.html",
        context={"student": student}
    )


# =====================================
# 6. EDIT STUDENT - GET
# =====================================

@app.get("/update-student/{student_id}", response_class=HTMLResponse)
def edit_student_page(request: Request, student_id: int):
    conn = get_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    if student is None:
        return RedirectResponse(
            url="/dashboard",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="edit_student.html",
        context={
            "student": student,
            "error": None
        }
    )


# =====================================
# 7. EDIT STUDENT - POST
# =====================================

@app.post("/update-student/{student_id}")
def update_student(
    request: Request,
    student_id: int,
    name: str = Form(...),
    email: str = Form(...),
    age: int = Form(...),
    course: str = Form(...)
):
    name = name.strip()
    email = email.strip()
    course = course.strip()

    if age <= 0:
        error = "Please enter a valid age."
    else:
        error = None

    conn = get_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:
        conn.close()
        return RedirectResponse(
            url="/dashboard",
            status_code=303
        )

    if error:
        conn.close()
        return templates.TemplateResponse(
            request=request,
            name="edit_student.html",
            context={
                "student": student,
                "error": error
            }
        )

    try:
        conn.execute(
            """
            UPDATE students
            SET name = ?, email = ?, age = ?, course = ?
            WHERE id = ?
            """,
            (name, email, age, course, student_id)
        )

        conn.commit()
        conn.close()

        return RedirectResponse(
            url="/dashboard",
            status_code=303
        )

    except sqlite3.IntegrityError:
        conn.close()

        return templates.TemplateResponse(
            request=request,
            name="edit_student.html",
            context={
                "student": {
                    "id": student_id,
                    "name": name,
                    "email": email,
                    "age": age,
                    "course": course
                },
                "error": "This email address already exists."
            }
        )


# =====================================
# 8. DELETE STUDENT
# =====================================

@app.post("/delete-student/{student_id}")
def delete_student(student_id: int):
    conn = get_connection()

    conn.execute(
        "DELETE FROM students WHERE id = ?",
        (student_id,)
    )

    conn.commit()
    conn.close()

    return RedirectResponse(
        url="/dashboard",
        status_code=303
    )
