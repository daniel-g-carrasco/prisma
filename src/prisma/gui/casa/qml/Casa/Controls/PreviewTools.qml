import QtQuick
import QtQuick.Layouts
import Casa.Controls as C
import Casa.Theme
RowLayout {
    required property Item preview
    property var labels: ({})
    id: previewBar
    objectName: "exportPreviewBar"
    visible: preview.count > 0
    spacing: Theme.space.XS
    C.CopyLabel {
        objectName: "exportPageNumber"
        textStyle: "secondary"; color: Theme.colors.muted; elide: Text.ElideRight
        text: preview.count > 0 ? (previewBar.labels.pageOf || "").replace("{n}", preview.currentPage).replace("{total}", preview.total || preview.count) : ""
    }
    C.TextField {
        id: pageEntry; objectName: "exportGoToPage"
        Layout.preferredWidth: Math.ceil(Theme.measureText(String(preview.count), "body").width) + 2 * Theme.space.L
        Accessible.name: previewBar.labels.goToPage || ""
        text: String(preview.currentPage)
        validator: IntValidator { bottom: 1; top: Math.max(1, preview.count) }
        onAccepted: {
            if (acceptableInput) preview.goToPage(Number(text), false)
            preview.focusPages()
        }
        onActiveFocusChanged: if (!activeFocus) text = String(preview.currentPage)
        Connections {
            target: preview
            function onCurrentPageChanged() { if (!pageEntry.activeFocus) pageEntry.text = String(preview.currentPage) }
        }
    }
    C.ToolButton { objectName: "exportZoomOut"; mode: "icons"; iconName: "zoom_out"; Accessible.name: text; text: previewBar.labels.zoomOut || ""; enabled: preview.zoom > preview.minZoom + 0.001; onClicked: preview.zoomBy(1 / 1.25) }
    C.CopyLabel {
        objectName: "exportZoom"
        Layout.preferredWidth: Math.ceil(Theme.measureText("300 %", "secondary").width) + Theme.space.S
        horizontalAlignment: Text.AlignHCenter; textStyle: "secondary"; font.features: {"tnum": 1}
        text: Math.round(preview.zoom * 100) + " %"
        TapHandler { onTapped: preview.zoomTo(1) }
    }
    C.ToolButton { objectName: "exportZoomIn"; mode: "icons"; iconName: "zoom_in"; Accessible.name: text; text: previewBar.labels.zoomIn || ""; enabled: preview.zoom < preview.maxZoom - 0.001; onClicked: preview.zoomBy(1.25) }
}
