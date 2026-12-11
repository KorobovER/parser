# -*- coding: utf-8 -*-
"""Сбор организаций из списка выдачи (пагинация .to-page / .nav-next).

Все ключевые поля (название, директор, адрес, ИНН, ОГРН, дата) уже есть
в элементах списка — карточки нужны только за телефоном и e-mail.
"""

import time

from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    NoSuchElementException, StaleElementReferenceException,
)

from . import settings
from .browser import jclick, close_paywall
from .models import OrgRecord, detect_city, split_director, parse_row_info


def parse_list_element(el) -> OrgRecord | None:
    """Разбирает один .list-element из выдачи."""
    try:
        a = el.find_element(By.CSS_SELECTOR, 'a.list-element__title')
    except NoSuchElementException:
        return None
    rec = OrgRecord(
        url=(a.get_attribute('href') or '').split('?')[0],
        name=a.text.strip() or '-',
    )
    for t in el.find_elements(By.CSS_SELECTOR, 'span.list-element__text'):
        text = t.text.strip()
        if not text:
            continue
        if ' - ' in text:  # "Иванов Иван Иванович - директор"
            rec.director, rec.position = split_director(text)
        else:
            rec.okved = text
    try:
        rec.address = el.find_element(
            By.CSS_SELECTOR, '.list-element__address').text.strip() or '-'
    except NoSuchElementException:
        pass
    try:
        info = el.find_element(
            By.CSS_SELECTOR, '.list-element__row-info').text
        for k, v in parse_row_info(info).items():
            setattr(rec, k, v)
    except NoSuchElementException:
        pass
    return rec


def _first_item_url(driver) -> str:
    try:
        return driver.find_element(
            By.CSS_SELECTOR, '.list-element a.list-element__title'
            ).get_attribute('href') or ''
    except NoSuchElementException:
        return ''


def _wait_page_loaded(driver, prev_first_url):
    """Ждёт смены первой ссылки в выдаче (AJAX-подгрузка страницы)."""
    for _ in range(15):
        time.sleep(settings.DELAY_CLICK)
        try:
            if _first_item_url(driver) != prev_first_url:
                return
        except (NoSuchElementException, StaleElementReferenceException):
            pass


def collect_links(driver) -> list:
    """Листает страницы выдачи и собирает организации."""
    orgs, seen = [], set()
    for page in range(1, settings.MAX_PAGES + 1):
        close_paywall(driver)
        for el in driver.find_elements(By.CSS_SELECTOR, '.list-element'):
            rec = parse_list_element(el)
            if rec and rec.url not in seen:
                seen.add(rec.url)
                rec.city = detect_city(rec.address, settings.CITIES)
                orgs.append(rec)

        prev_first_url = _first_item_url(driver)

        # стрелка "следующая страница", иначе номер следующей страницы
        nxt = [e for e in driver.find_elements(
                By.CSS_SELECTOR, '.nav-arrow.nav-next, .fakelink.nav-next')
               if e.is_displayed()]
        if not nxt:
            nxt = [e for e in driver.find_elements(
                    By.CSS_SELECTOR, f'.to-page[data-target="{page + 1}"]')
                   if e.is_displayed()]
        if not nxt:
            # может мешать попап тарифа — закрываем и проверяем ещё раз
            if close_paywall(driver):
                nxt = [e for e in driver.find_elements(
                        By.CSS_SELECTOR, '.nav-arrow.nav-next')
                       if e.is_displayed()]
            if not nxt:
                print(f'Страница {page} последняя — выдача закончилась')
                break
        try:
            jclick(driver, nxt[0])
        except StaleElementReferenceException:
            continue

        _wait_page_loaded(driver, prev_first_url)
        close_paywall(driver)
        # попап тарифа = лимит бесплатной выдачи; если страница
        # не сменилась — собрано всё, что доступно, идём в карточки
        if _first_item_url(driver) == prev_first_url:
            print('  выдача ограничена тарифом — переходим к собранному')
            break
        if page % 5 == 0:
            print(f'  страница {page}, собрано организаций: {len(orgs)}')
    print(f'Всего собрано из списка: {len(orgs)}')

    settings.OUTPUT_DIR.mkdir(exist_ok=True)
    with open(settings.LINKS_FILE, 'w', encoding='utf-8') as f:
        for o in orgs:
            f.write(o.url + '\n')
    return orgs
