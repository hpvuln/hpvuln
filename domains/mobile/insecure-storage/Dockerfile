FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
RUN mkdir -p /data/mobile_storage
EXPOSE 8080
CMD ["python", "app.py"]
