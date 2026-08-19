FROM python:3.11-slim
WORKDIR /app
RUN pip install aiosmtpd
COPY app/server.py .
EXPOSE 2525
CMD ["python", "server.py"]
