
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
from markupsafe import escape
from models import db, User
from config import Config
from quiz_data import QUIZ_QUESTIONS
import random

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        username = escape(request.form.get('username', '').strip())
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        nickname = escape(request.form.get('nickname', '').strip())
        
        if not username or not password or not nickname:
            flash('All fields are required!', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists. Please choose another one.', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(nickname=nickname).first():
            flash('Nickname already taken. Please choose another one.', 'error')
            return render_template('register.html')
        
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        new_user = User(
            username=username,
            password_hash=hashed_password,
            nickname=nickname,
            total_score=0
        )
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful, Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred during registration. Please try again.', 'error')
            return render_template('register.html')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        username = escape(request.form.get('username', '').strip())
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please provide both username and password.', 'error')
            return render_template('login.html')
        
        user = User.query.filter_by(username=username).first()
        
        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user)
            flash(f'Welcome back, {escape(user.nickname)}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('home'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('home'))

@app.route('/quiz')
@login_required
def quiz():
    if 'asked_questions' not in session:
        session['asked_questions'] = []
    if 'current_quiz_score' not in session:
        session['current_quiz_score'] = 0
    return render_template('quiz.html')

@app.route('/api/get_question', methods=['GET'])
@login_required
def get_question():
    if 'asked_questions' not in session:
        session['asked_questions'] = []
    
    question = random.choice(QUIZ_QUESTIONS)
    shuffled_options = question['options'].copy()
    random.shuffle(shuffled_options)
    
    session['asked_questions'] = session.get('asked_questions', []) + [question['id']]
    session.modified = True
    
    return jsonify({
        'id': question['id'],
        'question': question['question'],
        'options': shuffled_options,
        'question_number': len(session['asked_questions']),
        'total_questions': 'unlimited'
    })

@app.route('/api/submit_answer', methods=['POST'])
@login_required
def submit_answer():
    data = request.get_json()
    question_id = data.get('question_id')
    user_answer = data.get('answer')
    
    question = next((q for q in QUIZ_QUESTIONS if q['id'] == question_id), None)
    
    if not question:
        return jsonify({'error': 'Question not found'}), 404
    
    is_correct = user_answer == question['correct_answer']
    
    if 'current_quiz_score' not in session:
        session['current_quiz_score'] = 0
    
    if is_correct:
        session['current_quiz_score'] = session.get('current_quiz_score', 0) + 10
        new_score = session['current_quiz_score']
        if new_score > current_user.total_score:
            current_user.total_score = new_score
            db.session.commit()
        session.modified = True
    
    return jsonify({
        'is_correct': is_correct,
        'correct_answer': question['correct_answer'],
        'current_quiz_score': session.get('current_quiz_score', 0),
        'total_score': current_user.total_score
    })

@app.route('/api/exit_quiz', methods=['POST'])
@login_required
def exit_quiz():
    current_score = session.get('current_quiz_score', 0)
    if current_score > 0:
        if current_score > current_user.total_score:
            current_user.total_score = current_score
        db.session.commit()
    
    session.pop('current_quiz_score', None)
    session.pop('asked_questions', None)
    session.modified = True
    
    return jsonify({
        'success': True,
        'final_score': current_user.total_score,
        'session_score': current_score
    })

@app.route('/api/get_user_score', methods=['GET'])
@login_required
def get_user_score():
    return jsonify({'total_score': current_user.total_score})

@app.route('/leaderboard')
def leaderboard():
    top_users = User.query.order_by(User.total_score.desc()).all()
    return render_template('leaderboard.html', users=top_users)

@app.route('/api/current_datetime', methods=['GET'])
def get_current_datetime():
    from datetime import datetime
    import pytz
    
    tz = pytz.timezone('Asia/Jakarta')
    now = datetime.now(tz)
    
    days_id = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
    months_id = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
    
    day_name = days_id[now.weekday()]
    month_name = months_id[now.month - 1]
    
    return jsonify({
        'day': day_name,
        'date': now.day,
        'month': month_name,
        'year': now.year,
        'time': now.strftime('%H:%M:%S'),
        'full_date': f"{day_name}, {now.day} {month_name} {now.year}"
    })

@app.route('/api/today_temperature', methods=['POST'])
def get_today_temperature():
    import requests
    
    data = request.get_json()
    city = data.get('city', 'jakarta')
    
    city_coords = {
        'jakarta': {'lat': -6.2088, 'lon': 106.8456},
        'new york': {'lat': 40.7128, 'lon': -74.0060},
        'london': {'lat': 51.5074, 'lon': -0.1278},
        'tokyo': {'lat': 35.6762, 'lon': 139.6503},
        'singapore': {'lat': 1.3521, 'lon': 103.8198},
        'paris': {'lat': 48.8566, 'lon': 2.3522},
        'sydney': {'lat': -33.8688, 'lon': 151.2093},
        'dubai': {'lat': 25.2048, 'lon': 55.2708},
        'mumbai': {'lat': 19.0760, 'lon': 72.8777},
        'seoul': {'lat': 37.5665, 'lon': 126.9780}
    }
    
    city_lower = city.lower().strip()
    coords = city_coords.get(city_lower, city_coords['jakarta'])
    
    try:
        url = "https://open-weather13.p.rapidapi.com/fivedaysforcast"
        querystring = {
            "latitude": coords['lat'],
            "longitude": coords['lon'],
            "lang": "EN",
            "units": "metric"
        }
        headers = {
            "x-rapidapi-key": app.config['RAPIDAPI_KEY'],
            "x-rapidapi-host": "open-weather13.p.rapidapi.com"
        }
        
        response = requests.get(url, headers=headers, params=querystring, timeout=10)
        
        if response.status_code != 200:
            return jsonify({'error': 'Failed to fetch temperature'}), 500
        
        weather_data = response.json()
        
        if 'list' in weather_data and len(weather_data['list']) > 0:
            today_data = weather_data['list'][0]
            
            temp = today_data['main'].get('temp', 0)
            temp_max = today_data['main'].get('temp_max', 0)
            temp_min = today_data['main'].get('temp_min', 0)
            
            if temp > 100:
                temp = round(temp - 273.15, 1)
            if temp_max > 100:
                temp_max = round(temp_max - 273.15, 1)
            if temp_min > 100:
                temp_min = round(temp_min - 273.15, 1)
            
            return jsonify({
                'city': city.title(),
                'temp': round(temp),
                'temp_day': round(temp_max),
                'temp_night': round(temp_min),
                'description': today_data['weather'][0]['description'],
                'icon': today_data['weather'][0]['main']
            })
        
        return jsonify({'error': 'No data available'}), 500
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/weather', methods=['POST'])
def get_weather():
    import requests
    
    data = request.get_json()
    city = data.get('city', '')
    
    if not city:
        return jsonify({'error': 'City name is required'}), 400
    
    city_coords = {
        'jakarta': {'lat': -6.2088, 'lon': 106.8456},
        'new york': {'lat': 40.7128, 'lon': -74.0060},
        'london': {'lat': 51.5074, 'lon': -0.1278},
        'tokyo': {'lat': 35.6762, 'lon': 139.6503},
        'singapore': {'lat': 1.3521, 'lon': 103.8198},
        'paris': {'lat': 48.8566, 'lon': 2.3522},
        'sydney': {'lat': -33.8688, 'lon': 151.2093},
        'dubai': {'lat': 25.2048, 'lon': 55.2708},
        'mumbai': {'lat': 19.0760, 'lon': 72.8777},
        'seoul': {'lat': 37.5665, 'lon': 126.9780}
    }
    
    city_lower = city.lower().strip()
    coords = city_coords.get(city_lower)
    
    if not coords:
        return jsonify({'error': f'Kota "{city}" tidak ditemukan. Coba: Jakarta, New York, London, Tokyo, Singapore'}), 404
    
    try:
        url = "https://open-weather13.p.rapidapi.com/fivedaysforcast"
        querystring = {
            "latitude": coords['lat'],
            "longitude": coords['lon'],
            "lang": "EN",
            "units": "metric"
        }
        headers = {
            "x-rapidapi-key": app.config['RAPIDAPI_KEY'],
            "x-rapidapi-host": "open-weather13.p.rapidapi.com"
        }
        
        response = requests.get(url, headers=headers, params=querystring, timeout=10)
        
        if response.status_code != 200:
            error_msg = f'API error (status {response.status_code})'
            try:
                error_data = response.json()
                if 'message' in error_data:
                    error_msg = error_data['message']
            except:
                pass
            return jsonify({'error': error_msg}), 500
        
        weather_data = response.json()
        
        if 'list' in weather_data:
            for item in weather_data['list']:
                if 'main' in item:
                    if item['main'].get('temp', 0) > 100:
                        item['main']['temp'] = round(item['main']['temp'] - 273.15, 1)
                    if item['main'].get('temp_min', 0) > 100:
                        item['main']['temp_min'] = round(item['main']['temp_min'] - 273.15, 1)
                    if item['main'].get('temp_max', 0) > 100:
                        item['main']['temp_max'] = round(item['main']['temp_max'] - 273.15, 1)
        
        weather_data['city_name'] = city.title()
        return jsonify(weather_data)
        
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Request timeout. Coba lagi.'}), 500
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Network error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Error: {str(e)}'}), 500

@app.errorhandler(404)
def not_found_error(error):
    flash('Page not found!', 'error')
    return redirect(url_for('home'))

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    flash('An internal error occurred. Please try again.', 'error')
    return redirect(url_for('home'))

def init_database():
    """Initialize database with proper error handling"""
    import os
    try:
        # Ensure instance folder exists before app context
        instance_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance')
        if not os.path.exists(instance_path):
            os.makedirs(instance_path, mode=0o755)
            print(f"✓ Created instance directory: {instance_path}")
        
        with app.app_context():
            # Create all tables
            db.create_all()
            print("✓ Database initialized successfully")
            print(f"✓ Database location: {app.config['SQLALCHEMY_DATABASE_URI']}")
            
            # Verify database file exists
            db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
            if os.path.exists(db_path):
                print(f"✓ Database file confirmed: {db_path}")
            else:
                print(f"⚠ Database file not found at: {db_path}")
                
    except Exception as e:
        print(f"✗ Error initializing database: {e}")
        import traceback
        traceback.print_exc()
        # Don't raise exception to prevent app from crashing

# Initialize database when app starts (works for both local and WSGI)
try:
    init_database()
except Exception as e:
    print(f"⚠ Warning: Could not initialize database on startup: {e}")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
