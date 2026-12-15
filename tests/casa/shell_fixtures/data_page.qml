import QtQuick
import Casa.Controls as C
// A data page with synthetic names and values of every kind (docs/27-pagine-di-dati.md)
C.DataSheet {
    objectName: "fixtureDataSheet"
    yesText: "Sì"; noText: "No"; emptyText: "Non indicato"
    groups: [
        {title: "Documento", rows: [{label: "Intestazione", value: "Comune di Esempio"},
            {label: "Oggetto", kind: "long", value: "UN OGGETTO LUNGO CHE VA A CAPO SOTTO IL SUO NOME, DA SINISTRA, DENTRO IL RIQUADRO DELLA PAGINA"},
            {label: "Responsabile", value: ""}, {label: "Data", kind: "date", value: "14/02/2025"}]},
        {title: "Contenuto", rows: [{label: "Voci", kind: "number", value: "128"}]},
        {title: "Parametri", rows: [{label: "Spese generali", kind: "percent", value: "15 %"},
            {label: "Utili sul costo", kind: "bool", value: true}, {label: "Oneri detratti", kind: "bool", value: false}]},
        {title: "Firma", rows: [{label: "Firmato", kind: "bool", value: true}]}]
}
