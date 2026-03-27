from datetime import datetime, timedelta

from flask import redirect, render_template, request, session, url_for

from .access_control import get_current_admin, login_required, role_required
from .extensions import db
from .models import Admin, Scan, User
from .security import hash_password, verify_password


def register_admin_routes(app):
    @app.route("/admin")
    @login_required
    def admin_portal():
        current_admin = get_current_admin()
        search = request.args.get("search", "").strip()
        total_users = User.query.filter_by(archived=False).count()
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        active_farmers = db.session.query(Scan.user_id).join(User, User.id == Scan.user_id).filter(
            Scan.created_at >= seven_days_ago,
            User.archived.is_(False),
        ).distinct().count()
        pending_reviews = Scan.query.filter(Scan.status == "pending").count()
        users_query = User.query.filter_by(archived=False)
        if search:
            users_query = users_query.filter(User.fullname.ilike(f"%{search}%"))
        users = users_query.order_by(User.id.desc()).limit(6).all()
        logs = [
            {"icon": "server-outline", "title": "Database Backup", "meta": "Completed 1 hour ago", "status": "Success", "color": "#2E7D32"},
            {"icon": "warning-outline", "title": "Failed Login Attempt", "meta": "IP: 192.168.1.45 | 2 hrs ago", "status": "Alert", "color": "#C62828"},
            {"icon": "person-add-outline", "title": "New User Registration", "meta": "Maria Santos | 4 hrs ago", "status": "Review", "color": "#1565C0"},
        ]
        return render_template(
            "admin.html",
            total_users=total_users,
            active_farmers=active_farmers,
            pending_reviews=pending_reviews,
            users=users,
            search=search,
            logs=logs,
            current_admin=current_admin,
        )

    @app.route("/admin-login", methods=["GET", "POST"])
    def admin_login():
        if not Admin.query.first():
            return redirect(url_for("admin_setup"))
        error = None
        if request.method == "POST":
            identifier = request.form.get("identifier", "").strip().lower()
            password = request.form.get("password", "")
            admin = Admin.query.filter(
                (Admin.username.ilike(identifier)) | (Admin.email.ilike(identifier))
            ).first()
            if admin and verify_password(admin.password_hash, password):
                session["admin_id"] = admin.id
                return redirect(url_for("admin_portal"))
            error = "Invalid admin credentials. Please try again."
        return render_template("admin_login.html", error=error)

    @app.route("/superadmin-login", methods=["GET", "POST"])
    def superadmin_login():
        if not Admin.query.first():
            return redirect(url_for("admin_setup"))
        error = None
        if request.method == "POST":
            identifier = request.form.get("identifier", "").strip().lower()
            password = request.form.get("password", "")
            admin = Admin.query.filter(
                (Admin.username.ilike(identifier)) | (Admin.email.ilike(identifier))
            ).first()
            if admin and verify_password(admin.password_hash, password):
                if admin.role != "superadmin":
                    error = "Your account is not authorized for superadmin access."
                else:
                    session["admin_id"] = admin.id
                    return redirect(url_for("superadmin_portal"))
            else:
                error = "Invalid superadmin credentials. Please try again."
        return render_template("superadmin_login.html", error=error)

    @app.route("/admin-setup", methods=["GET", "POST"])
    def admin_setup():
        if Admin.query.first():
            return redirect(url_for("admin_login"))
        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            if not username or not email or not password:
                error = "Please complete all fields."
            elif password != confirm:
                error = "Passwords do not match."
            else:
                admin = Admin(
                    username=username,
                    email=email,
                    password_hash=hash_password(password),
                    role="superadmin",
                )
                db.session.add(admin)
                db.session.commit()
                session["admin_id"] = admin.id
                return redirect(url_for("admin_portal"))
        return render_template("admin_setup.html", error=error)

    @app.route("/admin-reset", methods=["GET", "POST"])
    def admin_reset():
        error = None
        success = None
        if request.method == "POST":
            identifier = request.form.get("identifier", "").strip().lower()
            email = request.form.get("email", "").strip().lower()
            new_password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            if new_password != confirm:
                error = "Passwords do not match."
            else:
                admin = Admin.query.filter(
                    (Admin.username.ilike(identifier)) | (Admin.email.ilike(identifier))
                ).first()
                if not admin or admin.email.lower() != email:
                    error = "Admin account not found with those details."
                else:
                    admin.password_hash = hash_password(new_password)
                    db.session.commit()
                    success = "Password updated. You can sign in now."
        return render_template("admin_reset.html", error=error, success=success)

    @app.route("/admin/users")
    @role_required("superadmin")
    def admin_users():
        return "Superadmin access granted."

    @app.route("/superadmin")
    @role_required("superadmin")
    def superadmin_portal():
        search = request.args.get("search", "").strip()
        total_users = User.query.filter_by(archived=False).count()
        total_admins = Admin.query.count()
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        active_farmers = db.session.query(Scan.user_id).join(User, User.id == Scan.user_id).filter(
            Scan.created_at >= seven_days_ago,
            User.archived.is_(False),
        ).distinct().count()
        total_scans = Scan.query.count()
        pending_scans = Scan.query.filter(Scan.status == "pending").count()
        admins = Admin.query.order_by(Admin.id.desc()).all()
        users_query = User.query.filter_by(archived=False)
        if search:
            users_query = users_query.filter(User.fullname.ilike(f"%{search}%"))
        users = users_query.order_by(User.id.desc()).limit(8).all()
        recent_scans = Scan.query.order_by(Scan.created_at.desc()).limit(6).all()
        return render_template(
            "superadmin.html",
            total_users=total_users,
            total_admins=total_admins,
            active_farmers=active_farmers,
            total_scans=total_scans,
            pending_scans=pending_scans,
            admins=admins,
            users=users,
            search=search,
            recent_scans=recent_scans,
            current_admin=get_current_admin(),
        )

    @app.route("/superadmin/model-management")
    @role_required("superadmin")
    def superadmin_model_management():
        current_admin = get_current_admin()
        model_management = {
            "current_version": "v1.2",
            "deployment_note": "Deployed March 2026",
            "accuracy_maturity": "91% maturity detection",
            "accuracy_yield": "88% yield prediction",
            "dataset_updated": "March 18, 2026",
            "dataset_samples": "24,680 samples",
            "training_status": "Ready for retraining",
            "training_progress": 64,
            "last_retrained_by": current_admin.username if current_admin else "System Admin",
            "last_retrained_on": "March 19, 2026",
        }
        return render_template(
            "superadmin_model_management.html",
            current_admin=current_admin,
            model_management=model_management,
        )

    @app.route("/superadmin/admins/role", methods=["POST"])
    @role_required("superadmin")
    def superadmin_update_role():
        admin_id = request.form.get("admin_id")
        role = request.form.get("role", "admin")
        current_admin = get_current_admin()
        admin = Admin.query.get(admin_id)
        if admin and current_admin and admin.id != current_admin.id:
            admin.role = role
            db.session.commit()
        return redirect(url_for("superadmin_portal"))

    @app.route("/superadmin/admins/delete", methods=["POST"])
    @role_required("superadmin")
    def superadmin_delete_admin():
        admin_id = request.form.get("admin_id")
        current_admin = get_current_admin()
        admin = Admin.query.get(admin_id)
        if admin and current_admin and admin.id != current_admin.id:
            db.session.delete(admin)
            db.session.commit()
        return redirect(url_for("superadmin_portal"))

    @app.route("/superadmin/users/archive", methods=["POST"])
    @role_required("superadmin")
    def superadmin_archive_user():
        user_id = request.form.get("user_id")
        user = User.query.get(user_id)
        if user:
            user.archived = True
            db.session.commit()
        return redirect(url_for("superadmin_portal"))

    @app.route("/admin-logout")
    def admin_logout():
        session.pop("admin_id", None)
        return redirect(url_for("portal"))
