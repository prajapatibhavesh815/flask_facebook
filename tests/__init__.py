from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from your_application import db, User

def init_db():
    engine = create_engine('sqlite:///your_database.db')
    db.metadata.create_all(engine)

if __name__ == "__main__":
    init_db()