from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///quiz.db"
db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ---------- MODELS ----------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    scores = db.relationship("Score", backref="user", lazy=True)

class Score(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

# ---------- LOGIN MANAGER ----------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------- ROUTES ----------
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        hashed_pw = generate_password_hash(password, method="pbkdf2:sha256")
        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash("Welcome, you are now logged in!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid credentials!", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    scores = Score.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard.html", scores=scores)

@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    questions = [
        {"q": "What is 2 + 2?", "options": ["3", "4", "5"], "answer": "4"},
        {"q": "Capital of France?", "options": ["Berlin", "Paris", "Rome"], "answer": "Paris"},
        {"q": "Which language is Flask written in?", "options": ["Python", "Java", "C++"], "answer": "Python"},
    ]

    if request.method == "POST":
        score = 0
        for i, q in enumerate(questions):
            selected = request.form.get(f"q{i}")
            if selected == q["answer"]:
                score += 1
        new_score = Score(score=score, user_id=current_user.id)
        db.session.add(new_score)
        db.session.commit()
        flash("Quiz completed! Your score has been saved.", "success")
        return redirect(url_for("results", score_id=new_score.id))

    return render_template("quiz.html", questions=questions)

@app.route("/results/<int:score_id>")
@login_required
def results(score_id):
    score = Score.query.get_or_404(score_id)
    if score.user_id != current_user.id:
        flash("Unauthorized access!", "danger")
        return redirect(url_for("dashboard"))
    return render_template("results.html", score=score)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
