FROM python:3.11-slim
WORKDIR /app
RUN pip install flask lxml pyyaml
COPY . .
EXPOSE 8080
CMD ["python", "app.py"]
