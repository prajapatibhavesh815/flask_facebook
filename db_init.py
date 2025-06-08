from app import create_app, db
from app.models import User, Post, Like, Comment, friends

def init_db():
    app = create_app()
    with app.app_context():
        # Drop all tables first to ensure clean state
        db.drop_all()
        # Create all tables including friends
        db.create_all()
        print("Database tables created successfully!")

if __name__ == '__main__':
    init_db()