# SPDX-License-Identifier: GPL-3.0-or-later
"""The profiles that sign an app's printouts, as Meridiana's report profiles (app/report/reports.py and the «Report»
section of its settings, 5e3c9907): who signs (name and title, professional register), the firm, its address and
contacts, the accent colour and the logo. They live in the person's settings, not in the documents; one of them, or
none, signs by default; the Export phase may choose another for a document. The page of the settings that edits them
is SignatureProfiles.qml (Meridiana's SettingsRecords.qml, its profiles' half).

The app gives `load()` -> {"profiles": [...], "default": name}, `save(that)`, and the words: the fields' labels and
hints, the page's texts (`text`: addProfile, remove, choose, noLogo, logo, logoFilter, nobody, byDefault,
defaultProfile, uniqueName, colour, chooseProfile, logoProblem, newProfile, mine)."""
from __future__ import annotations

import copy
import re
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot

from . import report_table

PROFILE_KEYS = ("name", "signer", "register", "firm", "address", "phone", "email", "web", "logo", "accent")
FIELDS = ("name", "signer", "register", "firm", "address", "phone", "email", "web", "accent", "logo")
TYPING_MS = 600                 # a field written is kept after this quiet, or when it loses the focus


def clean_profile(raw) -> dict | None:
    """A profile as the settings keep it: the known keys, as text; None for what is not a profile."""
    if not isinstance(raw, dict) or not str(raw.get("name") or "").strip():
        return None
    return {key: str(raw.get(key) or "").strip() for key in PROFILE_KEYS}


def accent_of(profile: dict | None) -> str:
    """The profile's accent («#1c6e8c» or «1c6e8c»), "" when it has none: the page's own accent then."""
    raw = str((profile or {}).get("accent") or "").strip().lstrip("#")
    return f"#{raw.lower()}" if re.fullmatch(r"[0-9a-fA-F]{6}", raw) else ""


def furniture_fields(profile: dict | None) -> dict:
    """What a profile puts on the pages, as Meridiana's report (report/compose.py): at the foot, at the left, the
    firm (or who signs) and, under it, who signs with the register (or the contacts); at the right, under «page n of
    N», the contacts when the left has no room for them; the accent of the head's rule; the logo's bytes (empty when
    the file is gone or is not an image)."""
    profile = profile or {}
    firm = profile.get("firm") or profile.get("signer") or ""
    second = " · ".join(x for x in (profile.get("signer") if profile.get("firm") else "", profile.get("register"))
                             if x)
    contacts = " · ".join(x for x in (profile.get(k) for k in ("phone", "email", "web")) if x)
    logo = b""
    if profile.get("logo"):
        try:
            data = Path(profile["logo"]).read_bytes()
        except OSError:
            data = b""
        logo = data if report_table.logo_usable(data) else b""
    return {"foot_left": firm, "foot_left2": second or contacts, "foot_right2": contacts if second else "",
            "accent": accent_of(profile), "logo": logo}


class Signature(QObject):
    """The profiles for the settings' page (SignatureProfiles.qml), the Export phase's «Signed by» and the outputs."""

    changed = Signal()
    failed = Signal(str)

    def __init__(self, load, save, labels, hints, text, parent=None):
        super().__init__(parent)
        self._save, self._labels, self._hints, self._text = save, dict(labels), dict(hints), dict(text)
        saved = load() or {}
        self._profiles = [p for p in (clean_profile(x) for x in saved.get("profiles", [])) if p]
        names = [p["name"] for p in self._profiles]
        self._default = saved.get("default") if saved.get("default") in names else ""
        self._pending = None
        self._typing = QTimer(self)
        self._typing.setSingleShot(True)
        self._typing.setInterval(TYPING_MS)
        self._typing.timeout.connect(self.flushPending)

    # what the pages read

    @Property('QVariantList', notify=changed)
    def records(self):
        return copy.deepcopy(self._profiles)

    @Property('QVariantList', constant=True)
    def recordFields(self):
        return [{"key": key, "label": self._labels.get(key, key), "hint": self._hints.get(key, "")} for key in FIELDS]

    @Property('QVariantMap', constant=True)
    def text(self):
        return dict(self._text)

    @Property(str, notify=changed)
    def default(self):
        return self._default

    @Property('QVariantList', notify=changed)
    def options(self):
        """The choices of «Signed by»: the default first («By default: …»), then every profile, then nobody."""
        by_default = self._text.get("byDefault", "{name}").format(name=self._default or self._text.get("nobody", ""))
        return ([{"value": "", "label": by_default}] + [{"value": p["name"], "label": p["name"]} for p in self._profiles]
                + [{"value": "<nobody>", "label": self._text.get("nobody", "")}])

    def names(self):
        return ["", "<nobody>", *(p["name"] for p in self._profiles)]

    def profile(self, name: str = "") -> dict | None:
        """The profile `name` chooses: "" the default, "<nobody>" none."""
        if name == "<nobody>":
            return None
        wanted = name or self._default
        return next((copy.deepcopy(p) for p in self._profiles if p["name"] == wanted), None)

    # what the pages change

    def _commit(self, profiles, default=None):
        self._profiles = profiles
        if default is not None:
            self._default = default
        self._save({"profiles": copy.deepcopy(self._profiles), "default": self._default})
        self.changed.emit()
        return True

    def _fail(self, message):
        self.failed.emit(message)
        return False

    @Slot(result=bool)
    def addProfile(self):
        self.flushPending()
        number = len(self._profiles) + 1
        base = self._text.get("newProfile", "Profile {number}")
        while any(p["name"] == base.format(number=number) for p in self._profiles):
            number += 1
        profile = dict.fromkeys(PROFILE_KEYS, "") | {"name": base.format(number=number)}
        return self._commit([*copy.deepcopy(self._profiles), profile],
                            default=self._default or (profile["name"] if not self._profiles else None))

    @Slot(int, str, str, result=bool)
    def editProfile(self, index, key, value):
        self.flushPending()
        return self._edit(index, key, value)

    def _edit(self, index, key, value):
        profiles = copy.deepcopy(self._profiles)
        if not 0 <= index < len(profiles) or key not in PROFILE_KEYS:
            return self._fail(self._text.get("chooseProfile", ""))
        value = str(value).strip()
        if key == "name" and (not value or any(i != index and p["name"] == value for i, p in enumerate(profiles))):
            return self._fail(self._text.get("uniqueName", ""))
        if key == "accent" and value and not accent_of({"accent": value}):
            return self._fail(self._text.get("colour", ""))
        if key == "logo" and value:
            value = QUrl(value).toLocalFile() if value.startswith("file:") else value
            try:
                data = Path(value).read_bytes()
            except OSError:
                data = b""
            if not report_table.logo_usable(data):
                return self._fail(self._text.get("logoProblem", "").format(file=Path(value).name))
        renamed = key == "name" and self._default == profiles[index]["name"]
        profiles[index][key] = value
        return self._commit(profiles, default=value if renamed else None)

    @Slot(int, str, str)
    def stageProfile(self, index, key, value):
        """A field being written: kept after a short quiet, or at once when the field is left."""
        self._pending = (index, key, value)
        self._typing.start()

    @Slot()
    def flushPending(self):
        self._typing.stop()
        pending, self._pending = self._pending, None
        if pending is not None:
            self._edit(*pending)

    @Slot(int, result=bool)
    def removeProfile(self, index):
        self.flushPending()
        profiles = copy.deepcopy(self._profiles)
        if not 0 <= index < len(profiles):
            return False
        removed = profiles.pop(index)
        return self._commit(profiles, default="" if self._default == removed["name"] else None)

    @Slot(str, result=bool)
    def setDefault(self, name):
        if name and name not in (p["name"] for p in self._profiles):
            return False
        return self._commit(copy.deepcopy(self._profiles), default=name)

    def put_logo(self, path, name="") -> str:
        """The logo of the bar (Meridiana's «Logo…», R331): into the profile `name` chooses, else the default; with no
        profile at all a new one, the default. Returns the profile's name, "" when the file is not a usable logo."""
        self.flushPending()
        wanted = name if name not in ("", "<nobody>") else self._default
        if not self._profiles or not any(p["name"] == wanted for p in self._profiles):
            if self._profiles and not wanted:
                wanted = self._profiles[0]["name"]
            else:
                wanted = wanted or self._text.get("mine", "My profile")
                profile = dict.fromkeys(PROFILE_KEYS, "") | {"name": wanted}
                self._commit([*copy.deepcopy(self._profiles), profile], default=self._default or wanted)
        index = next(i for i, p in enumerate(self._profiles) if p["name"] == wanted)
        return wanted if self._edit(index, "logo", str(path)) else ""
