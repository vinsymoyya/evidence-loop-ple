"""Engineering task loop for the PLE WebSocket protocol."""

import asyncio
import base64
from dataclasses import dataclass
from io import BytesIO
import json
import os
from pathlib import PurePosixPath
import re
import shlex
from time import monotonic

import httpx
from PIL import Image, ImageOps

from prompts import BASELINE, REVIEWER, ROUTES, WORKER
import taskbridge


def schema(tool_name, description, required, **properties):
    return {
        "type": "function",
        "function": {
            "name": tool_name,
            "description": description,
            "parameters": {
                "type": "object", "properties": properties, "required": required,
            },
        },
    }


STRING = {"type": "string"}
STRINGS = {"type": "array", "items": STRING}
FILE_TOOLS = [
    schema("bash", "Run a command in the project container. Use small, targeted queries.",
           ["command"], command=STRING, seconds={"type": "integer"}),
    schema("read_text", "Read a bounded excerpt with line numbers from a project text file.",
           ["path"], path=STRING, start={"type": "integer"}, lines={"type": "integer"}),
    schema("write_text", "Write UTF-8 text to the stated path, creating parents; overwrites.",
           ["path", "text"], path=STRING, text=STRING),
    schema("inspect", "Reopen and check output paths, archive contents, or basic file format.",
           ["paths"], paths=STRINGS),
]
CHECKPOINT = schema(
    "checkpoint", "Save current work state and a factual handoff for timeout recovery.",
    ["outputs", "verified", "remaining"], outputs=STRINGS, verified=STRINGS, remaining=STRINGS,
)
VISION_TOOL = schema(
    "view", "See a PNG/JPEG or one 1-indexed PDF page. Crop coordinates are relative to the original page.",
    ["path"], path=STRING, page={"type": "integer"},
    crop={"type": "array", "items": {"type": "number"}},
)
MCP_TOOLS = [
    schema("mcp_search", "Search the available app tools; use exact name to get its full schema.",
           ["query"], query=STRING),
    schema("mcp_call", "Call a discovered app tool with its documented input arguments as JSON.",
           ["server", "name", "arguments"], server=STRING, name=STRING, arguments=STRING),
]

INSPECT = """
import csv, json, pathlib, stat, sys, zipfile
from xml.etree import ElementTree

for value in sys.argv[1:]:
    path = pathlib.Path(value)
    try:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise ValueError('symbolic link')
        if path.is_dir():
            import itertools
            names = [p.name for p in itertools.islice(path.iterdir(), 25)]
            print(json.dumps([value, 'directory', sorted(names)]))
            continue
        if not stat.S_ISREG(mode):
            raise ValueError('not a regular file')
        size = path.stat().st_size
        if not size:
            raise ValueError('empty file')
        suffix = path.suffix.lower()
        detail = ''
        if suffix in {'.zip', '.docx', '.xlsx', '.pptx', '.odt', '.ods'}:
            with zipfile.ZipFile(path) as archive:
                entries = archive.infolist()
                names = archive.namelist()
                roots = {'.docx': 'word/document.xml', '.xlsx': 'xl/workbook.xml',
                         '.pptx': 'ppt/presentation.xml', '.odt': 'content.xml',
                         '.ods': 'content.xml'}
                if suffix in roots:
                    part = archive.getinfo(roots[suffix])
                    if part.file_size <= 16_000_000:
                        ElementTree.fromstring(archive.read(part))
                if sum(e.file_size for e in entries) < 100_000_000 and archive.testzip():
                    raise ValueError('CRC mismatch')
                detail = f'{len(names)} members: {names[:12]}'
        elif suffix == '.pdf':
            with path.open('rb') as stream:
                head = stream.read(1024)
                stream.seek(max(0, size - 2048))
                if b'%PDF-' not in head or b'%%EOF' not in stream.read():
                    raise ValueError('PDF header or trailer missing')
        elif suffix == '.ifc':
            with path.open('rb') as stream:
                head = stream.read(32768)
                stream.seek(max(0, size - 1024))
                if (b'ISO-10303-21;' not in head or b'FILE_SCHEMA' not in head
                        or b'END-ISO-10303-21;' not in stream.read()):
                    raise ValueError('IFC STEP header, schema or trailer missing')
                detail = str(head.split(b'FILE_SCHEMA', 1)[1].split(b';', 1)[0][:100])
        elif suffix == '.json' and size < 16_000_000:
            with path.open(encoding='utf-8-sig') as stream:
                data = json.load(stream)
            detail = type(data).__name__
        elif suffix == '.csv':
            with path.open(encoding='utf-8-sig', newline='') as stream:
                detail = f'columns: {next(csv.reader(stream), [])}'
        elif suffix == '.py' and size < 2_000_000:
            import ast
            ast.parse(path.read_bytes(), filename=value)
        elif suffix in {'.md', '.txt'}:
            with path.open(encoding='utf-8', errors='replace') as stream:
                detail = stream.read(500)
        print(json.dumps([value, 'readable', size, detail]))
    except (OSError, ValueError, KeyError, SyntaxError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        print(json.dumps([value, 'check failed', str(error)]))
"""

RENDER_PDF = """
import shutil, subprocess, sys, tempfile
from pathlib import Path

path, page, *crop = sys.argv[1:]
output = None
try:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / 'page'
        poppler = shutil.which('pdftoppm')
        if poppler and not crop:
            subprocess.run([poppler, '-f', page, '-l', page, '-scale-to', '1500',
                            '-singlefile', '-png', path, str(root)], check=True)
            output = root.with_suffix('.png').read_bytes()
        else:
            import fitz
            with fitz.open(path) as pdf:
                sheet = pdf[int(page) - 1]
                bounds = sheet.rect
                if crop:
                    left, top, right, bottom = map(float, crop)
                    bounds = fitz.Rect(bounds.width * left, bounds.height * top,
                                       bounds.width * right, bounds.height * bottom)
                scale = 1500 / max(bounds.width, bounds.height)
                output = sheet.get_pixmap(matrix=fitz.Matrix(scale, scale),
                                          clip=bounds, alpha=False).tobytes('png')
        if len(output) > 2_000_000:
            raise ValueError('render exceeds 2 MB; request a smaller region')
        with tempfile.NamedTemporaryFile(prefix='ple-page-', suffix='.png', delete=False) as file:
            file.write(output)
            print(file.name)
except Exception as error:
    sys.exit(f'Page render failed: {error}')
"""

OUTPUT_STATE = """
import hashlib, json, os, pathlib, sys

paths = [pathlib.Path(value) for value in json.loads(sys.argv[1])]
relative = [path for path in paths if not path.is_absolute()]
cwd = pathlib.Path.cwd()
roots = [cwd] if cwd != pathlib.Path('/') else [pathlib.Path('/app'), pathlib.Path('/filesystem')]
candidates = {path for path in paths if path.is_absolute()}
for root in roots:
    candidates.update(root / path for path in relative)
    for index, (name, dirs, _files) in enumerate(os.walk(root)):
        directory = pathlib.Path(name)
        depth = len(directory.relative_to(root).parts)
        if index >= 256:
            break
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in {
            'input', 'inputs', 'node_modules', 'tests', 'verifier', '__pycache__'
        }) if depth < 5 else []
        for path in relative:
            if directory.parts[-len(path.parent.parts):] == path.parent.parts:
                candidates.add(directory / path.name)
state = {}
for path in sorted(candidates):
    try:
        if not path.is_file() or path.is_symlink():
            continue
        info = path.stat()
        if info.st_size <= 16_000_000:
            digest = hashlib.sha256()
            with path.open('rb') as source:
                for block in iter(lambda: source.read(131072), b''):
                    digest.update(block)
            identity = digest.hexdigest()
        else:
            identity = str(info.st_mtime_ns)
        state[str(path)] = [info.st_size, identity]
    except OSError:
        continue
print(json.dumps(state, separators=(',', ':')))
"""


@dataclass(frozen=True)
class Budget:
    work: int
    review: int
    repair: int
    tokens: int


BUDGETS = {
    "baseline": Budget(52, 0, 0, 12000),
    "lean": Budget(52, 0, 0, 12000),
    "balanced": Budget(52, 4, 8, 12000),
    "continuation": Budget(64, 0, 0, 12000),
    "deep": Budget(82, 7, 14, 18000),
}
INVENTORY = (
    "find . -maxdepth 3 "
    "\\( -name .git -o -name node_modules -o -name tests -o -name __pycache__ \\) "
    "-prune -o -type f -printf '%s %p\\n' | head -140; "
    "for t in python3 pdftotext pdftoppm libreoffice; do command -v \"$t\" || true; done"
)
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}
MAX_IMAGE_SOURCE = 8_000_000
MAX_IMAGE_PAYLOAD = 2_000_000
MAX_IMAGE_EDGE = 1800
MAX_REQUEST_CHARS = 66_000


def clip(text, limit=8500):
    if len(text) <= limit:
        return text
    tail = min(1800, limit // 4)
    return text[:limit - tail] + "\n[… excerpt truncated …]\n" + text[-tail:]


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def prepare_image(raw, crop):
    """Crop in source coordinates before resizing to the model's image budget."""
    if len(raw) > MAX_IMAGE_SOURCE:
        raise ValueError("source image exceeds 8 MB")
    try:
        with Image.open(BytesIO(raw), formats=("PNG", "JPEG")) as source:
            if source.width * source.height > 40_000_000:
                raise ValueError("source image exceeds 40 megapixels")
            image = ImageOps.exif_transpose(source)
            size = image.size
            if crop:
                left, top, right, bottom = crop
                box = (int(left * image.width), int(top * image.height),
                       int(right * image.width), int(bottom * image.height))
                if box[0] >= box[2] or box[1] >= box[3]:
                    raise ValueError("crop is smaller than one source pixel")
                image = image.crop(box)
            image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE))
            if image.mode not in ("RGB", "L"):
                background = Image.new("RGBA", image.size, "white")
                background.alpha_composite(image.convert("RGBA"))
                image = background.convert("RGB")
            with BytesIO() as buffer:
                image.save(buffer, "PNG")
                media_type, payload = "image/png", buffer.getvalue()
            if len(payload) > MAX_IMAGE_PAYLOAD:
                with BytesIO() as buffer:
                    image.save(buffer, "JPEG", quality=91, subsampling=0)
                    media_type, payload = "image/jpeg", buffer.getvalue()
            if len(payload) > MAX_IMAGE_PAYLOAD:
                raise ValueError("image is too large to send; request a smaller crop")
            return media_type, payload, size, image.size
    except Image.DecompressionBombError as exc:
        raise ValueError("source image exceeds the decoding limit") from exc


def whole(value, default, lower, upper):
    if type(value) is not int:
        return default
    return min(upper, max(lower, value))


def lines(value):
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError("expected a list of strings")
    return [clip(item.strip(), 500) for item in value[:30] if item.strip()]


def result_text(result):
    return clip(f"exit={result['exit_code']}; timed_out={result.get('timed_out', False)}\n{result['output']}")


def python_command(program, *args):
    return " ".join(["python3", "-c", shlex.quote(program), *map(shlex.quote, args)])


def routing(instruction):
    words = set(re.findall(r"[a-z]+", instruction.lower()))
    ranked = sorted(ROUTES.values(), key=lambda item: -len(words.intersection(item[0].split())))
    return "\n".join(hint for terms, hint in ranked[:2] if words.intersection(terms.split()))


def output_paths(instruction):
    """Find explicitly named files in deliverable directories of the task brief."""
    candidates = re.finditer(r"`([/\w .-]{2,260})`", instruction)
    outputs = {"output", "outputs", "deliverables", "submission"}
    paths = []
    for match in candidates:
        path = PurePosixPath(match[1])
        if not path.suffix or ".." in path.parts:
            continue
        if path.is_absolute() and path.parts[1] not in {"app", "filesystem"}:
            continue
        in_output_dir = outputs.intersection(part.lower() for part in path.parent.parts)
        prefix = instruction[max(0, match.start() - 72):match.start()]
        explicitly_created = re.search(
            r"\b(?:write|save|create|produce|deliver|emit)\b[^.!?`\n]{0,54}$", prefix, flags=re.I,
        )
        if in_output_dir or explicitly_created:
            paths.append(path.as_posix())
    return list(dict.fromkeys(paths))[:12]


async def file_state(session, paths, deadline):
    if not paths or deadline - monotonic() < 5:
        return None
    try:
        async with asyncio.timeout_at(deadline):
            result = await session.exec(python_command(OUTPUT_STATE, encoded(paths)), 25)
        if result["exit_code"] != 0:
            return None
        state = json.loads(result["output"])
        return state if isinstance(state, dict) else None
    except (TimeoutError, ValueError, taskbridge.TaskError):
        return None


def has_changed_output(initial, current):
    return any(size > 0 and initial.get(path) != [size, signature]
               for path, (size, signature) in current.items())


class ModelError(Exception):
    pass


class Model:
    def __init__(self, http, session, budget, max_context):
        self.http = http
        self.session = session
        self.budget = budget
        self.max_context = max_context
        self.name = os.environ["MODEL_NAME"]
        self.base_url = os.environ["MODEL_BASE_URL"].rstrip("/")
        self.key = os.environ.get("MODEL_API_KEY", "")
        self.claude = "claude" in self.name.lower()
        vision = os.environ.get("PLE_VISION")
        self.vision = vision == "1" if vision else self.name.lower().startswith(("gemini", "gemma4", "claude"))

    async def reply(self, messages, tools, seconds):
        prefix = messages[:2]
        recent = messages[2:]
        # Keep complete tool-call groups so a trimmed request is still valid.
        while len(recent) > 1 and sum(message_size(item) for item in prefix + recent) > self.max_context:
            cut = next((i for i in range(1, len(recent)) if recent[i]["role"] in {"assistant", "user"}), 0)
            if not cut:
                break
            recent = recent[cut:]
        if len(recent) < len(messages) - 2 and self.session.final_message:
            prefix = [*prefix, message("user", "Most recent saved handoff:\n" + self.session.final_message)]
        messages = prefix + recent
        if self.claude:
            messages = list(messages)
            for index in {0, len(messages) - 1}:
                item = messages[index]
                if isinstance(item.get("content"), str) and item["role"] != "tool":
                    messages[index] = {
                        **item, "content": [{"type": "text", "text": item["content"],
                                             "cache_control": {"type": "ephemeral"}}],
                    }
        payload = {"model": self.name, "messages": messages, "max_tokens": self.budget.tokens}
        if tools:
            payload.update(tools=tools, tool_choice="auto")
        effort = os.environ.get("PLE_EFFORT")
        if effort:
            payload["reasoning_effort"] = effort
        deadline = monotonic() + seconds
        for backoff in (2, 5, 15, None):
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ModelError("model deadline reached")
            try:
                async with asyncio.timeout(remaining):
                    response = await self.http.post(
                        self.base_url + "/chat/completions", json=payload,
                        headers={"Authorization": "Bearer " + self.key},
                    )
                if response.status_code < 400:
                    break
                if response.status_code not in {408, 429, 500, 502, 503, 504}:
                    raise ModelError(f"model rejected request (HTTP {response.status_code})")
            except (TimeoutError, httpx.TransportError):
                pass
            if backoff is None or backoff >= deadline - monotonic():
                raise ModelError("temporary model failure exhausted retry budget")
            await asyncio.sleep(backoff)
        try:
            data = response.json()
            completion = data["choices"][0]["message"]
            usage = data.get("usage") or {}
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
            await self.session.usage(
                self.name, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0),
                cached or usage.get("cache_read_input_tokens", 0),
            )
            return {"role": "assistant", "content": completion.get("content") or "",
                    **({"tool_calls": completion["tool_calls"]} if completion.get("tool_calls") else {})}
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelError("model returned an invalid chat completion") from exc


def message_size(item):
    content = item.get("content")
    if isinstance(content, list):
        return 5400 * len(content)
    return len(encoded(item))


class Tools:
    def __init__(self, session):
        self.session = session
        self.clients = {}
        self.catalogs = {}
        self.outputs = []

    async def execute(self, name, args):
        try:
            if name == "bash":
                return result_text(await self.session.exec(
                    args["command"], whole(args.get("seconds"), 120, 5, 600),
                )), None
            if name == "read_text":
                start = whole(args.get("start"), 1, 1, 10_000_000)
                count = whole(args.get("lines"), 100, 1, 300)
                path = shlex.quote(args["path"])
                result = await self.session.exec(
                    f"awk 'NR >= {start} && NR < {start + count} "
                    f"{{print NR \": \" substr($0, 1, 1800)}} "
                    f"NR >= {start + count} {{exit}}' < {path}", 20,
                )
                return result_text(result), None
            if name == "write_text":
                size = await self.session.write_file(args["path"], args["text"])
                return f"Wrote {size} bytes to {args['path']}", None
            if name == "inspect":
                return result_text(await self.session.exec(
                    python_command(INSPECT, *lines(args["paths"])[:16]), 30,
                )), None
            if name == "checkpoint":
                self.outputs = lines(args["outputs"])
                verified, remaining = lines(args["verified"]), lines(args["remaining"])
                handoff = [
                    heading + ":\n" + "\n".join("- " + item for item in items)
                    for heading, items in (("Deliverables", self.outputs), ("Checked", verified),
                                           ("Open items", remaining)) if items
                ]
                if not handoff:
                    raise ValueError("checkpoint has no content")
                self.session.final_message = "\n\n".join(handoff)[:6000]
                return "Checkpoint recorded.", None
            if name == "view":
                return await self.view(args)
            if name in {"mcp_search", "mcp_call"}:
                return await self.mcp(name, args), None
            return "Unknown tool.", None
        except (OSError, TypeError, ValueError, KeyError, taskbridge.TaskError, taskbridge.MCPError) as exc:
            return clip(f"Tool failed ({type(exc).__name__}): {exc}", 1000), None

    async def view(self, args):
        path = args["path"]
        label = path
        kind = PurePosixPath(path).suffix.lower()
        crop = args.get("crop") or []
        if crop and (
            len(crop) != 4 or not all(type(x) in (float, int) and 0 <= x <= 1 for x in crop)
            or crop[0] >= crop[2] or crop[1] >= crop[3]
        ):
            return "Crop must be [left, top, right, bottom] in 0–1 coordinates.", None
        crop_label = f", crop {crop}" if crop else ""
        temp = None
        if kind == ".pdf":
            page = whole(args.get("page"), 1, 1, 20_000)
            label += f", page {page}"
            result = await self.session.exec(
                python_command(RENDER_PDF, path, str(page), *map(str, crop)), 50,
            )
            if result["exit_code"]:
                return result_text(result), None
            temp = result["output"].strip()
            if not re.fullmatch(r"/tmp/ple-page-[\w-]+\.png", temp):
                return "Unexpected render output path.", None
            path, kind = temp, ".png"
            crop = []
        if kind not in IMAGE_SUFFIXES:
            return "Use a PNG, JPEG or a PDF page.", None
        try:
            result = await self.session.read_result(path)
            if not result.get("ok") or result.get("truncated") or result.get("size", 0) > MAX_IMAGE_SOURCE:
                return "Image is unavailable or exceeds the 8 MB source limit.", None
            raw = base64.b64decode(result["content_b64"], validate=True)
            mime, payload, original, rendered = prepare_image(raw, crop)
            url = f"data:{mime};base64,{base64.b64encode(payload).decode('ascii')}"
            detail = f"{label}{crop_label} ({original[0]}×{original[1]} source pixels, {rendered[0]}×{rendered[1]} sent)"
            return detail, {"type": "image_url", "image_url": {"url": url}}
        finally:
            if temp:
                await self.session.exec("rm -f -- " + shlex.quote(temp), 8)

    async def mcp(self, method, args):
        for server in self.session.task.get("mcp_servers", []):
            key = server["name"]
            if key in self.catalogs:
                continue
            client = taskbridge.MCPClient(self.session, server["url"])
            await client.initialize()
            self.catalogs[key] = await client.list_tools()
            self.clients[key] = client
        if method == "mcp_search":
            query = args["query"][:150].lower().strip()
            terms = set(re.findall(r"[a-z0-9]+", query))
            hits = []
            for server, entries in self.catalogs.items():
                for entry in entries:
                    name = entry["name"]
                    description = entry.get("description") or ""
                    if name.lower() == query:
                        return clip(encoded({"server": server, **entry}), 14000)
                    label_terms = set(re.findall(r"[a-z0-9]+", name.lower()))
                    all_terms = label_terms | set(re.findall(r"[a-z0-9]+", description.lower()))
                    score = 5 * len(terms & label_terms) + len(terms & all_terms)
                    if score or not terms:
                        hits.append((-score, server, name, clip(description, 160)))
            return encoded([hit[1:] for hit in sorted(hits)[:18]])
        server, name = args["server"], args["name"]
        if not any(entry["name"] == name for entry in self.catalogs.get(server, [])):
            return "Tool unavailable. Use mcp_search to discover the name and schema."
        parameters = args["arguments"]
        if isinstance(parameters, str):
            parameters = json.loads(parameters)
        if not isinstance(parameters, dict):
            raise ValueError("arguments must be a JSON object or a string encoding one")
        result = await self.clients[server].call_tool(name, parameters)
        return clip(encoded(result), 14000)


def message(role, content):
    return {"role": role, "content": content}


def text_tool_call(content, allowed, index):
    """Recognize tool-shaped prose and normalize a complete permitted request."""
    if not isinstance(content, str) or not allowed:
        return None, False
    content = content.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", content, flags=re.S | re.I)
    if fence:
        content = fence[1]
    if not content.startswith("{"):
        return None, False
    try:
        value, end = json.JSONDecoder().raw_decode(content)
    except ValueError:
        return None, False
    if not isinstance(value, dict) or set(value) != {"name", "arguments"}:
        return None, False
    name, params = value["name"], value["arguments"]
    if content[end:].strip() or not isinstance(name, str) or name not in allowed or not isinstance(params, dict):
        return None, True
    return {"id": f"call_recovered_{index}", "type": "function",
            "function": {"name": name, "arguments": encoded(params)}}, True


async def loop(model, executor, messages, schemas, turns, deadline):
    allowed = {tool["function"]["name"] for tool in schemas}
    nudges = 0
    for index in range(turns):
        remaining = deadline - monotonic()
        if remaining < 1:
            break
        if index == turns - 2 and allowed:
            messages.append(message("user", "Wrap up now. Save the best usable deliverables and report open gaps."))
        reply = await model.reply(messages, schemas, min(remaining, 1080))
        calls = reply.get("tool_calls", [])
        if not calls:
            recovered, resembles_call = text_tool_call(reply["content"], allowed, len(messages))
            if recovered:
                calls = [recovered]
                reply = {"role": "assistant", "content": "", "tool_calls": calls}
            elif resembles_call:
                if nudges >= 2:
                    break
                nudges += 1
                messages.append(message(
                    "user", "The previous turn contained an invalid tool request. Send one valid "
                            "call using a tool from this list: " + ", ".join(sorted(allowed)) + ".",
                ))
                continue
        if not calls:
            if isinstance(reply["content"], str) and reply["content"].strip():
                return reply["content"].strip()
            if nudges >= 1:
                break
            nudges += 1
            messages.append(message("user", "Continue with a tool or give a concise final handoff."))
            continue
        messages.append(reply)
        images = []
        for call in calls:
            function = call.get("function") or {}
            name = function.get("name")
            if name not in allowed:
                text, image = "That tool is unavailable in this phase.", None
            else:
                try:
                    args = json.loads(function.get("arguments") or "{}")
                    if not isinstance(args, dict):
                        raise ValueError("arguments must be an object")
                    if monotonic() >= deadline:
                        raise TimeoutError
                    async with asyncio.timeout_at(deadline):
                        text, image = await executor.execute(name, args)
                except (TypeError, ValueError, TimeoutError) as exc:
                    text, image = f"Action was not completed: {type(exc).__name__}", None
            if image:
                images.append((text, image))
            messages.append({"role": "tool", "content": text, "tool_call_id": call["id"]})
        if images:
            parts = []
            for description, image in images[:3]:
                parts.extend((image, {"type": "text", "text": description}))
            messages.append(message("user", parts))
        # Retain the latest visual evidence; avoid re-sending a stack of already reviewed pages.
        image_turns = [item for item in messages if isinstance(item.get("content"), list)]
        for item in image_turns[:-1]:
            item["content"] = "Earlier image omitted from current context. Rerender if needed."
    return ""


async def solve(session):
    profile = os.environ.get("PLE_PROFILE", "balanced")
    budget = BUDGETS[profile]
    max_context = int(os.environ.get("PLE_CONTEXT_CHARS", MAX_REQUEST_CHARS))
    override = int(os.environ.get("PLE_MAX_OUTPUT_TOKENS", budget.tokens))
    budget = Budget(budget.work, budget.review, budget.repair, override)
    executor = Tools(session)
    instruction = session.task["instruction"]
    workdir = session.task.get("workdir", ".")
    seconds = session.time_left()
    seconds = 21600 if seconds is None else seconds
    end = monotonic() + max(1, seconds - 8)
    reserve = min(1500, seconds * 0.25) if budget.review and seconds >= 360 else 0
    session.final_message = "No completed deliverable was verified before the run ended."
    async with httpx.AsyncClient(timeout=httpx.Timeout(1100, connect=20)) as http:
        model = Model(http, session, budget, max_context)
        worker = BASELINE if profile == "baseline" else WORKER
        tools = list(FILE_TOOLS)
        if model.vision:
            tools.append(VISION_TOOL)
        if session.task.get("mcp_servers"):
            tools.extend(MCP_TOOLS)
        if profile != "baseline":
            tools.append(CHECKPOINT)
        context = f"Project workdir: {workdir}\n\nTask instruction:\n{instruction}"
        paths = output_paths(instruction) if profile != "baseline" and seconds > 90 else []
        initial_files = await file_state(session, paths, end - reserve)
        hint = routing(instruction)
        if hint and profile != "baseline":
            worker += "\n\nDomain checks to consider:\n" + hint
        if profile != "baseline" and seconds > 25:
            try:
                inventory = result_text(await session.exec(INVENTORY, 12))
            except taskbridge.TaskError:
                inventory = "Inventory unavailable; inspect the workspace directly."
            context += "\n\nInitial workspace inventory (relative paths, size in bytes):\n" + inventory
        thread = [message("system", worker), message("user", context)]
        summary = ""
        try:
            retry_turns = 4 if initial_files is not None else 0
            worker_deadline = end - reserve
            summary = await loop(model, executor, thread, tools, budget.work - retry_turns, worker_deadline)
            if initial_files is not None and worker_deadline - monotonic() > 45:
                current = await file_state(session, paths, worker_deadline)
                if current is not None and not has_changed_output(initial_files, current):
                    await session.log("Requested outputs were still absent or unchanged at handoff")
                    if summary:
                        thread.append(message("assistant", summary))
                    thread.append(message(
                        "user", "The workspace check found that these explicitly named outputs "
                                "are missing or unchanged from the initial project: " + encoded(paths)
                                + ". Use your tools now to produce the best supported deliverable. "
                                "If you cannot complete it, identify the missing work explicitly.",
                    ))
                    correction = await loop(model, executor, thread, tools, retry_turns, worker_deadline)
                    if correction:
                        summary = correction
                    final_state = await file_state(session, paths, worker_deadline)
                    if final_state is not None and not has_changed_output(initial_files, final_state):
                        summary = (summary + "\n\nWorkspace check: explicitly named outputs "
                                   "remain absent or unchanged.").strip()
        except ModelError as exc:
            await session.log(str(exc))
        if summary:
            session.final_message = summary[:9000]
        if not budget.review or end - monotonic() < 150 or not (summary or executor.outputs):
            return session.final_message

        await session.log("Starting independent engineering review")
        observations = "No filesystem paths were recorded at checkpoint."
        if executor.outputs:
            observations, _ = await executor.execute("inspect", {"paths": executor.outputs})
        report = [message("system", REVIEWER), message(
            "user", f"Task:\n{instruction}\n\nWorker handoff:\n{session.final_message}\n\n"
                    f"Deterministic checks of checkpoint paths:\n{observations}",
        )]
        review_tools = [tool for tool in tools if tool["function"]["name"] in {"inspect", "view", "read_text"}]
        try:
            feedback = await loop(model, executor, report, review_tools, budget.review,
                                  min(end - 85, monotonic() + max(110, reserve * 0.60)))
            if feedback and feedback.strip().upper().rstrip(".") != "PASS" and end - monotonic() > 30:
                thread.append(message("user", "Independent review found the following potential issues. "
                                      "Check and fix supported findings only, then reopen the changed "
                                      "artifacts and give the final handoff.\n" + feedback))
                repaired = await loop(model, executor, thread, tools, budget.repair, end)
                if repaired:
                    session.final_message = repaired[:9000]
        except ModelError as exc:
            await session.log(str(exc))
        return session.final_message
