import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

def parse_mingkh_novosibirsk():
    """
    Парсинг информации об управляющих компаниях Новосибирска с сайта mingkh.ru
    """
    
    # Настройка драйвера
    options = webdriver.ChromeOptions()
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    # Инициализация драйвера
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    # Список для хранения данных
    organizations = []
    
    try:
        # Открываем страницу
        print("Открываю страницу...")
        driver.get("https://mingkh.ru/novosibirskaya-oblast/novosibirsk/")
        driver.maximize_window()
        
        # Ждем появления капчи или основного контента
        time.sleep(2)
        
        # Проверяем наличие капчи
        try:
            captcha = driver.find_element(By.XPATH, "//*[contains(text(), 'робот') or contains(text(), 'капчу')]")
            if captcha:
                print("\n" + "="*50)
                print("ОБНАРУЖЕНА КАПЧА!")
                print("Пожалуйста, решите её вручную в открывшемся окне браузера.")
                print("="*50 + "\n")
                
                # Ждем, пока пользователь решит капчу и нажмет Enter
                input("После решения капчи и загрузки страницы нажмите Enter...")
        except NoSuchElementException:
            print("Капча не обнаружена, продолжаем...")
        
        # Ждем загрузки основного контента
        wait = WebDriverWait(driver, 10)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        
        print("Начинаю сбор ссылок на организации...")
        
        # Находим все ссылки на организации
        # На mingkh.ru организации обычно находятся в таблице или списке
        org_links = []
        
        # Пробуем разные селекторы для поиска ссылок
        selectors = [
            "a[href*='/uk/']",
            "a[href*='/novosibirsk/']",
            "td a",  # ссылки в таблицах
            ".org-list a",
            "table a"
        ]
        
        for selector in selectors:
            links = driver.find_elements(By.CSS_SELECTOR, selector)
            for link in links:
                href = link.get_attribute('href')
                if href and ('/uk/' in href or '/novosibirsk/' in href) and href not in org_links:
                    # Фильтруем, чтобы не собирать дубли и лишние ссылки
                    if not any(x in href for x in ['#', 'javascript', 'main']):
                        org_links.append(href)
                        print(f"Найдена ссылка: {href}")
            
            if org_links:
                print(f"Найдено {len(org_links)} организаций по селектору: {selector}")
                break
        
        if not org_links:
            print("Не удалось найти ссылки на организации. Сохраняю HTML для анализа...")
            with open('page_source.html', 'w', encoding='utf-8') as f:
                f.write(driver.page_source)
            print("HTML сохранен в файл page_source.html для ручного анализа")
            
            # Пробуем собрать данные прямо с текущей страницы
            print("Пробую собрать данные с текущей страницы...")
            elements = driver.find_elements(By.CSS_SELECTOR, "tr, .org-item, .company-card")
            for el in elements[:10]:  # Ограничим для теста
                print(el.text[:100])
        
        print(f"\nНайдено организаций на первой странице: {len(org_links)}")
        
        # Ищем пагинацию и собираем все страницы
        all_org_links = org_links.copy()
        page_num = 2
        
        while True:
            print(f"\nПроверяю страницу {page_num}...")
            
            # Ищем ссылку на следующую страницу
            try:
                # Пробуем разные селекторы для пагинации
                pagination_selectors = [
                    f"a[href*='page={page_num}']",
                    f"a[href*='p={page_num}']", 
                    f"a[href*='PAGEN_1={page_num}']",  # Битрикс
                    f".pagination a:nth-child({page_num + 1})",
                    f".pager a:nth-child({page_num + 1})",
                    f"a[title*='страница {page_num}']",
                    f"a[title*='page {page_num}']",
                    f".page-nav a:nth-child({page_num + 1})",
                    f".pages a:nth-child({page_num + 1})"
                ]
                
                next_page_link = None
                for selector in pagination_selectors:
                    try:
                        next_page_link = driver.find_element(By.CSS_SELECTOR, selector)
                        if next_page_link:
                            break
                    except:
                        continue
                
                if not next_page_link:
                    # Пробуем найти ссылку по тексту номера страницы
                    try:
                        next_page_link = driver.find_element(By.XPATH, f"//a[text()='{page_num}']")
                    except:
                        pass
                
                if not next_page_link:
                    print(f"Страница {page_num} не найдена, завершаю пагинацию")
                    break
                
                # Переходим на следующую страницу
                print(f"Перехожу на страницу {page_num}...")
                driver.get(next_page_link.get_attribute('href'))
                time.sleep(3)
                
                # Собираем ссылки с новой страницы
                page_org_links = []
                for selector in selectors:
                    links = driver.find_elements(By.CSS_SELECTOR, selector)
                    for link in links:
                        href = link.get_attribute('href')
                        if href and ('/uk/' in href or '/novosibirsk/' in href) and href not in all_org_links:
                            if not any(x in href for x in ['#', 'javascript', 'main']):
                                all_org_links.append(href)
                                page_org_links.append(href)
                
                if page_org_links:
                    print(f"Найдено {len(page_org_links)} организаций на странице {page_num}")
                else:
                    print(f"На странице {page_num} не найдено новых организаций")
                    break
                
                page_num += 1
                
                # Ограничение для безопасности, чтобы не уйти в бесконечность
                if page_num > 50:
                    print("Достигнут лимит страниц (50), завершаю")
                    break
                    
            except Exception as e:
                print(f"Ошибка при переходе на страницу {page_num}: {str(e)}")
                break
        
        print(f"\nВсего найдено организаций на всех страницах: {len(all_org_links)}")
        
        # Собираем данные по каждой организации
        for i, url in enumerate(all_org_links, 1):
            print(f"\nОбработка {i}/{len(all_org_links)}: {url}")
            
            try:
                # Открываем страницу организации
                driver.get(url)
                time.sleep(2)  # Ждем загрузки
                
                org_data = {
                    'Название': '-',
                    'Адрес': '-',
                    'Email': '-',
                    'Сайт': url,
                    'Телефон': '-',
                    'Руководитель': '-'
                }
                
                # Парсим название
                try:
                    name_selectors = ['h1', '.org-name', '.company-name', 'h2']
                    for sel in name_selectors:
                        name = driver.find_elements(By.CSS_SELECTOR, sel)
                        if name and name[0].text.strip():
                            org_data['Название'] = name[0].text.strip()
                            break
                except:
                    pass
                
                # Парсим адрес
                try:
                    address_selectors = [
                        "//*[contains(text(), 'Адрес')]/following-sibling::*",
                        "//*[contains(text(), 'адрес')]/following-sibling::*",
                        ".address",
                        ".org-address"
                    ]
                    for sel in address_selectors:
                        if sel.startswith('//'):  # XPath
                            addr = driver.find_elements(By.XPATH, sel)
                        else:  # CSS
                            addr = driver.find_elements(By.CSS_SELECTOR, sel)
                        
                        if addr:
                            text = addr[0].text.strip()
                            # Убираем " на карте" если есть
                            text = text.replace(' на карте', '').strip()
                            if text and len(text) > 5:
                                org_data['Адрес'] = text
                                break
                except:
                    pass
                
                # Парсим email
                try:
                    email_selectors = [
                        "//*[contains(text(), 'E-mail')]/following-sibling::*",
                        "//*[contains(text(), 'Email')]/following-sibling::*",
                        "//*[contains(text(), 'E-mail')]/following::a",
                        "a[href^='mailto:']"
                    ]
                    for sel in email_selectors:
                        if sel.startswith('//'):
                            email_elem = driver.find_elements(By.XPATH, sel)
                        else:
                            email_elem = driver.find_elements(By.CSS_SELECTOR, sel)
                        
                        if email_elem:
                            if 'mailto:' in sel:
                                org_data['Email'] = email_elem[0].get_attribute('href').replace('mailto:', '')
                            else:
                                text = email_elem[0].text.strip()
                                if text and '@' in text:
                                    org_data['Email'] = text
                                    break
                except:
                    # Пробуем найти email в тексте
                    page_text = driver.page_source
                    import re
                    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
                    emails = re.findall(email_pattern, page_text)
                    if emails:
                        org_data['Email'] = emails[0]
                
                # Парсим телефон
                try:
                    # Сначала пробуем найти через tel: ссылки
                    try:
                        phone_links = driver.find_elements(By.CSS_SELECTOR, "a[href^='tel:']")
                        if phone_links:
                            phones = []
                            for link in phone_links:
                                phone = link.get_attribute('href').replace('tel:', '').strip()
                                if phone:
                                    phones.append(phone)
                            if phones:
                                org_data['Телефон'] = ', '.join(phones[:3])
                    except:
                        pass
                    
                    # Если не найдено, пробуем XPath селекторы
                    if org_data['Телефон'] == '-':
                        phone_selectors = [
                            "//*[contains(text(), 'Телефон (ы)')]/parent::*/following-sibling::*",
                            "//*[contains(text(), 'Телефон (ы)')]/following-sibling::*",
                            "//*[contains(text(), 'Телефон')]/parent::*/following-sibling::*",
                            "//*[contains(text(), 'Телефон')]/following-sibling::*",
                            "//*[contains(text(), 'Телефоны')]/following-sibling::*",
                            ".phone",
                            ".org-phone"
                        ]
                        for sel in phone_selectors:
                            if sel.startswith('//'):
                                phone = driver.find_elements(By.XPATH, sel)
                            else:
                                phone = driver.find_elements(By.CSS_SELECTOR, sel)
                            
                            if phone:
                                text = phone[0].text.strip()
                                if text and len(text) > 5:
                                    org_data['Телефон'] = text
                                    break
                    
                    # Если телефон не найден через селекторы, пробуем найти в тексте страницы
                    if org_data['Телефон'] == '-':
                        page_text = driver.page_source
                        import re
                        # Ищем российские номера телефонов в разных форматах
                        phone_patterns = [
                            r'(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}',
                            r'\d{3}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}',
                            r'\+7\s*\(\d{3}\)\s*\d{3}[-\s]?\d{2}[-\s]?\d{2}'
                        ]
                        for pattern in phone_patterns:
                            phones = re.findall(pattern, page_text)
                            if phones:
                                org_data['Телефон'] = ', '.join(phones[:3])
                                break
                except:
                    pass
                
                # Парсим веб-сайт
                try:
                    website_selectors = [
                        "//*[contains(text(), 'Веб-сайт')]/following-sibling::*",
                        "//*[contains(text(), 'Веб-сайт')]/following::a",
                        "//*[contains(text(), 'Сайт')]/following-sibling::*",
                        "//*[contains(text(), 'Сайт')]/following::a",
                        "a[href^='http']"
                    ]
                    for sel in website_selectors:
                        if sel.startswith('//'):
                            website_elem = driver.find_elements(By.XPATH, sel)
                        else:
                            website_elem = driver.find_elements(By.CSS_SELECTOR, sel)
                        
                        if website_elem:
                            if 'http' in sel:
                                href = website_elem[0].get_attribute('href')
                                if href and 'mingkh.ru' not in href:  # Исключаем сам сайт mingkh
                                    org_data['Сайт'] = href
                                    break
                            else:
                                text = website_elem[0].text.strip()
                                if text and ('http' in text or 'www' in text):
                                    org_data['Сайт'] = text
                                    break
                except:
                    pass
                
                # Парсим руководителя
                try:
                    director_selectors = [
                        "//*[contains(text(), 'Руководитель')]/following-sibling::*",
                        "//*[contains(text(), 'руководитель')]/following-sibling::*",
                        "//*[contains(text(), 'Директор')]/following-sibling::*",
                        ".director",
                        ".org-director"
                    ]
                    for sel in director_selectors:
                        if sel.startswith('//'):
                            director = driver.find_elements(By.XPATH, sel)
                        else:
                            director = driver.find_elements(By.CSS_SELECTOR, sel)
                        
                        if director:
                            text = director[0].text.strip()
                            if text and len(text) > 3:
                                org_data['Руководитель'] = text
                                break
                except:
                    pass
                
                organizations.append(org_data)
                print(f"✓ Название: {org_data['Название'][:50]}...")
                print(f"✓ Адрес: {org_data['Адрес']}")
                print(f"✓ Email: {org_data['Email']}")
                print(f"✓ Телефон: {org_data['Телефон']}")
                
                # Небольшая задержка между запросами
                time.sleep(1)
                
            except Exception as e:
                print(f"✗ Ошибка при обработке {url}: {str(e)}")
                continue
        
        # Сохраняем результаты
        if organizations:
            df = pd.DataFrame(organizations)
            
            # Сохраняем в Excel
            filename = f'tsj_novosibirsk_{time.strftime("%Y%m%d_%H%M%S")}.xlsx'
            df.to_excel(filename, index=False)
            print(f"\n✅ Готово! Сохранено {len(organizations)} организаций в файл {filename}")
            
            # Выводим статистику
            print("\nСтатистика по найденным данным:")
            print(f"Названий найдено: {df['Название'].ne('-').sum()}")
            print(f"Адресов найдено: {df['Адрес'].ne('-').sum()}")
            print(f"Email'ов найдено: {df['Email'].ne('-').sum()}")
            print(f"Телефонов найдено: {df['Телефон'].ne('-').sum()}")
            print(f"Руководителей найдено: {df['Руководитель'].ne('-').sum()}")
        else:
            print("\n❌ Не удалось собрать данные. Возможно, сайт изменил структуру.")
            
    except Exception as e:
        print(f"Критическая ошибка: {str(e)}")
        
    finally:
        # Закрываем браузер
        print("\nЗакрываю браузер...")
        driver.quit()

def quick_manual_parse():
    """
    Альтернативный метод: ручной сбор с сохранением
    """
    print("\n" + "="*60)
    print("АЛЬТЕРНАТИВНЫЙ МЕТОД: Ручной сбор данных")
    print("="*60)
    print("\nИнструкция:")
    print("1. Откройте браузер и перейдите на https://mingkh.ru/novosibirskaya-oblast/novosibirsk/")
    print("2. Решите капчу вручную")
    print("3. Для каждой организации:")
    print("   - Откройте карточку")
    print("   - Скопируйте название, адрес, email")
    print("4. Вставьте данные в Excel")
    print("\nИли используйте консоль браузера (F12):")
    print("""
    // Выполните в консоли на странице организации:
    let data = {
        name: document.querySelector('h1')?.innerText || 'Не найдено',
        address: document.querySelector('[class*="address"]')?.innerText || 'Не найдено',
        email: document.querySelector('a[href^="mailto:"]')?.href.replace('mailto:', '') || 'Не найдено'
    };
    console.log(JSON.stringify(data));
    """)

if __name__ == "__main__":
    print("="*60)
    print("ПАРСЕР САЙТА МИНЖКХ.РУ (г. Новосибирск)")
    print("="*60)
    
    # Запускаем парсер
    parse_mingkh_novosibirsk()
    
    # Если автоматический сбор не удался, показываем инструкцию для ручного сбора
    print("\n" + "="*60)
    print("Если автоматический сбор не сработал,")
    quick_manual_parse()