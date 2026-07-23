
from __future__ import annotations

import os
import warnings
from collections import OrderedDict
from os.path import abspath, dirname, join
from typing import Any

from arpeggio import DebugPrinter, ParsingExpression

from textx.const import (
    MULT_ONE,
    MULT_ONEORMORE,
    MULT_ZEROORMORE,
    RULE_ABSTRACT,
    RULE_MATCH,
)
from textx.exceptions import TextXError
from textx.lang import (
    BASE_TYPE_NAMES,
    BASETYPE,
    BOOL,
    FLOAT,
    ID,
    INT,
    NUMBER,
    OBJECT,
    STRICTFLOAT,
    STRING,
    language_from_str,
    python_type,
)
from textx.scoping.rrel import create_rrel_scope_provider

from .model_params import ModelParamDefinitions, ModelParams
from .registration import LanguageDesc, metamodel_for_language

__all__ = ["metamodel_from_str", "metamodel_from_file"]


def metamodel_from_str(
    lang_desc: str,
    metamodel: TextXMetaModel | None = None,
    **kwargs: Any,
) -> TextXMetaModel:
    """
    Creates a new metamodel from the textX description given as a string.

    Args:
        lang_desc(str): A textX language description.
        metamodel(TextXMetaModel): A metamodel that should be used.
        other params: See TextXMetaModel.

    """

    is_main_metamodel = metamodel is None

    if not metamodel:
        metamodel = TextXMetaModel(**kwargs)

    file_name = kwargs.get("file_name")

    language_from_str(lang_desc, metamodel, file_name)

    if is_main_metamodel:
        metamodel.validate_user_classes()

    return metamodel


def metamodel_from_file(
    file_name: str | os.PathLike[str], **kwargs: Any
) -> TextXMetaModel:
    """
    Creates new metamodel from the given file.

    Args:
        file_name(str): The name of the file with textX language description.
        other params: See metamodel_from_str.
    """
    with open(file_name, encoding="utf-8") as f:
        lang_desc = f.read()

    metamodel = metamodel_from_str(lang_desc=lang_desc, file_name=file_name, **kwargs)

    return metamodel


class MetaAttr:

    def __init__(
        self,
        name,
        cls=None,
        mult=MULT_ONE,
        cont=True,
        ref=False,
        bool_assignment=False,
        position=0,
    ):
        self.name = name
        self.cls = cls
        self.mult = mult
        self.cont = cont
        self.ref = ref
        self.bool_assignment = bool_assignment
        self.position = position

    def __eq__(self, other):
        return (
            self.name == other.name
            and self.cls == other.cls
            and self.mult == other.mult
            and self.cont == other.cont
            and self.ref == other.ref
            and self.bool_assignment == other.bool_assignment
        )


class TextXMetaClass(type):

    _tx_fqn: str
    _tx_attrs: dict[str, MetaAttr]
    _tx_inh_by: list[Any]
    _tx_position: int
    _tx_type: str
    _tx_metamodel: TextXMetaModel
    _tx_peg_rule: ParsingExpression

    def __repr__(cls):
        return f"<textx:{cls._tx_fqn} class at {id(cls)}>"


class TextXMetaModel(DebugPrinter):

    def __init__(
        self,
        file_name=None,
        classes=None,
        builtins=None,
        builtin_models=None,
        auto_init_attributes=True,
        ignore_case=False,
        skipws=True,
        ws=None,
        autokwd=False,
        memoization=False,
        textx_tools_support=False,
        use_regexp_group=False,
        **kwargs,
    ):
        global_repository = kwargs.pop("global_repository", False)
        if global_repository:
            from textx.scoping import GlobalModelRepository

            if isinstance(global_repository, GlobalModelRepository):
                self._tx_model_repository = global_repository
            else:
                self._tx_model_repository = GlobalModelRepository()

        super().__init__(**kwargs)

        self.model_param_defs = ModelParamDefinitions()
        self.model_param_defs.add("project_root", "the project root path")

        self.file_name = file_name
        self.rootcls = None

        self.builtins = builtins
        self.builtin_models = builtin_models

        self.user_classes = {}
        self.user_classes_provider = None
        self._used_rule_names_for_user_classes = set()
        if classes:
            if callable(classes):
                self.user_classes_provider = classes
            else:
                for c in classes:
                    self.user_classes[c.__name__] = c

        self.auto_init_attributes = auto_init_attributes
        self.ignore_case = ignore_case
        self.skipws = skipws
        self.ws = ws
        self.autokwd = autokwd
        self.memoization = memoization
        self.textx_tools_support = textx_tools_support
        self.use_regexp_group = use_regexp_group

        self._model_processors = []

        self._default_obj_processors = {
            "BOOL": lambda x: x == "1" or x.lower() == "true",
            "INT": lambda x: int(x),
            "FLOAT": lambda x: float(x),
            "STRICTFLOAT": lambda x: float(x),
            "STRING": lambda x: (
                x[1:-1].replace(r"\"", '"')
                if x[0] == '"'
                else x[1:-1].replace(r"\'", "'")
            ),
        }

        self.register_obj_processors({})

        self.scope_providers = {}

        self.namespaces = {}
        self._namespace_stack = []

        self._imported_namespaces = {}

        self.referenced_languages = {}

        self._enter_namespace("__base__")

        base_id = self._new_class("ID", ID, 0)
        base_string = self._new_class("STRING", STRING, 0)
        base_bool = self._new_class("BOOL", BOOL, 0)
        base_int = self._new_class("INT", INT, 0)
        base_float = self._new_class("FLOAT", FLOAT, 0)
        base_strictfloat = self._new_class("STRICTFLOAT", STRICTFLOAT, 0)
        base_number = self._new_class(
            "NUMBER", NUMBER, 0, inherits=[base_strictfloat, base_int]
        )
        base_type = self._new_class(
            "BASETYPE",
            BASETYPE,
            0,
            inherits=[base_number, base_float, base_bool, base_id, base_string],
        )
        self._new_class(
            "OBJECT", OBJECT, 0, inherits=[base_type], rule_type=RULE_ABSTRACT
        )

        self._leave_namespace()

        if file_name:
            file_name = os.path.abspath(file_name)

        self.root_path = os.path.dirname(file_name) if file_name else None

        self._enter_namespace(self._namespace_for_file_name(file_name))

    def register_scope_providers(self, sp):
        self.scope_providers = sp
        for k, v in self.scope_providers.items():
            if isinstance(v, str):
                self.scope_providers[k] = create_rrel_scope_provider(v)

    def _namespace_for_file_name(self, file_name):
        if file_name is None or self.root_path is None:
            return None
        file_name = os.path.abspath(file_name)
        p = os.path
        q = p.splitext(p.relpath(file_name, start=self.root_path))[0]
        return ".".join(p.split(q)[1:])

    def _enter_namespace(self, namespace_name):
        """
        A namespace is usually an absolute file name of the grammar.
        A special namespace '__base__' is used for BASETYPE namespace.
        """
        if namespace_name not in self.namespaces:
            self.namespaces[namespace_name] = {}

            self._imported_namespaces[namespace_name] = [self.namespaces["__base__"]]

        self._namespace_stack.append(namespace_name)

    def _leave_namespace(self):
        """
        Leaves current namespace (i.e. grammar file).
        """
        self._namespace_stack.pop()

    def _new_import(self, import_name):
        pass

    def _new_class(
        self,
        name,
        peg_rule,
        position,
        position_end=None,
        inherits=None,
        root=False,
        rule_type=RULE_MATCH,
    ):
        """
        Creates a new class with the given name in the current namespace.
        Args:
            name(str): The name of the class.
            peg_rule(ParserExpression): An arpeggio peg rule used to match
                this class.
            position(int): A position in the input where class is defined.
            root(bool): Is this class a root class of the metamodel.
            rule_type: The type of the rule this meta-class is for. One of
                RULE_COMMON, RULE_ABSTRACT or RULE_MATCH.
        """

        class TextXClass(metaclass=TextXMetaClass):

            def __repr__(self):
                """
                Used for TextXClass bellow.
                """
                if hasattr(self, "name"):
                    return f"<{name}:{self.name}>"
                else:
                    return f"<textx:{self._tx_fqn} instance at {hex(id(self))}>"

        cls = TextXClass
        cls.__name__ = name

        self._init_class(cls, peg_rule, position, position_end, inherits, root, rule_type)

        return cls

    def _init_class(
        self,
        cls,
        peg_rule,
        position,
        position_end=None,
        inherits=None,
        root=False,
        rule_type=RULE_MATCH,
        external_attributes=False,
    ):
        """
        Setup meta-class special attributes, namespaces etc. This is called
        both for textX created classes as well as user classes.
        """
        cls._tx_metamodel = self
        cls._tx_filename = self.file_name

        cls._tx_attrs = OrderedDict()

        cls._tx_inh_by = inherits if inherits else []

        cls._tx_position = position

        cls._tx_position_end = position if position_end is None else position_end

        cls._tx_type = rule_type

        cls._tx_peg_rule = peg_rule
        if peg_rule:
            peg_rule._tx_class = cls

        current_namespace = self.namespaces[self._namespace_stack[-1]]
        cls._tx_fqn = self._cls_fqn(cls)
        current_namespace[cls.__name__] = cls

        if root:
            self.rootcls = cls

        if external_attributes:
            cls._tx_obj_attrs = {}

    def _cls_fqn(self, cls) -> str:
        """
        Returns fully qualified name for the class based on current namespace
        and the class name.
        """
        ns = self._namespace_stack[-1]
        if ns in ["__base__", None]:
            return cls.__name__
        else:
            return ns + "." + cls.__name__

    def _init_obj_attrs(self, obj):
        pass

    def _new_cls_attr(
        self,
        clazz,
        name,
        cls=None,
        mult=MULT_ONE,
        cont=True,
        ref=False,
        bool_assignment=False,
        position=0,
    ):
        pass

    def has_obj_processor(self, _type):
        pass

    def process(self, value, _type, filename, col, line, nchar=None):
        pass

    def validate(self):
        """
        Validates metamodel. Called after construction to check for some
        textX rules.
        """
        pass

    def validate_user_classes(self):
        """
        Validates user classes of the meta model.
        Called after construction of the main metamodel (not
        imported ones).
        """
        from textx.exceptions import TextXSemanticError

        for user_class in self.user_classes.values():
            if user_class.__name__ not in self._used_rule_names_for_user_classes:
                raise TextXSemanticError(
                    f"{user_class.__name__} class is not used in the grammar"
                )

    def __getitem__(self, name):
        """
        Search for and return class and peg_rule with the given name.
        Returns:
            TextXClass, ParsingExpression
        """
        if "." in name:
            namespace, name = name.rsplit(".", 1)
            if namespace in self.referenced_languages:
                language = self.referenced_languages[namespace]
                referenced_metamodel = metamodel_for_language(language)
                return referenced_metamodel[name]
            else:
                return self.namespaces[namespace][name]
        else:
            if name in self._current_namespace:
                return self._current_namespace[name]

            for namespace in self._imported_namespaces[self._namespace_stack[-1]]:
                if name in namespace:
                    return namespace[name]

            raise KeyError(f"{name} metaclass does not exists in the meta-model ")

    def __iter__(self):
        """
        Iterate over all classes in the current namespace and imported
        namespaces.
        """

        for name in self._current_namespace:
            yield self._current_namespace[name]

        for namespace in self._imported_namespaces[self._namespace_stack[-1]]:
            for name in namespace:
                yield namespace[name]

    def __contains__(self, name):
        """
        Check if given name is contained in the current namespace.
        The name can be fully qualified.
        """
        try:
            self[name]
            return True
        except KeyError:
            return False

    @property
    def _current_namespace(self):
        pass

    def model_from_str(
        self,
        model_str,
        file_name=None,
        debug=None,
        pre_ref_resolution_callback=None,
        encoding="utf-8",
        **kwargs,
    ):
        pass

    def model_from_file(self, file_name, encoding="utf-8", debug=None, **kwargs):
        pass

    def internal_model_from_file(
        self,
        file_name,
        encoding="utf-8",
        debug=None,
        pre_ref_resolution_callback=None,
        is_main_model=True,
        model_str=None,
        model_params=None,
    ):
        pass

    def register_model_processor(self, model_processor):
        pass

    def register_obj_processors(self, obj_processors):
        """
        Object processors are callables that will be called after
        each successful model object construction.
        Those callables receive model object as its parameter.
        Registration of new object processors will replace previous.

        Args:
            obj_processors(dict): A dictionary where key=class name,
                value=callable
        """
        self._obj_processors = dict(self._default_obj_processors)
        self._obj_processors.update(obj_processors)

    @property
    def _tx_model_param_definitions(self):
        pass


class TextXMetaMetaModel:

    def __init__(self):
        self._metamodel = None
        self.model_param_defs = ModelParamDefinitions()

    @property
    def metamodel(self):
        if self._metamodel is None:
            self._metamodel = metamodel_from_file(
                join(abspath(dirname(__file__)), "textx.tx")
            )
        return self._metamodel

    def model_from_str(self, model_str, debug=None, **kwargs):
        pass

    def model_from_file(self, file_name, encoding="utf-8", debug=None, **kwargs):
        pass

    def grammar_model_from_str(self, model_str, debug=None, **kwargs):
        pass

    def grammar_model_from_file(self, file_name, encoding="utf-8", debug=None, **kwargs):
        pass


textx = LanguageDesc(
    name="textX",
    pattern="*.tx",
    description="A meta-language for language definition",
    metamodel=lambda: TextXMetaMetaModel(),
)
