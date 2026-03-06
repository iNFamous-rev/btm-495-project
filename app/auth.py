"""Authentication: login/logout and session handling."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User

auth_bp = Blueprint("auth", __name__)


LOGIN_SIMPLE_HTML = """
<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ABONNET ISMS - Login</title>
<style>
  body { font-family: system-ui,sans-serif; margin: 0; background: #f0f4f8; padding: 2rem; }
  .box { max-width: 360px; margin: 3rem auto; background: #fff; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); border: 2px solid #0e7490; }
  h1 { margin: 0 0 0.5rem; color: #0e7490; font-size: 1.5rem; }
  p { color: #666; margin: 0 0 1.5rem; font-size: 0.9rem; }
  label { display: block; margin-bottom: 0.25rem; font-weight: 500; color: #333; }
  input { width: 100%; padding: 0.5rem 0.75rem; margin-bottom: 1rem; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
  button { width: 100%; padding: 0.6rem; background: #0e7490; color: white; border: none; border-radius: 4px; font-size: 1rem; cursor: pointer; }
  button:hover { background: #0c4a6e; }
  .err { background: #fee2e2; color: #991b1b; padding: 0.5rem; margin-bottom: 1rem; border-radius: 4px; font-size: 0.9rem; }
</style></head><body>
<div class="box">
  <h1>ABONNET Inc.</h1>
  <p>Subscriber Management System</p>
  <form method="post" action="/auth/login">
    <label for="u">Username</label>
    <input type="text" id="u" name="username" required autofocus>
    <label for="p">Password</label>
    <input type="password" id="p" name="password" required>
    <button type="submit">Sign in</button>
  </form>
</div></body></html>
"""


@auth_bp.route("/login-simple")
def login_simple():
    """Minimal login page (no templates) - use if main login doesn't display."""
    return LOGIN_SIMPLE_HTML, 200, {"Content-Type": "text/html; charset=utf-8"}


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("auth/login.html")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            next_url = request.args.get("next") or url_for("main.dashboard")
            return redirect(next_url)
        flash("Invalid username or password.", "danger")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
