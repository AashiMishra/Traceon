# Traceon

Traceon is an AI-powered incident monitoring and investigation system. It detects application anomalies, investigates possible root causes using Google Gemini, retrieves relevant source code, and suggests potential fixes for developers.

## Features

- API request and error monitoring
- CPU and memory monitoring
- ML-based anomaly detection
- AI-powered incident investigation
- Source code retrieval using embeddings
- Incident history and evidence verification
- AI-generated code fix suggestions with human approval

## Tech Stack

- Python, FastAPI
- Google Gemini API
- Scikit-learn
- MongoDB
- Redis and Celery
- Pandas and NumPy

## Installation

1. Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/Traceon.git
cd Traceon
```

2. Create and activate a virtual environment:

```bash
cd backend
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file inside the `backend` folder:

```env
MONGO_URI=mongodb://localhost:27017/
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Make sure MongoDB and Redis are running.

## Usage

**1. Start the backend:**

```bash
uvicorn main:app --reload --port 8000
```

**2. Start the Celery worker** in a separate terminal:

```bash
celery -A system_tasks worker --loglevel=info --pool=solo
```

**3. Start the test application** in another terminal:

```bash
cd test-application
uvicorn main:app --reload --port 8001
```

**4. Generate and investigate application traffic** using the test application's endpoints, such as `/products`, `/slow`, `/fail`, and `/crash`.

Traceon collects monitoring data, detects anomalies, and can investigate incidents using Gemini.

## Project Structure

```text
Traceon/
├── backend/
├── ml/
├── monitoring-sdk/
├── test-application/
└── README.md
```

## Author

Aashi Mishra
