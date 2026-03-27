from flask import render_template, request, session, redirect, url_for

from .models import User
from .extensions import db
from .security import hash_password, verify_and_upgrade_password


def register_auth_routes(app):
    @app.route("/auth", methods=["GET", "POST"])
    def auth():
        mode = request.args.get("mode", "login")

        if request.method == "POST":
            if mode == "register":
                email = request.form.get("email", "").strip().lower()
                phone = request.form.get("phone", "").strip()
                password = request.form.get("password", "")
                confirm = request.form.get("confirm_password", "")
                if password != confirm:
                    return render_template("auth.html", mode=mode, error="Passwords do not match.")
                if not phone.isdigit() or len(phone) != 11:
                    return render_template("auth.html", mode=mode, error="Contact number must contain exactly 11 digits.")
                existing = User.query.filter_by(email=email).first()
                if existing:
                    return render_template("auth.html", mode=mode, error="Email already registered.")
                new_user = User(
                    fullname=request.form.get("fullname", "").strip(),
                    email=email,
                    phone=phone,
                    province=request.form.get("province", "").strip(),
                    municipality=request.form.get("municipality", "").strip(),
                    barangay=request.form.get("barangay", "").strip(),
                    password=hash_password(password),
                )
                db.session.add(new_user)
                db.session.commit()
                session["user_id"] = new_user.id
                return render_template("registration_success.html", user=new_user)

            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = User.query.filter_by(email=email).first()
            if user and verify_and_upgrade_password(user, password):
                session["user_id"] = user.id
                return redirect(url_for("homepage"))
            return render_template("auth.html", mode=mode, error="Invalid credentials. Please try again.")

        if request.headers.get("HX-Request"):
            return render_template("auth_form.html", mode=mode)

        return render_template("auth.html", mode=mode)
