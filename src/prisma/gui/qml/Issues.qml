// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme

C.ScrollPage {
    id: root
    objectName: "issuesPanel"
    readonly property var words: ifcWords
    readonly property var selector: Window.window.selector
    readonly property bool loaded: Window.window.loaded
    readonly property bool available: Window.window.available
    readonly property var topic: issues.current
    readonly property bool hasTopic: topic.index !== undefined
    enabled: available

    function file(save) {
        selector.ask({kind: save ? "save" : "open", purpose: save ? "saveBcf" : "openBcf",
                      title: save ? words.exportBcf : words.importBcf,
                      suffix: "bcfzip", filters: [words.bcfFilter]})
    }
    function send() {
        if (reply.text.trim() && issues.reply(reply.text, author.text)) reply.text = ""
    }
    Connections {
        target: issues
        function onCreated() { title.clear() }
    }
    Flow {
        width: parent.width
        spacing: Theme.space.S
        C.Button {
            objectName: "importBcf"
            text: root.words.importBcf
            onClicked: root.file(false)
        }
        C.Button {
            objectName: "exportBcf"
            text: root.words.exportBcf
            enabled: root.hasTopic
            onClicked: root.file(true)
        }
    }
    C.TextField {
        id: author
        objectName: "issueAuthor"
        width: parent.width
        placeholderText: root.words.author
        Accessible.name: placeholderText
    }
    RowLayout {
        width: parent.width
        visible: root.loaded
        spacing: Theme.space.S
        C.TextField {
            id: title
            objectName: "topicTitle"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            placeholderText: root.words.topic
            Accessible.name: placeholderText
            onAccepted: if (createButton.enabled) createButton.clicked()
        }
        C.Button {
            id: createButton
            objectName: "createIssue"
            text: root.words.capture
            enabled: !!title.text.trim()
            onClicked: issues.create(title.text, author.text)
        }
    }
    C.ComboBox {
        objectName: "topicChoice"
        width: parent.width
        visible: root.hasTopic
        model: issues.titles
        currentIndex: root.topic.index ?? -1
        accessibleName: root.words.issues
        onActivated: index => issues.choose(index, 0)
    }
    component Detail: C.Label {
        width: parent.width
        wrapMode: Text.Wrap
        visible: text !== ""
    }
    Detail { text: root.topic.summary ?? "" }
    Detail { text: root.topic.description ?? "" }
    Detail { text: root.topic.warning ?? ""; color: Theme.colors.warning_ink }
    Image {
        width: parent.width
        height: Math.min(width * 0.62, implicitHeight)
        source: root.topic.image ?? ""
        visible: source.toString() !== ""
        fillMode: Image.PreserveAspectFit
        cache: false
    }
    RowLayout {
        width: parent.width
        visible: root.topic.count > 0
        spacing: Theme.space.S
        C.ComboBox {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            visible: root.topic.count > 1
            model: root.topic.count ?? 0
            displayText: (currentIndex + 1) + " / " + count
            currentIndex: root.topic.number ?? -1
            onActivated: index => issues.choose(root.topic.index, index)
            accessibleName: root.words.restoreBcf
        }
        C.Button {
            objectName: "restoreBcf"
            text: root.words.restoreBcf
            enabled: root.loaded
            onClicked: issues.restore()
        }
    }
    Detail { text: root.topic.components ?? "" }
    Detail { text: root.topic.comments ?? "" }
    RowLayout {
        width: parent.width
        visible: root.hasTopic
        spacing: Theme.space.S
        C.GrowingField {
            id: reply
            objectName: "issueReply"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            placeholderText: root.words.comment
            onAccepted: root.send()
        }
        C.Button {
            objectName: "addReply"
            enabled: !!reply.text.trim()
            text: root.words.sendReply
            onClicked: root.send()
        }
    }
}
