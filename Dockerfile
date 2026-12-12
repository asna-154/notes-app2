# Docker image for the Notes web application (Flask + Gunicorn)
FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY app.py .
COPY templates/ templates/

EXPOSE 5000

# Gunicorn is a production web server for Python apps
CMD ["gunicorn", "--workers", "2", "--worker-class", "gthread", "--threads", "4", "--timeout", "60", "--bind", "0.0.0.0:5000", "app:app"]