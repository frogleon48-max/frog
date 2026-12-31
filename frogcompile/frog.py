"""Compatibility/development runner for the compiled edition's test suite."""
from pathlib import Path
import argparse
import sys

from compiler import run_source
from frog_frontend import Parser, tokenize, link_source
from frog_runtime import FrogError, program_main
from frog_help import VERSION


def main():
    parser = argparse.ArgumentParser(description='Frog Compile development runner')
    parser.add_argument('--version', action='version', version='Frog Compile ' + VERSION)
    parser.add_argument('file', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    def run():
        source = args.file.read_text(encoding='utf-8-sig')
        if args.check:
            link_source(source, args.file)
            print('语法检查通过')
        else:
            run_source(source, args.file)
    return program_main(run, args.file)


if __name__ == '__main__':
    sys.exit(main())
