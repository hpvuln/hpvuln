FROM debian:bullseye-slim
RUN apt-get update && apt-get install -y vsftpd ftp && rm -rf /var/lib/apt/lists/*
COPY vsftpd.conf /etc/vsftpd.conf
COPY start.sh /start.sh
RUN chmod +x /start.sh
EXPOSE 21
CMD ["/start.sh"]
