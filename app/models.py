### app/models.py ###
from . import db
from flask_login import UserMixin
from . import login_manager
from itsdangerous import URLSafeTimedSerializer as Serializer
from flask import current_app
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=True, unique=True)
    email = db.Column(db.String(150), nullable=False, unique=True)
    mobile_number = db.Column(db.String(20), nullable=True, unique=True)
    password = db.Column(db.String(150), nullable=False)
    firstname = db.Column(db.String(50), nullable=False, default='')
    lastname = db.Column(db.String(50), nullable=False, default='')
    bio = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(100), nullable=True)
    website = db.Column(db.String(200))
    profile_image = db.Column(db.String(200), default='default.jpg')
    cover_image = db.Column(db.String(200), default='default_cover.jpg')
    birthday = db.Column(db.DateTime, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts = db.relationship('Post', backref='author', lazy=True)
    likes = db.relationship('Like', backref='user', lazy=True)
    comments = db.relationship('Comment', backref='user', lazy=True)
    # Friend system
    friends = db.relationship(
        'User', secondary='friends',
        primaryjoin='User.id==friends.c.user_id',
        secondaryjoin='User.id==friends.c.friend_id',
        lazy='dynamic'
    )

    def get_reset_token(self):
        s = Serializer(current_app.config['SECRET_KEY'])
        return s.dumps(self.email, salt='password-reset-salt')

    @staticmethod
    def verify_reset_token(token, expires_sec=1800):
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            email = s.loads(token, salt='password-reset-salt', max_age=expires_sec)
            return User.query.filter_by(email=email).first()
        except:
            return None

# Friend association table
friends = db.Table('friends',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('friend_id', db.Integer, db.ForeignKey('user.id'), primary_key=True)
)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    media_url = db.Column(db.String(200), nullable=True)  # For storing photo/video file path
    media_type = db.Column(db.String(10), nullable=True)  # 'photo' or 'video'
    views = db.Column(db.Integer, default=0)  # Track views for videos
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, nullable=True, default=datetime.utcnow)
    likes = db.relationship('Like', backref='post', lazy=True)
    comments = db.relationship('Comment', backref='post', lazy=True)

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class MarketplaceItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    image_url = db.Column(db.String(200), nullable=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    seller = db.relationship('User', backref='marketplace_items')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'price': float(self.price),  # Ensure price is serialized as float
            'location': self.location,
            'image_url': self.image_url,
            'category': self.category,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'seller': {
                'id': self.seller.id,
                'name': f"{self.seller.firstname} {self.seller.lastname}",
                'profile_image': self.seller.profile_image
            }
        }