import socket
import os
import json
from datetime import datetime

# Файли та папки
SERVER_DB = "server_users.txt"
TOKENS_DIR = "D:\\lab7\\tokens"
DATA_DIR = "server_data"  # Папка з об'єктами даних
ACCESS_MATRIX = "access_matrix.json"  # Матриця доступу
LOG_FILE = "server_log.txt"

# Права доступу (дискреційна модель)
RIGHTS = {
    'READ': 'r',      # Читання
    'WRITE': 'w',     # Запис
    'EXECUTE': 'x',   # Виконання
    'DELETE': 'd',    # Видалення
    'OWNER': 'o'      # Власник (всі права)
}

def generate_audit_report():
    """Генерація звіту аудиту в табличному форматі"""
    report_file = "audit_report.txt"
    
    with open(LOG_FILE, 'r', encoding='utf-8') as f:
        logs = f.readlines()
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("="*160 + "\n")
        f.write(f"{'ЗВІТ АУДИТУ СИСТЕМИ ДИСКРЕЦІЙНОГО КОНТРОЛЮ ДОСТУПУ':^160}\n")
        f.write("="*160 + "\n\n")
        
        # Заголовок таблиці
        header = f"{'№':^5} | {'Час':^19} | {'Тип події':^15} | {'Користувач':^12} | {'Дія':^45} | {'Статус':^10} | {'Деталі':^35}"
        f.write(header + "\n")
        f.write("-"*160 + "\n")
        
        counter = 1
        audit_counter = 0
        system_counter = 0
        success_counter = 0
        fail_counter = 0
        
        for log in logs:
            log = log.strip()
            if not log or log.startswith('==='):
                continue
            
            # Перевіряємо чи це аудит-запис (має квадратні дужки)
            if log.count('[') >= 4 and log.count(']') >= 4:
                try:
                    # Парсимо: [timestamp] [type] [user] [action] [status] [details]
                    parts = []
                    temp = log
                    while '[' in temp and ']' in temp:
                        start = temp.find('[')
                        end = temp.find(']')
                        if start != -1 and end != -1:
                            parts.append(temp[start+1:end].strip())
                            temp = temp[end+1:]
                        else:
                            break
                    
                    if len(parts) >= 5:
                        timestamp = parts[0]
                        event_type = parts[1]
                        username = parts[2]
                        action = parts[3]
                        status = parts[4]
                        details = parts[5] if len(parts) > 5 else ""
                        
                        # Обрізаємо довгі рядки
                        if len(action) > 45:
                            action = action[:42] + "..."
                        if len(details) > 35:
                            details = details[:32] + "..."
                        
                        line = f"{counter:^5} | {timestamp:^19} | {event_type:^15} | {username:^12} | {action:^45} | {status:^10} | {details:^35}"
                        f.write(line + "\n")
                        
                        audit_counter += 1
                        if status == "УСПІШНО":
                            success_counter += 1
                        else:
                            fail_counter += 1
                    else:
                        # Системне повідомлення
                        f.write(f"{counter:^5} | {log}\n")
                        system_counter += 1
                except Exception as e:
                    f.write(f"{counter:^5} | {log}\n")
                    system_counter += 1
            else:
                # Старий формат або системні повідомлення
                f.write(f"{counter:^5} | {log}\n")
                system_counter += 1
            
            counter += 1
        
        # Статистика
        f.write("="*160 + "\n")
        f.write("\nСТАТИСТИКА:\n")
        f.write(f"  Всього подій: {counter - 1}\n")
        f.write(f"  Аудит-записів: {audit_counter}\n")
        f.write(f"  Системних повідомлень: {system_counter}\n")
        f.write(f"  Успішних операцій: {success_counter}\n")
        f.write(f"  Невдалих операцій: {fail_counter}\n")
        
        # Розбивка по типах
        f.write("\nРОЗБИВКА ПО ТИПАХ ПОДІЙ:\n")
        with open(LOG_FILE, 'r', encoding='utf-8') as lf:
            content = lf.read()
            f.write(f"  РЕЄСТРАЦІЯ: {content.count('[РЕЄСТРАЦІЯ]')}\n")
            f.write(f"  АУТЕНТИФІКАЦІЯ: {content.count('[АУТЕНТИФІКАЦІЯ]')}\n")
            f.write(f"  ДОСТУП: {content.count('[ДОСТУП]')}\n")
            f.write(f"  УПРАВЛІННЯ: {content.count('[УПРАВЛІННЯ]')}\n")
        
        f.write("="*160 + "\n")
    
    print(f"\n✓ Звіт аудиту збережено: {os.path.abspath(report_file)}")
    return report_file

def log_action(message):
    """Логування дій"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_message = f"[{timestamp}] {message}\n"
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_message)
    print(f"  📝 {message}")

def log_audit(event_type, username, action, status, details=""):
    """Розширене логування для аудиту"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Форматований запис для таблиці
    log_message = f"[{timestamp}] [{event_type:^15}] [{username:^12}] [{action:^45}] [{status:^10}]"
    if details:
        log_message += f" [{details}]"
    log_message += "\n"
    
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_message)
    
    # Консольний вивід
    status_icon = "✓" if status == "УСПІШНО" else "✗"
    print(f"  {status_icon} [{event_type}] {username}: {action} - {status}")

def init_server():
    """Ініціалізація сервера"""
    # База користувачів
    if not os.path.exists(SERVER_DB):
        with open(SERVER_DB, 'w', encoding='utf-8') as f:
            f.write("# База користувачів\n")
            f.write("# Формат: username:password\n\n")
    
    # Папка токенів
    if not os.path.exists(TOKENS_DIR):
        os.makedirs(TOKENS_DIR)
    
    # Папка з об'єктами даних
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    
    # Матриця доступу
    if not os.path.exists(ACCESS_MATRIX):
        init_access_matrix()
    
    # Файл логів з заголовком
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w', encoding='utf-8') as f:
            f.write("="*160 + "\n")
            f.write(f"{'ЖУРНАЛ АУДИТУ СЕРВЕРА ДИСКРЕЦІЙНОГО КОНТРОЛЮ ДОСТУПУ':^160}\n")
            f.write("="*160 + "\n\n")
    
    log_action("Сервер ініціалізовано")

def init_access_matrix():
    """Ініціалізація матриці доступу"""
    matrix = {
        "users": {},
        "files": {}
    }
    save_access_matrix(matrix)

def load_access_matrix():
    """Завантаження матриці доступу"""
    try:
        with open(ACCESS_MATRIX, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                # Якщо файл порожній, ініціалізуємо матрицю
                init_access_matrix()
                with open(ACCESS_MATRIX, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return json.loads(content)
    except (json.JSONDecodeError, FileNotFoundError):
        # Якщо помилка парсингу або файл не знайдено
        init_access_matrix()
        with open(ACCESS_MATRIX, 'r', encoding='utf-8') as f:
            return json.load(f)

def save_access_matrix(matrix):
    """Збереження матриці доступу"""
    with open(ACCESS_MATRIX, 'w', encoding='utf-8') as f:
        json.dump(matrix, f, indent=2, ensure_ascii=False)

def load_server_db():
    """Завантаження бази даних користувачів"""
    users = {}
    with open(SERVER_DB, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                parts = line.split(':', 1)
                if len(parts) == 2:
                    username, password = parts
                    users[username] = password
    return users

def save_user_to_db(username, password):
    """Додавання користувача в базу даних"""
    with open(SERVER_DB, 'a', encoding='utf-8') as f:
        f.write(f"{username}:{password}\n")

def create_token_file(username, password):
    """Створення файлу токена"""
    token_filename = f"{username}_token.txt"
    token_path = os.path.join(TOKENS_DIR, token_filename)
    
    with open(token_path, 'w', encoding='utf-8') as f:
        f.write("# Токен безпеки\n")
        f.write(f"username:{username}\n")
        f.write(f"password:{password}\n")
    
    return token_path

def register_user(username, password):
    """Реєстрація нового користувача"""
    users = load_server_db()
    
    if username in users:
        log_audit("РЕЄСТРАЦІЯ", username, "Спроба реєстрації", "НЕВДАЛО", "Користувач вже існує")
        return False, "Користувач вже існує", None
    
    save_user_to_db(username, password)
    token_path = create_token_file(username, password)
    
    # Додаємо користувача в матрицю доступу
    matrix = load_access_matrix()
    matrix["users"][username] = {}
    save_access_matrix(matrix)
    
    log_audit("РЕЄСТРАЦІЯ", username, "Реєстрація користувача", "УСПІШНО", f"Токен: {token_path}")
    return True, f"Користувач зареєстрований. Токен: {token_path}", token_path

def authenticate_user(username, password):
    """Аутентифікація користувача"""
    users = load_server_db()
    
    if username not in users:
        log_audit("АУТЕНТИФІКАЦІЯ", username, "Спроба входу", "НЕВДАЛО", "Користувача не знайдено")
        return False, "❌ Користувача не знайдено"
    
    if users[username] == password:
        log_audit("АУТЕНТИФІКАЦІЯ", username, "Вхід в систему", "УСПІШНО", "")
        return True, "✓ Аутентифікація успішна"
    else:
        log_audit("АУТЕНТИФІКАЦІЯ", username, "Спроба входу", "НЕВДАЛО", "Невірний пароль")
        return False, "❌ Невірний пароль"

def check_access(username, filename, right):
    """Перевірка прав доступу (дискреційна модель)"""
    matrix = load_access_matrix()
    
    # Якщо файл не в матриці, ніхто не має доступу
    if filename not in matrix["files"]:
        return False
    
    file_rights = matrix["files"][filename]
    
    # Якщо користувач - власник, має всі права
    if file_rights.get("owner") == username:
        return True
    
    # Перевіряємо конкретне право
    user_rights = file_rights.get("users", {}).get(username, "")
    return right in user_rights

def list_files(username):
    """Список файлів, доступних користувачу"""
    matrix = load_access_matrix()
    accessible_files = []
    
    for filename in os.listdir(DATA_DIR):
        if filename.endswith('.txt'):
            # Перевіряємо, чи має користувач хоч якесь право
            has_access = False
            
            if filename in matrix["files"]:
                file_rights = matrix["files"][filename]
                if file_rights.get("owner") == username:
                    has_access = True
                    rights = "owner"
                else:
                    rights = file_rights.get("users", {}).get(username, "")
                    if rights:
                        has_access = True
            
            if has_access:
                accessible_files.append(f"{filename}:{rights}")
    
    return accessible_files

def read_file(username, filename):
    """Читання файлу"""
    if not check_access(username, filename, RIGHTS['READ']):
        log_audit("ДОСТУП", username, f"Читання файлу '{filename}'", "НЕВДАЛО", "Немає прав READ")
        return False, "❌ Немає прав на читання"
    
    filepath = os.path.join(DATA_DIR, filename)
    if not os.path.exists(filepath):
        log_audit("ДОСТУП", username, f"Читання файлу '{filename}'", "НЕВДАЛО", "Файл не існує")
        return False, "❌ Файл не знайдено"
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    log_audit("ДОСТУП", username, f"Читання файлу '{filename}'", "УСПІШНО", f"Прочитано {len(content)} символів")
    return True, content

def write_file(username, filename, content):
    """Запис у файл"""
    if not check_access(username, filename, RIGHTS['WRITE']):
        log_audit("ДОСТУП", username, f"Запис у файл '{filename}'", "НЕВДАЛО", "Немає прав WRITE")
        return False, "❌ Немає прав на запис"
    
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    log_audit("ДОСТУП", username, f"Запис у файл '{filename}'", "УСПІШНО", f"Записано {len(content)} символів")
    return True, "✓ Файл записано"

def delete_file(username, filename):
    """Видалення файлу"""
    if not check_access(username, filename, RIGHTS['DELETE']):
        log_audit("ДОСТУП", username, f"Видалення файлу '{filename}'", "НЕВДАЛО", "Немає прав DELETE")
        return False, "❌ Немає прав на видалення"
    
    filepath = os.path.join(DATA_DIR, filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    
    # Видаляємо з матриці доступу
    matrix = load_access_matrix()
    if filename in matrix["files"]:
        del matrix["files"][filename]
        save_access_matrix(matrix)
    
    log_audit("ДОСТУП", username, f"Видалення файлу '{filename}'", "УСПІШНО", "Файл видалено з системи")
    return True, "✓ Файл видалено"

def create_file(username, filename, content=""):
    """Створення нового файлу"""
    filepath = os.path.join(DATA_DIR, filename)
    
    if os.path.exists(filepath):
        log_audit("ДОСТУП", username, f"Створення файлу '{filename}'", "НЕВДАЛО", "Файл вже існує")
        return False, "❌ Файл вже існує"
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Додаємо в матрицю доступу (створювач = власник)
    matrix = load_access_matrix()
    matrix["files"][filename] = {
        "owner": username,
        "users": {}
    }
    save_access_matrix(matrix)
    
    log_audit("ДОСТУП", username, f"Створення файлу '{filename}'", "УСПІШНО", f"Користувач став власником, початковий вміст: {len(content)} символів")
    return True, "✓ Файл створено. Ви - власник."

def grant_access(owner, filename, target_user, rights):
    """Надання прав доступу (тільки власник)"""
    matrix = load_access_matrix()
    
    if filename not in matrix["files"]:
        log_audit("УПРАВЛІННЯ", owner, f"Надання прав на '{filename}' користувачу {target_user}", "НЕВДАЛО", "Файл не знайдено в системі")
        return False, "❌ Файл не знайдено в системі"
    
    if matrix["files"][filename]["owner"] != owner:
        log_audit("УПРАВЛІННЯ", owner, f"Надання прав на '{filename}' користувачу {target_user}", "НЕВДАЛО", "Не є власником файлу")
        return False, "❌ Тільки власник може надавати права"
    
    # Перевіряємо, чи існує користувач
    users = load_server_db()
    if target_user not in users:
        log_audit("УПРАВЛІННЯ", owner, f"Надання прав на '{filename}' користувачу {target_user}", "НЕВДАЛО", "Цільовий користувач не існує")
        return False, "❌ Користувача не існує"
    
    matrix["files"][filename]["users"][target_user] = rights
    save_access_matrix(matrix)
    
    log_audit("УПРАВЛІННЯ", owner, f"Надання прав на '{filename}' користувачу {target_user}", "УСПІШНО", f"Надано права: {rights}")
    return True, f"✓ Права '{rights}' надано користувачу {target_user}"

def revoke_access(owner, filename, target_user):
    """Відкликання прав доступу"""
    matrix = load_access_matrix()
    
    if filename not in matrix["files"]:
        log_audit("УПРАВЛІННЯ", owner, f"Відкликання прав на '{filename}' у {target_user}", "НЕВДАЛО", "Файл не знайдено")
        return False, "❌ Файл не знайдено"
    
    if matrix["files"][filename]["owner"] != owner:
        log_audit("УПРАВЛІННЯ", owner, f"Відкликання прав на '{filename}' у {target_user}", "НЕВДАЛО", "Не є власником")
        return False, "❌ Тільки власник може відкликати права"
    
    if target_user in matrix["files"][filename]["users"]:
        old_rights = matrix["files"][filename]["users"][target_user]
        del matrix["files"][filename]["users"][target_user]
        save_access_matrix(matrix)
        log_audit("УПРАВЛІННЯ", owner, f"Відкликання прав на '{filename}' у {target_user}", "УСПІШНО", f"Відкликано права: {old_rights}")
        return True, f"✓ Права користувача {target_user} відкликано"
    
    log_audit("УПРАВЛІННЯ", owner, f"Відкликання прав на '{filename}' у {target_user}", "НЕВДАЛО", "Користувач не мав прав")
    return False, "❌ Користувач не має прав на цей файл"

def get_file_rights(username, filename):
    """Отримати права на файл"""
    matrix = load_access_matrix()
    
    if filename not in matrix["files"]:
        return False, "❌ Файл не знайдено"
    
    file_info = matrix["files"][filename]
    owner = file_info["owner"]
    users_rights = file_info["users"]
    
    info = f"Файл: {filename}\n"
    info += f"Власник: {owner}\n"
    info += "Права доступу:\n"
    
    for user, rights in users_rights.items():
        info += f"  {user}: {rights}\n"
    
    return True, info

def start_server(host='0.0.0.0', port=5555):
    """Запуск сервера"""
    init_server()
    
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind((host, port))
        server_socket.listen(5)
        print(f"\n{'='*60}")
        print(f"🔐 СЕРВЕР З ДИСКРЕЦІЙНИМ КОНТРОЛЕМ ДОСТУПУ")
        print(f"{'='*60}")
        print(f"Адреса: {host}:{port}")
        print(f"Модель: Довірче (дискреційне) керування доступом")
        print(f"Права: READ, WRITE, EXECUTE, DELETE, OWNER")
        print(f"Об'єкти даних: {DATA_DIR}/")
        print(f"Матриця доступу: {ACCESS_MATRIX}")
        print(f"Логи: {LOG_FILE}")
        print(f"\nОчікування підключень...\n")
        
        while True:
            client_socket, address = server_socket.accept()
            print(f"\n→ Підключення від {address}")
            
            try:
                data = client_socket.recv(8192).decode('utf-8')
                lines = data.strip().split('\n')
                
                request = {}
                for line in lines:
                    if ':' in line:
                        key, value = line.split(':', 1)
                        request[key] = value.strip()
                
                action = request.get('action')
                username = request.get('username')
                
                print(f"  Дія: {action}, Користувач: {username}")
                
                response = ""
                
                # Аутентифікація та реєстрація
                if action == 'register':
                    success, message, token_path = register_user(username, request.get('password'))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                    if token_path:
                        response += f"token_path:{token_path}\n"
                
                elif action == 'authenticate':
                    success, message = authenticate_user(username, request.get('password'))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                
                elif action == 'get_token':
                    token_file = os.path.join(TOKENS_DIR, f"{username}_token.txt")
                    if os.path.exists(token_file):
                        with open(token_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        response = f"success:true\nmessage:Токен знайдено\n{content}"
                    else:
                        response = "success:false\nmessage:Токен не знайдено\n"
                
                # Операції з файлами
                elif action == 'list_files':
                    files = list_files(username)
                    response = f"success:true\nfiles:{','.join(files)}\n"
                
                elif action == 'read_file':
                    success, content = read_file(username, request.get('filename'))
                    response = f"success:{'true' if success else 'false'}\ncontent:{content}\n"
                
                elif action == 'write_file':
                    success, message = write_file(username, request.get('filename'), request.get('content'))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                
                elif action == 'delete_file':
                    success, message = delete_file(username, request.get('filename'))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                
                elif action == 'create_file':
                    success, message = create_file(username, request.get('filename'), request.get('content', ''))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                
                elif action == 'grant_access':
                    success, message = grant_access(username, request.get('filename'), 
                                                   request.get('target_user'), request.get('rights'))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                
                elif action == 'revoke_access':
                    success, message = revoke_access(username, request.get('filename'), request.get('target_user'))
                    response = f"success:{'true' if success else 'false'}\nmessage:{message}\n"
                
                elif action == 'get_rights':
                    success, info = get_file_rights(username, request.get('filename'))
                    response = f"success:{'true' if success else 'false'}\ninfo:{info}\n"
                
                else:
                    response = "success:false\nmessage:Невідома дія\n"
                
                client_socket.send(response.encode('utf-8'))
                
            except Exception as e:
                print(f"  ⚠ Помилка: {e}")
                log_action(f"Помилка: {e}")
                error_response = f"success:false\nmessage:Помилка: {e}\n"
                client_socket.send(error_response.encode('utf-8'))
            
            finally:
                client_socket.close()
    
    except KeyboardInterrupt:
        print("\n\n⚠ Сервер зупинено")
        log_action("Сервер зупинено")
    finally:
        server_socket.close()

if __name__ == '__main__':
    generate_audit_report()
    # start_server()