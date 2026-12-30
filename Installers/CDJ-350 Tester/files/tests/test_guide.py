"""The guide's judging and its safeguards, without a deck."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from cdj350_tester import guide, signal as s, sticks

M, X = s.Matcher(), s.make()


class Tape:
    """A deck that is only a recording, handed over a second at a time."""
    name = 'real deck'

    def __init__(self, x):
        rng = np.random.default_rng(2)
        self.x, self.at = -0.3 * x + rng.normal(0, 0.002, len(x)), 0

    def wait(self, seconds):
        self.at += int(seconds * 44100)

    def audio(self):
        return self.x[self.at - 44100:self.at].astype('f4')

    def close(self):
        pass


def track(a, b):
    return X[int(a * 44100):int(b * 44100)].copy()


def listen(x, seconds=40):
    return guide.play_through(Tape(np.concatenate([x, np.zeros(44100 * 20)])), M, seconds, wait=20)


def test_clean_playing_passes():
    ok, text = listen(np.concatenate([np.zeros(int(7.3 * 44100)), track(0, 60)]))
    assert ok, text


@pytest.mark.parametrize('length', [0.012, 0.05, 0.4])
def test_a_dropout_is_found(length):
    x = track(0, 60)
    x[20 * 44100:20 * 44100 + int(length * 44100)] = 0
    assert listen(x)[0] is False


@pytest.mark.parametrize('skip', [-0.1, 0.05, 2])
def test_a_skip_is_found(skip):
    assert listen(np.concatenate([track(0, 22.4), track(22.4 + skip, 60)]))[0] is False


def test_a_wrong_input_level_is_not_judged():
    assert 'quiet' in listen(track(0, 60) * 0.001)[1] or not listen(track(0, 60) * 0.001)[0]
    loud = np.clip(track(0, 60) * 40, -1, 1) / 0.3
    assert 'loud' in guide.play_through(Tape(np.clip(loud, -3.4, 3.4)), M, 40, wait=20)[1]


def test_stopping_early_and_silence_fail():
    assert listen(track(0, 25))[0] is False
    assert listen(np.zeros(44100))[0] is False


class Hands(guide.Person):
    """Answers from a script; nothing is asked and no deck is there."""
    simulated = True

    def __init__(self, **answers):
        super().__init__()
        self.answers, self.done = answers, []

    def say(self, text): self.done.append(text)
    def do(self, action, text): self.done.append(action)
    def settle(self): pass
    def count(self, action, seconds, text): self.done.append('count')
    def see(self, what, question): return self.answers.get(what, True)
    def version(self): return self.answers.get('version', '1.14')
    def stick(self, role, build): self.done.append('stick ' + build)


def make(tmp_path, passed=(), **answers):
    g = guide.Guide(Hands(**answers), str(tmp_path))
    g.state['passed'] = list(passed)
    g.sound = lambda build: None
    return g


def test_nothing_is_installed_before_the_baseline(tmp_path):
    g = make(tmp_path)
    assert g.run() and 'install' not in g.h.done and g.state['passed'] == ['baseline']


def test_a_deck_that_is_needed_gets_no_mod(tmp_path):
    g = make(tmp_path, ['baseline'], spare=False)
    assert not g.run() and not [d for d in g.h.done if d in ('install', 'stick candidate')]


def test_way_back_stick_comes_first(tmp_path):
    g = make(tmp_path, ['baseline'])
    g.run()
    assert [d for d in g.h.done if d.startswith('stick')][:2] == ['stick stock', 'stick candidate']


def test_wrong_version_and_no_start_stop(tmp_path):
    for answers in ({'version': '1.10'}, {'normal': False}, {'complete': False}):
        g = make(tmp_path, ['baseline'], **answers)
        assert not g.run() and g.state['passed'] == ['baseline'] and 'STOP' in g.h.done[-1]


def test_a_failed_guard_blocks_everything(tmp_path):
    g = make(tmp_path, ['baseline', 'candidate'], version='0.24', **{'E-7024': False})
    assert not g.run() and g.state['blocked']
    again = guide.Guide(Hands(), str(tmp_path))
    assert not again.run() and not again.h.done


def test_a_mod_left_from_last_time_goes_first(tmp_path):
    g = make(tmp_path, ['baseline'])
    g.state['deck'] = 'candidate-0.14'
    g.run()
    done = [d for d in g.h.done if d in ('install', 'recover') or d.startswith('stick')]
    assert done[:4] == ['stick stock', 'recover', 'stick candidate', 'install']


def test_an_unfinished_update_is_asked_about(tmp_path):
    g = make(tmp_path, ['baseline'], complete=False)
    g.run()
    again = guide.Guide(Hands(settled=False), str(tmp_path))
    assert again.state['deck'].endswith('(installing)') and not again.run() and not again.h.done


def test_a_stick_with_other_files_is_left_alone(tmp_path):
    (tmp_path / 'song.mp3').write_text('x')
    with pytest.raises(RuntimeError):
        sticks.write(str(tmp_path), guide.SECOND, guide.path_of('stock'), guide.B['stock'].sha)
    assert os.listdir(tmp_path) == ['song.mp3']


def test_only_the_known_firmware_is_written(tmp_path):
    with pytest.raises(RuntimeError):
        sticks.write(str(tmp_path), guide.SECOND, guide.path_of('stock'), guide.B['guard'].sha)
    assert not os.listdir(tmp_path)
    sticks.write(str(tmp_path), guide.SECOND, guide.path_of('guard'), guide.B['guard'].sha)
    assert sticks.ours(str(tmp_path), guide.SECOND) and not sticks.ours(str(tmp_path), guide.BACK)


def test_every_firmware_is_the_known_one():
    assert all(sticks.sha(guide.path_of(k)) == b.sha for k, b in guide.B.items())


def full(tmp_path, number, **answers):
    """Every stage, listening by ear, on a deck that shows what was installed last."""
    g = guide.Guide(Hands(**answers), str(tmp_path))
    g.sticks(number)
    shown = {'now': '1.14'}
    install = g.install
    def installing(build, recover=False):
        install(build, recover)
        shown['now'] = guide.B[build].label
    g.install = installing
    g.h.version = lambda: shown['now']
    return g, all(g.run() for _ in guide.STAGES)


def test_all_stages_by_ear_with_one_or_two_sticks(tmp_path):
    for number in (1, 2):
        g, ok = full(tmp_path / str(number), number)
        assert ok and len(g.state['passed']) == 4
        written = [d for d in g.h.done if d.startswith('stick ')]
        # One stick must hold 1.14 again before every way back, and at the end.
        if number == 1:
            assert written == ['stick ' + b for b in ('stock', 'candidate', 'stock', 'guard', 'stock', 'standard', 'stock')]


def test_a_bad_sound_stops_the_stage(tmp_path):
    g, ok = full(tmp_path, 1, again=False, Tempo=False)
    assert not ok and not g.state['passed'] and 'install' not in g.h.done


def test_a_skipped_candidate_is_noticed(tmp_path):
    g = make(tmp_path, ['baseline'], version='1.14')
    assert not g.run() and 'not written' in g.h.done[-1]


def test_only_standard_is_asked_about_its_own_features():
    names = [n for n, _ in guide.by_ear('candidate')]
    assert 'FLAC' not in names and 'FLAC' in [n for n, _ in guide.by_ear('standard')]


def test_a_prepared_stick_is_not_written_again(tmp_path):
    s = guide.B['stock'].sha
    sticks.write(str(tmp_path), guide.BACK, guide.path_of('stock'), s)
    assert not sticks.ready(str(tmp_path), guide.BACK, s)      # no test tracks yet
    (tmp_path / 'PIONEER').mkdir()
    (tmp_path / 'OTHER VERSIONS').mkdir()
    assert sticks.ready(str(tmp_path), guide.BACK, s) and not sticks.ready(str(tmp_path), guide.SECOND, s)
    assert not sticks.ready(str(tmp_path), guide.BACK, guide.B['guard'].sha)
