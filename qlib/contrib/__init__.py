# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""
qlib contrib module

This module contains additional contributions and extensions for qlib,
including data providers, models, strategies, and other utilities.
"""

# Import QMT integration module
try:
    from . import qmt
except ImportError:
    # QMT module requires optional dependencies
    pass