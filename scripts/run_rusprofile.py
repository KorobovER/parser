# -*- coding: utf-8 -*-
"""Точка входа парсера RusProfile.

Запуск:  venv\\Scripts\\python.exe scripts\\run_rusprofile.py
Настройки: src/rusprofile/settings.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from rusprofile.pipeline import main

if __name__ == '__main__':
    main()
