# -*- coding: utf-8 -*-
"""Оркестрация: сайт -> фильтры -> список -> карточки -> Excel."""

import time

from . import settings
from .browser import init_driver, check_captcha, close_paywall
from .filters import apply_filters
from .listing import collect_links
from .card import parse_card
from .export import save_xlsx, print_stats


def ask_login():
    print('\nПроверьте авторизацию в окне браузера.')
    print('Если не вошли — войдите в аккаунт RusProfile (тариф «Эксперт»).')
    print('Сессия сохранится в профиле chrome_profile — вход нужен один раз.')
    try:
        input('Нажмите Enter для продолжения...')
    except EOFError:
        time.sleep(30)


def main():
    print('=' * 60)
    print('ПАРСЕР RUSPROFILE: Новосибирск + Томск (ОКВЭД E, 68.2, 68.3)')
    print('=' * 60)
    driver = init_driver()
    try:
        driver.get(settings.SEARCH_URL)
        time.sleep(6)
        check_captcha(driver)

        if settings.ASK_LOGIN:
            ask_login()

        print('\nУстанавливаю фильтры...')
        apply_filters(driver)
        check_captcha(driver)
        close_paywall(driver)

        print('\nСобираю организации из выдачи...')
        orgs = collect_links(driver)
        if not orgs:
            print('Ничего не найдено')
            return

        if settings.PARSE_CARDS:
            print(f'\nОбхожу карточки за контактами (всего {len(orgs)})...')
            todo = orgs[:settings.MAX_CARDS] if settings.MAX_CARDS else orgs
            for i, rec in enumerate(todo, 1):
                try:
                    parse_card(driver, rec)
                except Exception as e:
                    print(f'  ошибка в карточке {rec.url}: {e}')
                    check_captcha(driver)
                if i % 20 == 0:
                    print(f'  карточек обработано: {i}/{len(todo)}')
                if i % settings.SAVE_EVERY == 0:
                    save_xlsx(orgs, suffix='_draft')

        fname, n_city, n_other = save_xlsx(orgs)
        print('\n' + '=' * 60)
        print(f'ГОТОВО! Файл: {fname}')
        print(f'  Новосибирск + Томск: {n_city} организаций')
        print(f'  Другие населённые пункты области: {n_other} (лист 2)')
        print_stats(orgs)
    finally:
        print('\nЗакрываю браузер...')
        driver.quit()
