from typing import List, Tuple


def parse_actions(response: str) -> List[Tuple[str, dict]]:
    """Very naive parser that extracts ``action: params`` lines.

    Example input::

        click: x=100 y=200
        type: text="Hello"

    Returns a list of ``(action_name, params_dict)``.
    """
    actions: List[Tuple[str, dict]] = []
    for line in response.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        name, raw = line.split(":", 1)
        name = name.strip().lower()
        params: dict = {}
        for part in raw.split():
            if "=" in part:
                k, v = part.split("=", 1)
                # Strip possible surrounding quotes
                v = v.strip('"\'')
                params[k] = v
        actions.append((name, params))
    return actions
