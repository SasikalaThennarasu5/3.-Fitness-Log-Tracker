from flask import Flask, render_template, redirect, url_for, flash, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Workout
from forms import RegisterForm, LoginForm, WorkoutForm, UpdateProfileForm

app = Flask(__name__)
app.config.from_object("config.Config")

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "warning"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route("/")
def home():
    return render_template("home.html", title="Home")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        hashed_pw = generate_password_hash(form.password.data)
        new_user = User(username=form.username.data, email=form.email.data, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form, title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid credentials!", "danger")
    return render_template("login.html", form=form, title="Login")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    form = WorkoutForm()
    if form.validate_on_submit():
        workout = Workout(
            user_id=current_user.id,
            workout_type=form.workout_type.data,
            duration=form.duration.data,
            steps=form.steps.data
        )
        db.session.add(workout)
        db.session.commit()
        session["last_workout_type"] = form.workout_type.data
        flash("Workout logged successfully!", "success")
        return redirect(url_for("history"))

    last_type = session.get("last_workout_type", None)
    return render_template("dashboard.html", form=form, last_type=last_type, title="Dashboard")


@app.route("/history")
@login_required
def history():
    workouts = Workout.query.filter_by(user_id=current_user.id).all()
    return render_template("history.html", workouts=workouts, title="History")


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = UpdateProfileForm()
    if form.validate_on_submit():
        if check_password_hash(current_user.password, form.current_password.data):
            current_user.username = form.username.data
            current_user.email = form.email.data
            if form.new_password.data:
                current_user.password = generate_password_hash(form.new_password.data)
            db.session.commit()
            flash("Profile updated successfully!", "success")
            return redirect(url_for("profile"))
        else:
            flash("Current password incorrect!", "danger")
    return render_template("profile.html", form=form, title="Profile")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
