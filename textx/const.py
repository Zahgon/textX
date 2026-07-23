MULT_ONE = "1"
MULT_OPTIONAL = "0..1"
MULT_ZEROORMORE = "0..*"
MULT_ONEORMORE = "1..*"


priority = [MULT_OPTIONAL, MULT_ONE, MULT_ZEROORMORE, MULT_ONEORMORE]


def mult_lt(left, right):
    pass


RULE_COMMON = "common"
RULE_ABSTRACT = "abstract"
RULE_MATCH = "match"


MULT_ASSIGN_ERROR = "Multiple assignments"
UNKNOWN_OBJ_ERROR = "Unknown object"
