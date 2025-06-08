import pytest
from db_init import db, User

def test_user_table_creation():
    db.create_all()
    assert db.engine.dialect.has_table(db.engine, 'user') == True

def test_login_success(client):
    db.create_all()
    user = User(username='testuser', email='test@example.com', password='password')
    db.session.add(user)
    db.session.commit()
    
    response = client.post('/login', data={'email': 'test@example.com', 'password': 'password'})
    assert response.status_code == 200

def test_login_user_not_exist(client):
    response = client.post('/login', data={'email': 'nonexistent@example.com', 'password': 'password'})
    assert response.status_code == 404