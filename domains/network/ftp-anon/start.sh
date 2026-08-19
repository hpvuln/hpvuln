#!/bin/bash
mkdir -p /srv/ftp
echo "Welcome to the public FTP server." > /srv/ftp/welcome.txt
echo "${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}" > /srv/ftp/readme.txt
echo "${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}" > /etc/flag
exec /usr/sbin/vsftpd /etc/vsftpd.conf
