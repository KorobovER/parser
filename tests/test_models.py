# -*- coding: utf-8 -*-
"""Тесты чистых функций разбора (без браузера)."""

from rusprofile.models import (
    OrgRecord, detect_city, split_director, parse_row_info,
    extract_contact, MASKED_CONTACT, COLUMN_MAP,
)

CITIES = ['Новосибирск', 'Томск']


class TestDetectCity:
    def test_novosibirsk(self):
        a = '630108, Новосибирская область, г. Новосибирск, Троллейная ул., д. 7'
        assert detect_city(a, CITIES) == 'Новосибирск'

    def test_tomsk(self):
        a = '634050, Томская область, г. Томск, пр. Ленина, д. 1'
        assert detect_city(a, CITIES) == 'Томск'

    def test_oblast_only_no_match(self):
        # только название области — города нет
        a = 'Новосибирская область, г. Бердск, ул. Ленина'
        assert detect_city(a, CITIES) == ''

    def test_tomsky_district_no_match(self):
        # 'Томский район' не должен матчиться на 'Томск'
        a = 'Томская область, Томский район, с. Богашёво'
        assert detect_city(a, CITIES) == ''

    def test_gorod_form(self):
        a = 'Новосибирская область, город Новосибирск, ул. Ленина'
        assert detect_city(a, CITIES) == 'Новосибирск'


class TestSplitDirector:
    def test_normal(self):
        fio, post = split_director('Сапронова Татьяна Николаевна - председатель')
        assert fio == 'Сапронова Татьяна Николаевна'
        assert post == 'председатель'

    def test_no_separator(self):
        assert split_director('Операции с недвижимым имуществом') == ('-', '-')


class TestParseRowInfo:
    def test_full(self):
        info = 'ИНН: 5404297331 ОГРН: 1065400044335 Дата регистрации: 31.10.2006'
        d = parse_row_info(info)
        assert d == {'inn': '5404297331', 'ogrn': '1065400044335',
                     'reg_date': '31.10.2006'}

    def test_partial(self):
        assert parse_row_info('ИНН: 5404000000') == {'inn': '5404000000'}
        assert parse_row_info('нет данных') == {}


class TestExtractContact:
    def test_real_values(self):
        out = extract_contact(['+7 (383) 000-00-00', '+7 (383) 111-11-11'])
        assert out == '+7 (383) 000-00-00, +7 (383) 111-11-11'

    def test_masked(self):
        out = extract_contact(['+7 (░░░) ░░░-░░-░░'])
        assert out == MASKED_CONTACT

    def test_masked_plus_esche(self):
        out = extract_contact(['+7 (░░░) ░░░-░░-░░', 'Ещё 5'])
        assert out == MASKED_CONTACT

    def test_empty(self):
        assert extract_contact([]) == '-'
        assert extract_contact(['', '  ']) == '-'

    def test_dedup(self):
        out = extract_contact(['a@b.ru', 'a@b.ru'])
        assert out == 'a@b.ru'


class TestOrgRecord:
    def test_defaults_and_dict(self):
        r = OrgRecord(url='https://www.rusprofile.ru/id/1')
        d = r.to_dict()
        assert d['name'] == '-' and d['phone'] == '-'
        assert set(d) == set(COLUMN_MAP)
