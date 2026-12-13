# Adapted under MIT. See THIRD_PARTY_NOTICES.md.
"""Lidl Plus country table (offline fallback + locale helpers)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Country:
    """A Lidl Plus country supported by the European mobile backend."""

    code: str
    name: str
    languages: tuple[str, ...]
    currency: str
    time_zone: str

    @property
    def default_language(self) -> str:
        return self.languages[0] if self.languages else "en"

    def locale(self, language: str | None = None) -> str:
        """Return OAuth/API language tag, e.g. pl-PL."""
        lang = (language or self.default_language).strip()
        if not lang:
            lang = "en"
        if "-" in lang:
            return lang
        return f"{lang}-{self.code}"


_COUNTRIES: tuple[Country, ...] = (
    Country("AT", "Austria", ("de",), "EUR", "Europe/Vienna"),
    Country("BE", "Belgium", ("nl", "fr", "de"), "EUR", "Europe/Brussels"),
    Country("BG", "Bulgaria", ("bg",), "BGN", "Europe/Sofia"),
    Country("CH", "Switzerland", ("de", "fr", "it"), "CHF", "Europe/Zurich"),
    Country("CY", "Cyprus", ("el", "en"), "EUR", "Asia/Nicosia"),
    Country("CZ", "Czechia", ("cs",), "CZK", "Europe/Prague"),
    Country("DE", "Germany", ("de",), "EUR", "Europe/Berlin"),
    Country("DK", "Denmark", ("da",), "DKK", "Europe/Copenhagen"),
    Country("EE", "Estonia", ("et",), "EUR", "Europe/Tallinn"),
    Country("ES", "Spain", ("es",), "EUR", "Europe/Madrid"),
    Country("FI", "Finland", ("fi",), "EUR", "Europe/Helsinki"),
    Country("FR", "France", ("fr",), "EUR", "Europe/Paris"),
    Country("GB", "United Kingdom", ("en",), "GBP", "Europe/London"),
    Country("GR", "Greece", ("el",), "EUR", "Europe/Athens"),
    Country("HR", "Croatia", ("hr",), "EUR", "Europe/Zagreb"),
    Country("HU", "Hungary", ("hu",), "HUF", "Europe/Budapest"),
    Country("IE", "Ireland", ("en",), "EUR", "Europe/Dublin"),
    Country("IT", "Italy", ("it",), "EUR", "Europe/Rome"),
    Country("LT", "Lithuania", ("lt",), "EUR", "Europe/Vilnius"),
    Country("LU", "Luxembourg", ("fr", "de"), "EUR", "Europe/Luxembourg"),
    Country("LV", "Latvia", ("lv",), "EUR", "Europe/Riga"),
    Country("MT", "Malta", ("en", "mt"), "EUR", "Europe/Malta"),
    Country("NL", "Netherlands", ("nl",), "EUR", "Europe/Amsterdam"),
    Country("PL", "Poland", ("pl",), "PLN", "Europe/Warsaw"),
    Country("PT", "Portugal", ("pt",), "EUR", "Europe/Lisbon"),
    Country("RO", "Romania", ("ro",), "RON", "Europe/Bucharest"),
    Country("RS", "Serbia", ("sr",), "RSD", "Europe/Belgrade"),
    Country("SE", "Sweden", ("sv",), "SEK", "Europe/Stockholm"),
    Country("SI", "Slovenia", ("sl",), "EUR", "Europe/Ljubljana"),
    Country("SK", "Slovakia", ("sk",), "EUR", "Europe/Bratislava"),
)
COUNTRIES: dict[str, Country] = {country.code: country for country in _COUNTRIES}
