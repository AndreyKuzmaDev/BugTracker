import sqlite3
from datetime import datetime
import hashlib
import secrets


class BugTrackerDB:
    def __init__(self, db_name='bugtracker.db'):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.create_tables()
        self.insert_sample_data()

    def create_tables(self):
        cursor = self.conn.cursor()

        cursor.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        salt TEXT NOT NULL,
                        full_name TEXT NOT NULL,
                        position TEXT,
                        department TEXT,
                        phone TEXT,
                        bio TEXT,
                        role TEXT DEFAULT 'user',
                        is_active INTEGER DEFAULT 1,
                        last_login TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

        # Таблица сессий
        cursor.execute('''
                   CREATE TABLE IF NOT EXISTS sessions (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       user_id INTEGER NOT NULL,
                       session_token TEXT UNIQUE NOT NULL,
                       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                       expires_at TIMESTAMP NOT NULL,
                       FOREIGN KEY (user_id) REFERENCES users (id)
                   )
               ''')

        # Таблица проектов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица компонентов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS components (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                project_id INTEGER,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )
        ''')

        # Таблица статусов багов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bug_statuses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                color TEXT DEFAULT 'secondary',
                order_index INTEGER DEFAULT 0
            )
        ''')

        # Таблица багов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bugs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bug_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                project_id INTEGER,
                component_id INTEGER,
                priority TEXT NOT NULL,
                severity TEXT DEFAULT 'normal',
                status_id INTEGER DEFAULT 1,
                created_by INTEGER,
                assigned_to INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects (id),
                FOREIGN KEY (component_id) REFERENCES components (id),
                FOREIGN KEY (status_id) REFERENCES bug_statuses (id),
                FOREIGN KEY (created_by) REFERENCES users (id),
                FOREIGN KEY (assigned_to) REFERENCES users (id)
            )
        ''')

        # Таблица комментариев
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bug_id INTEGER,
                user_id INTEGER,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (bug_id) REFERENCES bugs (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Таблица прикрепленных файлов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bug_id INTEGER,
                filename TEXT NOT NULL,
                filepath TEXT NOT NULL,
                filetype TEXT,
                filesize INTEGER,
                uploaded_by INTEGER,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (bug_id) REFERENCES bugs (id),
                FOREIGN KEY (uploaded_by) REFERENCES users (id)
            )
        ''')

        # Таблица активности
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                bug_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (bug_id) REFERENCES bugs (id)
            )
        ''')

        # Таблица тегов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        ''')

        # Таблица связи багов и тегов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bug_tags (
                bug_id INTEGER,
                tag_id INTEGER,
                PRIMARY KEY (bug_id, tag_id),
                FOREIGN KEY (bug_id) REFERENCES bugs (id),
                FOREIGN KEY (tag_id) REFERENCES tags (id)
            )
        ''')

        self.conn.commit()

    def hash_password(self, password, salt=None):
        """Хеширование пароля с солью"""
        if salt is None:
            salt = secrets.token_hex(16)
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        ).hex()
        return password_hash, salt

    def verify_password(self, password, password_hash, salt):
        """Проверка пароля"""
        test_hash, _ = self.hash_password(password, salt)
        return test_hash == password_hash

    def create_user(self, username, email, password, full_name, **kwargs):
        """Создание нового пользователя"""
        cursor = self.conn.cursor()

        # Проверяем, существует ли пользователь
        cursor.execute('SELECT id FROM users WHERE username = ? OR email = ?', (username, email))
        if cursor.fetchone():
            return None

        # Хешируем пароль
        password_hash, salt = self.hash_password(password)

        cursor.execute('''
            INSERT INTO users 
            (username, email, password_hash, salt, full_name, position, department, phone, bio, role)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            username,
            email,
            password_hash,
            salt,
            full_name,
            kwargs.get('position'),
            kwargs.get('department'),
            kwargs.get('phone'),
            kwargs.get('bio'),
            kwargs.get('role', 'user')
        ))

        user_id = cursor.lastrowid
        self.conn.commit()
        return user_id

    def authenticate_user(self, username, password):
        """Аутентификация пользователя"""
        cursor = self.conn.cursor()

        cursor.execute('''
            SELECT id, username, password_hash, salt, full_name, role, is_active
            FROM users 
            WHERE username = ? OR email = ?
        ''', (username, username))

        user = cursor.fetchone()

        if not user:
            return None

        if not user['is_active']:
            return None

        if self.verify_password(password, user['password_hash'], user['salt']):
            # Обновляем время последнего входа
            cursor.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user['id'],))
            self.conn.commit()

            return {
                'id': user['id'],
                'username': user['username'],
                'full_name': user['full_name'],
                'role': user['role']
            }

        return None

    def create_session(self, user_id, duration_hours=24):
        """Создание сессии"""
        cursor = self.conn.cursor()

        # Удаляем старые сессии
        cursor.execute('DELETE FROM sessions WHERE user_id = ? OR expires_at < CURRENT_TIMESTAMP', (user_id,))

        # Создаем новую сессию
        session_token = secrets.token_urlsafe(64)
        expires_at = datetime.now().timestamp() + (duration_hours * 3600)

        cursor.execute('''
            INSERT INTO sessions (user_id, session_token, expires_at)
            VALUES (?, ?, datetime(?, 'unixepoch'))
        ''', (user_id, session_token, expires_at))

        self.conn.commit()
        return session_token

    def validate_session(self, session_token):
        """Проверка валидности сессии"""
        cursor = self.conn.cursor()

        cursor.execute('''
            SELECT s.*, u.username, u.full_name, u.role
            FROM sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.session_token = ? 
            AND s.expires_at > CURRENT_TIMESTAMP
            AND u.is_active = 1
        ''', (session_token,))

        session = cursor.fetchone()

        if session:
            # Обновляем время истечения сессии
            new_expires_at = datetime.now().timestamp() + (24 * 3600)
            cursor.execute('''
                UPDATE sessions 
                SET expires_at = datetime(?, 'unixepoch')
                WHERE id = ?
            ''', (new_expires_at, session['id']))
            self.conn.commit()

            return {
                'user_id': session['user_id'],
                'username': session['username'],
                'full_name': session['full_name'],
                'role': session['role']
            }

        return None

    def delete_session(self, session_token):
        """Удаление сессии"""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM sessions WHERE session_token = ?', (session_token,))
        self.conn.commit()

    def get_user_by_id(self, user_id):
        """Получение пользователя по ID"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        return dict(user) if user else None

    def insert_sample_data(self):
        cursor = self.conn.cursor()

        # Проверяем, есть ли уже данные
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            # Добавляем пользователей
            users = [
                {
                    'username': 'admin',
                    'email': 'admin@bugtracker.com',
                    'password': 'admin123',
                    'full_name': 'Иванов Алексей',
                    'position': 'Frontend разработчик',
                    'department': 'Разработка',
                    'phone': '+7 (123) 456-78-90',
                    'bio': 'Главный разработчик системы',
                    'role': 'admin'
                },
                {
                    'username': 'developer1',
                    'email': 'petrova@bugtracker.com',
                    'password': 'dev123',
                    'full_name': 'Петрова Мария',
                    'position': 'Backend разработчик',
                    'department': 'Разработка',
                    'phone': '+7 (123) 456-78-91',
                    'bio': 'Backend разработчик с опытом работы 4 года',
                    'role': 'user'
                },
                {
                    'username': 'tester1',
                    'email': 'sidorov@bugtracker.com',
                    'password': 'test123',
                    'full_name': 'Сидоров Владимир',
                    'position': 'Тестировщик',
                    'department': 'QA',
                    'phone': '+7 (123) 456-78-92',
                    'bio': 'QA инженер, ответственный за тестирование',
                    'role': 'user'
                }
            ]

            for user_data in users:
                self.create_user(**user_data)

            # Добавляем проекты
            projects = [
                ('Веб-сайт компании', 'Корпоративный веб-сайт компании'),
                ('Мобильное приложение', 'Мобильное приложение для iOS и Android'),
                ('Внутренняя CRM система', 'CRM система для управления клиентами'),
                ('API сервис', 'REST API сервис для интеграции')
            ]

            cursor.executemany('''
                INSERT INTO projects (name, description)
                VALUES (?, ?)
            ''', projects)

            # Добавляем компоненты
            components = [
                ('Пользовательский интерфейс', 1),
                ('Серверная часть', 1),
                ('База данных', 1),
                ('iOS приложение', 2),
                ('Android приложение', 2),
                ('API Gateway', 4)
            ]

            cursor.executemany('''
                INSERT INTO components (name, project_id)
                VALUES (?, ?)
            ''', components)

            # Добавляем статусы
            statuses = [
                ('Открыт', 'danger', 1),
                ('В работе', 'warning', 2),
                ('Исправлен', 'success', 3),
                ('Закрыт', 'secondary', 4),
                ('Проверяется', 'info', 5)
            ]

            cursor.executemany('''
                INSERT INTO bug_statuses (name, color, order_index)
                VALUES (?, ?, ?)
            ''', statuses)

            # Добавляем теги
            tags = ['ui', 'mobile', 'performance', 'security', 'database', 'api', 'backend', 'frontend']
            cursor.executemany('INSERT OR IGNORE INTO tags (name) VALUES (?)', [(tag,) for tag in tags])

            self.conn.commit()

    def get_all_bugs(self, filters=None):
        cursor = self.conn.cursor()
        query = '''
            SELECT 
                b.*,
                p.name as project_name,
                c.name as component_name,
                s.name as status_name,
                s.color as status_color,
                u1.full_name as created_by_name,
                u2.full_name as assigned_to_name
            FROM bugs b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN components c ON b.component_id = c.id
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            LEFT JOIN users u1 ON b.created_by = u1.id
            LEFT JOIN users u2 ON b.assigned_to = u2.id
            WHERE 1=1
        '''
        params = []

        if filters:
            if filters.get('status'):
                query += ' AND s.name = ?'
                params.append(filters['status'])
            if filters.get('priority'):
                query += ' AND b.priority = ?'
                params.append(filters['priority'])
            if filters.get('project'):
                query += ' AND p.name = ?'
                params.append(filters['project'])
            if filters.get('search'):
                query += ' AND (b.title LIKE ? OR b.description LIKE ? OR b.bug_id LIKE ?)'
                search_term = f"%{filters['search']}%"
                params.extend([search_term, search_term, search_term])

        query += ' ORDER BY b.created_at DESC'

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_bug_by_id(self, bug_id):
        cursor = self.conn.cursor()
        query = '''
            SELECT 
                b.*,
                p.name as project_name,
                c.name as component_name,
                s.name as status_name,
                s.color as status_color,
                u1.full_name as created_by_name,
                u2.full_name as assigned_to_name
            FROM bugs b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN components c ON b.component_id = c.id
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            LEFT JOIN users u1 ON b.created_by = u1.id
            LEFT JOIN users u2 ON b.assigned_to = u2.id
            WHERE b.id = ? OR b.bug_id = ?
        '''
        cursor.execute(query, (bug_id, bug_id))
        row = cursor.fetchone()
        return dict(row) if row else None

    def create_bug(self, bug_data):
        cursor = self.conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM bugs WHERE bug_id LIKE ?', (f'BUG-%',))
        count = cursor.fetchone()[0] + 1
        bug_id = f'BUG-{700 + count}'

        query = '''
            INSERT INTO bugs (
                bug_id, title, description, project_id, component_id,
                priority, severity, created_by, assigned_to
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''

        params = (
            bug_id,
            bug_data['title'],
            bug_data['description'],
            bug_data.get('project_id'),
            bug_data.get('component_id'),
            bug_data['priority'],
            bug_data.get('severity', 'normal'),
            bug_data.get('created_by', 1),
            bug_data.get('assigned_to')
        )

        cursor.execute(query, params)
        bug_db_id = cursor.lastrowid

        # Добавляем теги, если есть
        if 'tags' in bug_data:
            tags = bug_data['tags']
            for tag_name in tags:
                cursor.execute('INSERT OR IGNORE INTO tags (name) VALUES (?)', (tag_name,))
                cursor.execute('SELECT id FROM tags WHERE name = ?', (tag_name,))
                tag_id = cursor.fetchone()[0]
                cursor.execute('INSERT OR IGNORE INTO bug_tags (bug_id, tag_id) VALUES (?, ?)', (bug_db_id, tag_id))

        # Добавляем активность
        cursor.execute('''
            INSERT INTO activities (user_id, bug_id, action, details)
            VALUES (?, ?, ?, ?)
        ''', (bug_data.get('created_by', 1), bug_db_id, 'Создан', 'Создан новый баг'))

        self.conn.commit()
        return bug_db_id

    def update_bug(self, bug_id, bug_data):
        cursor = self.conn.cursor()

        # Получаем старые данные для логирования изменений
        old_bug = self.get_bug_by_id(bug_id)

        updates = []
        params = []

        for field, value in bug_data.items():
            if field in ['title', 'description', 'project_id', 'component_id',
                         'priority', 'severity', 'status_id', 'assigned_to']:
                if old_bug and old_bug.get(field) != value:
                    updates.append(f"{field} = ?")
                    params.append(value)

        if not updates:
            return False

        params.append(bug_id)
        query = f'UPDATE bugs SET {", ".join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?'

        cursor.execute(query, params)

        # Логируем изменения
        changes = []
        for field, value in bug_data.items():
            if field in old_bug and old_bug[field] != value:
                changes.append(f"{field}: {old_bug[field]} → {value}")

        if changes:
            cursor.execute('''
                INSERT INTO activities (user_id, bug_id, action, details)
                VALUES (?, ?, ?, ?)
            ''', (1, bug_id, 'Обновлен', '; '.join(changes)))

        self.conn.commit()
        return cursor.rowcount > 0

    def get_users(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users ORDER BY full_name')
        return [dict(row) for row in cursor.fetchall()]

    def get_projects(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM projects WHERE status = "active" ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]

    def get_components(self, project_id=None):
        cursor = self.conn.cursor()
        if project_id:
            cursor.execute('SELECT * FROM components WHERE project_id = ? ORDER BY name', (project_id,))
        else:
            cursor.execute('SELECT * FROM components ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]

    def get_statuses(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM bug_statuses ORDER BY order_index')
        return [dict(row) for row in cursor.fetchall()]

    def get_activities(self, bug_id=None):
        cursor = self.conn.cursor()
        if bug_id:
            cursor.execute('''
                SELECT a.*, u.full_name as user_name
                FROM activities a
                LEFT JOIN users u ON a.user_id = u.id
                WHERE a.bug_id = ?
                ORDER BY a.created_at DESC
            ''', (bug_id,))
        else:
            cursor.execute('''
                SELECT a.*, u.full_name as user_name, b.bug_id as bug_identifier
                FROM activities a
                LEFT JOIN users u ON a.user_id = u.id
                LEFT JOIN bugs b ON a.bug_id = b.id
                ORDER BY a.created_at DESC
                LIMIT 50
            ''')
        return [dict(row) for row in cursor.fetchall()]

    def get_bug_comments(self, bug_id):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT c.*, u.full_name as user_name
            FROM comments c
            LEFT JOIN users u ON c.user_id = u.id
            WHERE c.bug_id = ?
            ORDER BY c.created_at
        ''', (bug_id,))
        return [dict(row) for row in cursor.fetchall()]

    def add_comment(self, bug_id, user_id, content):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO comments (bug_id, user_id, content)
            VALUES (?, ?, ?)
        ''', (bug_id, user_id, content))

        # Логируем активность
        cursor.execute('''
            INSERT INTO activities (user_id, bug_id, action, details)
            VALUES (?, ?, ?, ?)
        ''', (user_id, bug_id, 'Комментарий', f'Добавлен комментарий'))

        self.conn.commit()
        return cursor.lastrowid

    def search_bugs(self, search_term):
        cursor = self.conn.cursor()
        query = '''
            SELECT 
                b.*,
                p.name as project_name,
                s.name as status_name,
                s.color as status_color,
                u1.full_name as created_by_name
            FROM bugs b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            LEFT JOIN users u1 ON b.created_by = u1.id
            WHERE b.title LIKE ? OR b.description LIKE ? OR b.bug_id LIKE ?
            ORDER BY b.created_at DESC
        '''
        search_pattern = f"%{search_term}%"
        cursor.execute(query, (search_pattern, search_pattern, search_pattern))
        return [dict(row) for row in cursor.fetchall()]

    def get_bug_statistics(self):
        cursor = self.conn.cursor()

        # Общая статистика
        cursor.execute('SELECT COUNT(*) as total FROM bugs')
        total = cursor.fetchone()[0]

        cursor.execute(
            'SELECT COUNT(*) as open FROM bugs b JOIN bug_statuses s ON b.status_id = s.id WHERE s.name = "Открыт"')
        open_count = cursor.fetchone()[0]

        cursor.execute(
            'SELECT COUNT(*) as in_progress FROM bugs b JOIN bug_statuses s ON b.status_id = s.id WHERE s.name = "В работе"')
        in_progress_count = cursor.fetchone()[0]

        cursor.execute(
            'SELECT COUNT(*) as resolved FROM bugs b JOIN bug_statuses s ON b.status_id = s.id WHERE s.name = "Исправлен"')
        resolved_count = cursor.fetchone()[0]

        cursor.execute(
            'SELECT COUNT(*) as closed FROM bugs b JOIN bug_statuses s ON b.status_id = s.id WHERE s.name = "Закрыт"')
        closed_count = cursor.fetchone()[0]

        # Статистика по приоритетам
        cursor.execute('''
            SELECT 
                priority,
                COUNT(*) as count,
                ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM bugs), 2) as percentage
            FROM bugs 
            GROUP BY priority 
            ORDER BY 
                CASE priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                END
        ''')
        priority_stats = [dict(row) for row in cursor.fetchall()]

        # Статистика по проектам
        cursor.execute('''
            SELECT 
                p.name as project_name,
                COUNT(b.id) as bug_count,
                COUNT(CASE WHEN s.name = 'Открыт' THEN 1 END) as open_count,
                COUNT(CASE WHEN s.name = 'В работе' THEN 1 END) as in_progress_count,
                COUNT(CASE WHEN s.name = 'Исправлен' THEN 1 END) as resolved_count,
                COUNT(CASE WHEN s.name = 'Закрыт' THEN 1 END) as closed_count,
                ROUND(COUNT(b.id) * 100.0 / (SELECT COUNT(*) FROM bugs), 2) as percentage
            FROM bugs b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            GROUP BY p.id, p.name
            ORDER BY bug_count DESC
        ''')
        project_stats = [dict(row) for row in cursor.fetchall()]

        # Статистика по разработчикам
        cursor.execute('''
            SELECT 
                u.full_name as developer_name,
                u.position,
                COUNT(b.id) as assigned_bugs,
                COUNT(CASE WHEN s.name = 'Открыт' THEN 1 END) as open_bugs,
                COUNT(CASE WHEN s.name = 'Исправлен' THEN 1 END) as resolved_bugs,
                COUNT(CASE WHEN s.name = 'Закрыт' THEN 1 END) as closed_bugs,
                ROUND(AVG(
                    julianday(datetime(b.updated_at)) - julianday(datetime(b.created_at))
                ), 2) as avg_days_to_resolve
            FROM users u
            LEFT JOIN bugs b ON u.id = b.assigned_to
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            WHERE u.id IN (SELECT DISTINCT assigned_to FROM bugs WHERE assigned_to IS NOT NULL)
            GROUP BY u.id, u.full_name, u.position
            ORDER BY assigned_bugs DESC
        ''')
        developer_stats = [dict(row) for row in cursor.fetchall()]

        # Динамика по месяцам
        cursor.execute('''
            SELECT 
                strftime('%Y-%m', created_at) as month,
                COUNT(*) as created_count,
                COUNT(CASE WHEN status_id IN (3, 4) THEN 1 END) as resolved_count,
                strftime('%Y', created_at) as year,
                strftime('%m', created_at) as month_num
            FROM bugs
            WHERE created_at >= date('now', '-6 months')
            GROUP BY strftime('%Y-%m', created_at)
            ORDER BY year, month_num
        ''')
        monthly_stats = [dict(row) for row in cursor.fetchall()]

        # Компоненты с наибольшим количеством багов
        cursor.execute('''
            SELECT 
                c.name as component_name,
                COUNT(b.id) as bug_count,
                p.name as project_name
            FROM components c
            LEFT JOIN bugs b ON c.id = b.component_id
            LEFT JOIN projects p ON c.project_id = p.id
            GROUP BY c.id, c.name, p.name
            HAVING bug_count > 0
            ORDER BY bug_count DESC
            LIMIT 10
        ''')
        component_stats = [dict(row) for row in cursor.fetchall()]

        # Топ тегов
        cursor.execute('''
            SELECT 
                t.name as tag_name,
                COUNT(bt.bug_id) as bug_count
            FROM tags t
            JOIN bug_tags bt ON t.id = bt.tag_id
            GROUP BY t.id, t.name
            ORDER BY bug_count DESC
            LIMIT 10
        ''')
        tag_stats = [dict(row) for row in cursor.fetchall()]

        return {
            'total': total,
            'open': open_count,
            'in_progress': in_progress_count,
            'resolved': resolved_count,
            'closed': closed_count,
            'priority_stats': priority_stats,
            'project_stats': project_stats,
            'developer_stats': developer_stats,
            'monthly_stats': monthly_stats,
            'component_stats': component_stats,
            'tag_stats': tag_stats,
            'open_percentage': round(open_count * 100.0 / total if total > 0 else 0, 1),
            'resolved_percentage': round(resolved_count * 100.0 / total if total > 0 else 0, 1),
            'closed_percentage': round(closed_count * 100.0 / total if total > 0 else 0, 1)
        }

    def get_bug_creation_trend(self, days=30):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                date(created_at) as date,
                COUNT(*) as count
            FROM bugs
            WHERE created_at >= date('now', ? || ' days')
            GROUP BY date(created_at)
            ORDER BY date
        ''', (f'-{days}',))
        return [dict(row) for row in cursor.fetchall()]

    def get_average_resolution_time(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                AVG(julianday(datetime(updated_at)) - julianday(datetime(created_at))) as avg_days,
                MIN(julianday(datetime(updated_at)) - julianday(datetime(created_at))) as min_days,
                MAX(julianday(datetime(updated_at)) - julianday(datetime(created_at))) as max_days
            FROM bugs 
            WHERE status_id IN (3, 4)  -- Исправлен или Закрыт
            AND updated_at IS NOT NULL
            AND created_at IS NOT NULL
        ''')
        return dict(cursor.fetchone())

    def get_user_statistics(self, user_id):
        cursor = self.conn.cursor()

        # Основная статистика пользователя
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = dict(cursor.fetchone())

        # Баги созданные пользователем
        cursor.execute('''
            SELECT COUNT(*) as created_count
            FROM bugs 
            WHERE created_by = ?
        ''', (user_id,))
        created = cursor.fetchone()[0]

        # Баги назначенные на пользователя
        cursor.execute('''
            SELECT 
                COUNT(*) as assigned_count,
                COUNT(CASE WHEN status_id = 1 THEN 1 END) as open_count,
                COUNT(CASE WHEN status_id = 2 THEN 1 END) as in_progress_count,
                COUNT(CASE WHEN status_id = 3 THEN 1 END) as resolved_count,
                COUNT(CASE WHEN status_id = 4 THEN 1 END) as closed_count
            FROM bugs 
            WHERE assigned_to = ?
        ''', (user_id,))
        assigned_data = dict(cursor.fetchone())

        # Время на исправление багов
        cursor.execute('''
            SELECT 
                ROUND(AVG(julianday(datetime(updated_at)) - julianday(datetime(created_at))), 2) as avg_resolution_days,
                MIN(julianday(datetime(updated_at)) - julianday(datetime(created_at))) as min_resolution_days,
                MAX(julianday(datetime(updated_at)) - julianday(datetime(created_at))) as max_resolution_days
            FROM bugs 
            WHERE assigned_to = ? 
            AND status_id IN (3, 4)
            AND updated_at IS NOT NULL
        ''', (user_id,))
        resolution_data = dict(cursor.fetchone())

        # Активность пользователя (последние 50 действий)
        cursor.execute('''
            SELECT 
                a.*,
                b.bug_id,
                b.title as bug_title,
                s.name as status_name,
                s.color as status_color
            FROM activities a
            LEFT JOIN bugs b ON a.bug_id = b.id
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            WHERE a.user_id = ?
            ORDER BY a.created_at DESC
            LIMIT 50
        ''', (user_id,))
        activities = [dict(row) for row in cursor.fetchall()]

        # Проекты, над которыми работает пользователь
        cursor.execute('''
            SELECT DISTINCT
                p.name as project_name,
                COUNT(b.id) as bug_count
            FROM bugs b
            LEFT JOIN projects p ON b.project_id = p.id
            WHERE b.assigned_to = ? OR b.created_by = ?
            GROUP BY p.id, p.name
            ORDER BY bug_count DESC
        ''', (user_id, user_id))
        projects = [dict(row) for row in cursor.fetchall()]

        # Статистика по приоритетам для назначенных багов
        cursor.execute('''
            SELECT 
                priority,
                COUNT(*) as count,
                ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM bugs WHERE assigned_to = ?), 2) as percentage
            FROM bugs 
            WHERE assigned_to = ?
            GROUP BY priority
            ORDER BY 
                CASE priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                END
        ''', (user_id, user_id))
        priority_stats = [dict(row) for row in cursor.fetchall()]

        # Недавние комментарии пользователя
        cursor.execute('''
            SELECT 
                c.*,
                b.bug_id,
                b.title as bug_title
            FROM comments c
            LEFT JOIN bugs b ON c.bug_id = b.id
            WHERE c.user_id = ?
            ORDER BY c.created_at DESC
            LIMIT 10
        ''', (user_id,))
        comments = [dict(row) for row in cursor.fetchall()]

        # Эффективность по неделям
        cursor.execute('''
            SELECT 
                strftime('%Y-%W', updated_at) as week,
                COUNT(*) as resolved_count
            FROM bugs 
            WHERE assigned_to = ? 
            AND status_id IN (3, 4)
            AND updated_at >= date('now', '-8 weeks')
            GROUP BY strftime('%Y-%W', updated_at)
            ORDER BY week DESC
            LIMIT 8
        ''', (user_id,))
        weekly_stats = [dict(row) for row in cursor.fetchall()]

        # Баги требующие внимания (открытые и назначенные)
        cursor.execute('''
            SELECT 
                b.*,
                p.name as project_name,
                s.name as status_name,
                s.color as status_color
            FROM bugs b
            LEFT JOIN projects p ON b.project_id = p.id
            LEFT JOIN bug_statuses s ON b.status_id = s.id
            WHERE b.assigned_to = ? 
            AND b.status_id IN (1, 2)  -- Открыт или В работе
            ORDER BY 
                CASE b.priority
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                END,
                b.created_at DESC
            LIMIT 10
        ''', (user_id,))
        attention_bugs = [dict(row) for row in cursor.fetchall()]

        return {
            'user': user,
            'created_count': created,
            'assigned': assigned_data,
            'resolution_time': resolution_data,
            'activities': activities,
            'projects': projects,
            'priority_stats': priority_stats,
            'comments': comments,
            'weekly_stats': weekly_stats,
            'attention_bugs': attention_bugs,
            'total_assigned': assigned_data['assigned_count'] if assigned_data else 0,
            'open_assigned': assigned_data['open_count'] if assigned_data else 0,
            'resolved_assigned': assigned_data['resolved_count'] if assigned_data else 0
        }

    def get_user_achievements(self, user_id):
        cursor = self.conn.cursor()
        achievements = []

        # Проверяем достижения
        cursor.execute('SELECT COUNT(*) FROM bugs WHERE assigned_to = ? AND status_id = 3', (user_id,))
        resolved_count = cursor.fetchone()[0]

        if resolved_count >= 10:
            achievements.append({
                'name': 'Исправитель багов',
                'description': f'Исправил {resolved_count} багов',
                'icon': 'bi-trophy',
                'color': 'warning'
            })

        cursor.execute('''
            SELECT COUNT(*) FROM bugs 
            WHERE assigned_to = ? AND priority = 'critical' AND status_id = 3
        ''', (user_id,))
        critical_resolved = cursor.fetchone()[0]

        if critical_resolved >= 3:
            achievements.append({
                'name': 'Критический специалист',
                'description': f'Исправил {critical_resolved} критических багов',
                'icon': 'bi-exclamation-triangle',
                'color': 'danger'
            })

        cursor.execute('''
            SELECT ROUND(AVG(julianday(datetime(updated_at)) - julianday(datetime(created_at))), 1) 
            FROM bugs 
            WHERE assigned_to = ? AND status_id = 3
        ''', (user_id,))
        avg_time = cursor.fetchone()[0]

        if avg_time and avg_time <= 2:
            achievements.append({
                'name': 'Спринтер',
                'description': f'Среднее время исправления: {avg_time} дней',
                'icon': 'bi-lightning',
                'color': 'success'
            })

        return achievements

    def close(self):
        self.conn.close()


if __name__ == '__main__':
    db = BugTrackerDB()
    db.create_tables()
    db.insert_sample_data()
    db.close()