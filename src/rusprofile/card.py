# -*- coding: utf-8 -*-
"""Обход карточек организаций за телефоном и e-mail.

ВНИМАНИЕ: без тарифа «Эксперт» контакты на RusProfile замаскированы
(+7 (░░░) ░░░-░░-░░) — функция вернёт 'скрыт (тариф «Эксперт»)'.
"""

import time

from selenium.webdriver.common.by import By

from . import settings
from .browser import jclick, close_paywall
from .models import extract_contact


def parse_card(driver, rec):
    """Заходит в карточку и заполняет rec.phone / rec.email."""
    rec.phone = '-'
    rec.email = '-'
    driver.get(rec.url)
    time.sleep(settings.DELAY_CARD)
    close_paywall(driver)

    # контакты могут прятаться за кнопкой «Показать ...»
    for btn in driver.find_elements(
            By.XPATH, "//*[self::button or self::a or self::span]"
            "[contains(., 'Показать телефон') or contains(., 'Показать контакты')"
            " or contains(., 'Показать е-mail') or contains(., 'Показать email')]"):
        try:
            jclick(driver, btn)
            time.sleep(1.5)
        except Exception:
            pass

    phones = [a.get_attribute('href').replace('tel:', '').strip()
              for a in driver.find_elements(By.CSS_SELECTOR, 'a[href^="tel:"]')]
    phones = [p for p in phones if p]
    if phones:
        rec.phone = ', '.join(dict.fromkeys(phones))
    else:
        rec.phone = extract_contact(
            el.text for el in driver.find_elements(
                By.CSS_SELECTOR,
                '#contacts-row .company-info__contact.phone .company-info__contact'))

    emails = [a.get_attribute('href').replace('mailto:', '').strip()
              for a in driver.find_elements(By.CSS_SELECTOR, 'a[href^="mailto:"]')]
    emails = [e for e in emails if '@' in e]
    if emails:
        rec.email = ', '.join(dict.fromkeys(emails))
    else:
        rec.email = extract_contact(
            el.text for el in driver.find_elements(
                By.CSS_SELECTOR,
                '#contacts-row .company-info__contact.email .company-info__contact'))
