import logging
import os
import sys

from textx.registration import generator_description

try:
    import click
except ImportError as e:
    raise Exception(
        "textX must be installed with CLI dependencies to use "
        "textx command.\npip install textX[cli]"
    ) from e
from textx import (
    TextXError,
    TextXRegistrationError,
    language_for_file,
    metamodel_for_file,
    metamodel_for_language,
    metamodel_from_file,
)

logger = logging.getLogger(__name__)


def generate(textx):
    pass
