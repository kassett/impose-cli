# Admin Tool Example

This example shows how to use Impose to expose the same project functions as both an admin CLI and a FastAPI router.

The command tree is generated from the Python package structure:

```text
admin_tool/
  application.py
  data.py
  middleware.py
  storage.py
  users.py
```

The example uses project structure to create command groups:

```text
admin-tool data seed-data
admin-tool storage move-s3-files
admin-tool users delete-user
```

It also demonstrates all middleware attachment points for generated API endpoints:

- App-wide middleware: every API endpoint requires `x-auth-user-scopes: admin`.
- Command-set middleware: every `users` endpoint writes an audit message.
- Single-endpoint middleware: `users delete-user` requires `x-admin-delete-approved: true`.

Run the CLI:

```sh
uv run python examples/admin_tool/cli.py data seed-data dev --rows 10
uv run python examples/admin_tool/cli.py users delete-user user-123 "duplicate account"
uv run python examples/admin_tool/cli.py storage move-s3-files s3://inbox/raw s3://archive/raw --dry-run
```

Use the same application as an API router:

```python
# examples/admin_tool/api.py
from admin_tool.application import application


app = application.api_app(title="Admin Tool")
```

The example only creates a FastAPI application. Run it however your project normally serves FastAPI apps. If you already have an app, include `application.api_router()` into it instead. The app-wide Impose middleware still applies to generated Impose endpoints when used as a router; it does not apply to unrelated routes in the parent app.

To run this example directly with uvicorn, make both the local `src` package and the example package importable:

```sh
export PYTHONPATH="$PWD/src:$PWD/examples/admin_tool${PYTHONPATH:+:$PYTHONPATH}"
```

From the repo root:

```sh
uvicorn api:app --app-dir examples/admin_tool
```

Or from the example directory:

```sh
cd examples/admin_tool
uvicorn api:app
```

Example request shape once mounted:

```sh
curl -X POST http://localhost:8000/admin/data/seed-data \
  -H 'content-type: application/json' \
  -H 'x-auth-user-scopes: admin' \
  -d '{"environment":"dev","rows":10}'
```

API requests without the `admin` scope fail before the function body runs.

The `users` command set has additional audit middleware:

```sh
curl -X PATCH http://localhost:8000/admin/users/disable-user \
  -H 'content-type: application/json' \
  -H 'x-auth-user: sam@example.com' \
  -H 'x-auth-user-scopes: admin' \
  -d '{"user_id":"user-123","ticket":"INC-42"}'
```

The `delete-user` endpoint has single-endpoint middleware that requires an explicit approval header:

```sh
curl -X DELETE http://localhost:8000/admin/users/delete-user/user-123/duplicate-account \
  -H 'x-auth-user: sam@example.com' \
  -H 'x-auth-user-scopes: admin' \
  -H 'x-admin-delete-approved: true'
```

The same call without `x-admin-delete-approved: true` fails before `delete_user()` runs.
