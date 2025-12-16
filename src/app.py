from functools import wraps

from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for, make_response
from database import BugTrackerDB
from auth import auth_bp
import json
import os
from datetime import datetime

app = Flask(__name__, template_folder='.')
db = BugTrackerDB()

# Регистрируем blueprint аутентификации
app.register_blueprint(auth_bp)


# Декоратор для защиты маршрутов
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        session_token = request.cookies.get('session_token')

        if not session_token:
            return redirect(url_for('login_page'))

        user = db.validate_session(session_token)

        if not user:
            response = redirect(url_for('login_page'))
            response.set_cookie('session_token', '', expires=0)
            return response

        return f(*args, **kwargs)

    return decorated_function


# Декоратор для API endpoints
def api_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        session_token = request.cookies.get('session_token')

        if not session_token:
            return jsonify({'success': False, 'error': 'Требуется аутентификация'}), 401

        user = db.validate_session(session_token)

        if not user:
            return jsonify({'success': False, 'error': 'Сессия истекла'}), 401

        return f(*args, **kwargs)

    return decorated_function


# Страница входа
@app.route('/login')
def login_page():
    return render_template('login.html')


# Страница регистрации
@app.route('/register')
def register_page():
    return render_template('register.html')
@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html')


@app.route('/bugs')
@login_required
def bugs_page():
    return render_template('bugs.html')


@app.route('/new-bug')
def new_bug_page():
    return render_template('new-bug.html')


@app.route('/profile')
@login_required
def profile_page():
    return render_template('profile.html')


@app.route('/reports')
@login_required
def reports_page():
    return render_template('reports.html')


@app.route('/about')
def about_page():
    return render_template('about.html')


# API endpoints

@app.route('/api/bugs', methods=['GET'])
def get_bugs():
    filters = {}

    if request.args.get('status'):
        filters['status'] = request.args.get('status')
    if request.args.get('priority'):
        filters['priority'] = request.args.get('priority')
    if request.args.get('project'):
        filters['project'] = request.args.get('project')
    if request.args.get('search'):
        filters['search'] = request.args.get('search')

    bugs = db.get_all_bugs(filters)
    return jsonify({'success': True, 'bugs': bugs})


@app.route('/api/bugs/<bug_id>', methods=['GET'])
def get_bug(bug_id):
    bug = db.get_bug_by_id(bug_id)
    if bug:
        comments = db.get_bug_comments(bug['id'])
        activities = db.get_activities(bug['id'])
        return jsonify({
            'success': True,
            'bug': bug,
            'comments': comments,
            'activities': activities
        })
    return jsonify({'success': False, 'error': 'Bug not found'}), 404


@app.route('/api/bugs', methods=['POST'])
def create_bug():
    try:
        data = request.json
        bug_id = db.create_bug(data)
        return jsonify({'success': True, 'bug_id': bug_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/bugs/<int:bug_id>', methods=['PUT'])
def update_bug(bug_id):
    try:
        data = request.json
        success = db.update_bug(bug_id, data)
        if success:
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Update failed'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/bugs/<int:bug_id>/comments', methods=['POST'])
def add_comment(bug_id):
    try:
        data = request.json
        comment_id = db.add_comment(bug_id, data.get('user_id', 1), data.get('content', ''))
        return jsonify({'success': True, 'comment_id': comment_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/search', methods=['GET'])
def search_bugs():
    search_term = request.args.get('q', '')
    if search_term:
        bugs = db.search_bugs(search_term)
        return jsonify({'success': True, 'results': bugs})
    return jsonify({'success': False, 'error': 'No search term'}), 400


@app.route('/api/data', methods=['GET'])
def get_data():
    """Получение всех справочных данных"""
    users = db.get_users()
    projects = db.get_projects()
    components = db.get_components()
    statuses = db.get_statuses()
    activities = db.get_activities()

    return jsonify({
        'success': True,
        'data': {
            'users': users,
            'projects': projects,
            'components': components,
            'statuses': statuses,
            'activities': activities
        }
    })

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    try:
        stats = db.get_bug_statistics()
        return jsonify({'success': True, 'statistics': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/statistics/trend', methods=['GET'])
def get_trend():
    days = request.args.get('days', 30, type=int)
    try:
        trend = db.get_bug_creation_trend(days)
        return jsonify({'success': True, 'trend': trend})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/statistics/resolution-time', methods=['GET'])
def get_resolution_time():
    try:
        resolution_time = db.get_average_resolution_time()
        return jsonify({'success': True, 'resolution_time': resolution_time})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/user/<int:user_id>/statistics', methods=['GET'])
def get_user_statistics(user_id):
    try:
        stats = db.get_user_statistics(user_id)
        achievements = db.get_user_achievements(user_id)
        return jsonify({
            'success': True,
            'statistics': stats,
            'achievements': achievements
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/user/<int:user_id>/update', methods=['POST'])
def update_user_profile(user_id):
    try:
        data = request.json
        cursor = db.conn.cursor()

        updates = []
        params = []

        for field in ['full_name', 'email', 'position', 'department', 'phone', 'bio']:
            if field in data:
                updates.append(f"{field} = ?")
                params.append(data[field])

        if not updates:
            return jsonify({'success': False, 'error': 'No data to update'}), 400

        params.append(user_id)
        query = f'UPDATE users SET {", ".join(updates)} WHERE id = ?'

        cursor.execute(query, params)
        db.conn.commit()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session_token = request.cookies.get('session_token')

    if session_token:
        db.delete_session(session_token)

    response = make_response(jsonify({
        'success': True,
        'message': 'Выход выполнен успешно'
    }))

    # Удаляем cookie с токеном сессии
    response.set_cookie('session_token', '', expires=0, httponly=True, secure=False, samesite='Strict')

    return response


if __name__ == '__main__':
    app.run(debug=True, port=5000)