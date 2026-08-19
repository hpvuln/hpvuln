FROM ubuntu:22.04
RUN apt-get update && apt-get install -y openssh-server nmap && rm -rf /var/lib/apt/lists/*
RUN mkdir /var/run/sshd
COPY sshd_config /etc/ssh/sshd_config
COPY start.sh /start.sh
RUN chmod +x /start.sh
RUN useradd -m -s /bin/bash labuser
EXPOSE 22
CMD ["/start.sh"]
