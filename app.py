
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import numpy as np
import joblib
import os
from io import BytesIO
from flask import send_file
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from datetime import datetime
from database import get_db, create_tables
# Initialize database when Flask starts on Render
create_tables()
from dotenv import load_dotenv
from flask_mail import Mail, Message
import os
load_dotenv()

app = Flask(__name__)
app.secret_key = "gold_predictor_local_demo_secret_2026"
load_dotenv()

app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER")
app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", 587))
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")

mail = Mail(app)




app.secret_key = "gold_predictor_secret_key"

# Load trained ML model
model = joblib.load("gold_model.pkl")
model_metrics = joblib.load("model_metrics.pkl")
features = joblib.load("features.pkl")

# Load historical gold data
df = pd.read_csv("data/gold_data.csv", index_col=0, parse_dates=True)

def get_prediction():
    latest = df["Price"].dropna()

    if len(latest) < 30:
        raise ValueError("Not enough historical data.")

    latest = latest.tail(30)

    input_data = pd.DataFrame([{
        "Previous_Day": latest.iloc[-1],
        "Previous_2_Days": latest.iloc[-2],
        "Previous_3_Days": latest.iloc[-3],
        "Previous_7_Days": latest.iloc[-7],
        "Moving_Average_7": latest.tail(7).mean(),
        "Moving_Average_30": latest.mean()
    }])

    predicted = float(model.predict(input_data[features])[0])

    return predicted

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        if not name or not email or not password:
            flash("Please fill all fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        conn = get_db()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )
            conn.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        except Exception:
            flash("This email may already be registered.")

        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("user_role") != "admin":
        return "Access Denied: Admin Only", 403

    conn = get_db()

    users = conn.execute(
        "SELECT id, name, email, role FROM users ORDER BY id DESC"
    ).fetchall()

    total_users = len(users)

    conn.close()

    return render_template(
        "admin.html",
        users=users,
        total_users=total_users
    )

@app.route("/")
def home():

    # Check login
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Create database tables
    create_tables()

    # Latest and predicted price
    latest_price = float(df["Price"].iloc[-1])
    predicted_price = get_prediction()

    # Last 30 days data
    trend_data = df.tail(30)
    dates = trend_data.index.strftime("%Y-%m-%d").tolist()
    prices = trend_data["Price"].tolist()

    # Calculate weekly averages
    last_7 = df["Price"].tail(7).mean()
    previous_7 = df["Price"].iloc[-14:-7].mean()

    # Market trend
    if last_7 > previous_7:
        market_trend = "Bullish"
    elif last_7 < previous_7:
        market_trend = "Bearish"
    else:
        market_trend = "Neutral"

    # Prediction history
    conn = get_db()

    history = conn.execute(
        "SELECT * FROM predictions ORDER BY id DESC LIMIT 5"
    ).fetchall()

    conn.close()

    # Percentage price change
    price_change = (
        ((last_7 - previous_7) / previous_7) * 100
        if previous_7 != 0 else 0
    )

    # Return dashboard
    return render_template(
        "index.html",
        latest_price=latest_price,
        predicted_price=predicted_price,
        dates=dates,
        prices=prices,
        history=history,
        total_records=len(df),
        model_name=model_metrics.get("model_name", "ML Model"),
        market_trend=market_trend,
        price_change=round(price_change, 2)
    )


@app.route("/predict", methods=["GET", "POST"])
def predict():

    if request.method == "GET":
        return render_template("predict.html")

    try:
        # Form se values lena
        input_data = {
            "Previous_Day": float(request.form["Previous_Day"]),
            "Previous_2_Days": float(request.form["Previous_2_Days"]),
            "Previous_3_Days": float(request.form["Previous_3_Days"]),
            "Previous_7_Days": float(request.form["Previous_7_Days"]),
            "Moving_Average_7": float(request.form["Moving_Average_7"]),
            "Moving_Average_30": float(request.form["Moving_Average_30"])
        }

        # Model aur features load karna
        model = joblib.load("gold_model.pkl")
        features = joblib.load("features.pkl")

        # Prediction generate karna
        input_df = pd.DataFrame([input_data])
        predicted_price = float(model.predict(input_df[features])[0])

        latest_price = float(df["Price"].iloc[-1])

        # Database mein save karna
        conn = get_db()
        conn.execute(
            "INSERT INTO predictions (gold_price, predicted_price) VALUES (?, ?)",
            (latest_price, predicted_price)
        )
        conn.commit()
        conn.close()

        flash("Prediction generated successfully!")

        return render_template(
            "predict.html",
            predicted_price=round(predicted_price, 2)
        )

    except (ValueError, KeyError) as e:
        flash(f"Please enter valid values: {e}")
        return render_template("predict.html")


@app.route("/history")
def history():
    conn = get_db()
    records = conn.execute(
        "SELECT * FROM predictions ORDER BY id DESC"
    ).fetchall()
    conn.close()

    return render_template("history.html", records=records)
@app.route("/trend")
def trend():
    trend_data = df.tail(30)
    last_7 = df["Price"].tail(7).mean()
    previous_7 = df["Price"].iloc[-14:-7].mean()

    if last_7 > previous_7:
        market_trend = "Bullish"
    elif last_7 < previous_7:
        market_trend = "Bearish"
    else:
        market_trend = "Neutral"
    dates = trend_data.index.strftime("%Y-%m-%d").tolist()
    prices = trend_data["Close"].tolist()

    return render_template(
        "trend.html",
        dates=dates,
        prices=prices
    )

@app.route("/yearly")
def yearly():
    selected_year = request.args.get("year", type=int)

    available_years = sorted(
        df.index.year.unique().tolist(),
        reverse=True
    )

    if not available_years:
        return "No historical gold price data available."

    if selected_year not in available_years:
        selected_year = available_years[0]

    yearly_data = df[df.index.year == selected_year]

    dates = yearly_data.index.strftime("%Y-%m-%d").tolist()
    prices = yearly_data["Price"].tolist()

    # Multi-year comparison data
    comparison_years = [
        year for year in [2024, 2025, 2026]
        if year in available_years
    ]

    comparison_data = {}

    for year in comparison_years:
        year_data = df[df.index.year == year]
        comparison_data[str(year)] = {
            "dates": year_data.index.strftime("%m-%d").tolist(),
            "prices": year_data["Price"].tolist()
        }

    return render_template(
        "yearly.html",
        years=available_years,
        selected_year=selected_year,
        dates=dates,
        prices=prices,
        comparison_data=comparison_data,
        comparison_years=comparison_years
    )
@app.route("/alerts", methods=["GET", "POST"])
def alerts():

    create_tables()

    conn = get_db()

    if request.method == "POST":
        target_price = request.form.get("target_price", type=float)
        alert_type = request.form.get("alert_type")

        if target_price is not None and target_price > 0 and alert_type in ["above", "below"]:
            conn.execute(
                "INSERT INTO price_alerts (target_price, alert_type) VALUES (?, ?)",
                (target_price, alert_type)
            )
            conn.commit()

    current_price = float(df["Price"].iloc[-1])

    alerts_list = conn.execute(
        "SELECT * FROM price_alerts ORDER BY id DESC"
    ).fetchall()

    conn.close()

    active_alerts = []

    for alert in alerts_list:
        triggered = (
            current_price >= alert["target_price"]
            if alert["alert_type"] == "above"
            else current_price <= alert["target_price"]
        )

        active_alerts.append({
            "id": alert["id"],
            "target_price": alert["target_price"],
            "alert_type": alert["alert_type"],
            "triggered": triggered
        })

    return render_template(
        "alerts.html",
        current_price=current_price,
        alerts=active_alerts
    )


@app.route("/delete-alert/<int:alert_id>", methods=["POST"])
def delete_alert(alert_id):

    conn = get_db()

    conn.execute(
        "DELETE FROM price_alerts WHERE id = ?",
        (alert_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("alerts"))
@app.route("/send-alert-email", methods=["POST"])
def send_alert_email():

    recipient_email = request.form.get("recipient_email")

    if not recipient_email:
        return "Please enter recipient email."

    current_price = float(df["Price"].iloc[-1])

    try:
        msg = Message(
            subject="Gold Price Alert - GoldAI",
            sender=app.config["MAIL_USERNAME"],
            recipients=[recipient_email]
        )

        msg.body = f"""
Gold Price Alert Notification

Current Gold Price: ${current_price:.2f}

This is an update from your Gold Price Predictor project.

Price unit: USD per troy ounce.
"""

        mail.send(msg)

        return redirect(url_for("alerts"))

    except Exception as e:
        return f"Email sending failed: {str(e)}"
@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/download-report")
def download_report():

    latest_price = float(df["Price"].iloc[-1])
    predicted_price = get_prediction()

    buffer = BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()
    content = []

    content.append(Paragraph(
        "GOLD AI - PRICE PREDICTION REPORT",
        styles["Title"]
    ))

    content.append(Spacer(1, 25))

    content.append(Paragraph(
        "Gold Price Predictor - Machine Learning Project",
        styles["Heading2"]
    ))

    content.append(Spacer(1, 20))

    content.append(Paragraph(
        f"Report Date: {datetime.now().strftime('%d-%m-%Y %H:%M')}",
        styles["Normal"]
    ))

    content.append(Spacer(1, 15))

    content.append(Paragraph(
        f"Latest Historical Gold Price: ${latest_price:.2f}",
        styles["Normal"]
    ))

    content.append(Spacer(1, 10))

    content.append(Paragraph(
        f"AI Predicted Price: ${predicted_price:.2f}",
        styles["Normal"]
    ))

    content.append(Spacer(1, 10))

    content.append(Paragraph(
        f"Historical Records: {len(df)}",
        styles["Normal"]
    ))

    content.append(Spacer(1, 10))

    content.append(Paragraph(
        "Machine Learning Algorithm: Random Forest Regressor",
        styles["Normal"]
    ))

    content.append(Spacer(1, 25))

    content.append(Paragraph(
        "Note: This is an educational machine learning estimate. "
        "It is not a guaranteed future market price or investment advice.",
        styles["Italic"]
    ))

    pdf.build(content)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="GoldAI_Prediction_Report.pdf",
        mimetype="application/pdf"
    )
@app.route("/forecast")
def forecast():
    latest_price = float(df["Price"].iloc[-1])

    # Experimental estimates based on recent price movement
    recent_prices = df["Price"].tail(30).dropna()

    if len(recent_prices) < 2:
        return "Not enough historical data for forecasting."

    daily_change = recent_prices.pct_change().dropna().median()

    forecast_7 = []
    forecast_30 = []

    price_7 = latest_price
    for day in range(1, 8):
        price_7 = price_7 * (1 + daily_change)
        forecast_7.append(round(float(price_7), 2))

    price_30 = latest_price
    for day in range(1, 31):
        price_30 = price_30 * (1 + daily_change)
        forecast_30.append(round(float(price_30), 2))

    return render_template(
        "forecast.html",
        latest_price=round(latest_price, 2),
        forecast_7=forecast_7,
        forecast_30=forecast_30
    )
@app.route("/calculator")
def calculator():
    return render_template("calculator.html")
@app.route("/performance")
def performance():
    metrics = joblib.load("model_metrics.pkl")
    return render_template(
        "performance.html",
        metrics=metrics
    )
if __name__ == "__main__":
    create_tables()
    app.run(debug=True)
