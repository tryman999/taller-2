FROM python:3.13-alpine
WORKDIR /app
COPY app/ ./
RUN pip install -r requirements.txt
RUN pip install psycopg2-binary
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
