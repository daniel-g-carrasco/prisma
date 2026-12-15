import QtQuick
import Casa.Controls as C
FocusScope {
    property int visits: 0
    property alias draft: field.text
    C.TextField { id: field; objectName: "pageField"; width: parent.width - 32; x: 16; y: 16; text: "Synthetic draft"; focus: true }
}
