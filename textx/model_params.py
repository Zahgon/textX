
from collections import namedtuple
from collections.abc import Mapping
from functools import reduce

from textx.exceptions import TextXError


class ModelParams(Mapping):

    def __init__(self, *args, **kwargs):
        self.store = dict(*args, **kwargs)
        self.used_keys = set()

    def __getitem__(self, key):
        self.used_keys.add(key)
        return self.store[self.__keytransform__(key)]

    def __iter__(self):
        return iter(self.store)

    def __len__(self):
        return len(self.store)

    def __keytransform__(self, key):
        return key

    def _have_all_parameters_been_used(self):
        pass

    @property
    def all_used(self):
        pass


"""
Class describing a model parameter.
"""
ModelParamDefinition = namedtuple("ModelParamDefinition", ["name", "description"])


class ModelParamDefinitions(Mapping):

    def __init__(self):
        self.store = dict()

    def __getitem__(self, key):
        return self.store[self.__keytransform__(key)]

    def __iter__(self):
        return iter(self.store)

    def __len__(self):
        return len(self.store)

    def __keytransform__(self, key):
        return key

    def add(self, name, description):
        self.store[name] = ModelParamDefinition(name, description)

    def check_params(self, source, **kwargs):
        pass
