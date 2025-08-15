import os
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, flash, request, send_file
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session
import pandas as pd

from models import Base, Donation, Admin
from forms import DonateForm, LoginForm
from utils import build_upi_link, qr_base64

load_dotenv()

APP_SECRET = os.getenv("FLASK_SECRET", "change-me")
UPI_ID = os.getenv("UPI_ID", "yourupi@bank")
PAYEE_NAME = os.getenv("PAYEE_NAME", "Chowdeswary")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "changeme123")

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = APP_SECRET

# SQLite (simple local). Replace with MySQL URL if needed.
engine = create_engine("sqlite:///instance/fund.db", echo=False)
os.makedirs("instance", exist_ok=True)
os.makedirs("exports", exist_ok=True)
Base.metadata.create_all(engine)

# Seed admin if missing
with Session(engine) as s:
    if not s.execute(select(Admin).where(Admin.email == ADMIN_EMAIL)).scalar_one_or_none():
        s.add(Admin(email=ADMIN_EMAIL, password=ADMIN_PASSWORD))
        s.commit()

login_manager = LoginManager(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(uid):
    with Session(engine) as s:
        return s.get(Admin, int(uid))

# ---------- Public ----------
@app.route("/", methods=["GET", "POST"])
def index():
    form = DonateForm()
    if form.validate_on_submit():
        # Save pledge as Pending
        with Session(engine) as s:
            d = Donation(
                name=form.name.data.strip(),
                phone=form.phone.data.strip(),
                month=form.month.data,
                year=form.year.data.strip(),
                amount=float(form.amount.data),
                status="Pending",
            )
            s.add(d)
            s.commit()
            donation_id = d.id

        # Build UPI deeplink + QR
        note = f"Chowdeswary-{form.name.data}-{form.month.data}{form.year.data}"
        upi_link = build_upi_link(UPI_ID, PAYEE_NAME, float(form.amount.data), note)
        qr = qr_base64(upi_link)

        # Mobile? Try to open UPI app; Desktop shows QR/Link page
        ua = request.headers.get("User-Agent","").lower()
        if "mobile" in ua:
            return redirect(upi_link)

        return render_template("pay.html",
                               upi_link=upi_link,
                               qr_base64=qr,
                               amount=form.amount.data,
                               vpa=UPI_ID,
                               donation_id=donation_id)

    return render_template("index.html", form=form)

@app.route("/thanks")
def thanks():
    return render_template("thanks.html")

# ---------- Admin ----------
@app.route("/admin/login", methods=["GET","POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        if form.email.data == ADMIN_EMAIL and form.password.data == ADMIN_PASSWORD:
            with Session(engine) as s:
                admin = s.execute(select(Admin).where(Admin.email==ADMIN_EMAIL)).scalar_one()
                login_user(admin)
                return redirect(url_for("dashboard"))
        flash("Invalid credentials", "error")
    return render_template("login.html", form=form)

@app.route("/admin/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))

@app.route("/admin", methods=["GET","POST"])
@login_required
def dashboard():
    q = request.args.get("q","").strip()
    with Session(engine) as s:
        stmt = select(Donation).order_by(Donation.timestamp.desc())
        rows = s.execute(stmt).scalars().all()

    if q:
        ql = q.lower()
        rows = [r for r in rows if ql in r.name.lower() or ql in r.phone or ql in (r.month or "").lower() or ql in (r.year or "")]

    return render_template("dashboard.html", donations=rows, q=q)

@app.route("/admin/mark_paid/<int:donation_id>", methods=["POST"])
@login_required
def mark_paid(donation_id):
    upi_txn = request.form.get("upi_txn","").strip()
    with Session(engine) as s:
        s.execute(
            update(Donation)
            .where(Donation.id==donation_id)
            .values(status="Paid", upi_txn=upi_txn)
        )
        s.commit()
    flash("Marked as Paid.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/export")
@login_required
def export_excel():
    with Session(engine) as s:
        stmt = select(Donation).order_by(Donation.timestamp.desc())
        rows = s.execute(stmt).scalars().all()

    data = [{
        "timestamp": d.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        "name": d.name, "phone": d.phone,
        "amount": d.amount, "month": d.month, "year": d.year,
        "upi_txn": d.upi_txn, "status": d.status
    } for d in rows]

    df = pd.DataFrame(data, columns=["timestamp","name","phone","amount","month","year","upi_txn","status"])
    out_path = "exports/donations.xlsx"
    df.to_excel(out_path, index=False)
    return send_file(out_path, as_attachment=True, download_name="donations.xlsx")

if __name__ == "__main__":
    # Use 0.0.0.0 to open from phone on same Wi-Fi
    app.run(host="0.0.0.0", port=5000, debug=True)
