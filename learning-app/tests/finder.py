"""The magnifier at the top (hb-suche, menue.js), for the tests: find(page, words) → text of the list; HIT = one hit"""
FIELD, LIST, HIT = '.hb-suchblatt input', '.hb-funde', '.hb-fund'
def find(pg, words):
    if not pg.is_visible(FIELD): pg.click('.hb-lupe')
    pg.fill(FIELD, words); pg.wait_for_function("w=>document.querySelector('.hb-suchblatt input').dataset.frage===w", arg=words)
    return pg.inner_text(LIST)
