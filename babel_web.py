#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import hashlib
import os
import random
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

class BabylonLibrary:
    ALPHABET = list("абвгдежзийклмнопрстуфхцчшщъыьэюяё ,.")
    CHAR_TO_IDX = {ch: i for i, ch in enumerate(ALPHABET)}
    PAGE_LEN = 3200

    @staticmethod
    def _seed_from_coords(hex_val: int, wall: int, shelf: int, book: int, page: int) -> int:
        coord_str = f"{hex_val}:{wall}:{shelf}:{book}:{page}"
        h = hashlib.sha256(coord_str.encode('utf-8')).digest()
        return int.from_bytes(h[:8], 'big')

    @classmethod
    def get_page(cls, hex_val: int, wall: int, shelf: int, book: int, page: int,
                 forced_prefix: str = None) -> str:
        seed = cls._seed_from_coords(hex_val, wall, shelf, book, page)
        rng = random.Random(seed)
        if forced_prefix is not None:
            for ch in forced_prefix:
                if ch not in cls.CHAR_TO_IDX:
                    raise ValueError(f"Недопустимый символ '{ch}'")
            if len(forced_prefix) > cls.PAGE_LEN:
                raise ValueError("Префикс длиннее страницы")
            suffix_len = cls.PAGE_LEN - len(forced_prefix)
            suffix = ''.join(rng.choice(cls.ALPHABET) for _ in range(suffix_len))
            return forced_prefix + suffix
        else:
            return ''.join(rng.choice(cls.ALPHABET) for _ in range(cls.PAGE_LEN))

    @classmethod
    def find_coordinates(cls, text: str):
        text = text.lower()
        for ch in text:
            if ch not in cls.CHAR_TO_IDX:
                raise ValueError(f"Недопустимый символ '{ch}'")
        h = hashlib.sha256(text.encode('utf-8')).digest()
        parts = [int.from_bytes(h[i*8:(i+1)*8], 'big') for i in range(4)]
        hex_val, wall, shelf, book = parts[0], parts[1], parts[2], parts[3]
        page = 0
        return hex_val, wall, shelf, book, page

lib = BabylonLibrary

@app.route('/')
def index():
    hex_val = random.randint(0, 2**32)
    wall    = random.randint(0, 2**32)
    shelf   = random.randint(0, 2**32)
    book    = random.randint(0, 2**32)
    page    = 0
    return redirect(url_for('page', hex=hex_val, wall=wall, shelf=shelf, book=book, page=page))

@app.route('/page')
def page():
    hex = request.args.get('hex', type=int)
    wall = request.args.get('wall', type=int)
    shelf = request.args.get('shelf', type=int)
    book = request.args.get('book', type=int)
    page = request.args.get('page', type=int)
    prefix = request.args.get('prefix', default=None, type=str)
    if None in (hex, wall, shelf, book, page):
        return redirect(url_for('index'))
    try:
        page_text = lib.get_page(hex, wall, shelf, book, page, forced_prefix=prefix)
        lines = [page_text[i:i+80] for i in range(0, min(len(page_text), 3200), 80)]
        return render_template('babel.html',
                               hex=hex, wall=wall, shelf=shelf, book=book, page=page,
                               lines=lines[:40], prefix=prefix)
    except ValueError as e:
        return f"Ошибка: {e}", 400

@app.route('/search', methods=['POST'])
def search():
    phrase = request.form.get('phrase', '').strip().lower()
    if not phrase:
        return redirect(url_for('index'))
    try:
        hex_val, wall, shelf, book, page = lib.find_coordinates(phrase)
        return redirect(url_for('page', hex=hex_val, wall=wall, shelf=shelf, book=book, page=page, prefix=phrase))
    except ValueError as e:
        return f"Ошибка: {e}", 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))