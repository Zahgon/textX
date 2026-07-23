
from os.path import abspath, dirname, isabs, join

import textx.scoping as scoping
from textx.exceptions import TextXSemanticError
from textx.scoping import Postponed

"""
This module defines scope providers to be used in conjunctions with a
textx.metamodel meta model.

See docs/scoping.md

"""


class PlainName:

    def __init__(self, multi_metamodel_support=True):
        """
        the default scope provider constructor

        Args:
            multi_metamodel_support: enable a AST based search, instead
            of using the parser._instances
        """
        self.multi_metamodel_support = multi_metamodel_support
        pass

    def __call__(self, obj, attr, obj_ref):
        """
        the default scope provider

        Args:
            obj: unused (used for multi_metamodel_support)
            attr: unused
            obj_ref: the cross reference to be resolved

        Returns:
            the resolved reference or None
        """
        from textx.const import RULE_ABSTRACT, RULE_COMMON
        from textx.model import ObjCrossRef
        from textx.scoping.tools import get_parser

        if obj_ref is None:
            return None  # an error! (see model.py: resolve_refs (TODO check)

        assert type(obj_ref) is ObjCrossRef, type(obj_ref)

        if get_parser(obj).debug:
            get_parser(obj).dprint(
                f"Resolving obj crossref: {obj_ref.cls}:{obj_ref.obj_name}"
            )

        def _inner_resolve_link_rule_ref(cls, obj_name):
            pass

        if self.multi_metamodel_support:
            from textx import get_children, get_model, textx_isinstance

            result_lst = get_children(
                lambda x: (
                    hasattr(x, "name")
                    and x.name == obj_ref.obj_name
                    and textx_isinstance(x, obj_ref.cls)
                ),
                get_model(obj),
            )
            if len(result_lst) == 1:
                result = result_lst[0]
            elif len(result_lst) > 1:
                line, col = get_parser(obj).pos_to_linecol(obj_ref.position)
                raise TextXSemanticError(
                    f"name {obj_ref.obj_name} is not unique.",
                    line=line,
                    col=col,
                    filename=get_model(obj)._tx_filename,
                )
            else:
                result = None
        else:
            result = _inner_resolve_link_rule_ref(obj_ref.cls, obj_ref.obj_name)
        return result  # error handled outside


class FQN:

    def __init__(self, scope_redirection_logic=None):
        """
        Args:
            scope_redirection_logic: this callable gets a
            named model being processed. **(a)** This callable
            is required to return a list of elements,
            in which the FQN provider continues to
            search for named elements (you may also
            return an empty list of a list with one
            element). **(b)** The scope_redirection_logic may
            also return a Postponed object. **(c)** The
            scope_redirection_logic is not applied for the
            object containing the reference to be resolved
            (in order to prevent getting circular dependencies).
        """
        self.scope_redirection_logic = scope_redirection_logic

    def __call__(self, current_obj, attr, obj_ref):
        """
        find a fully qualified name.
        Use this callable as scope_provider in a meta-model:
          my_metamodel.register_scope_provider(
            {"*.*":textx.scoping.providers.FQN})

        Args:
            current_obj: object corresponding a instance of an
                         object (rule instance)
            attr: the referencing attribute (unused)
            obj_ref: ObjCrossRef to be resolved

        Returns: None or the referenced object
        """

        def _find_obj_fqn(p, fqn_name, cls):
            pass

        def _find_referenced_obj(p, name, cls):
            pass

        from textx.model import ObjCrossRef

        assert type(obj_ref) is ObjCrossRef, type(obj_ref)
        obj_cls, obj_name = obj_ref.cls, obj_ref.obj_name
        return _find_referenced_obj(current_obj, obj_name, obj_cls)


class ImportURI(scoping.ModelLoader):

    def __init__(
        self,
        scope_provider,
        glob_args=None,
        search_path=None,
        importAs=False,
        importURI_converter=None,
        importURI_to_scope_name=None,
    ):
        """
        Creates a new ImportURI Provider.
        Args:
            scope_provider: The underlying scope provider to be used to locate
                mode items
            glob_args: arguments for the glob module (you can load model
                elements using globbing. With this arg you can enable, e.g.,
                recursion while globbing. This option is irrelevant when
                using a search path.
            search_path: a list with path strings used to find files. Without
                this information (None), the current model file location
                indicates where to search files.
            importAs: activate importAs feature (see class documentation).
            importURI_converter: Callable to convert the importURI attribute
                to a filename pattern (default: None).
            importURI_to_scope_name: Callable to define a name based on the
                rule instance containing the importURI attribute. With this
                you can set the name of the importURI object to something
                dependent of the original importURI value (caution: for an
                FQN based lookup, this name should NOT contain dots '.').

        """
        from textx.scoping import ModelLoader

        ModelLoader.__init__(self)
        self.scope_provider = scope_provider
        if (glob_args is not None) and (search_path is not None):
            raise Exception("you cannot use globbing together with a search path")
        self.glob_args = {}
        self.search_path = search_path
        self.importAs = importAs
        if importURI_converter is not None:
            self.importURI_converter = importURI_converter
        else:
            self.importURI_converter = lambda x: x
        self.importURI_to_scope_name = importURI_to_scope_name
        if glob_args:
            self.set_glob_args(glob_args)

    def set_glob_args(self, glob_args):
        self.glob_args = glob_args

    def _load_referenced_models(self, model, encoding):
        pass

    def load_models(self, model, encoding="utf-8"):
        pass

    def __call__(self, obj, attr, obj_ref):
        from textx.model import ObjCrossRef, get_model

        assert type(obj_ref) is ObjCrossRef, type(obj_ref)


        model = get_model(obj)
        model_repository = model._tx_model_repository

        ret = self.scope_provider(obj, attr, obj_ref)
        if ret:
            return ret

        for m in model_repository.local_models:
            ret = self.scope_provider(m, attr, obj_ref)
            if ret:
                return ret

        if model._tx_metamodel.builtin_models:
            for m in model._tx_metamodel.builtin_models:
                ret = self.scope_provider(m, attr, obj_ref)
                if ret:
                    return ret
        return None


def follow_loaded_models_scope_redirection_logic(obj, scope_redirection_logic):
    lst = []
    if scope_redirection_logic is not None:
        lst = scope_redirection_logic(obj)
        assert lst is not None, "scope_redirection_logic must not return None"
        if type(lst) is Postponed:
            return lst
    if hasattr(obj, "_tx_loaded_models"):
        lst = lst + obj._tx_loaded_models
    return lst


class FQNImportURI(ImportURI):

    def __init__(
        self,
        glob_args=None,
        search_path=None,
        importAs=False,
        importURI_converter=None,
        importURI_to_scope_name=None,
        scope_redirection_logic=None,
    ):
        if importAs:

            def my_scope_redirection_logic_def(obj):
                pass

            my_scope_redirection_logic = my_scope_redirection_logic_def
        else:
            my_scope_redirection_logic = scope_redirection_logic
        ImportURI.__init__(
            self,
            FQN(scope_redirection_logic=my_scope_redirection_logic),
            glob_args=glob_args,
            search_path=search_path,
            importAs=importAs,
            importURI_converter=importURI_converter,
            importURI_to_scope_name=importURI_to_scope_name,
        )


class PlainNameImportURI(ImportURI):

    def __init__(self, glob_args=None, search_path=None, importURI_converter=None):
        ImportURI.__init__(
            self,
            PlainName(),
            glob_args=glob_args,
            search_path=search_path,
            importURI_converter=importURI_converter,
        )


class GlobalRepo(ImportURI):

    def __init__(self, scope_provider, filename_pattern=None, glob_args=None):
        ImportURI.__init__(self, scope_provider, glob_args=glob_args)
        self.filename_pattern_list = []
        self.models_to_be_added_directly = []
        if filename_pattern:
            self.register_models(filename_pattern)

    def register_models(self, filename_pattern):
        """
        register models into provider object - visible for all

        Args:
            filename_pattern: the pattern (e.g. file.myext or dir/**/*.myext)

        Returns:
            None
        """
        self.filename_pattern_list.append(filename_pattern)

    def _load_referenced_models(self, model, encoding):
        pass

    def add_model(self, model):
        pass

    def load_models_in_model_repo(
        self, global_model_repo=None, encoding="utf-8", **kwargs
    ):
        pass


class FQNGlobalRepo(GlobalRepo):

    def __init__(self, filename_pattern=None, glob_args=None):
        GlobalRepo.__init__(self, FQN(), filename_pattern, glob_args=glob_args)


class PlainNameGlobalRepo(GlobalRepo):

    def __init__(self, filename_pattern=None, glob_args=None):
        GlobalRepo.__init__(self, PlainName(), filename_pattern, glob_args=glob_args)


class RelativeName:

    def __init__(self, path_to_container_object):
        """
        Here, you specify the path from the instance to the methods:
        The path is given in a dot-separated way: "classref.methods". Then a
        concrete method "f" is searched as "classref.methods.f".

        Args:
            path_to_container_object: This identifies (starting from the
            instance) how to find the methods.
        """
        self.path_to_container_object = path_to_container_object
        self.postponed_counter = 0

    def get_reference_propositions(self, obj, attr, name_part):
        pass

    def __call__(self, obj, attr, obj_ref):
        lst = self.get_reference_propositions(obj, attr, obj_ref.obj_name)
        if type(lst) is Postponed:
            return lst
        lst = [x for x in lst if x.name == obj_ref.obj_name]
        if len(lst) > 0:
            return lst[0]
        else:
            return None


class ExtRelativeName:

    def __init__(self, path_to_definition_object, path_to_target, path_to_extension):
        self.path_to_definition_object = path_to_definition_object
        self.path_to_target = path_to_target
        self.path_to_extension = path_to_extension
        self.postponed_counter = 0

    def get_reference_propositions(self, obj, attr, name_part):
        pass

    def __call__(self, obj, attr, obj_ref):
        lst = self.get_reference_propositions(obj, attr, obj_ref.obj_name)
        if type(lst) is Postponed:
            return lst
        lst = [x for x in lst if x.name == obj_ref.obj_name]
        if len(lst) > 0:
            return lst[0]
        else:
            return None
