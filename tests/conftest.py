from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from your_application import db, User

@pytest.fixture(scope='session')
def setup_database():
    engine = create_engine('sqlite:///test.db')
    db.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()