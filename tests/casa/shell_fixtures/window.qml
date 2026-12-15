import QtQuick
import Casa.Shell
import Casa.Controls as C
Workbench {
    id: root
    title: "Synthetic shell fixture"
    headerSlot: Component {
        C.ComboBox {
            model: ["native", "casa"]
            Accessible.name: "Decoration comparison"
            currentIndex: root.controller && root.controller.frameController.mode === "casa" ? 1 : 0
            onActivated: { if (root.controller) root.controller.frameController.set_mode(currentText) }
        }
    }
}
