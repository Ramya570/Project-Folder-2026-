from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import pandas as pd
from datetime import datetime
import io

# -------------------------------------------------
# App Configuration
# -------------------------------------------------

app = FastAPI(
    title="Automated Mobile Number Intelligence API",
    description="Cybercrime Preliminary Telecom Intelligence System",
    version="1.1"
)

# -------------------------------------------------
# Enable CORS (Frontend Integration)
# -------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Hackathon / demo purpose
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------
# Load Telecom Prefix Dataset
# -------------------------------------------------

try:
    prefix_df = pd.read_csv("numbering_plan.csv", dtype=str)
except Exception as e:
    raise RuntimeError(f"Failed to load numbering_plan.csv: {e}")

# -------------------------------------------------
# Request Model (JSON Input)
# -------------------------------------------------

class NumberRequest(BaseModel):
    numbers: List[str]

# -------------------------------------------------
# Utility Functions
# -------------------------------------------------

def validate_number(number: str) -> bool:
    return (
        len(number) == 10 and
        number.isdigit() and
        number[0] in ["6", "7", "8", "9"]
    )

def find_operator_circle(number: str):
    for length in range(6, 4, -1):  # Try 6-digit then 5-digit prefix
        prefix = number[:length]
        match = prefix_df[prefix_df["prefix"] == prefix]
        if not match.empty:
            return match.iloc[0]["operator"], match.iloc[0]["circle"]
    return "Unknown", "Unknown"

def assess_risk(status: str, operator: str) -> str:
    if status == "Invalid":
        return "High"
    if operator == "Unknown":
        return "Medium"
    return "Low"

def build_response(number: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if not validate_number(number):
        return {
            "mobile_number": number,
            "operator": "-",
            "circle": "-",
            "status": "Invalid",
            "risk": "High",
            "timestamp": timestamp
        }

    operator, circle = find_operator_circle(number)

    status = "Valid" if operator != "Unknown" else "Unmapped"
    risk = assess_risk(status, operator)

    return {
        "mobile_number": number,
        "operator": operator,
        "circle": circle,
        "status": status,
        "risk": risk,
        "timestamp": timestamp
    }

# -------------------------------------------------
# API: JSON Bulk Analysis
# -------------------------------------------------

@app.post("/analyze")
def analyze_numbers(request: NumberRequest):
    results = []

    for number in request.numbers:
        results.append(build_response(number.strip()))

    return {
        "count": len(results),
        "results": results
    }

# -------------------------------------------------
# API: CSV Bulk Upload (Cybercrime Real-World)
# -------------------------------------------------

@app.post("/analyze_csv")
async def analyze_csv(file: UploadFile = File(...)):
    content = await file.read()
    df = pd.read_csv(io.StringIO(content.decode("utf-8")), dtype=str)

    if "mobile_number" not in df.columns:
        return {"error": "CSV must contain 'mobile_number' column"}

    results = []

    for number in df["mobile_number"]:
        results.append(build_response(str(number).strip()))

    return {
        "count": len(results),
        "results": results
    }

# -------------------------------------------------
# Health Check Endpoint
# -------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "Running",
        "service": "Mobile Number Intelligence API",
        "time": datetime.now().isoformat()
    }
