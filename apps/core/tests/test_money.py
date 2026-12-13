import pytest

from apps.core.money import format_bdt, percent_of, taka_to_paisa


@pytest.mark.parametrize(("paisa", "lang", "expected"), [
    (0, "en", "৳0"),
    (200_000, "en", "৳2,000"),
    (12_345_678_900, "en", "৳12,34,56,789"),
    (150, "en", "৳1.50"),
    (200_000, "bn", "৳২,০০০"),
    (-72_000, "en", "-৳720"),
])
def test_format_bdt(paisa, lang, expected):
    assert format_bdt(paisa, lang) == expected


def test_taka_to_paisa_is_exact():
    assert taka_to_paisa("19.99") == 1999
    assert taka_to_paisa(2000) == 200_000


def test_cod_example_from_specification():
    """৳2,000 dress, 30% advance, ৳120 delivery -> ৳720 upfront, ৳1,400 on delivery."""
    dress, delivery = taka_to_paisa(2000), taka_to_paisa(120)
    advance = percent_of(dress, 30)
    upfront = advance + delivery
    assert upfront == taka_to_paisa(720)
    assert dress - advance == taka_to_paisa(1400)
