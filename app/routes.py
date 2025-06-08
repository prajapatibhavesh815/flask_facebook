### app/routes.py ###
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app, jsonify
from flask_login import login_user, login_required, logout_user, current_user
from .models import User, Post, Like, Comment, MarketplaceItem
from . import db, mail
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Message
from datetime import datetime
import os
from werkzeug.utils import secure_filename
import secrets

main = Blueprint('main', __name__)

def save_profile_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_filename = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/profile_pics', picture_filename)
    form_picture.save(picture_path)
    return picture_filename

def save_media_file(file):
    try:
        # Generate a random filename to prevent name collisions
        random_hex = secrets.token_hex(8)
        _, f_ext = os.path.splitext(file.filename)
        filename = random_hex + f_ext
        filepath = os.path.join(current_app.root_path, 'static/post_media', filename)
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Save the file
        file.save(filepath)
        
        # Verify file was saved correctly
        if not os.path.exists(filepath):
            raise Exception("File was not saved successfully")
            
        # For video files, verify they're not corrupted
        if f_ext.lower() in ['.mp4', '.mov', '.avi', '.webm']:
            # Try to open the video file to verify it's valid
            import cv2
            video = cv2.VideoCapture(filepath)
            if not video.isOpened():
                raise Exception("Invalid video file")
            video.release()
            
        return filename
        
    except Exception as e:
        # Clean up the file if it exists
        try:
            if 'filepath' in locals() and os.path.exists(filepath):
                os.remove(filepath)
        except:
            pass
        raise Exception(f"Error saving media file: {str(e)}")

def save_marketplace_image(image):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(image.filename)
    image_filename = random_hex + f_ext
    image_path = os.path.join(current_app.root_path, 'static/marketplace_images', image_filename)
    image.save(image_path)
    return image_filename

@main.route('/')
@main.route('/login', methods=['GET', 'POST'])
def login():
    # If user is already logged in, redirect to home
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('main.home'))
        else:
            flash('Invalid login credentials')
    return render_template('login.html')

@main.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        firstname = request.form.get('firstname')
        surname = request.form.get('surname')
        email = request.form.get('email')
        mobile = request.form.get('mobile')
        password = request.form.get('password')
        day = request.form.get('day')
        month = request.form.get('month')
        year = request.form.get('year')
        gender = request.form.get('gender')

        # Combine birthday components
        try:
            birthday = datetime(int(year), int(month), int(day))
        except (ValueError, TypeError):
            flash('Please enter a valid birth date', 'error')
            return render_template('register.html')

        # Check if email already exists
        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            flash('This email ID is already in use. Please use a different email ID.', 'error')
            return render_template('register.html')
        
        # Check if mobile number already exists
        if mobile:
            existing_mobile = User.query.filter_by(mobile_number=mobile).first()
            if existing_mobile:
                flash('This mobile number is already in use. Please use a different number.', 'error')
                return render_template('register.html')
            
        # Generate username from firstname and check if it exists
        username = firstname.lower()
        existing_username = User.query.filter_by(username=username).first()
        counter = 1
        while existing_username:
            username = f"{firstname.lower()}{counter}"
            existing_username = User.query.filter_by(username=username).first()
            counter += 1

        # Create new user
        new_user = User(
            username=username,
            email=email,
            mobile_number=mobile,
            password=generate_password_hash(password, method='pbkdf2:sha256'),
            firstname=firstname if firstname else '',
            lastname=surname if surname else '',  # Changed from surname to ensure consistency
            birthday=birthday,
            gender=gender
        )
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Your account has been created successfully!', 'success')
            return redirect(url_for('main.login'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Registration error: {str(e)}")
            flash('Something went wrong during registration. Please try again.', 'error')
            return render_template('register.html')
        
    return render_template('register.html')

@main.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.login'))

@main.route('/home')
@login_required
def home():
    page = request.args.get('page', 1, type=int)
    posts = Post.query.order_by(Post.created_at.desc()).paginate(page=page, per_page=10)
    
    # Get users with birthdays today
    today = datetime.now()
    users_with_birthdays = User.query.filter(
        db.extract('month', User.birthday) == today.month,
        db.extract('day', User.birthday) == today.day
    ).all()
    birthdays_count = len(users_with_birthdays)
    
    # Get friends for the contacts section
    online_contacts = current_user.friends.all()
    
    # Get liked posts for the current user
    liked_posts = {like.post_id: True for like in current_user.likes}
    
    return render_template('home.html', 
                        user=current_user, 
                        posts=posts.items,
                        liked_posts=liked_posts,
                        birthdays_count=birthdays_count,
                        online_contacts=online_contacts,
                        has_next=posts.has_next,
                        has_prev=posts.has_prev,
                        next_page=posts.next_num,
                        prev_page=posts.prev_num)

@main.route('/profile')
@login_required
def profile():
    # Use default.jpg if profile_image is None
    image_filename = current_user.profile_image or 'default.jpg'
    cover_filename = current_user.cover_image or 'default_cover.jpg'
    profile_image = url_for('static', filename=f'profile_pics/{image_filename}')
    cover_image = url_for('static', filename=f'profile_pics/{cover_filename}')
    return render_template('profile.html', user=current_user, profile_image=profile_image, cover_image=cover_image)

@main.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        if 'profile_picture' in request.files:
            picture_file = request.files['profile_picture']
            if picture_file.filename != '':
                picture_file = save_profile_picture(picture_file)
                current_user.profile_image = picture_file
                
        if 'cover_photo' in request.files:
            cover_file = request.files['cover_photo']
            if cover_file.filename != '':
                cover_file = save_profile_picture(cover_file)  # Reuse same function for cover
                current_user.cover_image = cover_file

        current_user.firstname = request.form.get('firstname') or ''
        current_user.lastname = request.form.get('lastname') or ''
        current_user.bio = request.form.get('bio') or ''
        current_user.location = request.form.get('location') or ''
        current_user.website = request.form.get('website') or ''
        current_user.mobile_number = request.form.get('mobile_number') or None  # Allow None for unique field
        
        db.session.commit()
        flash('Your profile has been updated!', 'success')
        return redirect(url_for('main.profile'))
    
    return render_template('edit_profile.html', user=current_user)

@main.route('/post', methods=['POST'])
@login_required
def post():
    content = request.form.get('content', '').strip()
    media = request.files.get('media')
    
    if not content and not media:
        return jsonify({'error': 'Post must have content or media'}), 400
        
    media_url = None
    media_type = None
        
    if media and media.filename:
        allowed_image_types = {'png', 'jpg', 'jpeg', 'gif'}
        allowed_video_types = {'mp4', 'mov', 'avi'}
        file_ext = os.path.splitext(media.filename)[1][1:].lower()
            
        if file_ext in allowed_image_types:
            media_type = 'photo'
        elif file_ext in allowed_video_types:
            media_type = 'video'
            
        if media_type:
            try:
                media_url = save_media_file(media)
            except Exception as e:
                current_app.logger.error(f"Error saving media: {str(e)}")
                return jsonify({'error': 'Error uploading media'}), 500
    
    try:
        new_post = Post(
            content=content,
            author=current_user,
            media_url=media_url,
            media_type=media_type
        )
        db.session.add(new_post)
        db.session.commit()
        return jsonify({'success': True}), 200
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating post: {str(e)}")
        return jsonify({'error': 'Error creating post'}), 500

@main.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        identifier = request.form.get('identifier')
        recovery_method = request.form.get('recovery_method', 'email')  # email, whatsapp, or sms
        
        # First try email
        user = User.query.filter_by(email=identifier).first()
        
        # If no user found by email, try mobile number
        if not user and identifier.replace('+', '').replace(' ', '').isdigit():
            user = User.query.filter_by(mobile_number=identifier).first()
        
        if user:
            token = user.get_reset_token()
            reset_url = url_for('main.reset_password', token=token, _external=True)
            
            if recovery_method == 'email':
                try:
                    english_content = f'''Dear {user.firstname},

To reset your password, click on the following link:
{reset_url}

If you did not request this, please ignore this email.

Best regards,
Facebook Team'''

                    msg = Message(
                        'Facebook Password Reset Request',
                        sender=current_app.config['MAIL_DEFAULT_SENDER'],
                        recipients=[user.email]
                    )
                    msg.body = english_content
                    mail.send(msg)
                    flash('Password reset link has been sent to your email.', 'success')
                    current_app.logger.info(f"Password reset email sent to {user.email}")
                except Exception as e:
                    current_app.logger.error(f"Failed to send email: {str(e)}")
                    flash('Error sending email. Please try again later.', 'error')
            
            elif recovery_method == 'whatsapp':
                flash('Reset link will be sent via WhatsApp (This feature is currently unavailable).', 'info')
            
            elif recovery_method == 'sms':
                flash('Reset link will be sent via SMS (This feature is currently unavailable).', 'info')
            
            return redirect(url_for('main.forgot_password'))
        else:
            flash('No account found with this email or mobile number.', 'error')
    
    return render_template('forgot_password.html')

@main.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.verify_reset_token(token)
    if not user:
        flash('Invalid or expired reset token', 'error')
        return redirect(url_for('main.forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not password or not confirm_password:
            flash('Please fill in all fields', 'error')
        elif password != confirm_password:
            flash('Passwords do not match', 'error')
        else:
            user.password = generate_password_hash(password, method='pbkdf2:sha256')
            db.session.commit()
            flash('Your password has been updated! You can now log in.', 'success')
            return redirect(url_for('main.login'))
    
    return render_template('reset_password.html')

@main.route('/search')
@login_required
def search():
    query = request.args.get('query', '')
    if query:
        users = User.query.filter(
            db.or_(
                User.firstname.ilike(f'%{query}%'),
                User.lastname.ilike(f'%{query}%'),
                User.username.ilike(f'%{query}%')
            )
        ).all()
        posts = Post.query.filter(Post.content.ilike(f'%{query}%')).all()
    else:
        users = []
        posts = []
    return jsonify({'users': [{'id': u.id, 'name': f'{u.firstname} {u.lastname}', 'username': u.username} for u in users],
                'posts': [{'id': p.id, 'content': p.content, 'author': f'{p.author.firstname} {p.author.lastname}'} for p in posts]})

@main.route('/post/<int:post_id>/like', methods=['POST'])
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    like = Like.query.filter_by(user_id=current_user.id, post_id=post_id).first()
    
    if like:
        db.session.delete(like)
        db.session.commit()
        return jsonify({'liked': False, 'count': len(post.likes)})
    else:
        like = Like(user_id=current_user.id, post_id=post_id)
        db.session.add(like)
        db.session.commit()
        return jsonify({'liked': True, 'count': len(post.likes)})

@main.route('/post/<int:post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form.get('content')
    if content:
        comment = Comment(content=content, user_id=current_user.id, post_id=post_id)
        db.session.add(comment)
        db.session.commit()
        return jsonify({
            'success': True,
            'comment': {
                'content': comment.content,
                'author': f'{comment.user.firstname} {comment.user.lastname}',
                'created_at': comment.created_at.strftime('%B %d at %I:%M %p')
            }
        })
    return jsonify({'success': False}), 400

@main.route('/user/<int:user_id>/add_friend', methods=['POST'])
@login_required
def add_friend(user_id):
    user_to_friend = User.query.get_or_404(user_id)
    if user_to_friend not in current_user.friends:
        current_user.friends.append(user_to_friend)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Already friends'})

@main.route('/user/<int:user_id>/remove_friend', methods=['POST'])
@login_required
def remove_friend(user_id):
    user_to_unfriend = User.query.get_or_404(user_id)
    if user_to_unfriend in current_user.friends:
        current_user.friends.remove(user_to_unfriend)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Not friends'})

@main.route('/marketplace')
@login_required
def marketplace():
    category = request.args.get('category', 'all')
    
    # Check if it's an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        if category == 'all':
            items = MarketplaceItem.query.order_by(MarketplaceItem.created_at.desc()).all()
        else:
            items = MarketplaceItem.query.filter_by(category=category).order_by(MarketplaceItem.created_at.desc()).all()
        
        return jsonify([item.to_dict() for item in items])
    
    # For regular page load
    items = MarketplaceItem.query.order_by(MarketplaceItem.created_at.desc()).all()
    return render_template('marketplace.html', items=[item.to_dict() for item in items])

@main.route('/marketplace/create', methods=['POST'])
@login_required
def create_marketplace_item():
    title = request.form.get('title')
    price = request.form.get('price')
    description = request.form.get('description')
    location = request.form.get('location')
    category = request.form.get('category')
    image = request.files.get('image')

    if not all([title, price, location, category]):
        return jsonify({'error': 'Missing required fields'}), 400

    try:
        price = float(price)
    except ValueError:
        return jsonify({'error': 'Invalid price'}), 400

    image_url = None
    if image:
        image_url = save_marketplace_image(image)

    item = MarketplaceItem(
        title=title,
        price=price,
        description=description,
        location=location,
        category=category,
        image_url=image_url,
        seller=current_user
    )

    db.session.add(item)
    db.session.commit()

    return jsonify({
        'success': True, 
        'item': item.to_dict()
    }), 201

@main.route('/marketplace-page')
@login_required
def marketplace_page():
    # Get initial marketplace items for the page load
    items = MarketplaceItem.query.order_by(MarketplaceItem.created_at.desc()).all()
    return render_template('marketplace.html', user=current_user, items=items)

@main.route('/marketplace/search')
@login_required
def search_marketplace():
    query = request.args.get('query', '').strip()
    items = MarketplaceItem.query.filter(
        db.or_(
            MarketplaceItem.title.ilike(f'%{query}%'),
            MarketplaceItem.description.ilike(f'%{query}%'),
            MarketplaceItem.location.ilike(f'%{query}%')
        )
    ).order_by(MarketplaceItem.created_at.desc()).all()
    
    return jsonify([item.to_dict() for item in items])

@main.route('/watch')
@login_required
def watch():
    page = request.args.get('page', 1, type=int)
    videos = Post.query.filter_by(media_type='video').order_by(Post.created_at.desc()).paginate(page=page, per_page=10)
    
    # Get liked videos for the current user
    liked_videos = {like.post_id: True for like in current_user.likes}
    
    return render_template('watch.html', 
                        user=current_user,
                        videos=videos.items,
                        liked_videos=liked_videos,
                        has_next=videos.has_next,
                        has_prev=videos.has_prev,
                        next_page=videos.next_num,
                        prev_page=videos.prev_num)

@main.route('/upload_video', methods=['POST'])
@login_required
def upload_video():
    # Get form data
    description = request.form.get('description', '').strip()
    video = request.files.get('video')
    
    # Validate video file
    if not video:
        return jsonify({'error': 'No video uploaded'}), 400
        
    # Check file extension
    allowed_video_types = {'mp4', 'mov', 'avi', 'webm'}
    file_ext = os.path.splitext(video.filename)[1][1:].lower()
        
    if file_ext not in allowed_video_types:
        return jsonify({
            'error': f'Invalid video format. Allowed formats: {", ".join(allowed_video_types)}'
        }), 400
    
    # Check file size (limit to 100MB)
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB in bytes
    video.seek(0, os.SEEK_END)
    file_size = video.tell()
    video.seek(0)  # Reset file pointer
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({
            'error': 'Video file is too large. Maximum size allowed is 100MB'
        }), 400
    
    try:
        # Save the video file
        video_url = save_media_file(video)
        
        # Create new post
        new_post = Post(
            content=description,
            author=current_user,
            media_url=video_url,
            media_type='video',
            views=0
        )
        
        # Add and commit to database
        db.session.add(new_post)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Video uploaded successfully'
        }), 200
        
    except Exception as e:
        # Log the error
        current_app.logger.error(f"Error uploading video: {str(e)}")
        
        # Roll back database changes
        db.session.rollback()
        
        # Try to clean up the uploaded file if it exists
        if 'video_url' in locals():
            try:
                os.remove(os.path.join(current_app.root_path, 'static/post_media', video_url))
            except:
                pass
                
        return jsonify({
            'error': 'An error occurred while uploading your video. Please try again.'
        }), 500

@main.route('/watch/like/<int:video_id>', methods=['POST'])
@login_required
def like_video(video_id):
    video = Post.query.get_or_404(video_id)
    like = Like.query.filter_by(user_id=current_user.id, post_id=video_id).first()
    
    if like:
        db.session.delete(like)
        db.session.commit()
        return jsonify({'success': True, 'liked': False, 'count': len(video.likes)})
    else:
        like = Like(user_id=current_user.id, post_id=video_id)
        db.session.add(like)
        db.session.commit()
        return jsonify({'success': True, 'liked': True, 'count': len(video.likes)})

@main.route('/watch/view/<int:video_id>', methods=['POST'])
@login_required
def track_video_view(video_id):
    video = Post.query.get_or_404(video_id)
    video.views += 1
    db.session.commit()
    return jsonify({'success': True, 'views': video.views})

@main.route('/groups')
@login_required
def groups():
    # Placeholder for groups data
    groups = []  # This will be replaced with actual groups data from database
    return render_template('groups.html', user=current_user, groups=groups)

@main.route('/gaming')
@login_required
def gaming():
    # Placeholder for games data
    games = []  # This will be replaced with actual games data from database
    return render_template('gaming.html', user=current_user, games=games)