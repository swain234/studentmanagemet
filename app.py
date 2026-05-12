from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"

# ================= DATABASE CONNECTION =================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Puja@123",
    database="srms"
)
cursor = db.cursor(dictionary=True)

# ================= HOME =================
@app.route('/', endpoint='index')
def index():
    return render_template('index.html')

# ================= ADMIN LOGIN =================
@app.route('/admin', methods=['GET', 'POST'], endpoint='admin_login')
def admin_login():
    session.clear()
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        cursor.execute("SELECT * FROM admins WHERE email=%s", (email,))
        admin = cursor.fetchone()

        if admin and admin['password'] == password:
            session['admin_logged_in'] = True
            session['admin_email'] = admin['email']
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid email or password", "danger")
    return render_template('admin_login.html')

# ================= ADMIN DASHBOARD =================
@app.route('/admin/dashboard', endpoint='admin_dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT COUNT(*) AS total FROM students")
    total_students = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM teachers")
    total_teachers = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM classes")
    total_classes = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM subjects")
    total_subjects = cursor.fetchone()['total']

    cursor.execute("SELECT * FROM notices ORDER BY created_at DESC LIMIT 5")
    recent_notices = cursor.fetchall()

    return render_template(
        'admin_dashboard.html',
        total_students=total_students,
        total_teachers=total_teachers,
        total_classes=total_classes,
        total_subjects=total_subjects,
        recent_notices=recent_notices
    )

# ================= ADMIN LOGOUT =================
@app.route('/admin/logout', endpoint='admin_logout')
def admin_logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for('admin_login'))

# ================= STUDENT LOGIN =================
@app.route('/student', methods=['GET', 'POST'], endpoint='student_login')
def student_login():
    session.clear()
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        cursor.execute("SELECT * FROM students WHERE email=%s", (email,))
        student = cursor.fetchone()

        if student and student['password'] == password:
            session['student_logged_in'] = True
            session['student_id'] = student['id']
            return redirect(url_for('student_dashboard'))
        else:
            flash("Invalid email or password", "danger")
    return render_template('student_login.html')

# ================= STUDENT DASHBOARD =================
@app.route('/student/dashboard', endpoint='student_dashboard')
def student_dashboard():
    if not session.get('student_logged_in'):
        return redirect(url_for('student_login'))

    # Get logged-in student
    cursor.execute(
        "SELECT * FROM students WHERE id=%s",
        (session['student_id'],)
    )
    student = cursor.fetchone()

    # Get recent notices for students
    cursor.execute("""
        SELECT * FROM notices
        ORDER BY created_at DESC
        LIMIT 5
    """)
    notices = cursor.fetchall()

    return render_template(
        'student_dashboard.html',
        student=student,
        notices=notices
    )


# ================= STUDENT PROFILE =================
@app.route('/student/profile', endpoint='student_profile')
def student_profile():
    if not session.get('student_logged_in'):
        return redirect(url_for('student_login'))

    cursor.execute("SELECT * FROM students WHERE id=%s", (session['student_id'],))
    student = cursor.fetchone()
    return render_template('student_profile.html', student=student)

# ================= STUDENT CHANGE PASSWORD =================
@app.route('/student/change-password', methods=['GET', 'POST'], endpoint='student_change_password')
def student_change_password():
    if not session.get('student_logged_in'):
        return redirect(url_for('student_login'))

    cursor.execute("SELECT * FROM students WHERE id=%s", (session['student_id'],))
    student = cursor.fetchone()

    if request.method == 'POST':
        current_password = request.form['current_password']
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']

        if current_password != student['password']:
            flash("Current password is incorrect", "danger")
        elif new_password != confirm_password:
            flash("New passwords do not match", "danger")
        else:
            cursor.execute(
                "UPDATE students SET password=%s WHERE id=%s",
                (new_password, session['student_id'])
            )
            db.commit()
            flash("Password updated successfully", "success")
            return redirect(url_for('student_dashboard'))

    return render_template('student_change_password.html', student=student)

# ================= STUDENT LOGOUT =================
@app.route('/student/logout', endpoint='student_logout')
def student_logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for('student_login'))

# ================= STUDENT MANAGEMENT =================
@app.route('/admin/students', endpoint='view_students')
def view_students():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("""
        SELECT s.*, c.name AS class_name
        FROM students s
        LEFT JOIN classes c ON s.class_id = c.id
    """)
    students = cursor.fetchall()
    return render_template('view_students.html', students=students)


@app.route('/admin/students/add', methods=['GET', 'POST'], endpoint='add_student')
def add_student():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM classes")
    classes = cursor.fetchall()

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email'].strip().lower()
        phone = request.form['phone']
        password = request.form['password']
        class_id = request.form['class_id']

        cursor.execute("""
            INSERT INTO students (name, email, phone, password, class_id)
            VALUES (%s,%s,%s,%s,%s)
        """, (name, email, phone, password, class_id))
        db.commit()

        flash("Student added successfully", "success")
        return redirect(url_for('view_students'))

    return render_template('add_student.html', classes=classes)


@app.route('/admin/students/edit/<int:id>', methods=['GET', 'POST'], endpoint='edit_student')
def edit_student(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM students WHERE id=%s", (id,))
    student = cursor.fetchone()

    cursor.execute("SELECT * FROM classes")
    classes = cursor.fetchall()

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email'].strip().lower()
        phone = request.form['phone']
        password = request.form['password']
        class_id = request.form['class_id']

        cursor.execute("""
            UPDATE students
            SET name=%s, email=%s, phone=%s, password=%s, class_id=%s
            WHERE id=%s
        """, (name, email, phone, password, class_id, id))
        db.commit()

        flash("Student updated successfully", "success")
        return redirect(url_for('view_students'))

    return render_template('edit_student.html', student=student, classes=classes)


@app.route('/admin/students/delete/<int:id>', endpoint='delete_student')
def delete_student(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("DELETE FROM students WHERE id=%s", (id,))
    db.commit()
    flash("Student deleted successfully", "danger")
    return redirect(url_for('view_students'))

# ================= TEACHER MANAGEMENT =================
@app.route('/admin/teachers', endpoint='view_teachers')
def view_teachers():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM teachers")
    teachers = cursor.fetchall()
    return render_template('view_teachers.html', teachers=teachers)


@app.route('/admin/teachers/add', methods=['GET', 'POST'], endpoint='add_teacher')
def add_teacher():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        cursor.execute("""
            INSERT INTO teachers (name, email, phone)
            VALUES (%s,%s,%s)
        """, (
            request.form['name'],
            request.form['email'].strip().lower(),
            request.form['phone']
        ))
        db.commit()
        flash("Teacher added successfully", "success")
        return redirect(url_for('view_teachers'))

    return render_template('add_teacher.html')


@app.route('/admin/teachers/edit/<int:id>', methods=['GET', 'POST'], endpoint='edit_teacher')
def edit_teacher(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM teachers WHERE id=%s", (id,))
    teacher = cursor.fetchone()

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email'].strip().lower()
        phone = request.form['phone']

        cursor.execute("""
            UPDATE teachers
            SET name=%s, email=%s, phone=%s
            WHERE id=%s
        """, (name, email, phone, id))
        db.commit()
        flash("Teacher updated successfully", "success")
        return redirect(url_for('view_teachers'))

    return render_template('edit_teacher.html', teacher=teacher)


@app.route('/admin/teachers/delete/<int:id>', endpoint='delete_teacher')
def delete_teacher(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("DELETE FROM teachers WHERE id=%s", (id,))
    db.commit()
    flash("Teacher deleted successfully", "danger")
    return redirect(url_for('view_teachers'))

# ================= SUBJECT MANAGEMENT =================
@app.route('/admin/subjects', endpoint='view_subjects')
def view_subjects():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM subjects")
    subjects = cursor.fetchall()
    return render_template('view_subjects.html', subjects=subjects)


@app.route('/admin/subjects/add', methods=['GET', 'POST'], endpoint='add_subject')
def add_subject():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        cursor.execute("INSERT INTO subjects (name) VALUES (%s)", (request.form['name'],))
        db.commit()
        flash("Subject added successfully", "success")
        return redirect(url_for('view_subjects'))

    return render_template('add_subject.html')


@app.route('/admin/subjects/edit/<int:id>', methods=['GET', 'POST'], endpoint='edit_subject')
def edit_subject(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM subjects WHERE id=%s", (id,))
    subject = cursor.fetchone()

    if request.method == 'POST':
        cursor.execute("UPDATE subjects SET name=%s WHERE id=%s", (request.form['name'], id))
        db.commit()
        flash("Subject updated successfully", "success")
        return redirect(url_for('view_subjects'))

    return render_template('edit_subject.html', subject=subject)


@app.route('/admin/subjects/delete/<int:id>', endpoint='delete_subject')
def delete_subject(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("DELETE FROM subjects WHERE id=%s", (id,))
    db.commit()
    flash("Subject deleted successfully", "danger")
    return redirect(url_for('view_subjects'))

# ================= NOTICE MANAGEMENT =================
@app.route('/admin/notices', endpoint='view_notices')
def view_notices():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("SELECT * FROM notices ORDER BY created_at DESC")
    notices = cursor.fetchall()
    return render_template('view_notices.html', notices=notices)


@app.route('/admin/notices/add', methods=['GET', 'POST'], endpoint='add_notice')
def add_notice():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        cursor.execute("""
            INSERT INTO notices (title, message, created_at)
            VALUES (%s,%s,%s)
        """, (request.form['title'], request.form['message'], datetime.now()))
        db.commit()
        flash("Notice published successfully", "success")
        return redirect(url_for('view_notices'))

    return render_template('add_notice.html')


@app.route('/admin/notices/edit/<int:id>', methods=['GET', 'POST'], endpoint='edit_notice')
def edit_notice(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        cursor.execute("UPDATE notices SET title=%s, message=%s WHERE id=%s",
                       (request.form['title'], request.form['message'], id))
        db.commit()
        flash("Notice updated successfully", "success")
        return redirect(url_for('view_notices'))

    cursor.execute("SELECT * FROM notices WHERE id=%s", (id,))
    notice = cursor.fetchone()
    return render_template('edit_notice.html', notice=notice)


@app.route('/admin/notices/delete/<int:id>', endpoint='delete_notice')
def delete_notice(id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    cursor.execute("DELETE FROM notices WHERE id=%s", (id,))
    db.commit()
    flash("Notice deleted successfully", "danger")
    return redirect(url_for('view_notices'))

# ================= RUN APP =================
if __name__ == '__main__':
    app.run(debug=True)
