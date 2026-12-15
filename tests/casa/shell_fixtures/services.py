# SPDX-License-Identifier: GPL-3.0-or-later
"""Host-owned, deliberately synthetic services. No filesystem access."""
from concurrent.futures import Future
from copy import deepcopy


class Memory:
    def __init__(self):
        self.data = {'version': 1, 'language': 'it', 'future': {'keep': 42}}
        self.writes = 0

    def load(self):
        return deepcopy(self.data)

    def save(self, value):
        self.writes += 1
        self.data.update(deepcopy(value))


class Documents:
    def __init__(self, **capabilities):
        self.capabilities = dict(new=True, open=True, save=True, **capabilities)
        self.dirty = False
        self.busy = False
        self.value = 'original'
        self.outcome = 'success'
        self.calls = []
        self.pending = None

    def snapshot(self):
        return (self.value, self.dirty)

    def restore(self, snapshot):
        self.value, self.dirty = snapshot

    def perform(self, operation, path=''):
        self.calls.append((operation, path))
        if self.outcome == 'pending':
            self.pending = Future()
            return self.pending
        if self.outcome == 'success':
            self.dirty = False
            self.value = operation + path
        return {'status': self.outcome, 'message': 'synthetic error' if self.outcome == 'error' else ''}

    def new(self):
        return self.perform('new')

    def open(self, path):
        return self.perform('open', path)

    def save(self, path):
        return self.perform('save', path)
