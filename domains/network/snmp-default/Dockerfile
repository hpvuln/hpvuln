FROM python:3.11-slim
RUN pip install snmpsim
WORKDIR /app
COPY app/snmp_server.py .
EXPOSE 161/udp
CMD ["python", "snmp_server.py"]
