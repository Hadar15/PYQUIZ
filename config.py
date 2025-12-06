import os

class Config:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-2024'

    # Use absolute path for SQLite database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'pyai_master.db')

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    RAPIDAPI_KEY = os.environ.get('RAPIDAPI_KEY') or 'f1ea43015dmshb200547b42e6499p1f24fajsna6deeec40638'
