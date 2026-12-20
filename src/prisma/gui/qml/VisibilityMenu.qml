// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import Casa.Controls as C

C.Menu {
    id: menu
    objectName: "ifcVisibilityMenu"
    required property Item viewport
    readonly property var viewer: viewport.viewer
    readonly property var words: viewport.words
    Connections {
        target: menu.viewport
        function onObjectClick(hit, kind, mods, x, y) {
            const context = kind === "menu"
            const extend = mods.includes("ctrl") || mods.includes("shift")
            if (menu.viewer.pickObject(hit || {}, extend, context) && context)
                menu.popup(menu.viewport, x, y)
        }
    }
    C.MenuItem { objectName: "ifcHide"; text: menu.words.hide; onTriggered: menu.viewer.visibility("hide") }
    C.MenuItem { text: menu.words.isolate; onTriggered: menu.viewer.visibility("isolate") }
    C.MenuSeparator {}
    C.MenuItem { text: menu.words.hideClass; onTriggered: menu.viewer.visibility("hideClass") }
    C.MenuItem { text: menu.words.isolateClass; onTriggered: menu.viewer.visibility("isolateClass") }
    C.MenuItem { text: menu.words.hideType; onTriggered: menu.viewer.visibility("hideType") }
    C.MenuItem { text: menu.words.isolateType; onTriggered: menu.viewer.visibility("isolateType") }
    C.MenuSeparator {}
    C.MenuItem { text: menu.words.all; enabled: menu.viewer.filtered; onTriggered: menu.viewer.visibility("all") }
}
