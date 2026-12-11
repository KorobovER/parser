# -*- coding: utf-8 -*-
"""Установка фильтров расширенного поиска RusProfile.

Страница бывает в двух вариантах: фильтры открываются кнопкой «Фильтры»
(модалка) либо сразу видны как aside-панель — обрабатываем оба.
Деревья региона и ОКВЭД фильтруются вводом в поле поиска дерева;
чекбоксы ОКВЭД выбираются по тексту подписи ('68.2.', а не id).
"""

import re
import time

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException

from . import settings
from .browser import jclick


def find_checkbox(driver, scope, fid, tries=4):
    """Кликает label чекбокса по id инпута (напр. 'tree-region-54')."""
    for _ in range(tries):
        lab = scope.find_elements(By.CSS_SELECTOR, f'label[for="{fid}"]')
        if lab:
            jclick(driver, lab[0])
            return True
        time.sleep(1.0)
    print(f'  ! чекбокс {fid} не найден')
    return False


def type_filter(driver, scope, text):
    """Вводит текст в поле поиска дерева фильтра (.filter-field)."""
    inp = scope.find_element(By.CSS_SELECTOR, 'input.filter-field')
    try:
        jclick(driver, inp)
        inp.clear()
        inp.send_keys(text)
    except Exception:
        driver.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
            inp, text)


def _apply_region(driver):
    fs = driver.find_element(By.ID, 'region-list')
    jclick(driver, fs.find_element(By.CSS_SELECTOR, '.toggle-fields'))
    time.sleep(1.5)
    for query, fid in settings.REGIONS.items():
        type_filter(driver, fs, query)
        time.sleep(2.5)
        ok = find_checkbox(driver, fs, fid)
        print(f"  регион '{query}':", 'ok' if ok else 'FAIL')
    jclick(driver, fs.find_element(By.CSS_SELECTOR, '.tree-list-submit'))
    time.sleep(2)
    print("Фильтр 'Регион' применён")


def _find_okved_fieldset(driver):
    for f in driver.find_elements(By.TAG_NAME, 'fieldset'):
        try:
            if 'Вид деятельности' in f.find_element(By.TAG_NAME, 'legend').text:
                return f
        except NoSuchElementException:
            continue
    raise RuntimeError('Секция фильтра «Вид деятельности» не найдена')


def _apply_okved(driver):
    okved_fs = _find_okved_fieldset(driver)
    jclick(driver, okved_fs.find_element(By.CSS_SELECTOR, '.toggle-fields'))
    time.sleep(1.5)

    def click_okved(code):
        """Кликает чекбокс ОКВЭД по тексту подписи '68.2.' (не '68.20.x')."""
        pat = re.compile(r'^' + re.escape(code) + r'\.\D')
        for lab in okved_fs.find_elements(By.CSS_SELECTOR,
                                          'label.checkbox-label'):
            if pat.match(lab.text.strip()):
                jclick(driver, lab)
                return True
        return False

    for code, queries, expand_path in settings.OKVED_SEARCH:
        ok = False
        for query in queries:  # поиск в дереве фильтра
            type_filter(driver, okved_fs, query)
            for _ in range(3):
                time.sleep(2)
                if click_okved(code):
                    ok = True
                    break
            if ok:
                break
        if not ok and expand_path:  # запасной путь: раскрыть ветки дерева
            type_filter(driver, okved_fs, '')
            time.sleep(1.5)
            for node in expand_path:
                tog = okved_fs.find_elements(
                    By.CSS_SELECTOR, f'.tree-list-toggle[data-code="{node}"]')
                if tog:
                    jclick(driver, tog[0])
                    time.sleep(1.5)
            for _ in range(3):
                if click_okved(code):
                    ok = True
                    break
                time.sleep(1.5)
        print(f'  ОКВЭД {code}:', 'ok' if ok else 'FAIL')
    jclick(driver, okved_fs.find_element(By.CSS_SELECTOR, '.tree-list-submit'))
    time.sleep(2)
    print("Фильтр 'ОКВЭД' применён")


def apply_filters(driver):
    """Открывает фильтры, выставляет регион и ОКВЭД, жмёт 'Показать'."""
    btn = []
    for attempt in range(20):  # ждём отрисовки Vue-приложения
        btn = [b for b in driver.find_elements(By.TAG_NAME, 'button')
               if b.text.strip() == 'Фильтры']
        if btn or driver.find_elements(By.ID, 'region-list'):
            break
        if attempt == 10:
            print('  страница не отрисовалась, перезагружаю...')
            driver.refresh()
        time.sleep(2)
    if btn:  # модальный вариант: открываем панель
        jclick(driver, btn[0])
        time.sleep(2)
    if not driver.find_elements(By.ID, 'region-list'):
        raise RuntimeError('Панель фильтров не найдена на странице')

    _apply_region(driver)
    _apply_okved(driver)

    # ----- Кнопка "Показать" -----
    conf = driver.find_elements(
        By.CSS_SELECTOR, '.advanced-filters__panel-btn.--confirm')
    jclick(driver, conf[0])
    time.sleep(4)
    tabs = driver.find_elements(By.CSS_SELECTOR, '.adv-search-tabs__item')
    print('Результатов:', ' | '.join(
        t.text.replace('\xa0', ' ').replace('\n', ' ') for t in tabs))
    if settings.TAB_NAME != 'Все':
        for t in tabs:
            if t.text.strip().startswith(settings.TAB_NAME):
                jclick(driver, t)
                time.sleep(3)
                print(f"Вкладка '{settings.TAB_NAME}' выбрана")
                break
