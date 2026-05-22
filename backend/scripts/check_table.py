#!/usr/bin/env python
"""检查表结构"""
import os
import sys
import django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

from django.db import connection

cursor = connection.cursor()
cursor.execute('DESCRIBE cn_stock_spot')
print("=== cn_stock_spot 表结构 ===")
for row in cursor.fetchall():
    print(row)

print("\n=== cn_stock_basic 表结构 ===")
cursor.execute('DESCRIBE cn_stock_basic')
for row in cursor.fetchall():
    print(row)