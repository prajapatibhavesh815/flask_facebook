### config.py ###
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or '2e3d07ddefb4e55e77947339417b3ff3'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///db.sqlite3'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Email Configuration - Using Gmail SMTP
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'your-email@gmail.com'  # Replace with your Gmail
    MAIL_PASSWORD = 'your-app-password'     # Replace with your Gmail App Password
    MAIL_DEFAULT_SENDER = 'your-email@gmail.com'  # Replace with your Gmail