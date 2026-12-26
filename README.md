
# GoldAI – Advanced Gold Price Predictor

## Project Overview
GoldAI is a Machine Learning based web application designed to analyze historical gold prices and generate gold price predictions.

## Features
- Gold Price Prediction
- Manual Prediction Form
- Prediction History
- Gold Price Trend Analysis
- Yearly Price Analysis
- Model Performance Dashboard
- Price Calculator
- Email Price Alerts
- PDF Report Generation
- User Registration and Login
- Admin Dashboard

## Technologies Used
- Python
- Flask
- Machine Learning
- Pandas
- NumPy
- Scikit-learn
- SQLite Database
- HTML
- CSS
- JavaScript
- Matplotlib / ReportLab

## Project Structure
```text
GOLD_PRICE_PREDICTOR/
│
├── app.py
├── database.py
├── gold_model.pkl
├── model_metrics.pkl
├── features.pkl
├── data/
├── templates/
├── static/
├── README.md
└── requirements.txt
```

## Installation

1. Install Python.
2. Open the project folder in VS Code.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python app.py
```

5. Open in browser:

```text
http://127.0.0.1:5000/
```

## Database
SQLite is used to store user accounts and prediction history.

## Machine Learning
The application loads a trained Machine Learning model and uses historical price-related features to generate predictions.

## Disclaimer
Predictions are educational estimates based on the available dataset and model. They are not guaranteed future market prices or financial advice.

## Developed As
Final Year Major Project – Computer Science and Engineering

