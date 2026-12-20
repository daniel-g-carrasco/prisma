# SPDX-License-Identifier: GPL-3.0-or-later
"""Prisma's pages, panels and commands for one Casa window."""

from concurrent.futures import Future
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Slot, qVersion

from prisma import APP_NAME, SLUG, __version__
from prisma.app.paths import Paths
from prisma.data import atomic
from prisma.gui.casa.commands import Command
from prisma.gui.casa.files import ReadOnlyDocuments
from prisma.gui.casa.pages import Page
from prisma.gui.casa.shell import ShellController
from prisma.gui.navigation_preferences import NavigationPreferences
from prisma.i18n import _


def source(name):
    return QUrl.fromLocalFile(str(Path(__file__).parent / "qml" / (name + ".qml")))


class Workspace(QObject):
    """One registry for shortcuts, File, Alt, phase groups and scene controls."""

    def __init__(self, engine, viewer, words, theme, translate, language):
        super().__init__(engine)
        self.viewer = viewer
        self.words = words
        self.preferences = Paths.from_env(SLUG, APP_NAME).config / "workspace.json"
        self.pending = None
        self.recent = []
        self.ready = None
        self.commands = {}

        def action(key, text, icon, shortcut="", callback=None, **options):
            self.commands[key] = Command(key, text, shortcut, icon=icon,
                                         callback=callback or (lambda: self.execute(key)), **options)

        action("openIfc", words["open"], "folder-open", "Ctrl+O", self.choose)
        action("remove", words["remove"], "x", label=_("Remove"))
        action("search", _("Find"), "search", "Ctrl+F")
        action("saveView", words["saveView"], "save", "Ctrl+S", label=_("Save view"))
        action("openView", words["openView"], "eye", "Ctrl+Shift+O", label=_("Open view"))
        action("fit", words["fit"], "fit", "F")
        action("home", _("Go to Home"), "house", "Home")
        action("setHome", _("Set this view as Home"), "pin")
        action("parallel", _("Parallel projection"), "parallel", "P")
        action("zoomIn", words["zoomIn"], "zoom_in")
        action("zoomOut", words["zoomOut"], "zoom_out")
        action("section", words["section"], "section_toggle", "Ctrl+B", label=words["section"],
               more=["lookSection", "rotate", "align", "resetSection", "undo"])
        action("lookSection", _("Look at section"), "eye")
        action("navigation3D", _("3D navigation"), "settings", callback=lambda: self.controller.dialogs.open("navigation3D"))
        action("rotate", words["rotateSection"], "section_rotate", tip=words["rotateHint"])
        action("align", words["alignSection"], "section_align")
        action("resetSection", words["resetSection"], "section_reset")
        action("undo", words["undo"], "undo-2")
        action("measure", words["measure"], "measure", "Ctrl+M")
        action("isolate", words["isolate"], "selection-all", more=["hide", "show", "all", "undoVisibility", "redoVisibility"])
        action("hide", words["hide"], "selection-slash")
        action("show", words["show"], "eye")
        action("all", words["all"], "layers")
        action("undoVisibility", words["undoVisibility"], "undo-2", "Ctrl+Z", lambda: viewer.visibility("undo"))
        action("redoVisibility", words["redoVisibility"], "redo-2", "Ctrl+Y", lambda: viewer.visibility("redo"))
        action("bcf", words["issues"], "message-circle", "Ctrl+I", label="BCF")
        action("compare", words["revisions"], "git-compare", "Ctrl+R",
               lambda: self.controller.select_page("compare"), label=words["compare"])
        action("export", words["export"], "printer", "Ctrl+P")
        action("back", words["back"], "arrow-left", callback=lambda: self.controller.select_page("model"))
        action("before", words["before"], "export_ifc")
        action("after", words["after"], "export_ifc")
        action("run", words["compare"], "git-compare", callback=viewer.compareFiles)
        action("csv", words["exportCsv"], "export_csv")
        action("print", words["print"], "printer", callback=viewer.printouts.printView)
        action("pdf", words["raster"], "export_pdf")
        action("data", words["png"], "export_png")
        action("profile", words["signature"], "report_profile")
        action("reset", words["reset"], "rotate-ccw", callback=viewer.printouts.controller.reset)
        action("settings", _("Settings"), "settings", "Ctrl+,", lambda: self.controller.show_view("settings"))
        action("help", words["help"], "circle-question-mark", "F1", self.help, more=["shortcuts", "assistant", "updates", "about"])
        action("shortcuts", _("Keyboard shortcuts"), "keyboard", callback=lambda: self.controller.dialogs.open("shortcuts"))
        action("about", _("About"), "info", callback=lambda: self.controller.dialogs.open("about"))
        action("updates", viewer.updates.labels["check"], "download", callback=viewer.updates.check)
        self.commands["assistant"] = viewer.assistant.link.command
        for key, title, icon in (("panel_project", words["models"], "panel-left"),
                                 ("panel_properties", words["properties"], "panel-right"),
                                 ("panel_measures", _("Measurements"), "measure"),
                                 ("default_layout", _("Restore layout"), "layout-grid")):
            action(key, title, icon, callback=lambda k=key: self.controller.scaffold.commandRequested.emit(k))

        def group(title, *keys):
            return {"title": title, "commands": list(keys)}

        model, view, review = _("Model"), _("View"), _("Review")
        panels = [("project", words["models"], "left", "Models"),
                  ("properties", words["properties"], "right", "Properties"),
                  ("measures", _("Measurements"), "right", "Measurements"),
                  ("bcf", words["issues"], "right", "Issues"),
                  ("revisions", words["revisions"], "left", "Revisions"),
                  ("options", words["sectionTitle"], "right", "PrintOptions")]
        self.files = ReadOnlyDocuments(self.open, save_reason=_("IFC models are read-only."), parent=viewer)

        self.navigation = NavigationPreferences(self)
        services = {
            "files": self.files, "file_filters": [words["filter"]], "recent": lambda: self.recent,
            "file_sections": [self.section("help", words["help"], "shortcuts", "assistant", "updates", "about"),
                              self.section("export", words["export"], "export"),
                              self.section("save", _("View"), "saveView", "openView")],
            "work": viewer, "properties": viewer.properties, "summary": self.summary,
            "load": lambda: self.load(language), "save": self.save, "theme_tokens": theme,
            "preferences_changed": lambda v: theme.configure(dict(v["appearance"], reducedMotion=v["reducedMotion"])),
            "translate": translate,
            "about_text": lambda: f"{APP_NAME} {__version__}\n{_('IFC viewer')}\nDaniel Grasso Carrasco\nGPL-3.0-or-later\nQt {qVersion()}",
            "menus": [
                dict(group(_("File"), "openIfc", "remove", "openView", "saveView", "export", "settings"), mnemonic="F"),
                dict(group(view, "search", "home", "setHome", "fit", "parallel", "zoomIn", "zoomOut", "navigation3D",
                           "isolate", "hide", "show", "all", "undoVisibility", "redoVisibility",
                           "panel_project", "panel_properties", "panel_measures",
                           "default_layout"), mnemonic="V"),
                dict(group(review, "section", "lookSection", "rotate", "align", "resetSection", "undo", "measure", "bcf", "compare"), mnemonic="R"),
                dict(group(words["help"], "shortcuts", "assistant", "updates", "about"), mnemonic="H"),
            ],
            "toolbar_groups": {
                "model": [group(model, "openIfc", "remove", "search"),
                          group(view, "fit", "isolate", "openView", "saveView"),
                          group(_("Section"), "section"), group(_("Tools"), "measure"),
                          group(review, "bcf", "compare"), group(_("Output"), "export"),
                          group(APP_NAME, "settings", "help")],
                "compare": [group(model, "back"), group(words["revisions"], "before", "after", "run"),
                            group(words["export"], "csv"), group(APP_NAME, "settings", "help")],
                "export": [group(model, "back"), group(words["export"], "print", "pdf", "data"),
                           group(words["layout"], "profile", "reset"), group(APP_NAME, "settings", "help")],
            },
            "panels": [{"id": key, "title": title, "zone": zone, "source": source(body),
                        "flush": key == "properties"} for key, title, zone, body in panels],
            "workspaces": {
                "model": {"panels": ["project", "properties", "measures", "bcf"],
                          "sizes": {"left": 378}, "open": {"measures": False, "bcf": False}},
                "compare": {"panels": ["revisions"]},
                "export": {"panels": ["options"]},
            },
        }
        self.sections = services["file_sections"]
        self.controller = ctl = ShellController(
            pages=[Page("model", model, source("Model"), flush=True),
                   Page("compare", words["revisions"], source("Comparison")),
                   Page("export", words["export"], source("PrintPhase"), flush=True)],
            commands=self.commands.values(), services=services, parent=engine)
        ctl.set_page_shown("export", False)
        self.navigation.register(ctl, _("3D navigation"), source("NavigationOptions").toString())
        self.commands["navigation3D"].set_state(enabled=viewer._scene is not None)
        ctl.dialogs.register("about", lambda: {"title": _("About")})
        ctl.dialogs.register("shortcuts", lambda: {"title": _("Keyboard shortcuts"),
                            "source": source("../casa/qml/Casa/Dialogs/ShortcutsPage").toString()})
        viewer.assistant.bind(ctl)
        viewer.workChanged.connect(ctl.scaffold.work.changed)
        viewer.ended.connect(self.finished)
        viewer.sceneChanged.connect(self.refresh)
        viewer.selectionChanged.connect(self.selection)
        viewer.visibilityChanged.connect(self.visibility)
        viewer.workChanged.connect(self.refresh)
        viewer.errorChanged.connect(ctl.scaffold.changed)
        viewer.comparison.changed.connect(self.comparison)
        viewer.comparison.filtered.connect(self.comparison)
        viewer.updates.changed.connect(self.update)
        viewer.printouts.opened.connect(self.export)
        viewer.printouts.controller.actionRequested.connect(self.option)
        viewer.printouts.changed.connect(self.printing)
        self.refresh()
        self.selection()
        self.visibility()
        self.comparison()
        self.printing()

    def section(self, key, title, *commands):
        return {"id": key, "title": title, "tiles": [
            {"action": k, "icon": self.commands[k].icon, "title": self.commands[k].text,
             "button": self.commands[k].text, "formats": "", "group": title, "description": ""} for k in commands]}

    def sync_tiles(self):
        for section in self.sections:
            for tile in section["tiles"]:
                tile["enabled"] = self.commands[tile["action"]].enabled
        self.controller.files.changed.emit()

    def choose(self):
        self.controller.scaffold.filePage.request("open")

    def open(self, path):
        if self.viewer.job:
            return {"status": "error", "message": _("Opening IFC")}
        self.controller.select_page("model")
        self.viewer.openFile(QUrl.fromLocalFile(path))
        if not self.viewer.job:
            return {"status": "error", "message": self.viewer.error}
        future = Future()
        self.pending = future, path
        return future

    def finished(self, _job, state):
        if self.pending:
            (future, path), self.pending = self.pending, None
            if state == "done":
                self.recent = [{"path": path, "title": Path(path).name},
                               *(r for r in self.recent if r["path"] != path)][:10]
                future.set_result({"status": "success"})
            else:
                future.set_result({"status": "cancelled" if state == "cancelled" else "error",
                                   "message": self.viewer.error})

    def help(self):
        self.controller.show_view("file")
        self.controller.scaffold.filePage.selectSection("help")

    def execute(self, key):
        self.controller.window.execute(key)

    def export(self):
        self.controller.set_page_shown("export", True)
        self.controller.select_page("export")

    def option(self, key):
        if key == "profile" and not self.commands[key].checked:
            self.controller.trigger(key)

    @Slot(bool)
    def editing_profile(self, editing):
        self.commands["profile"].set_state(checked=editing, text=self.words["done" if editing else "signature"])
        self.commands["reset"].set_state(enabled=not editing)
        self.printing()

    def printing(self):
        printer = self.viewer.printouts
        raster = printer.controller.document == "view"
        ready = printer.ready and not self.commands["profile"].checked
        self.commands["print"].set_state(enabled=ready)
        self.commands["pdf"].set_state(enabled=ready, text=self.words["raster" if raster else "vector"])
        self.commands["data"].set_state(enabled=ready, text=self.words["png" if raster else "exportCsv"])

    def update(self):
        self.commands["updates"].set_state(enabled=not self.viewer.updates.busy)
        self.sync_tiles()

    def comparison(self):
        changes = self.viewer.comparison
        self.commands["run"].set_state(enabled=not self.viewer.job and all(changes.paths))
        self.commands["csv"].set_state(enabled=bool(changes.count))
        self.controller.scaffold.changed.emit()

    def selection(self):
        for key in ("isolate", "hide", "show"):
            self.state(key, bool(self.viewer.chosen), False)
        self.controller.scaffold.changed.emit()

    def visibility(self):
        self.state("undoVisibility", bool(self.viewer.history.undo), False)
        self.state("redoVisibility", bool(self.viewer.history.redo), False)
        self.state("all", self.viewer.filtered, False)

    @Slot(str, bool, bool)
    def state(self, key, enabled, checked):
        command = self.commands[key]
        if key == "lookSection" and command.checked != checked:
            command.set_state(text=_("Return to previous view") if checked else _("Look at section"))
        if command.checked != checked or command.enabled != enabled:
            command.set_state(enabled=enabled, checked=checked)

    def refresh(self):
        loaded, idle = bool(self.viewer.models), not self.viewer.job
        if self.ready == (loaded, idle):
            return
        self.ready = loaded, idle
        if not loaded:
            self.controller.set_page_shown("export", False)
        for key in ("openIfc", "before", "after"):
            self.commands[key].set_state(enabled=idle)
        self.commands["openIfc"].set_state(text=self.words["add" if loaded else "open"])
        for key in ("measure", "section", "fit", "home", "parallel", "setHome", "zoomIn", "zoomOut",
                    "remove", "saveView", "openView", "export", "assistant"):
            self.commands[key].set_state(enabled=loaded and idle, reason=_("Open a model first.") if not loaded else "")
        self.comparison()
        self.sync_tiles()

    def summary(self):
        v = self.viewer
        if v.error:
            return v.error
        if self.controller.currentPage == "compare":
            return f"{self.words['revisions']} · {v.comparison.count}"
        count = f"{_('Objects')} {v.object_count}" if v.models else ""
        return " · ".join(filter(None, (v.modelNames or _("No IFC model open"), count,
                                       self.words["chosen"] + " " + str(len(v.chosen)) if len(v.chosen) > 1
                                       else v.selection.get("title"))))

    def load(self, language):
        try:
            values, _warning = atomic.read_json(self.preferences)
        except (ValueError, OSError):
            values = {}
        values = values if isinstance(values, dict) else {}
        for key in ("appearance", "layout"):
            if not isinstance(values.get(key), dict):
                values.pop(key, None)
        self.navigation.restore(values.pop("navigation3D", {}))
        recent = values.pop("recent", [])
        self.recent = [r for r in (recent if isinstance(recent, list) else []) if isinstance(r, dict)
                       and isinstance(r.get("path"), str) and isinstance(r.get("title"), str)][:10]
        values["language"] = language
        return values

    def save(self, values):
        try:
            atomic.write_json(self.preferences, dict(values, recent=self.recent, navigation3D=self.navigation.values))
        except OSError:
            self.viewer._set_error(_("Settings could not be saved."))

    def bind(self, window):
        ctl = self.controller
        ctl.bind(window)
        shortcuts = ctl.settings.values["layout"].get("shortcuts", {})
        for key, shortcut in (shortcuts if isinstance(shortcuts, dict) else {}).items():
            if key in self.commands and isinstance(shortcut, str):
                self.commands[key].set_state(shortcut=shortcut)

        ctl.closed.connect(self.remember)

    def remember(self):
        ctl = self.controller
        layout = ctl.capture_layout()
        layout["shortcuts"] = {key: c.shortcut for key, c in self.commands.items()}
        layout["page"] = "model"
        ctl.settings.set_value("layout", layout)
        ctl.settings.save()
