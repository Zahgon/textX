
import codecs
import re
from typing import Dict

from arpeggio import (
    EOF,
    And,
    Match,
    NoMatch,
    Not,
    OneOrMore,
    Optional,
    OrderedChoice,
    Parser,
    ParserPython,
    ParsingExpression,
    RegExMatch,
    Sequence,
    StrMatch,
    UnorderedGroup,
    ZeroOrMore,
    visit_parse_tree,
)
from arpeggio import RegExMatch as _
from arpeggio.export import PMDOTExporter

from textx.scoping.rrel import RRELVisitor, rrel_expression

from .const import (
    MULT_ONE,
    MULT_ONEORMORE,
    MULT_OPTIONAL,
    MULT_ZEROORMORE,
    RULE_ABSTRACT,
    RULE_COMMON,
    RULE_MATCH,
    mult_lt,
)
from .exceptions import TextXError, TextXSemanticError, TextXSyntaxError

ESCAPE_SEQUENCE_RE = re.compile(
    r"""
    ( \\U........      # 8-digit hex escapes
    | \\u....          # 4-digit hex escapes
    | \\x..            # 2-digit hex escapes
    | \\[0-7]{1,3}     # Octal escapes
    | \\N\{[^}]+\}     # Unicode characters by name
    | \\[\\'"abfnrtv]  # Single-character escapes
    )""",
    re.UNICODE | re.VERBOSE,
)


def decode_escapes(s):
    pass


def textx_model():
    pass


def import_or_reference_stm():
    pass


def import_stm():
    pass


def reference_stm():
    pass


def language_alias():
    pass


def language_name():
    pass


def grammar_to_import():
    pass


def textx_rule():
    pass


def rule_params():
    pass


def rule_param():
    pass


def param_name():
    pass


def textx_rule_body():
    pass


def choice():
    pass


def sequence():
    pass


def repeatable_expr():
    pass


def expression():
    pass


def bracketed_choice():
    pass


def repeat_operator():
    pass


def repeat_modifiers():
    pass


def syntactic_predicate():
    pass


def simple_match():
    pass


def assignment():
    pass


def attribute():
    pass


def assignment_op():
    pass


def assignment_rhs():
    pass


def reference():
    pass


def rule_ref():
    pass


def obj_ref():
    pass


def rule_name():
    pass


def obj_ref_rule():
    pass


def class_name():
    pass


def str_match():
    pass


def re_match():
    pass


def ident():
    pass


def qualified_ident():
    pass


def integer():
    pass


def string_value():
    pass


def comment():
    pass


def comment_line():
    pass


def comment_block():
    pass


ID = _(r"[^\d\W]\w*\b", rule_name="ID", root=True)
BOOL = _(r"(True|true|False|false|0|1)\b", rule_name="BOOL", root=True)
INT = _(r"[-+]?[0-9]+", rule_name="INT", root=True)
FLOAT = _(
    r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?(?<=[\w\.])(?![\w\.])", "FLOAT", root=True
)
STRICTFLOAT = _(
    r"[+-]?(((\d+\.(\d*)?|\.\d+)([eE][+-]?\d+)?)|((\d+)([eE][+-]?\d+)))(?<=[\w\.])(?![\w\.])",
    "STRICTFLOAT",
    root=True,
)
STRING = _(r'("(\\"|[^"])*")|(\'(\\\'|[^\'])*\')', "STRING", root=True)
NUMBER = OrderedChoice(nodes=[STRICTFLOAT, INT], rule_name="NUMBER", root=True)
BASETYPE = OrderedChoice(
    nodes=[NUMBER, FLOAT, BOOL, ID, STRING], rule_name="BASETYPE", root=True
)

OBJECT = _(r"", rule_name="OBJECT", root=True)

BASE_TYPE_RULES = {
    rule.rule_name: rule
    for rule in [ID, BOOL, INT, FLOAT, STRICTFLOAT, STRING, NUMBER, BASETYPE]
}
BASE_TYPE_NAMES = list(BASE_TYPE_RULES.keys())
ALL_TYPE_NAMES = BASE_TYPE_NAMES + ["OBJECT"]

PRIMITIVE_PYTHON_TYPES = [int, float, str, bool]

for regex in [ID, BOOL, INT, FLOAT, STRICTFLOAT, STRING]:
    regex.compile()


def python_type(textx_type_name):
    """Return Python type from the name of base textx type."""
    return {
        "ID": str,
        "BOOL": bool,
        "INT": int,
        "FLOAT": float,
        "STRICTFLOAT": float,
        "STRING": str,
        "NUMBER": float,
        "BASETYPE": str,
    }.get(textx_type_name, textx_type_name)


class RuleCrossRef:

    def __init__(self, rule_name, cls, position, rrel_tree):
        self.rule_name = rule_name
        self.cls = cls
        self.position = position
        self.suppress = False
        self.scope_provider = None
        if rrel_tree is not None:
            from textx.scoping.rrel import create_rrel_scope_provider

            self.scope_provider = create_rrel_scope_provider(rrel_tree)

    def __str__(self):
        return self.rule_name


class ClassCrossRef:

    def __init__(self, cls_name, position=0):
        self.cls_name = cls_name
        self.position = position


class TextXVisitor(RRELVisitor):
    def __init__(self, grammar_parser, metamodel):
        self.grammar_parser = grammar_parser
        self.metamodel = metamodel
        self.debug = metamodel.debug

        flags = 0
        if metamodel.ignore_case:
            flags = re.IGNORECASE
        self.keyword_regex = re.compile(r"[^\d\W]\w*", flags)

        super().__init__()

    def visit_textx_model(self, node, children):
        pass

    def second_textx_model(self, model_parser):
        pass

    def _resolve_rule_refs(self, grammar_parser, model_parser):
        pass

    def _determine_rule_types(self, metamodel):
        pass

    def _resolve_cls_refs(self, grammar_parser, model_parser):
        pass

    def visit_import_stm(self, node, children):
        pass

    def visit_reference_stm(self, node, children):
        pass

    def visit_grammar_to_import(self, node, children):
        pass

    def visit_textx_rule(self, node, children):
        pass

    def visit_rule_name(self, node, children):
        pass

    def visit_rule_params(self, node, children):
        pass

    def visit_rule_param(self, node, children):
        pass

    def visit_rule_ref(self, node, children):
        pass

    def visit_textx_rule_body(self, node, children):
        pass

    def visit_sequence(self, node, children):
        pass

    def visit_choice(self, node, children):
        pass

    def visit_expression(self, node, children):
        pass

    def visit_repeat_modifiers(self, node, children):
        pass

    def visit_repeat_operator(self, node, children):
        pass

    def visit_repeatable_expr(self, node, children):
        pass

    def visit_assignment_rhs(self, node, children):
        pass

    def visit_assignment(self, node, children):
        pass

    def visit_str_match(self, node, children):
        pass

    def visit_re_match(self, node, children):
        pass

    def visit_obj_ref(self, node, children):
        pass

    def visit_integer(self, node, children):
        pass

    def visit_string_value(self, node, children):
        pass

    def bracketed_choice(self, node, children):
        pass


textX_parsers: Dict[bool, Parser] = {}


def language_from_str(language_def, metamodel, file_name):
    """
    Constructs parser and initializes metamodel from language description
    given in textX language.

    Args:
        language_def (str): A language description in textX.
        metamodel (TextXMetaModel): A metamodel to initialize.

    Returns:
        Parser for the new language.
    """

    if not isinstance(language_def, str):
        raise TextXError("textX accepts only strings.")

    if metamodel.debug:
        metamodel.dprint("*** PARSING LANGUAGE DEFINITION ***")

    if metamodel.debug in textX_parsers:
        parser = textX_parsers[metamodel.debug]
    else:
        parser = ParserPython(
            textx_model,
            comment_def=comment,
            ignore_case=False,
            reduce_tree=False,
            memoization=metamodel.memoization,
            debug=metamodel.debug,
            file=metamodel.file,
        )

        textX_parsers[metamodel.debug] = parser

    try:
        parse_tree = parser.parse(language_def, file_name)
    except NoMatch as e:
        e.eval_attrs()
        raise TextXSyntaxError(
            e.message, e.line, e.col, filename=e.parser.file_name, context=e.context
        ) from e

    lang_parser = visit_parse_tree(parse_tree, TextXVisitor(parser, metamodel))

    metamodel.validate()

    lang_parser.metamodel = metamodel
    metamodel._parser_blueprint = lang_parser

    if metamodel.debug:
        PMDOTExporter().exportFile(
            lang_parser.parser_model,
            f"{metamodel.rootcls.__name__}_parser_model.dot",
        )

    return lang_parser
