FROM python:3.11-slim

RUN pip install --no-cache-dir flask pycryptodome cryptography

ENV PYTHONUNBUFFERED=1

WORKDIR /app
COPY app.py /app/app.py

EXPOSE 8080

CMD ["python", "-u" , "app.py"]

