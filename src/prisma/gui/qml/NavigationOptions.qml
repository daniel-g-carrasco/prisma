// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import Casa.Theme
import Casa.Settings
import Casa.Controls as C

// The Casa dialog commits the draft on OK. Escape and Cancel leave the camera settings alone.
Column {
    id: panel
    property var backend
    readonly property var preferences: scenePreferences
    readonly property var settings: Object.assign({}, sceneNavigation.defaults, preferences.draft)
    spacing: Theme.space.M
    function setValue(key, value) {
        const next = Object.assign({}, settings)
        next[key] = value
        preferences.edit(next)
    }
    Repeater {
        model: sceneNavigation.fields
        delegate: SettingField {
            required property var modelData
            width: panel.width
            labelWidth: 180
            field: modelData
            backend: panel
            values: panel.settings
            section: "navigation"
        }
    }
    C.Button {
        text: panel.backend ? panel.backend.labels.reset : ""
        onClicked: panel.preferences.edit(sceneNavigation.defaults)
    }
}
