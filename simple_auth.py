import hashlib
import json
import os
from functools import wraps
from flask import request, redirect, url_for, session

class SimpleAuth:
    def __init__(self, users_file='data/users.json'):
        self.users_file = users_file
        self._ensure_users_file()

    def _ensure_users_file(self):
        """确保用户文件存在"""
        os.makedirs('data', exist_ok=True)
        if not os.path.exists(self.users_file):
            # 创建默认管理员用户
            default_users = [
                {
                    'username': 'admin',
                    'password_hash': self._hash_password('admin123')
                }
            ]
            with open(self.users_file, 'w') as f:
                json.dump(default_users, f, indent=2)

    def _hash_password(self, password):
        """简单密码哈希"""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_user(self, username, password):
        """验证用户"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)

            for user in users:
                if user['username'] == username:
                    return user['password_hash'] == self._hash_password(password)
        except:
            pass
        return False

# 创建认证实例
auth = SimpleAuth()
