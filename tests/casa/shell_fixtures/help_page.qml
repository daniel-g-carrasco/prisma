import QtQuick
import Casa.Controls as C
// A search field with its «?» (TextField.helpKey)
FocusScope {
    objectName: "helpPage"
    C.TextField { objectName: "searchField"; x: 16; y: 16; width: 320; placeholderText: "Find"; helpKey: "search" }
}
