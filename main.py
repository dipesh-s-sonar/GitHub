from flask import Flask, render_template, request, redirect, session, flash
from datetime import datetime

import mysql.connector

app = Flask(__name__)
app.secret_key = "secret123"

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="online_exam"
)

@app.route('/')
def home():
    return render_template("index.html")

@app.route('/user_login')
def userlogin():
    return render_template("login.html")

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']

    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
    user = cursor.fetchone()

    if user:
        session['user'] = email
        return redirect('/dashboard')
    else:
        # inside else
        flash("Invalid email or password ❌")
        return redirect('/user_login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        cursor = db.cursor()
        cursor.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)", (name, email, password))
        db.commit()

        flash("Registration Successful ✅")

        return redirect('/user_login')

    return render_template("register.html")

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor()

    # 👉 check exam status
    cursor.execute("SELECT * FROM results WHERE user_email=%s", (session['user'],))
    result = cursor.fetchone()

    exam_done = True if result else False

    return render_template("dashboard.html", exam_done=exam_done)

from datetime import datetime, timedelta

@app.route('/exam')
def exam():
    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor()

    cursor.execute("SELECT * FROM results WHERE user_email=%s ORDER BY id DESC LIMIT 1", (session['user'],))
    result = cursor.fetchone()

    if result:
        last_exam_time = result[3]   # exam_time column

        current_time = datetime.now()

        # 🔥 1 hour check
        if current_time < last_exam_time + timedelta(hours=1):
            return render_template("exam_locked.html")

    # 👉 allow exam
    cursor.execute("SELECT * FROM questions")
    questions = cursor.fetchall()

    return render_template("exam.html", questions=questions)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/')

@app.route('/submit_exam', methods=['POST'])
def submit_exam():
    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor()

    # 🔥 CHECK: user already submitted exam?
    cursor.execute("SELECT * FROM results WHERE user_email=%s", (session['user'],))
    already = cursor.fetchone()

    if already:
        return "Exam already submitted ❌"

    # 👉 fetch questions
    cursor.execute("SELECT * FROM questions")
    questions = cursor.fetchall()

    score = 0
    total = len(questions)

    result_details = []  # for showing correct/wrong

    for q in questions:
        q_id = q[0]
        question_text = q[1]
        correct_answer = q[6]

        user_answer = request.form.get(f"q{q_id}")

        is_correct = (user_answer == correct_answer)

        if is_correct:
            score += 1

        result_details.append({
            "question": question_text,
            "correct": correct_answer,
            "user": user_answer,
            "status": is_correct
        })

    # 👉 save result only once


    current_time = datetime.now()

    cursor.execute("INSERT INTO results (user_email, score, exam_time) VALUES (%s, %s, %s)",
                   (session['user'], score, current_time))
    db.commit()

    return render_template("result.html",
                           score=score,
                           total=total,
                           details=result_details)


@app.route('/admin', methods=['GET'])
def admin():
    return render_template("admin_login.html")

@app.route('/admin_login', methods=['POST'])
def admin_login():
    username = request.form['username']
    password = request.form['password']

    # simple static login
    if username == "admin" and password == "admin123":
        session['admin'] = True
        return redirect('/admin_dashboard')
    else:
        # inside else
        flash("Invalid username or password ❌")
        return redirect('/admin')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin' in session:
        return render_template("admin_dashboard.html")
    else:
        return redirect('/admin')

@app.route('/add_question', methods=['GET', 'POST'])
def add_question():
    if 'admin' not in session:
        return redirect('/admin')

    if request.method == 'POST':
        q = request.form.get('question')
        o1 = request.form.get('option1')
        o2 = request.form.get('option2')
        o3 = request.form.get('option3')
        o4 = request.form.get('option4')
        ans = request.form.get('answer')

        # ✅ Validation
        if not all([q, o1, o2, o3, o4, ans]):
            flash("All fields are required ❌")
            return redirect('/add_question')

        try:
            cursor = db.cursor()

            cursor.execute("""
                INSERT INTO questions 
                (question, option1, option2, option3, option4, answer) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (q, o1, o2, o3, o4, ans))

            db.commit()
            cursor.close()

            flash("Question added successfully ✅")

        except Exception as e:
            print("Error:", e)
            flash("Something went wrong ❌")

        return redirect('/add_question')

    return render_template("add_question.html")

@app.route('/view_questions')
def view_questions():
    if 'admin' not in session:
        return redirect('/admin')

    cursor = db.cursor()
    cursor.execute("SELECT * FROM questions")
    data = cursor.fetchall()

    return render_template("view_questions.html", questions=data)

@app.route('/delete_question/<int:id>')
def delete_question(id):
    cursor = db.cursor()
    cursor.execute("DELETE FROM questions WHERE id=%s", (id,))
    db.commit()

    flash("Question deleted successfully ✅")

    return redirect('/view_questions')


@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        new_password = request.form['new_password']

        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user:
            cursor.execute("UPDATE users SET password=%s WHERE email=%s", (new_password, email))
            db.commit()

            flash("Password reset successful ✅")
            return redirect('/user_login')
        else:
            flash("Email not found ❌")
            return redirect('/forgot_password')

    return render_template("forgot_password.html")

@app.route('/view_result')
def view_result():
    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor()

    # 👉 get latest result
    cursor.execute("SELECT * FROM results WHERE user_email=%s ORDER BY id DESC LIMIT 1", (session['user'],))
    result = cursor.fetchone()

    if not result:
        return "No result found ❌"

    # 👉 get questions
    cursor.execute("SELECT * FROM questions")
    questions = cursor.fetchall()

    score = result[2]

    # 👉 rebuild result (VIEW MODE)
    result_details = []
    for q in questions:
        result_details.append({
            "question": q[1],
            "correct": q[6],
            "user": "Viewed",
            "status": "view"   # 🔥 IMPORTANT CHANGE
        })

    return render_template("result.html",


                           score=score,
                           total=len(questions),
                           details=result_details)

@app.route('/admin_results')
def admin_results():
    cursor = db.cursor(dictionary=True)

    # Highest score first
    cursor.execute("SELECT * FROM results ORDER BY score DESC")
    results = cursor.fetchall()

    return render_template("admin_results.html", results=results)

@app.route('/exam_locked')
def exam_locked():
    return render_template("exam_locked.html")

if __name__ == "__main__":
    app.run(debug=True)

