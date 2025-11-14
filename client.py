import socket
import os

TOKEN_PATH = "D:\\lab7\\tokens\\user2_token.txt"
SERVER_HOST = '127.0.0.1'
SERVER_PORT = 5555

# Поточна сесія
current_user = None

def read_from_token():
    """Зчитування даних з токена"""
    if not os.path.exists(TOKEN_PATH):
        return None, None
    
    try:
        username = None
        password = None
        
        with open(TOKEN_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('username:'):
                    username = line.split(':', 1)[1].strip()
                elif line.startswith('password:'):
                    password = line.split(':', 1)[1].strip()
        
        return username, password
    except Exception as e:
        print(f"⚠ Помилка читання токена: {e}")
        return None, None

def save_token(token_content):
    """Збереження токена"""
    try:
        os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
        with open(TOKEN_PATH, 'w', encoding='utf-8') as f:
            f.write(token_content)
        print(f"✓ Токен збережено: {os.path.abspath(TOKEN_PATH)}")
    except Exception as e:
        print(f"❌ Помилка збереження токена: {e}")

def send_request(request_dict):
    """Відправка запиту на сервер"""
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(10)  # Таймаут 10 секунд
    
    try:
        client_socket.connect((SERVER_HOST, SERVER_PORT))
        
        # Формуємо запит
        request = ""
        for key, value in request_dict.items():
            if value is not None:
                # Замінюємо переноси рядків у content на спеціальний маркер
                if key == 'content' and isinstance(value, str):
                    value = value.replace('\n', '\\n')
                request += f"{key}:{value}\n"
        
        client_socket.send(request.encode('utf-8'))
        
        # Отримуємо відповідь (збільшений буфер для великих файлів)
        response_data = client_socket.recv(65536).decode('utf-8')
        
        # Перевіряємо чи є відповідь
        if not response_data or not response_data.strip():
            return {'success': 'false', 'message': "❌ Порожня відповідь від сервера"}
        
        # Парсимо відповідь
        response = {}
        lines = response_data.strip().split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i]
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                # Якщо це content або info, може бути багаторядковим
                if key in ['content', 'info'] and i + 1 < len(lines):
                    # Збираємо всі наступні рядки до наступного ключа
                    full_value = value
                    i += 1
                    while i < len(lines) and ':' not in lines[i]:
                        full_value += '\n' + lines[i]
                        i += 1
                    response[key] = full_value
                    i -= 1  # Повертаємось назад, бо цикл while збільшить
                else:
                    # Для токенів зберігаємо як є
                    if key in ['username', 'password'] and '# Токен безпеки' in response_data:
                        response[key] = value
                    else:
                        response[key] = value
            i += 1
        
        # Перевіряємо чи є ключ success
        if 'success' not in response:
            response['success'] = 'false'
            if 'message' not in response:
                response['message'] = "❌ Невірний формат відповіді сервера"
        
        return response
        
    except ConnectionRefusedError:
        return {'success': 'false', 'message': "❌ Не вдалося підключитися до сервера. Перевірте чи сервер запущений."}
    except socket.timeout:
        return {'success': 'false', 'message': "❌ Час очікування відповіді від сервера вичерпано"}
    except Exception as e:
        return {'success': 'false', 'message': f"❌ Помилка: {str(e)}"}
    finally:
        client_socket.close()

def register():
    """Реєстрація"""
    print("\n" + "="*60)
    print("📝 РЕЄСТРАЦІЯ КОРИСТУВАЧА")
    print("="*60)
    
    username = input("Ім'я користувача: ").strip()
    password = input("Пароль: ").strip()
    
    if not username or not password:
        print("❌ Ім'я та пароль не можуть бути порожніми!")
        return
    
    response = send_request({'action': 'register', 'username': username, 'password': password})
    print(f"\n{response.get('message', 'Помилка виконання операції')}")
    
    if response.get('success') == 'true':
        print("💡 Тепер отримайте токен (пункт 2)")

def download_token():
    """Отримання токена"""
    print("\n" + "="*60)
    print("📥 ОТРИМАННЯ ТОКЕНА")
    print("="*60)
    
    username = input("Ім'я користувача: ").strip()
    
    if not username:
        print("❌ Ім'я користувача не може бути порожнім!")
        return
    
    response = send_request({'action': 'get_token', 'username': username})
    
    if response.get('success') == 'true':
        # Зберігаємо токен
        token_content = ""
        for key, value in response.items():
            if key not in ['success', 'message']:
                token_content += f"{key}:{value}\n"
        
        if token_content:
            save_token(token_content)
            print("✓ Токен отримано!")
        else:
            print("❌ Токен порожній!")
    else:
        print(f"\n{response.get('message', 'Помилка отримання токена')}")

def authenticate():
    """Аутентифікація з токена"""
    global current_user
    
    print("\n" + "="*60)
    print("🔐 АУТЕНТИФІКАЦІЯ")
    print("="*60)
    
    if not os.path.exists(TOKEN_PATH):
        print("❌ Токен не знайдено! Спочатку отримайте токен (пункт 2)")
        return
    
    username, password = read_from_token()
    
    if not username or not password:
        print("❌ Не вдалося прочитати токен!")
        return
    
    print(f"→ Користувач з токена: {username}")
    
    response = send_request({'action': 'authenticate', 'username': username, 'password': password})
    print(f"\n{response.get('message', 'Помилка аутентифікації')}")
    
    if response.get('success') == 'true':
        current_user = username
        print(f"\n✨ Ласкаво просимо, {username}!")
        print("Тепер ви можете працювати з файлами (пункт 4)")

def list_files():
    """Список доступних файлів"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію (пункт 3)")
        return
    
    print("\n" + "="*60)
    print(f"📁 ДОСТУПНІ ФАЙЛИ ({current_user})")
    print("="*60)
    
    response = send_request({'action': 'list_files', 'username': current_user})
    
    if response.get('success') == 'true':
        files = response.get('files', '')
        if files:
            print("\nВаші файли:")
            for file_info in files.split(','):
                if file_info.strip():
                    parts = file_info.strip().split(':')
                    if len(parts) == 2:
                        filename, rights = parts
                        print(f"  📄 {filename.strip()} (права: {rights.strip()})")
        else:
            print("У вас немає доступних файлів")
    else:
        print(f"❌ {response.get('message', 'Помилка отримання списку файлів')}")

def read_file():
    """Читання файлу"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("📖 ЧИТАННЯ ФАЙЛУ")
    print("="*60)
    
    filename = input("Назва файлу: ").strip()
    
    if not filename:
        print("❌ Назва файлу не може бути порожньою!")
        return
    
    response = send_request({'action': 'read_file', 'username': current_user, 'filename': filename})
    
    if response.get('success') == 'true':
        print(f"\n--- Вміст файлу '{filename}' ---")
        print(response.get('content', ''))
        print("-" * 40)
    else:
        print(f"\n❌ {response.get('message', response.get('content', 'Помилка читання файлу'))}")

def write_file():
    """Запис у файл"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("✏️  ЗАПИС У ФАЙЛ")
    print("="*60)
    
    filename = input("Назва файлу: ").strip()
    
    if not filename:
        print("❌ Назва файлу не може бути порожньою!")
        return
    
    print("Введіть текст (для завершення введіть порожній рядок):")
    
    lines = []
    while True:
        line = input()
        if not line:
            break
        lines.append(line)
    
    content = '\n'.join(lines)
    
    response = send_request({'action': 'write_file', 'username': current_user, 
                           'filename': filename, 'content': content})
    
    print(f"\n{response.get('message', 'Помилка запису')}")

def create_file():
    """Створення файлу"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("➕ СТВОРЕННЯ ФАЙЛУ")
    print("="*60)
    
    filename = input("Назва файлу: ").strip()
    
    if not filename:
        print("❌ Назва файлу не може бути порожньою!")
        return
    
    if not filename.endswith('.txt'):
        filename += '.txt'
    
    print("Початковий вміст (Enter - порожній):")
    content = input()
    
    response = send_request({'action': 'create_file', 'username': current_user, 
                           'filename': filename, 'content': content})
    
    print(f"\n{response.get('message', 'Помилка створення файлу')}")

def delete_file():
    """Видалення файлу"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("🗑️  ВИДАЛЕННЯ ФАЙЛУ")
    print("="*60)
    
    filename = input("Назва файлу: ").strip()
    
    if not filename:
        print("❌ Назва файлу не може бути порожньою!")
        return
    
    confirm = input(f"Видалити '{filename}'? (yes/no): ").lower()
    
    if confirm == 'yes':
        response = send_request({'action': 'delete_file', 'username': current_user, 'filename': filename})
        print(f"\n{response.get('message', 'Помилка видалення файлу')}")
    else:
        print("Відмінено")

def grant_access():
    """Надання прав доступу"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("🔑 НАДАННЯ ПРАВ ДОСТУПУ")
    print("="*60)
    print("Тільки власник файлу може надавати права!")
    
    filename = input("Назва файлу: ").strip()
    target_user = input("Користувач: ").strip()
    
    if not filename or not target_user:
        print("❌ Назва файлу та користувач не можуть бути порожніми!")
        return
    
    print("\nДоступні права:")
    print("  r - читання (READ)")
    print("  w - запис (WRITE)")
    print("  x - виконання (EXECUTE)")
    print("  d - видалення (DELETE)")
    print("  rw - читання + запис")
    print("  rwx - всі права крім видалення")
    print("  rwxd - всі права")
    
    rights = input("Права (наприклад, 'rw'): ").strip()
    
    if not rights:
        print("❌ Права не можуть бути порожніми!")
        return
    
    response = send_request({'action': 'grant_access', 'username': current_user, 
                           'filename': filename, 'target_user': target_user, 'rights': rights})
    
    print(f"\n{response.get('message', 'Помилка надання прав')}")

def revoke_access():
    """Відкликання прав"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("🚫 ВІДКЛИКАННЯ ПРАВ")
    print("="*60)
    
    filename = input("Назва файлу: ").strip()
    target_user = input("Користувач: ").strip()
    
    if not filename or not target_user:
        print("❌ Назва файлу та користувач не можуть бути порожніми!")
        return
    
    response = send_request({'action': 'revoke_access', 'username': current_user, 
                           'filename': filename, 'target_user': target_user})
    
    print(f"\n{response.get('message', 'Помилка відкликання прав')}")

def get_file_rights():
    """Переглянути права на файл"""
    if not current_user:
        print("❌ Спочатку виконайте аутентифікацію")
        return
    
    print("\n" + "="*60)
    print("ℹ️  ПРАВА НА ФАЙЛ")
    print("="*60)
    
    filename = input("Назва файлу: ").strip()
    
    if not filename:
        print("❌ Назва файлу не може бути порожньою!")
        return
    
    response = send_request({'action': 'get_rights', 'username': current_user, 'filename': filename})
    
    info_msg = response.get('info', response.get('message', 'Немає інформації'))
    print(f"\n{info_msg}")

def settings():
    """Налаштування"""
    global TOKEN_PATH, SERVER_HOST, SERVER_PORT
    
    print("\n" + "="*60)
    print("⚙️  НАЛАШТУВАННЯ")
    print("="*60)
    print(f"Сервер: {SERVER_HOST}:{SERVER_PORT}")
    print(f"Токен: {os.path.abspath(TOKEN_PATH)}")
    
    print("\n1. Змінити адресу сервера")
    print("2. Змінити шлях до токена")
    print("0. Назад")
    
    choice = input("\nВибір: ").strip()
    
    if choice == '1':
        new_host = input(f"IP адреса ({SERVER_HOST}): ").strip()
        if new_host:
            SERVER_HOST = new_host
            print(f"✓ Адреса: {SERVER_HOST}")
        
        new_port = input(f"Порт ({SERVER_PORT}): ").strip()
        if new_port:
            try:
                SERVER_PORT = int(new_port)
                print(f"✓ Порт: {SERVER_PORT}")
            except ValueError:
                print("❌ Невірний формат порту!")
    
    elif choice == '2':
        new_path = input("Новий шлях: ").strip()
        if new_path:
            TOKEN_PATH = new_path
            print(f"✓ Шлях: {TOKEN_PATH}")

def main():
    """Головне меню"""
    global current_user
    
    print("\n" + "="*60)
    print("🔐 КЛІЄНТ З ДИСКРЕЦІЙНИМ КОНТРОЛЕМ ДОСТУПУ")
    print("="*60)
    print("Модель: Довірче керування доступом")
    print("Права: READ, WRITE, EXECUTE, DELETE, OWNER")
    
    while True:
        print("\n" + "-"*60)
        if current_user:
            print(f"👤 Поточний користувач: {current_user}")
        else:
            print("👤 Не аутентифіковано")
        print("-"*60)
        
        print("\n=== АУТЕНТИФІКАЦІЯ ===")
        print("1. Реєстрація")
        print("2. Отримати токен")
        print("3. Аутентифікація (вхід)")
        
        print("\n=== РОБОТА З ФАЙЛАМИ ===")
        print("4. Список доступних файлів")
        print("5. Прочитати файл")
        print("6. Записати у файл")
        print("7. Створити файл")
        print("8. Видалити файл")
        
        print("\n=== УПРАВЛІННЯ ПРАВАМИ ===")
        print("9. Надати права користувачу")
        print("10. Відкликати права")
        print("11. Переглянути права на файл")
        
        print("\n=== ІНШЕ ===")
        print("12. Налаштування")
        print("0. Вихід")
        
        choice = input("\nВибір: ").strip()
        
        if choice == '1':
            register()
        elif choice == '2':
            download_token()
        elif choice == '3':
            authenticate()
        elif choice == '4':
            list_files()
        elif choice == '5':
            read_file()
        elif choice == '6':
            write_file()
        elif choice == '7':
            create_file()
        elif choice == '8':
            delete_file()
        elif choice == '9':
            grant_access()
        elif choice == '10':
            revoke_access()
        elif choice == '11':
            get_file_rights()
        elif choice == '12':
            settings()
        elif choice == '0':
            print("\n👋 До побачення!")
            break
        else:
            print("❌ Невірний вибір!")

if __name__ == '__main__':
    main()