# -*- coding: utf-8 -*-
"""Запуск Chrome, низкоуровневые действия и обработка капчи.

RusProfile блокирует небраузерные HTTP-клиенты (requests обрывается
на TLS-рукопожатии), поэтому работаем только через реальный Chrome.
"""

import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from . import settings


def init_driver():
    """Chrome с постоянным профилем — авторизация RusProfile
    сохраняется между запусками (вход нужен один раз)."""
    options = webdriver.ChromeOptions()
    options.add_argument('--user-data-dir=' + str(settings.PROFILE_DIR))
    options.add_argument('--profile-directory=Default')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    try:
        service = Service(ChromeDriverManager().install())
    except Exception:
        # запасной вариант — локальный драйвер рядом с проектом
        service = Service(str(settings.LOCAL_DRIVER))
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    driver.maximize_window()
    return driver


def jclick(driver, el):
    """Клик через JS — устойчив к перекрытиям и вьюпорту."""
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});", el)
    driver.execute_script("arguments[0].click();", el)


def close_paywall(driver) -> bool:
    """Закрывает попап «Подключить тариф» / «Больше контрагентов...».

    На бесплатном доступе RusProfile ограничивает выдачу и показывает
    это окно. Возвращает True, если попап был найден и закрыт.
    """
    try:
        modals = driver.find_elements(
            By.XPATH,
            "//*[contains(., 'Подключить тариф') or "
            "contains(., 'Больше контрагентов')]")
    except Exception:
        return False
    closed = False
    for m in modals:
        if not m.is_displayed():
            continue
        # крестик/кнопка закрытия внутри модалки
        for sel in ('.modal-pop-close', '.modal-close', '.vModal__close',
                    '.popup__close', '[class*="close"]', '[aria-label*="акрыт"]'):
            for btn in m.find_elements(By.CSS_SELECTOR, sel):
                if btn.is_displayed():
                    try:
                        jclick(driver, btn)
                        closed = True
                        break
                    except Exception:
                        continue
            if closed:
                break
        if closed:
            break
    if not closed:
        # запасной вариант — ESC
        try:
            driver.find_element(By.TAG_NAME, 'body').send_keys('\ue00c')
            closed = True
        except Exception:
            pass
    if closed:
        time.sleep(1)
        print('  (закрыл попап «тариф Эксперт»)')
    return closed


def check_captcha(driver):
    """Если на странице видимая капча — ждём ручного решения.

    По тексту в page_source не проверяем: слово 'captcha' встречается
    в служебных скриптах и даёт ложные срабатывания.
    """
    captcha = (driver.find_elements(
        By.CSS_SELECTOR, 'iframe[src*="smartcaptcha"], iframe[src*="captcha"], '
        '.CheckboxCaptcha, .SmartCaptcha') or
        [e for e in driver.find_elements(
            By.XPATH, "//*[contains(text(),'Вы не робот') or "
                      "contains(text(),'Подтвердите, что вы')]")
         if e.is_displayed()])
    if captcha:
        print('\n' + '=' * 55)
        print('ОБНАРУЖЕНА КАПЧА! Решите её в окне браузера.')
        print('=' * 55)
        try:
            input('После решения капчи нажмите Enter...')
        except EOFError:
            time.sleep(60)
        time.sleep(2)
