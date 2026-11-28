---
name: clickup-api
description: Use the repository's ClickUp API client when reading or changing ClickUp tasks, especially when the connected ClickUp integration is unavailable, rate limited, or returning errors.
metadata:
  short-description: Access ClickUp through this project's API client
---

# ClickUp API for this project

Use this skill when a task requires ClickUp data or an operation and the connected ClickUp integration is failing, rate limited, or does not expose the needed operation. This project already has a REST API client in `src/clickup.py` and agent tool wrappers in `src/agent.py`; inspect those files before making API calls or changing behavior.

## Credentials and safety

- The client reads `CLICKUP_API_KEY` from the process environment, then from the root `.env` file. Never print, log, include in a prompt, or commit the token.
- Use the existing client functions rather than constructing a separate authentication flow. The API base URL is ClickUp API v2 and requests have a 15 second timeout.
- A failed API call must be reported as a failure. Do not claim an operation succeeded when the helper returns `False`, `None`, or an empty result after an error.
- Treat writes as real external changes. Only create or modify tasks when the user's request or the active workflow explicitly calls for that operation. Confirm the task/list ID and intended values from available context before writing.
- Do not retry indefinitely on rate limits or transient errors. Make at most one retry after a short wait when appropriate; if it still fails, surface the error and continue any independent work that does not require ClickUp.

## Available client operations

Import from `src.clickup`:

- `get_tasks_with_status(view_id, status_name=None)` lists tasks in a view, paging through results and optionally filtering status locally.
- `get_task_decription(task_id)` returns a task description (the function name is spelled this way in the existing module).
- `move_task_to_status(task_id, status_name)` changes status.
- `add_description_to_task(task_id, description)` replaces the task description.
- `create_task(list_id, task_name, description="", status="PENDENTE")` creates a task and returns its ID.

The equivalent tools registered on the Agno agents in `src/agent.py` are `list_clickup_tasks`, `get_clickup_task_description`, `update_clickup_task_status`, `update_clickup_task_description`, and `create_clickup_task`. Prefer these tools when operating as one of those agents. When working as Codex in this repository, use the Python client directly if execution is needed, or adjust its code only when the requested task involves implementation.

## Workflow

1. Determine the relevant task, view, or list ID from the user request or workflow context. Do not guess IDs.
2. Read first when a write depends on current task data. For a view, call `get_tasks_with_status`; for a task, fetch its description.
3. Perform only the requested operation with the existing helper.
4. Check the helper's return value and report the result plainly. If API access fails, explain that the task could not be completed through the API; do not silently skip required ClickUp work or imply that switching to API guarantees availability.

## Example

```python
from src.clickup import get_tasks_with_status, move_task_to_status

tasks = get_tasks_with_status("VIEW_ID", "IN PROGRESS")
# After identifying the intended task and being authorized to update it:
ok = move_task_to_status("TASK_ID", "REVIEW")
```
