"""Ponto de entrada local usado pelas skills do SPA Support."""

import sys

sys.dont_write_bytecode = True

from robo.cli import main


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdin.reconfigure(encoding='utf-8-sig')
    raise SystemExit(main())
