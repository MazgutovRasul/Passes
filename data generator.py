import random
from datetime import date, timedelta


# Тут мы берём текущий день, а также задаются списки фамилий, имён и отчеств (мужских и женских).
# m - мужские фамилия/имя/отчество, f - женские. В списки можно добавлять фамилии, имена и отчества, ничего не сломается
today = date.today()
m_surnames = ['Иванов', 'Панин', 'Пивоваров', 'Баранов', 'Кудрявцев']
f_surnames = ['Фролова', 'Дедова', 'Ахметова', 'Брыксина', 'Валеева']
m_names = ['Николай', 'Олег', 'Родион', 'Павел', 'Константин']
f_names = ['Дарья', 'Дарьяна', 'Елизавета', 'Екатерина', 'Алсу']
m_patronymics = ['Михайлович', 'Анатольевич', 'Олегович', 'Артурович', 'Егорович']
f_patronymics = ['Равилевна', 'Рафаэлевна', 'Рамзисовна', 'Викторовна', 'Евгеньевна']


# По сути мы перебираем все имена, фамилии и отчества и случайным образом даём им доступ.
# unrestricted - неограниченный доступ, иначе выбирается случайная дата +- 10 дней от текущей и выбирается время.
# Доступ будет начиная с того момента в течение 8 часов
def generate(surnames, names, patronymics):
    records = []
    for i in range(len(surnames)):
        for j in range(len(names)):
            for k in range(len(patronymics)):
                if random.randint(1, 2) == 1:
                    records.append(surnames[i] + ' ' + names[j] + ' ' + patronymics[k] + ';' + 'unrestricted')
                else:
                    access = today + timedelta(days=random.randint(-10, 10))
                    hour = random.randint(8, 13)
                    records.append(surnames[i] + ' ' + names[j] + ' ' + patronymics[k] + ';' + str(hour) + '-' + str(hour + 8) + ' ' + str(access))
    return records


with open("data.txt", "w", encoding='utf-8') as f:
    # Мы отдельно генерируем мужские доступы и женские, чтобы не было человека с мужскими фамилией и именем и женским отчеством.
    # Затем мы их перемешиваем, чтобы немного сымитировать реальные данные и записываем
    accesses = generate(m_surnames, m_names, m_patronymics) + generate(f_surnames, f_names, f_patronymics)
    random.shuffle(accesses)
    f.write('\n'.join(accesses))