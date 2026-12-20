import QtQuick
import QtQuick.Controls as T
import QtQuick.Layouts
import Casa.Theme

// Meridiana's sun calendar, independent of the scene and of the date format in the document.
Popup {
    id: calendar
    focus: true
    align: "end"
    property date selected: new Date(NaN)
    property int month
    property int year
    signal picked(date day)
    readonly property real unit: Math.max(Theme.size.CONTROL,
        Math.ceil(Math.max(...Array.from({length: 7}, (_, d) =>
            Theme.measureText(Qt.locale().dayName(d, Locale.ShortFormat)).width))) + Theme.space.XL)
    width: 7 * unit + 2 * padding
    height: 8 * Theme.size.CONTROL + 2 * padding
    padding: Theme.space.XS

    function showDate(date) {
        selected = date
        const base = isNaN(date.getTime()) ? new Date() : date
        month = base.getMonth()
        year = base.getFullYear()
        open()
    }
    function turn(delta) {
        const d = new Date(year, month + delta, 1)
        month = d.getMonth()
        year = d.getFullYear()
    }
    onAboutToHide: yearEdit.visible = false
    contentItem: ColumnLayout {
        spacing: Theme.space.XXS
        RowLayout {
            spacing: 0
            Button {
                objectName: "calendarPrevious"
                flat: true; Layout.preferredWidth: Theme.size.CONTROL
                contentItem: Item { Chevron { anchors.centerIn: parent; rotation: 90 } }
                tip: Theme.tr("Previous month")
                onClicked: calendar.turn(-1)
            }
            Button {
                text: Qt.locale().standaloneMonthName(calendar.month)
                font.weight: Font.Normal; flat: true
                Layout.fillWidth: true
                menu: months
            }
            Button {
                text: calendar.year; flat: true; visible: !yearEdit.visible
                font.weight: Font.Normal; Layout.preferredWidth: 2 * calendar.unit
                onClicked: {
                    yearEdit.text = calendar.year
                    yearEdit.visible = true
                    yearEdit.forceActiveFocus()
                    yearEdit.selectAll()
                }
            }
            TextField {
                id: yearEdit
                visible: false; Layout.preferredWidth: 2 * calendar.unit
                validator: IntValidator { bottom: 100; top: 9999 }
                onCommitRequested: {
                    if (acceptableInput) calendar.year = Number(text)
                    visible = false
                }
            }
            Button {
                objectName: "calendarNext"
                flat: true; Layout.preferredWidth: Theme.size.CONTROL
                contentItem: Item { Chevron { anchors.centerIn: parent; rotation: -90 } }
                tip: Theme.tr("Next month")
                onClicked: calendar.turn(1)
            }
        }
        T.DayOfWeekRow {
            locale: Qt.locale(); Layout.fillWidth: true
            delegate: Label {
                required property string shortName
                text: shortName; horizontalAlignment: Text.AlignHCenter; color: Theme.colors.muted
            }
        }
        T.MonthGrid {
            month: calendar.month; year: calendar.year; locale: Qt.locale()
            spacing: 0; padding: 0
            Layout.fillWidth: true; Layout.fillHeight: true
            delegate: Item {
                required property var model
                objectName: model.month === calendar.month ? "calendarDay" + model.day : ""
                readonly property bool chosen: model.day === calendar.selected.getDate()
                    && model.month === calendar.selected.getMonth() && model.year === calendar.selected.getFullYear()
                Rectangle {
                    anchors.fill: parent; anchors.margins: Theme.space.XXS
                    radius: Theme.radius.INNER
                    color: cellHover.hovered ? Theme.colors.hover : parent.chosen ? Theme.colors.line : "transparent"
                    border.width: model.today ? Theme.line.HAIR : 0; border.color: Theme.colors.line
                }
                HoverHandler { id: cellHover }
                Label {
                    anchors.centerIn: parent; text: model.day
                    color: model.month === calendar.month ? Theme.colors.text : Theme.colors.muted
                }
            }
            onClicked: date => { calendar.close(); calendar.picked(date) }
        }
    }
    Menu {
        id: months
        Repeater {
            model: 12
            MenuItem {
                required property int index
                text: Qt.locale().standaloneMonthName(index)
                onTriggered: calendar.month = index
            }
        }
    }
}
