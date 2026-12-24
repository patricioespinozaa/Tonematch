import pytest

from tonematch.catalog.loader import load_catalog
from tonematch.songs.lint import block_role, lint_song
from tonematch.songs.model import read_song

GTRIN = ("ZNR", {"Detect": "GTRIN"})


def lint(sheet, *chain, channel="Clean", tempo=None, ignore=()):
    """Return the issues of a patch. A block is a name or `(name, params)`."""
    blocks = [b if isinstance(b, tuple) else (b, {}) for b in chain]
    patch = sheet["patches"][0]
    patch["chain"] = [{"block": name, "params": params} for name, params in blocks]
    patch["amp"]["channel"] = channel
    patch["lint_ignore"] = [{"rule": rule, "reason": "me gusta así"} for rule in ignore]
    if tempo:
        sheet["tempo"] = [{"from_measure": 1, "bpm": tempo}]
    song, errors = read_song(sheet)
    assert not errors
    return lint_song(song, load_catalog())


def rules(issues):
    return [i.rule for i in issues if i.level == "warning"]


@pytest.mark.parametrize(
    ("chain", "channel", "expected"),
    [
        (["MS 800"], "Drive", ["L-01"]),
        (["MS 800"], "Clean", []),
        (["NYC Muff"], "Drive", []),
        ([GTRIN, "NYC Muff"], "Clean", ["L-02"]),
        (["NYC Muff", GTRIN, "FD Spring"], "Clean", []),
        (["TS Drive", GTRIN, "MS 800"], "Clean", ["L-02"]),
        (["NYC Muff", "TapeEcho", GTRIN], "Clean", ["L-02"]),
        ([GTRIN, "NYC Muff", GTRIN], "Clean", []),
        ([GTRIN], "Clean", []),
        (["NYC Muff", "Phaser", "VinFLNGR"], "Clean", ["L-03"]),
        (["NYC Muff", "VinFLNGR"], "Clean", []),
        (["Octave", "VinFLNGR"], "Clean", []),
        (["TS Drive", ("ZNR", {"Detect": "EFXIN"})], "Clean", ["L-04"]),
        (["TS Drive", ("ZNR", {"DETCT": "gtrin"})], "Clean", []),
        (["TS Drive", "ZNR"], "Clean", ["L-04"]),
        ([("ZNR", {"Detect": "EFXIN"})], "Clean", []),
        (["NYC Muff", ("NoiseGate", {"Detect": "GTRIN"})], "Clean", []),
        (["PDL Drive", "ZNR"], "Clean", ["L-04"]),
        (["PDL Delay", GTRIN], "Clean", ["L-02"]),
        (["PDL Vibe", "Chorus"], "Clean", ["L-03"]),
        (["Comp"] * 6, "Clean", ["L-05"]),
        (["Comp"] * 5, "Clean", []),
        ([("NYC Muff", {"Sustain": 700})], "Clean", ["L-07"]),
        ([("NYC Muff", {"Sustian": 70})], "Clean", ["L-07"]),
        ([("NYC Muff", {"Sustain": 70, "SUSTN": 30})], "Clean", ["L-07"]),
        ([("FD Spring", {"Color": 0, "Mix": 12.5})], "Clean", []),
    ],
)
def test_rules(sheet, chain, channel, expected):
    assert rules(lint(sheet, *chain, channel=channel)) == expected


def test_messages_say_what_to_do(sheet):
    [two_amps] = lint(sheet, "MS 800", channel="Drive")
    assert two_amps.path == "patches[0].amp.channel"
    assert "pasa el ampli a Clean" in two_amps.message
    [detect] = lint(sheet, "TS Drive", ("ZNR", {"Detect": "EFXIN"}))
    assert "Usa GTRIN" in detect.message


def test_unknown_block_is_information_and_counts_only_for_l05(sheet):
    [issue] = lint(sheet, "Futuro", GTRIN)
    assert (issue.level, issue.path) == ("info", "patches[0].chain[0].block")
    assert "Futuro" in issue.message
    assert rules(lint(sheet, *["Futuro"] * 6)) == ["L-05"]


def test_lint_ignore_silences_the_rule(sheet):
    assert lint(sheet, "MS 800", channel="Drive", ignore=["L-01"]) == []


def test_delay_times_from_the_tempo(sheet):
    [issue] = lint(sheet, "TapeEcho", tempo=120)
    assert (issue.level, issue.rule) == ("info", "L-06")
    assert "negra 500 ms" in issue.message
    assert "corchea 250 ms" in issue.message
    assert lint(sheet, "Room", tempo=120) == []


@pytest.mark.parametrize(
    ("name", "role"), [("ZNR", "gate"), ("PDL Delay", "delay"), ("NYC Muff", "drive")]
)
def test_block_role_is_the_category_with_exceptions(name, role):
    assert block_role(load_catalog().find_effect(name)) == role
