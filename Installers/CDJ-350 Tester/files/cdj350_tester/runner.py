"""Run the checks on a deck and write down the results."""
import datetime
import os

from .checks import checks
from .signal import Trace

MARK = {True: 'PASS', False: 'FAIL', None: 'SKIPPED'}


def run(deck, firmware, matcher, say=print, skip=lambda: False, again=lambda check, text: False):
    """[(check name, True/False/None, measurement)]. skip() is polled so a
    person can move on without waiting. again(check, text) decides whether a
    failed check is done once more, since a person can press the wrong button."""
    trace, results = Trace(matcher), []
    trace.feed(deck.audio())
    todo = checks()
    while todo:
        check = todo.pop(0)
        # Later Experimental builds have the same functions as the first.
        if firmware.split('-')[0] not in check.firmwares:
            continue
        if deck.name == 'real deck':
            say('\n' + check.ask)
        try:
            began = trace.length
            deck.press(check.press)
            ok, text = None, 'nothing heard'
            waited = 0
            # A loop that is already running is judged from its own start.
            view_from = began if check.press else max(0, began - 6)
            while waited < (check.patience if deck.name == 'real deck' else min(check.patience, 25)):
                deck.wait(1)
                waited += 1
                trace.feed(deck.audio())
                ok, text = check.judge(trace.since(view_from))
                if ok is not None:
                    break
                if skip():
                    text = 'skipped by you; ' + text
                    break
            else:
                ok = False
        except RuntimeError as error:
            ok, text = False, str(error)
        if ok is False and again(check, text):
            todo.insert(0, check)
            continue
        results.append((check.name, ok, text))
        say('  %-8s %-24s %s' % (MARK[ok], check.name, text))
    return results


def report(folder, title, results, note=''):
    os.makedirs(folder, exist_ok=True)
    now = datetime.datetime.now()
    path = os.path.join(folder, '%s %s.md' % (now.strftime('%Y-%m-%d %H%M'), title))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('# %s\n\n%s\n\n' % (title, now.strftime('%d %B %Y, %H:%M')))
        if note:
            f.write(note + '\n\n')
        f.write('| Check | Result | Measured |\n| --- | --- | --- |\n')
        for name, ok, text in results:
            f.write('| %s | %s | %s |\n' % (name, MARK[ok], text))
    return path
