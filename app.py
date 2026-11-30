"""Main Flask application for the Student Management System."""

from __future__ import annotations

import os
import re
import sqlite3

from flask import Flask, flash, redirect, render_template, request, url_for

from database import (
    add_student,
    delete_student,
    get_all_students,
    get_student_by_id,
    init_db,
    update_student,
)

app = Flask(__name__)
# Secret key is required by Flask to sign session cookies used by flash().
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key-change-in-production")

# Initialize the SQLite database and students table when the app starts.
init_db()

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^[0-9+\-()\s]{7,20}$")


def validate_student_form(form_data) -> tuple[dict[str, str], list[str]]:
    """Clean and validate student form inputs. Returns (cleaned_data, errors)."""
    cleaned = {
        "name": form_data.get("name", "").strip(),
        "email": form_data.get("email", "").strip(),
        "phone": form_data.get("phone", "").strip(),
        "course": form_data.get("course", "").strip(),
    }
    errors: list[str] = []

    if not cleaned["name"]:
        errors.append("Name is required.")
    if not cleaned["email"]:
        errors.append("Email is required.")
    elif not EMAIL_PATTERN.match(cleaned["email"]):
        errors.append("Please enter a valid email address.")
    if cleaned["phone"] and not PHONE_PATTERN.match(cleaned["phone"]):
        errors.append("Phone number must be 7-20 characters (digits, spaces, +, -, or parentheses).")
    if not cleaned["course"]:
        errors.append("Course is required.")

    return cleaned, errors


@app.route("/")
def index():
    """Display all students (with optional search filtering)."""
    search_query = request.args.get("q", "").strip()
    students = get_all_students(search_query)
    return render_template("index.html", students=students, search_query=search_query)


@app.route("/add", methods=["GET", "POST"])
def add():
    """Show the Add Student form and handle creating a new student."""
    if request.method == "POST":
        cleaned, errors = validate_student_form(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("add_student.html", student=cleaned)

        try:
            add_student(
                name=cleaned["name"],
                email=cleaned["email"],
                phone=cleaned["phone"],
                course=cleaned["course"],
            )
            flash("Student added successfully!", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("A student with this email already exists.", "error")
            return render_template("add_student.html", student=cleaned)

    return render_template("add_student.html", student={})


@app.route("/student/<int:student_id>")
def student_detail(student_id: int):
    """Display full details for a single student."""
    student = get_student_by_id(student_id)
    if student is None:
        flash("Student not found.", "error")
        return redirect(url_for("index"))
    return render_template("student_detail.html", student=student)


@app.route("/edit/<int:student_id>", methods=["GET", "POST"])
def edit(student_id: int):
    """Show the Edit Student form and handle updating an existing student."""
    existing_student = get_student_by_id(student_id)
    if existing_student is None:
        flash("Student not found.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        cleaned, errors = validate_student_form(request.form)
        form_student = {"id": student_id, **cleaned}

        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("edit_student.html", student=form_student)

        try:
            updated = update_student(
                student_id=student_id,
                name=cleaned["name"],
                email=cleaned["email"],
                phone=cleaned["phone"],
                course=cleaned["course"],
            )
            if not updated:
                flash("Student not found.", "error")
            else:
                flash("Student updated successfully!", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("Another student with this email already exists.", "error")
            return render_template("edit_student.html", student=form_student)

    return render_template("edit_student.html", student=existing_student)


@app.route("/delete/<int:student_id>", methods=["POST"])
def delete(student_id: int):
    """Delete a student record by ID."""
    deleted = delete_student(student_id)
    if deleted:
        flash("Student deleted successfully!", "success")
    else:
        flash("Student not found.", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
