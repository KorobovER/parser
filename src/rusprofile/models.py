# -*- coding: utf-8 -*-
"""Модель данных организации и чистые функции разбора текстов."""

import re
from dataclasses import dataclass, asdict, field

MASKED_CONTACT = 'скрыт (тариф «Эксперт»)'
EMPTY = '-'


@dataclass
class OrgRecord:
    """Одна организация из выдачи/карточки RusProfile."""
    url: str = ''
    name: str = EMPTY
    inn: str = EMPTY
    ogrn: str = EMPTY
    reg_date: str = EMPTY
    okved: str = EMPTY
    address: str = EMPTY
    director: str = EMPTY
    position: str = EMPTY
    city: str = ''
    phone: str = EMPTY
    email: str = EMPTY

    def to_dict(self):
        return asdict(self)


# русские заголовки колонок в Excel
COLUMN_MAP = {
    'name': 'Название',
    'inn': 'ИНН',
    'ogrn': 'ОГРН',
    'director': 'Директор',
    'position': 'Должность',
    'address': 'Адрес',
    'city': 'Город',
    'phone': 'Телефон',
    'email': 'Email',
    'okved': 'ОКВЭД',
    'reg_date': 'Дата регистрации',
    'url': 'Ссылка',
}


def detect_city(address: str, cities) -> str:
    """Город по адресу вида '630000, Новосибирская область, г. Новосибирск, ...'.

    Смотрим только на 'г. X' / 'город X', чтобы 'Новосибирская область'
    и 'Томский район' не давали ложных срабатываний.
    """
    for city in cities:
        if re.search(r'г\.?\s*' + city + r'\b|город\s+' + city + r'\b', address):
            return city
    return ''


def split_director(text: str):
    """'Иванов Иван Иванович - генеральный директор' -> (ФИО, должность)."""
    if ' - ' not in text:
        return EMPTY, EMPTY
    fio, _, post = text.partition(' - ')
    return fio.strip() or EMPTY, post.strip() or EMPTY


def parse_row_info(info_text: str) -> dict:
    """Строка 'ИНН: 5404... ОГРН: 1065... Дата регистрации: 31.10.2006'
    -> {'inn': ..., 'ogrn': ..., 'reg_date': ...}"""
    out = {}
    m = re.search(r'ИНН:\s*(\d+)', info_text)
    if m:
        out['inn'] = m.group(1)
    m = re.search(r'ОГРН:\s*(\d+)', info_text)
    if m:
        out['ogrn'] = m.group(1)
    m = re.search(r'Дата регистрации:\s*([\d.]+)', info_text)
    if m:
        out['reg_date'] = m.group(1)
    return out


def extract_contact(texts) -> str:
    """Значение контакта из текстов блока «Контакты» карточки.

    - реальные значения собираются списком через запятую;
    - замаскированные (символы ░) -> 'скрыт (тариф «Эксперт»)';
    - пустые и служебные 'Ещё N' игнорируются.
    """
    vals, masked = [], False
    for t in texts:
        t = (t or '').strip()
        if not t or t.lower().startswith(('ещё', 'еще')):
            continue
        if '░' in t:
            masked = True
        elif t not in vals:
            vals.append(t)
    if vals:
        return ', '.join(vals)
    return MASKED_CONTACT if masked else EMPTY
