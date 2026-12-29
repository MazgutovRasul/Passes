import hmac, hashlib, time
from Crypto.Cipher import AES
import base64
import binascii
import qrcode
from datetime import date, datetime


# Здесь мы считываем данные из файла и переписываем их в словарь для удобной проверки данных.
# В качестве ключа выступает полное имя, а в качестве значения - тип доступа.
# unrestricted - доступ неограничен, иначе он задаётся датой и временным промежутком, в котором этот доступ есть
with open('data.txt', 'r', encoding='utf-8') as f:
    accesses = f.read().split('\n')
    library = {}
    for temp in accesses:
        if not temp.strip():
            continue
        parts = temp.split(';')
        full_name = parts[0]
        if parts[1] == 'unrestricted':
            library[full_name] = 'unrestricted'
        else:
            period = parts[1].split()
            start, end = map(int, period[0].split('-'))
            library[full_name] = (start, end, period[-1])

# Считывается специальный код из отдельного файла, без него шифровка/расшифровка невозможны
with open("SECRET.txt") as f:
    SECRET = bytes.fromhex(f.read().strip())

# Код должен быть 32-байтным, если это не так, вызываем ошибку
if len(SECRET) != 32:
    raise ValueError("SECRET.txt должен содержать 64 hex-символа")

# Так как нужно, чтобы время от времени код менялся,
# мы каждый час будем менять код, который будет участвовать в генерации
def key_for_window(window):
    # Мы хэшируем временное окно, переведённое в байты (длина равна 8), с помощью ключа SECRET.
    # hashlib.sha256 означает, что мы будем хэшировать алгоритмом sha-256.
    # digest() просто возвращает нам наш хэш, так как сама по себе функция этого не делает
    return hmac.new(SECRET, window.to_bytes(8, "big"), hashlib.sha256).digest()

# Собственно тут и задаётся временное окно, по умолчанию стоит 1 час, но можно поменять на любой промежуток времени
def current_window(period=3600):
    # Берётся нынешнее время и делится на период, чтобы получить номер временного промежутка
    return int(time.time()) // period

# Эта функция отвечает за шифровку данных
def encrypt(data):
    # Берётся нынешний временной промежуток и из него делается хэш (в байтах) для шифра.
    # Затем создаётся новый объект шифрования AES в режиме GCM
    # (я выбрал его, так как другие режимы, как ECB и CBC, шифруют блочно, gcm делает это потоково, на основе счётчика и случайного числа nonce,
    # а потом добавляется тег, который нужен для аутентификации данных, если или в теге, или в данных будет хоть
    # какая-то ошибка, расшифровка провалится, я думаю, не нужно объяснять, для чего нужна проверка),
    # в него передаётся наше хэшированное окно.
    # Затем мы передаём в наш шифр необходимые данные и получаем сами зашифрованные данные и тег, без которого проверка, а следовательно и расшифровка невозможна.
    # Затем мы возвращаем в виде байтов текущее окно, случайное число nonce, тег и сами данные
    w = current_window()
    cipher = AES.new(key_for_window(w), AES.MODE_GCM)
    ct, tag = cipher.encrypt_and_digest(data)
    return w.to_bytes(8, "big") + cipher.nonce + tag + ct

# Эта функция отвечает за расшифровку данных
def decrypt(data, tolerance=0):
    # Тут мы сначала вычисляем временное окно, для этого берём первые 8 байт, так как мы изначально его переводили в 8 байт
    # Далее мы смотрим просрочен ли код и если да, то насколько (и не является ли наш друг путешественником во времени).
    # Если код просрочен больше, чем на tolerance, то возвращаем ошибку
    # Далее мы считываем nonce, тег и зашифрованные данные из соответствующих частей информации
    # Затем мы создаём новый объект шифра AES, но в этот раз задаём nonce
    # А дальше мы проверяем данные и расшифровываем. Если тег и данные верны, то мы получаем расшифрованные данные
    w = int.from_bytes(data[:8], "big")
    if abs(w - current_window()) > tolerance:
        raise ValueError("QR-код просрочен")
    nonce, tag, ct = data[8:24], data[24:40], data[40:]
    cipher = AES.new(key_for_window(w), AES.MODE_GCM, nonce=nonce)
    return cipher.decrypt_and_verify(ct, tag)


# Тут проверяется наличие доступа по базе данных
def access_check(data):
    # Если имени нет, то доступ запрещён, если неограниченный доступ, то доступ разрешён, если доступ временный,
    # то сверяем дату и время и в зависимости от него выдаём доступ
    name = ' '.join(data.split()[:3])
    if name not in library:
        return False
    access = library[name]
    if access == 'unrestricted':
        return True
    today = date.today()
    cur_hour = datetime.now().hour
    if (access[2] == str(today)) and (access[0] <= cur_hour < access[1]):
        return True
    return False


# Тут просто исполняется базовый цикл работы шифрования и дешифровки в текстовом формате, а также он используется для сохранения qr-кода в файл
while True:
    action = input('Что вы хотите сделать, зашифровать/дешифровать/выйти? (1/2/0) ')
    if action == '1':
        in_data = input('Введите данные: ')
        encrypted_data = encrypt(in_data.encode('utf-8'))
        text = base64.b64encode(encrypted_data).decode("ascii")
        print("Зашифровано:", text)
        img = qrcode.make(text)
        img.save("qrcode.png")
        print("QR-код сохранён в qrcode.png")
    elif action == '2':
        text = input("Вставьте зашифрованную строку: ").strip()
        if not text.isascii():
            print("Ошибка: это не base64-строка")
            continue
        try:
            encrypted_data = base64.b64decode(text, validate=True)
            if len(encrypted_data) < 40:
                raise ValueError("слишком короткие данные")
            result = decrypt(encrypted_data).decode("utf-8")
            print("Расшифровано:", result)
            if access_check(result):
                print('Доступ разрешён')
            else:
                print('Доступ запрещён')
        except binascii.Error:
            print("Ошибка: это не base64-строка")
        except ValueError as e:
            print("Не удалось расшифровать:", e)
    if action == '0':
        break