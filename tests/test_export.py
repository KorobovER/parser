# -*- coding: utf-8 -*-
"""Тесты выгрузки в Excel."""

import pandas as pd

from rusprofile.models import OrgRecord, COLUMN_MAP
from rusprofile.export import save_xlsx, build_dataframe, CITY_SHEET, OTHER_SHEET


def _rec(name, city, url):
    return OrgRecord(url=url, name=name, city=city)


class TestBuildDataframe:
    def test_columns_russian(self):
        df = build_dataframe([_rec('ООО "Ромашка"', 'Новосибирск', 'u1')])
        assert list(df.columns) == list(COLUMN_MAP.values())
        assert df.iloc[0]['Название'] == 'ООО "Ромашка"'


class TestSaveXlsx:
    def test_two_sheets(self, tmp_path):
        orgs = [
            _rec('ТСЖ "А"', 'Новосибирск', 'u1'),
            _rec('ТСЖ "Б"', 'Томск', 'u2'),
            _rec('ТСЖ "В"', '', 'u3'),          # другой н.п. области
        ]
        path, n_city, n_other = save_xlsx(orgs, out_dir=tmp_path)
        assert n_city == 2 and n_other == 1
        assert path.exists() and path.suffix == '.xlsx'

        city = pd.read_excel(path, sheet_name=CITY_SHEET)
        other = pd.read_excel(path, sheet_name=OTHER_SHEET)
        assert len(city) == 2 and len(other) == 1
        assert set(city['Город']) == {'Новосибирск', 'Томск'}

    def test_only_city_sheet(self, tmp_path):
        orgs = [_rec('ТСЖ "А"', 'Томск', 'u1')]
        path, n_city, n_other = save_xlsx(orgs, out_dir=tmp_path)
        assert (n_city, n_other) == (1, 0)
        book = pd.ExcelFile(path)
        assert book.sheet_names == [CITY_SHEET]
