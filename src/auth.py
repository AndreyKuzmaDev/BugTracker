from flask import Blueprint, request, jsonify, make_response
from database import BugTrackerDB
import json

auth_bp = Blueprint('auth', __name__)
db = BugTrackerDB()


@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json

    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'success': False, 'error': 'Необходимо указать имя пользователя и пароль'}), 400

    username = data['username']
    password = data['password']

    # Аутентификация пользователя
    user = db.authenticate_user(username, password)

    if not user:
        return jsonify({'success': False, 'error': 'Неверное имя пользователя или пароль'}), 401

    # Создание сессии
    session_token = db.create_session(user['id'])

    response = make_response(jsonify({
        'success': True,
        'user': user,
        'message': 'Вход выполнен успешно'
    }))

    # Устанавливаем cookie с токеном сессии
    response.set_cookie(
        'session_token',
        session_token,
        httponly=True,
        secure=False,  # В продакшене должно быть True
        samesite='Strict',
        max_age=24 * 60 * 60  # 24 часа
    )

    return response


@auth_bp.route('/api/auth/logout', methods=['POST'])
def logout():
    session_token = request.cookies.get('session_token')

    if session_token:
        db.delete_session(session_token)

    response = make_response(jsonify({
        'success': True,
        'message': 'Выход выполнен успешно'
    }))

    # Удаляем cookie
    response.set_cookie('session_token', '', expires=0)

    return response


@auth_bp.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json

    required_fields = ['username', 'email', 'password', 'full_name']
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'success': False, 'error': f'Поле {field} обязательно'}), 400

    # Проверяем сложность пароля
    if len(data['password']) < 6:
        return jsonify({'success': False, 'error': 'Пароль должен содержать не менее 6 символов'}), 400

    # Создаем пользователя
    user_id = db.create_user(
        username=data['username'],
        email=data['email'],
        password=data['password'],
        full_name=data['full_name'],
        position=data.get('position'),
        department=data.get('department'),
        phone=data.get('phone'),
        bio=data.get('bio')
    )

    if not user_id:
        return jsonify({'success': False, 'error': 'Пользователь с таким именем или email уже существует'}), 400

    # Автоматически входим после регистрации
    user = db.authenticate_user(data['username'], data['password'])
    session_token = db.create_session(user['id'])

    response = make_response(jsonify({
        'success': True,
        'user': user,
        'message': 'Регистрация выполнена успешно'
    }))

    response.set_cookie(
        'session_token',
        session_token,
        httponly=True,
        secure=False,
        samesite='Strict',
        max_age=24 * 60 * 60
    )

    return response


@auth_bp.route('/api/auth/check', methods=['GET'])
def check_auth():
    session_token = request.cookies.get('session_token')

    if not session_token:
        return jsonify({'success': False, 'authenticated': False}), 401

    user = db.validate_session(session_token)

    if not user:
        response = make_response(jsonify({
            'success': False,
            'authenticated': False
        }))
        response.set_cookie('session_token', '', expires=0)
        return response, 401

    return jsonify({
        'success': True,
        'authenticated': True,
        'user': user
    })


@auth_bp.route('/api/auth/user', methods=['GET'])
def get_current_user():
    session_token = request.cookies.get('session_token')

    if not session_token:
        return jsonify({'success': False, 'error': 'Не авторизован'}), 401

    user = db.validate_session(session_token)

    if not user:
        return jsonify({'success': False, 'error': 'Сессия истекла'}), 401

    # Получаем полную информацию о пользователе
    user_data = db.get_user_by_id(user['user_id'])

    if not user_data:
        return jsonify({'success': False, 'error': 'Пользователь не найден'}), 404

    # Убираем чувствительные данные
    user_data.pop('password_hash', None)
    user_data.pop('salt', None)

    return jsonify({
        'success': True,
        'user': user_data
    })