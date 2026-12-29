import secrets

# Тут просто генерируется SECRET (32 случайных байта)
with open("SECRET.txt", "w") as f:
    f.write(secrets.token_hex(32))