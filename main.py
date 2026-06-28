#!/usr/bin/env python3
import sys
import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(PROJECT_DIR, 'venv')
VENV_PYTHON = os.path.join(PROJECT_DIR, 'venv', 'bin', 'python')

if os.path.exists(VENV_PYTHON) and os.path.abspath(sys.prefix) != os.path.abspath(VENV_DIR):
    os.execv(VENV_PYTHON, [VENV_PYTHON, __file__, *sys.argv[1:]])

sys.path.insert(0, PROJECT_DIR)

from clipmaster.main import main

if __name__ == '__main__':
    main()
