from __future__ import annotations

try:
    from examples.admin_tool.admin_tool.application import application
except ModuleNotFoundError:
    from admin_tool.application import application

app = application.api_app(title="Admin Tool")
