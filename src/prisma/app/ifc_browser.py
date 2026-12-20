# SPDX-License-Identifier: GPL-3.0-or-later
"""Two projections of the same stable IFC references and reversible visibility."""

from collections import defaultdict


class Browser:
    """Keep the reader's spatial IDs. Resolve groups once, outside the QML delegates."""

    def __init__(self, layer):
        self.model = model = layer.model
        self.label = layer.label
        self.root = model.instance
        self.objects = model.catalogue["objects"]
        self.members = {}
        self.classes = defaultdict(dict)
        self.types = {}
        self.order = {}
        directory = model.directory
        for group, steps in directory.leaves.items():
            first = self.objects[steps[0]]
            ids = frozenset(map(int, steps))
            self.members[self.key(group)] = ids
            cls = first["cls"]
            class_id = self.root + "/c/" + cls
            type_key = first.get("type_id"), first["type"]
            types = self.classes[class_id]
            if type_key not in types:
                tid = f"{class_id}/{len(types)}"
                types[type_key] = tid
            tid = types[type_key]
            self.types[group] = tid
            self.order.setdefault(tid, []).extend(steps)
        for class_id, types in self.classes.items():
            for tid in types.values():
                self.members[tid] = frozenset(map(int, self.order[tid]))
            self.members[class_id] = frozenset().union(*(self.members[t] for t in types.values()))
        for group in reversed(range(len(directory.groups))):
            if children := directory.groups[group]:
                self.members[self.key(group)] = frozenset().union(*(self.members[self.key(n)] for n, _ in children))
        self.members.setdefault(self.root, frozenset())

    def key(self, group):
        return f"{self.root}/{group}" if group else self.root

    def class_path(self, step):
        tid = self.types[self.model.directory.paths[str(step)][-1]]
        return [self.root, tid.rsplit("/", 1)[0], tid]

    def targets(self, key):
        if key in self.members:
            return self.members[key]
        source, _, step = key.partition(":")
        return {int(step)} if source == self.root and step in self.objects else set()

    def initial(self):
        # Reveal the building without opening all the storeys and their contents.
        opened = [self.root]
        groups = self.model.directory.groups
        n = 0
        path = next(iter(self.model.directory.paths.values()), ())
        # The final three levels are storey, class and type. Follow only
        # unambiguous parents and stop before expanding the first storey.
        for group in path[:-3]:
            if len(groups[n]) != 1:
                break
            if len(path) == 4 and len(groups[group]) == 1:
                # A fixture or file with a single building and storey, no site.
                break
            opened.append(self.key(group))
            n = group
        return opened

    def nodes(self, opened, missing, by_class):
        if not by_class:
            nodes = self.model.directory.nodes(self.root, self.label, self.objects, opened, "", missing)

            def count(node):
                if node and "children" in node:
                    node["amount"] = len(self.members[node["id"]])
                    for child in node["children"]:
                        count(child)
                elif node:
                    step = node["id"].partition(":")[2]
                    node["text"] = self.title(step)

            count(nodes[0])
            return nodes

        def branch(key, title, children):
            return {"id": key, "text": title, "amount": len(self.members[key]),
                    "children": list(children()) if key in opened else [None]}

        def types(key):
            for (type_id, name), tid in self.classes[key].items():
                title = name or missing[3]
                if type_id:
                    title += f" #{type_id}"
                yield branch(tid, title, lambda tid=tid: (self.leaf(step) for step in self.order[tid]))

        return [branch(self.root, self.label, lambda: (
            branch(k, k.rsplit("/", 1)[1], lambda k=k: types(k)) for k in sorted(self.classes)
        ))]

    def title(self, step):
        obj = self.objects[step]
        name = obj["name"] or obj["cls"]
        tag = obj.get("tag")
        # Exporters often repeat the entire type before a unique tag. At
        # seven levels deep only that common prefix would fit in the panel.
        if tag and name.endswith(f":{tag}"):
            return f"#{step} · {tag}"
        return f"{name} · #{step}"

    def leaf(self, step, context=False):
        obj = self.objects[step]
        title = self.title(step)
        if context:
            title = " · ".join(filter(None, (title, obj["storey"], self.label, obj["name"] if title.startswith("#") else "")))
        return {"id": f"{self.root}:{step}", "text": title}

    def search(self, query, hidden, scope):
        terms = query.casefold().split()
        for step, obj in self.objects.items():
            if scope and (int(step) in hidden) != (scope == 2):
                continue
            if terms:
                fields = (obj.get(k) or "" for k in ("name", "guid", "building", "storey", "cls", "type", "tag"))
                haystack = " ".join((self.label, *fields, "#" + step)).casefold()
                if not all(term in haystack for term in terms):
                    continue
            yield self.leaf(step, True)


def source(key):
    return key.partition("/")[0].partition(":")[0]


def products(browsers, keys):
    """Expand group keys once, keeping equal STEP numbers in different files apart."""
    targets = defaultdict(set)
    for key in keys:
        root = source(key)
        if root in browsers:
            targets[root].update(browsers[root].targets(key))
    return targets


class Visibility:
    """Undo one action across all files. Never store or restore the camera or the section."""

    def __init__(self):
        self.undo = []
        self.redo = []

    def change(self, layers, browsers, keys, command):
        old = {layer.model.instance: frozenset(layer.hidden) for layer in layers}
        if command in ("undo", "redo"):
            history, dest = (self.undo, self.redo) if command == "undo" else (self.redo, self.undo)
            if not history:
                return False
            new = history.pop()
            dest.append(old)
        else:
            if command not in ("hide", "show", "isolate", "all"):
                return False
            targets = products(browsers, keys)
            if command != "all" and not any(targets.values()):
                return False
            new = {}
            for root, hidden in old.items():
                if command == "isolate":
                    new[root] = browsers[root].members[root] - targets[root]
                elif command == "hide":
                    new[root] = hidden | targets[root]
                elif command == "show":
                    new[root] = hidden - targets[root]
                else:
                    new[root] = frozenset()
            if old == new:
                return False
            self.undo.append(old)
            del self.undo[:-30]
            self.redo.clear()
        for layer in layers:
            if layer.model.instance in new:
                layer.hidden = set(new[layer.model.instance])
        return True
