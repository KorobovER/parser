# -*- coding: utf-8 -*-
"""Выгрузка результатов в Excel.

Лист 1 — организации из целевых городов (Новосибирск + Томск),
лист 2 — остальные населённые пункты области (для справки).
"""

import time
from pathlib import Path

import pandas as pd

from . import settings
from .models import COLUMN_MAP

CITY_SHEET = 'Новосибирск и Томск'
OTHER_SHEET = 'Другие населённые пункты'


def build_dataframe(orgs) -> pd.DataFrame:
    df = pd.DataFrame([o.to_dict() for o in orgs])
    df = df.reindex(columns=list(COLUMN_MAP))
    return df.rename(columns=COLUMN_MAP)


def save_xlsx(orgs, out_dir: Path = None, suffix: str = ''):
    """Сохраняет записи в xlsx. Возвращает (путь, n_города, n_прочие)."""
    out_dir = out_dir or settings.OUTPUT_DIR
    out_dir.mkdir(exist_ok=True)
    df = build_dataframe(orgs)
    city_df = df[df['Город'] != '']
    other_df = df[df['Город'] == '']
    fname = out_dir / f'rusprofile_orgs_{time.strftime("%Y%m%d_%H%M%S")}{suffix}.xlsx'
    with pd.ExcelWriter(fname, engine='openpyxl') as w:
        city_df.to_excel(w, index=False, sheet_name=CITY_SHEET)
        if not other_df.empty:
            other_df.to_excel(w, index=False, sheet_name=OTHER_SHEET)
    return fname, len(city_df), len(other_df)


def print_stats(orgs):
    df = build_dataframe(orgs)
    for col in ['Директор', 'Адрес', 'Телефон', 'Email']:
        n = (df[col].notna() & df[col].ne('-')).sum()
        print(f'  заполнено «{col}»: {n}')
