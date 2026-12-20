import asyncio
import json
from pathlib import Path

LINE_LIMIT = 64 * 1024 * 1024
NUMBER = {"type": ["number", "null"]}
TEXT = {"type": ["string", "null"]}


class JobFailed(Exception):
    pass


def schema_object(properties):
    return {"type": "object", "additionalProperties": False, "required": list(properties), "properties": properties}


def fill(template, values):
    text = Path(template).read_text()
    for key, value in values.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def _step(block, finishing):
    name, given = block["name"], block.get("input", {})
    if name == "Read":
        return f"Looking at {Path(given.get('file_path', '')).name}"
    if name == "StructuredOutput":
        return finishing
    return given.get("description") or name


def _progress(event, finishing):
    if event.get("type") != "assistant":
        return
    for block in event["message"].get("content", []):
        if block.get("type") == "text" and block["text"].strip():
            yield {"kind": "say", "text": block["text"].strip()}
        elif block.get("type") == "tool_use":
            yield {"kind": "step", "text": _step(block, finishing)}


async def run(prompt, schema, cwd, add_dirs=(), on_progress=lambda line: None, timeout=900, finishing="Writing up the answer"):
    extra = [arg for folder in add_dirs for arg in ("--add-dir", str(Path(folder).resolve()))]
    proc = await asyncio.create_subprocess_exec(
        "claude", "-p", prompt,
        "--output-format", "stream-json", "--verbose",
        "--json-schema", json.dumps(schema),
        "--allowedTools", "Read", "Bash",
        *extra,
        cwd=Path(cwd).resolve(), stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        limit=LINE_LIMIT,
    )

    async def events():
        reply = None
        async for line in proc.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            for found in _progress(event, finishing):
                on_progress(found)
            if event.get("type") == "result":
                reply = event
        return reply

    try:
        reply, stderr, _ = await asyncio.wait_for(asyncio.gather(events(), proc.stderr.read(), proc.wait()), timeout)
    except BaseException:
        proc.kill()
        await proc.wait()
        raise
    if reply is None:
        raise JobFailed(stderr.decode().strip() or f"exit {proc.returncode}")
    if reply.get("is_error") or "structured_output" not in reply:
        raise JobFailed(reply.get("result") or "no structured output")
    return reply["structured_output"], reply
