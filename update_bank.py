import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\bank\app\app.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

old_insert = "db.execute('INSERT INTO users (username, password, balance, account_number) VALUES (?, ?, ?, ?)', \n                       (username, password, 100.00, acct_num))"
new_insert = "db.execute('INSERT INTO users (username, password, balance, account_number, loyalty_points) VALUES (?, ?, ?, ?, ?)', (username, password, 100.00, acct_num, 0))"

content = content.replace(old_insert, new_insert)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
