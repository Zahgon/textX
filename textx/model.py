
from __future__ import annotations

import traceback
from collections import OrderedDict
from collections.abc import Callable
from contextlib import suppress
from typing import TYPE_CHECKING, Any, TypeVar

from arpeggio import EOF, NoMatch, Parser, Sequence, Terminal

from textx.const import (
    MULT_ASSIGN_ERROR,
    MULT_ONE,
    MULT_ONEORMORE,
    MULT_OPTIONAL,
    MULT_ZEROORMORE,
    RULE_ABSTRACT,
    RULE_MATCH,
    UNKNOWN_OBJ_ERROR,
)
from textx.exceptions import TextXError, TextXSemanticError, TextXSyntaxError
from textx.lang import PRIMITIVE_PYTHON_TYPES
from textx.scoping import Postponed, get_included_models, remove_models_from_repositories
from textx.scoping.providers import PlainName as DefaultScopeProvider

if TYPE_CHECKING:
    from textx.metamodel import TextXMetaModel

__all__ = ["get_children_of_type", "get_parent_of_type", "get_model", "get_metamodel"]


T = TypeVar("T")


def textx_isinstance(obj: Any, obj_cls: type[Any]) -> bool:
    """
    This function determines, if a textx object is an instance of a
     textx class.
    Args:
        obj: the object to be analyzed
        obj_cls: the class to be checked

    Returns:
        True if obj is an instance of obj_cls.
    """
    if obj_cls.__name__ == "OBJECT":
        return True
    if isinstance(obj, obj_cls):
        return True
    if (
        hasattr(obj_cls, "_tx_fqn")
        and hasattr(obj, "_tx_fqn")
        and obj_cls._tx_fqn == obj._tx_fqn
    ):
        return True
    if hasattr(obj_cls, "_tx_inh_by"):
        for cls in obj_cls._tx_inh_by:
            if textx_isinstance(obj, cls):
                return True
    return False


def get_model(obj: T) -> Any:
    """
    Finds model root element for the given object.
    """
    p = obj
    while hasattr(p, "parent"):
        p = p.parent
    return p


def get_metamodel(obj: Any) -> TextXMetaModel:
    """
    Returns metamodel of the given object's model.
    """
    return get_model(obj)._tx_metamodel


def get_parent_of_type(typ: str | type[T], obj: Any) -> T | None:
    """
    Finds first object up the parent chain of the given type.
    If no parent of the given type exists None is returned.

    Args:
        typ(str or python class): The type of the model object we are
            looking for.
        obj (model object): Python model object which is the start of the
            search process.
    """
    if not isinstance(typ, str):
        typ = typ.__name__

    while hasattr(obj, "parent"):
        obj = obj.parent
        if obj.__class__.__name__ == typ:
            return obj
    return None


def get_children(
    selector: Callable[[Any], bool],
    root: Any,
    children_first: bool = False,
    should_follow: Callable[[Any], bool] = lambda obj: True,
) -> list[Any]:
    """
    Returns a list of all model elements that satisfies the given predicate
    starting from the `root` element. The search process will follow containment
    links only. Non-containing references shall not be followed.

    Args:
        selector(callable): a predicate to decide if the object is of interest.
        root (model object): Python model object which is the start of the
            search process.
        children_first (bool): a flag indicating whether children will be
            returned before their parents (default=False)
        should_follow(callable): A predicate to decide if the element should be
            traversed.
    """
    collected = []
    collected_ids = set()

    def follow(elem):
        if id(elem) in collected_ids:
            return

        cls = elem.__class__

        if not children_first and hasattr(cls, "_tx_attrs") and selector(elem):
            collected.append(elem)
            collected_ids.add(id(elem))

        if hasattr(cls, "_tx_attrs"):
            for attr_name, attr in cls._tx_attrs.items():
                if attr.cont:
                    if attr.mult in (MULT_ONE, MULT_OPTIONAL):
                        new_elem = getattr(elem, attr_name)
                        if new_elem is not None and should_follow(new_elem):
                            follow(new_elem)
                    else:
                        new_elem_list = getattr(elem, attr_name)
                        if new_elem_list:
                            for new_elem in new_elem_list:
                                if should_follow(new_elem):
                                    follow(new_elem)

        if children_first and hasattr(cls, "_tx_attrs") and selector(elem):
            collected.append(elem)
            collected_ids.add(id(elem))

    follow(root)
    return collected


def get_children_of_type(
    typ: str | type[T],
    root: Any,
    children_first: bool = False,
    should_follow: Callable[[Any], bool] = lambda obj: True,
) -> list[T]:
    """
    Returns a list of all model elements of type 'typ' starting from model
    element 'root'. The search process will follow containment links only.
    Non-containing references shall not be followed.

    Args:
        typ(str or python class): The type of the model object we are
            looking for.
        root (model object): Python model object which is the start of the
            search process.
        children_first (bool): a flag indicating whether children will be
            returned before their parents (default=False)
        should_follow(callable): A predicate to decide if the element should be
            traversed.
    """

    if not isinstance(typ, str):
        typ = typ.__name__

    return get_children(
        lambda x: x.__class__.__name__ == typ,
        root,
        children_first=children_first,
        should_follow=should_follow,
    )


def get_location(model_obj: Any) -> dict[str, Any]:
    """
    Args:
        model_obj: the model object of interest

    Returns:
        the line, col, nchar and filename of the model element.
        The filename may be None.
        This function may be used to fill exceptions
    """
    from textx.model import get_model

    the_model = get_model(model_obj)
    line, col = the_model._tx_parser.pos_to_linecol(model_obj._tx_position)
    nchar = model_obj._tx_position_end - model_obj._tx_position
    return {"line": line, "col": col, "nchar": nchar, "filename": the_model._tx_filename}


def textxerror_wrap(obj_processor: Callable[[T], Any]) -> Callable[[T], Any]:
    """
    This is a decorator to wrap your object processors
    if you desire to automatically convert any exception
    into a TextXError (with file/position information).

    This is useful when non-textx exceptions are used
    to indicate a problem in a model file:

    ```
    @textxerror_wrap
    def date_converter(model_date):
        from datetime import datetime
        return datetime(day=model_date.d, month=model_date.m, year=model_date.y)
    ```
    Args:
        obj_processor: an object processor (a callable)

    Returns:
        the decorated object processor
    """

    def wrapper(obj):
        pass

    return wrapper


class ObjCrossRef:

    def __init__(self, obj_name, cls, position, scope_provider, match_rule_name):
        self.obj_name = obj_name
        self.cls = cls
        self.position = position
        self.scope_provider = scope_provider
        self.match_rule_name = match_rule_name


class RefRulePosition:

    def __init__(
        self, name, ref_pos_start, ref_pos_end, def_file_name, def_pos_start, def_pos_end
    ):
        self.name = name
        self.ref_pos_start = ref_pos_start
        self.ref_pos_end = ref_pos_end
        self.def_file_name = def_file_name
        self.def_pos_start = def_pos_start
        self.def_pos_end = def_pos_end


def get_model_parser(top_rule, comments_model, **kwargs):
    pass


def parse_tree_to_objgraph(
    parser,
    parse_tree,
    file_name=None,
    pre_ref_resolution_callback=None,
    is_main_model=True,
    encoding="utf-8",
):
    pass


def _start_model_construction(model):
    pass


def _end_model_construction(model):
    pass


def _remove_all_affected_models_in_construction(model):
    pass


class ReferenceResolver:

    def __init__(self, parser, model, pos_crossref_list):
        self.parser = parser
        self.model = model
        self.pos_crossref_list = pos_crossref_list  # tool support
        self.delayed_crossrefs = []

    def has_unresolved_crossrefs(self, obj, attr_name=None):
        """
        Args:
            obj: has this object unresolved crossrefs in its fields
            (non recursively)

        Returns:
            True (has unresolved crossrefs) or False (else)
        """
        if get_model(obj) != self.model:
            return get_model(obj)._tx_reference_resolver.has_unresolved_crossrefs(obj)
        else:
            for crossref_obj, attr, _ in self.parser._crossrefs:
                if crossref_obj is obj and ((not attr_name) or attr_name == attr.name):
                    return True
            return False

    def resolve_one_step(self):
        pass
