import QtQuick
import Casa.Controls as C
// A summary page: two results and the totals by chapter (docs/27-pagine-di-dati.md)
C.SummarySheet {
    objectName: "fixtureSummarySheet"
    figures: [{label: "Totale", figure: "419.503,50", unit: "€", detail: "128 voci"},
              {label: "Manodopera", figure: "81.377,12", unit: "€", badge: "Parziale", detail: "117 voci su 128"}]
    model: [{id: "all", text: "Tutto", amount: "100,00 €", value: 100, children: [
        {id: "a", text: "A", amount: "30,00 €", value: 30, children: [{id: "a1", text: "A1", amount: "10,00 €", value: 10},
                                                                    {id: "a2", text: "A2", amount: "20,00 €", value: 20}]},
        {id: "b", text: "B", amount: "60,00 €", value: 60, children: [{id: "b1", text: "B1", amount: "60,00 €", value: 60}]},
        {id: "c", text: "C", amount: "10,00 €", value: 10}]}]
    labels: ({title: "Importi per capitolo", name: "Capitolo", amount: "Importo", share: "Sul totale",
              parentShare: "Sul capitolo", byAmount: "Per importo", levels: "Livelli", all: "Tutti"})
}
