"""
MakeinWood — Developer Tools Module
Enables AI-driven code modifications with backup and rollback capabilities.
Only available in development mode with ENABLE_DEV_TOOLS=True
"""
from flask import Blueprint

dev_tools_bp = Blueprint('dev_tools', __name__)

from dev_tools import controllers
