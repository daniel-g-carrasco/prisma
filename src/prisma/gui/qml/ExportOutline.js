.pragma library
// Copied from Meridiana's Report/Outline.js (a045d82f): the document's sections (level 1) and their rows (level 2)
// as the tree's nodes, each with a key that survives a new preview; shared by ExportContents.qml and ExportPage.qml.
function rowsOf(outline) {
    return (outline || []).filter(row => row.level >= 1 && row.page > 0)
}
// any depth (Meridiana's has two: chapters and paragraphs; a bill has its categories between its sections and items)
function nodesOf(rows) {
    const nodes = [], occurrences = {}, open = []
    for (let i = 0; i < rows.length; ++i) {
        const row = rows[i]
        while (open.length && open[open.length - 1].level >= row.level) open.pop()
        const parent = open.length ? open[open.length - 1].node : null
        const parentKey = parent ? parent.key : ""
        const name = JSON.stringify([parentKey, row.title, row.level])
        occurrences[name] = (occurrences[name] || 0) + 1
        const node = {id: String(i), key: name + "/" + occurrences[name], parentKey: parentKey,
                      text: row.title, page: row.page, children: []}
        if (parent) parent.children.push(node)
        else nodes.push(node)
        open.push({level: row.level, node: node})
    }
    return nodes
}
// every node in order, chapters and paragraphs
function flat(nodes) {
    let out = []
    for (const node of nodes) out = out.concat([node], flat(node.children || []))
    return out
}
