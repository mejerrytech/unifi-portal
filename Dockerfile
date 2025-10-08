FROM python:3.10-slim

# Disable Python output buffering
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY . .

COPY requirements.txt .
RUN pip install -r requirements.txt

CMD ["python", "run.py"]
