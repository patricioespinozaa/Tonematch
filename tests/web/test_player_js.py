"""Tests of `web/static/js/player.js` (F0008) with a fake audio context and a manual clock."""

import pytest

SETUP = """
const started = [];
let clock = 0;
const volumes = [];
globalThis.AudioContext = class {
  get currentTime() { return clock; }
  resume() {}
  createGain() {
    const gain = {
      value: null,
      setValueAtTime() {}, cancelScheduledValues() {},
      linearRampToValueAtTime(v) { this.value = v; },
      setTargetAtTime(v) { this.value = v; },
    };
    volumes.push(gain);
    return { gain, connect: (to) => to };
  }
  createBufferSource() {
    return {
      connect: (to) => to, stop() {},
      start(when, from) { started.push([this.buffer, Math.round(from * 10) / 10]); },
    };
  }
};
const track = (buffer, start, end, gain = 1) =>
  ({ buffer, range: { start, end, length: end - start }, gain });
const p = new m.RangePlayer(() => {});
p.setTrack("mine", track("A", 2, 12));
"""


@pytest.fixture
def play(run_js):
    return lambda steps, result: run_js("player.js", result, SETUP + steps)


def test_switching_keeps_the_place_in_the_passage(play):
    steps = """p.setTrack("ref", track("B", 30, 40)); p.play(); clock = 3; p.switchTo("ref");"""
    assert play(steps, "started") == [["A", 2], ["B", 33]]


def test_switching_to_a_shorter_range_starts_it_again(play):
    steps = """p.setTrack("ref", track("B", 30, 36)); p.play(); clock = 8; p.switchTo("ref");"""
    assert play(steps, "started")[-1] == ["B", 30]


def test_the_range_repeats_only_with_loop(play):
    assert play("p.play(); clock = 13;", "p.position") == 3
    assert play("p.setLoop(false); p.play(); clock = 13;", "p.position") == 10


def test_switching_to_a_side_that_is_still_loading_waits_for_it(play):
    steps = """
    p.play(); clock = 3; p.switchTo("ref"); const waiting = p.playing;
    clock = 9; p.setTrack("ref", track("B", 30, 40));
    """
    assert play(steps, "[waiting, started]") == [True, [["A", 2], ["B", 33]]]


def test_pausing_cancels_the_wait(play):
    steps = """
    p.play(); p.switchTo("ref"); p.pause(); p.setTrack("ref", track("B", 30, 40));
    """
    assert play(steps, "[p.playing, started.length]") == [False, 1]


def test_changing_the_range_keeps_the_second_and_the_volume(play):
    steps = """p.play(); clock = 4; p.setTrack("mine", track("A", 5, 12, 0.3));"""
    assert play(steps, "[started.at(-1), volumes.at(-1).value]") == [["A", 6], 0.3]


def test_gain_changes_while_it_sounds(play):
    assert play("""p.play(); p.setGain("mine", 0.5);""", "volumes.at(-1).value") == 0.5


def test_stop_goes_back_to_the_start(play):
    assert play("p.play(); clock = 4; p.stop();", "[p.playing, p.position]") == [False, 0]
