from datetime import datetime, timedelta

from flask import redirect, render_template, request, session, url_for

from .access_control import farmer_login_required
from .extensions import db
from .models import Scan, User


def register_portal_routes(app):
    @app.route("/")
    def portal():
        return render_template("portal.html")

    @app.route("/homepage")
    @farmer_login_required
    def homepage():
        user = User.query.get(session.get("user_id"))
        if not user:
            session.pop("user_id", None)
            return redirect(url_for("auth", mode="login"))

        if not Scan.query.filter_by(user_id=user.id).first():
            sample_scans = [
                Scan(user_id=user.id, plot_name="Plot #4 Sample", grade="A", maturity_pct=91, status="ready", created_at=datetime.utcnow() - timedelta(hours=2)),
                Scan(user_id=user.id, plot_name="Plot #2 Sample", grade="B", maturity_pct=76, status="monitor", created_at=datetime.utcnow() - timedelta(hours=3)),
                Scan(user_id=user.id, plot_name="Plot #1 Sample", grade="A", maturity_pct=88, status="healthy", created_at=datetime.utcnow() - timedelta(days=1)),
            ]
            db.session.add_all(sample_scans)
            db.session.commit()

        today = datetime.utcnow().date()
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        scans_today = Scan.query.filter(Scan.user_id == user.id, Scan.created_at >= datetime(today.year, today.month, today.day)).count()
        pending_scans = Scan.query.filter(Scan.user_id == user.id, Scan.status == "pending").count()
        scans_last7 = Scan.query.filter(Scan.user_id == user.id, Scan.created_at >= seven_days_ago).all()
        recent_scans = Scan.query.filter_by(user_id=user.id).order_by(Scan.created_at.desc()).limit(3).all()

        if scans_last7:
            grade_a = sum(1 for scan in scans_last7 if scan.grade.upper() == "A")
            avg_grade_a = int((grade_a / len(scans_last7)) * 100)
            avg_maturity = int(sum(scan.maturity_pct for scan in scans_last7) / len(scans_last7))
        else:
            avg_grade_a = 0
            avg_maturity = 0

        if avg_maturity >= 85:
            yield_est = "High"
            harvest_window = "3-7 days"
        elif avg_maturity >= 75:
            yield_est = "Medium"
            harvest_window = "8-12 days"
        else:
            yield_est = "Low"
            harvest_window = "14-18 days"

        return render_template(
            "homepage.html",
            user=user,
            scans_today=scans_today,
            pending_scans=pending_scans,
            avg_grade_a=avg_grade_a,
            yield_est=yield_est,
            harvest_window=harvest_window,
            avg_maturity=avg_maturity,
            recent_scans=recent_scans,
        )

    @app.route("/calculate", methods=["POST"])
    @farmer_login_required
    def calculate_results():
        user = User.query.get(session.get("user_id"))
        if not user:
            session.pop("user_id", None)
            return redirect(url_for("auth", mode="login"))

        variety = request.form.get("variety", "").strip()
        plowing_count = request.form.get("plowing_count", "").strip()
        weeding_count = request.form.get("weeding_count", "").strip()
        rssi_infected = request.form.get("rssi_infected", "").strip()
        tons_per_hectare = request.form.get("tons_per_hectare", "").strip()

        latest_scan = Scan.query.filter_by(user_id=user.id).order_by(Scan.created_at.desc()).first()
        maturity_pct = latest_scan.maturity_pct if latest_scan else None

        variety_display = variety or "Not provided"
        maturity_display = f"{maturity_pct}%" if maturity_pct is not None else "Not provided"
        tch_display = tons_per_hectare if tons_per_hectare else "Not provided"
        lkg_tc_display = "Pending"
        predicted_lkg_tc_display = "Pending"

        return render_template(
            "calculate_results.html",
            user=user,
            variety_display=variety_display,
            maturity_display=maturity_display,
            lkg_tc_display=lkg_tc_display,
            tch_display=tch_display,
            predicted_lkg_tc_display=predicted_lkg_tc_display,
            plowing_count=plowing_count,
            weeding_count=weeding_count,
            rssi_infected=rssi_infected,
        )

    @app.route("/logout")
    def logout():
        session.pop("user_id", None)
        return redirect(url_for("portal"))

    @app.route("/scan/new", methods=["GET", "POST"])
    @farmer_login_required
    def scan_new():
        error = None
        if request.method == "POST":
            plot_name = request.form.get("plot_name", "").strip()
            grade = request.form.get("grade", "").strip().upper()
            maturity_pct = request.form.get("maturity_pct", "").strip()
            status = request.form.get("status", "pending").strip().lower()
            if not plot_name or not grade or not maturity_pct:
                error = "Please complete all fields."
            else:
                try:
                    maturity_value = int(maturity_pct)
                except ValueError:
                    maturity_value = None
                if maturity_value is None or maturity_value < 0 or maturity_value > 100:
                    error = "Maturity must be between 0 and 100."
                else:
                    scan = Scan(
                        user_id=session.get("user_id"),
                        plot_name=plot_name,
                        grade=grade,
                        maturity_pct=maturity_value,
                        status=status,
                    )
                    db.session.add(scan)
                    db.session.commit()
                    return redirect(url_for("homepage"))
        return render_template("scan_new.html", error=error)
