#!/bin/bash
FLAG=${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}
echo "$FLAG" > /etc/flag
echo "labuser:password123" | chpasswd
echo "$FLAG" > /home/labuser/flag.txt
chown labuser:labuser /home/labuser/flag.txt
chmod 400 /home/labuser/flag.txt
exec /usr/sbin/sshd -D
