from __future__ import annotations

import ast
import copy
import json
import string
from dataclasses import dataclass
from pathlib import Path


def _json_string_literal(value: str) -> str:
    rendered = json.dumps(value, ensure_ascii=False)
    return (
        rendered.replace("\u0085", "\\u0085")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


_FUNCTION_NAME_MAP: dict[str, str] = {
    "range": "range numbers",
    "str": "text of",
    "len": "length of",
    "list": "list from",
    "dict": "map from",
    "set": "set from",
    "frozenset": "set from",
    "sum": "sum numbers",
    "any": "check any",
    "all": "check all",
    "int": "to integer",
    "float": "to number",
    "bool": "to boolean",
    "max": "largest of",
    "hash": "hash value",
    "issubclass": "is subclass",
    "min": "smallest of",
    "abs": "absolute of",
    "sorted": "sorted items",
    "reversed": "reversed items",
    "repr": "representation of",
    "round": "round number",
    "enumerate": "indexed items",
    "zip": "zipped items",
    "iter": "iterator from",
    "next": "next value",
    "map": "mapped items",
    "filter": "filtered items",
    "ord": "character code",
    "chr": "from character code",
    "__import__": "import module",
    "globals": "module globals",
    "vars": "attributes of",
    "dir": "attribute names",
    "setattr": "set property",
    "object": "blank",
    "tuple": "tuple from",
    "type": "class of",
    "callable": "is callable",
    "divmod": "quotient and remainder",
    "id": "object id",
    "property": "make property using getter",
    "print": "print value",
    "pow": "power",
    "hex": "hex representation",
    "format": "format value",
    "slice": "slice object",
}

_ISINSTANCE_HELPERS: dict[str, str] = {
    "str": "is text",
    "dict": "is map",
    "list": "is list",
    "int": "is integer",
    "bool": "is boolean",
    "float": "is float",
    "set": "is set",
    "frozenset": "is set",
    "tuple": "is tuple",
    "bytes": "is bytes",
    "bytearray": "is bytes",
    "staticmethod": "is method descriptor",
    "classmethod": "is method descriptor",
}

_DYNAMIC_MODULES: frozenset[str] = frozenset({
    "random", "atexit", "mimetypes", "binascii", "difflib", "traceback",
    "struct", "tomllib", "weakref", "ast", "decimal", "fractions",
    "statistics", "textwrap", "string", "pprint", "calendar",
    "functools", "ctypes", "zipfile", "ipaddress", "html", "webbrowser",
    "unicodedata", "tarfile", "glob", "fnmatch", "getpass", "select", "pty",
    "codecs", "warnings", "gzip", "ssl", "operator", "heapq", "bisect",
    "array", "posixpath", "ntpath", "pwd", "grp", "termios", "tty",
    "sysconfig", "linecache", "keyword", "token", "tokenize", "pkgutil",
    "locale", "xml", "msvcrt", "winreg",
    "asyncio", "fastapi", "aiohttp", "rich", "prompt_toolkit", "websockets",
    "PIL", "acp", "openai", "requests", "telegram", "mcp", "google",
    "discord", "starlette", "openpyxl", "pypdf", "qrcode", "docx",
    "tiktoken", "jwt", "playwright", "ruamel", "fire", "uvicorn",
    "slack_sdk", "packaging", "boto3", "httpcore", "cryptography",
    "truststore", "http", "unittest", "curses", "plistlib", "wave", "site",
    "gc", "zlib", "faulthandler", "email", "pydantic", "enum",
})


_MODULE_LIBRARY_MAP: dict[str, str] = {
    "csv": "stdlib",
    "json": "stdlib",
    "pathlib": "stdlib",
    "urllib": "stdlib",
    "numpy": "scientific",
    "pandas": "scientific",
    "scipy": "scientific",
    "nicegui": "nicegui",
    "p5": "p5",
}


_TRANSLATED_MODULES: frozenset[str] = frozenset({
    "os", "sys", "re", "time", "json", "shlex", "hashlib", "datetime",
    "logging", "pathlib", "contextlib", "uuid", "shutil", "tempfile",
    "threading", "subprocess", "base64", "platform", "math", "contextvars",
    "csv", "errno", "random", "atexit", "mimetypes", "binascii", "difflib",
    "traceback", "struct", "tomllib", "weakref", "ast", "decimal",
    "fractions", "statistics", "textwrap", "string", "pprint", "calendar",
    "functools", "ctypes", "zipfile", "ipaddress", "html", "webbrowser",
    "unicodedata", "tarfile", "glob", "fnmatch", "getpass", "select", "pty",
    "codecs", "warnings", "gzip", "ssl", "operator", "heapq", "bisect",
    "array", "posixpath", "ntpath", "pwd", "grp", "termios", "tty",
    "sysconfig", "linecache", "keyword", "token", "tokenize", "pkgutil",
    "locale", "xml", "msvcrt", "winreg",
    "asyncio", "fastapi", "aiohttp", "rich", "prompt_toolkit", "websockets",
    "PIL", "acp", "openai", "requests", "telegram", "mcp", "google",
    "discord", "starlette", "openpyxl", "pypdf", "qrcode", "docx",
    "tiktoken", "jwt", "playwright", "ruamel", "fire", "uvicorn",
    "slack_sdk", "packaging", "boto3", "httpcore", "cryptography",
    "truststore", "http", "unittest", "curses", "plistlib", "wave", "site",
    "gc", "zlib", "faulthandler", "email", "pydantic", "enum", "typing",
    "argparse", "sqlite3", "hmac", "socket", "collections", "urllib",
    "copy", "stat", "secrets", "types", "io", "queue", "itertools",
    "signal", "fcntl", "importlib", "inspect", "concurrent", "psutil", "httpx",
    "numpy",
    "mautrix", "pptx", "darwinian_evolver", "lark_oapi", "reportlab", "dotenv", "googleapiclient", "jsonschema",
    "winrt", "google_auth_oauthlib", "lxml", "pymupdf", "anthropic", "slack_bolt", "anyio", "pytest",
    "resource", "lzma", "zoneinfo", "_winapi", "tomli_w", "fastmcp", "transformers", "pinecone",
    "langchain_openai", "runpy", "vercel", "mutagen", "setuptools", "marker", "azure", "pillow_heif",
    "multiprocessing", "venv", "aiohttp_socks", "distlib", "pip", "configparser", "ptyprocess", "nemo_relay",
    "winpty", "win32con", "ntsecuritycon", "win32file", "win32security", "torch", "websocket", "datasets",
    "youtube_transcript_api", "markdown", "pilk", "microsoft_teams", "defusedxml", "selectors", "portalocker", "soundfile",
    "sounddevice", "sherpa_onnx", "huggingface_hub", "dmgbuild", "nacl", "wcwidth", "certifi", "croniter",
    "tracemalloc", "botocore", "mmap", "setproctitle", "builtins", "graphlib", "py_compile", "win32event",
    "win32gui", "win32api", "peft", "trl", "jinja2", "pickle", "imaplib", "smtplib",
    "urllib3", "olm", "filecmp", "ddgs", "exa_py", "firecrawl", "davey", "resvg_py",
    "_pytest", "bz2", "pypdfium2", "pymupdf4llm", "pywintypes", "daytona", "fal_client", "neutts",
    "modal", "snowballstemmer", "mistralai", "faster_whisper", "piper", "elevenlabs", "cairosvg", "svglib",
    "pyopen_wakeword", "pvporcupine",
    "compression", "sandbox", "parallel", "hermes_undo", "authority_controls_peer", "authority_clarify_peer", "pm", "tui_gateway",
    "_thread", "socketserver", "dingtalk_stream", "alibabacloud_dingtalk",
    "alibabacloud_tea_openapi", "alibabacloud_tea_util", "concurrent_log_handler",
})

_MODULE_ALIASES: dict[str, str] = {}
_FROM_IMPORTS: dict[str, tuple[str, str]] = {}
_RUNTIME_ISINSTANCE_TYPES: dict[str, str] = {}

_MODULE_KNOWN_CALLS: frozenset[tuple[str, str]] = frozenset({
    ("time", "time"), ("time", "monotonic"), ("time", "sleep"),
    ("json", "dumps"), ("json", "loads"), ("json", "load"), ("json", "dump"),
    ("re", "match"), ("re", "search"), ("re", "fullmatch"),
    ("re", "findall"), ("re", "sub"), ("re", "escape"), ("re", "compile"),
    ("re", "split"), ("re", "finditer"),
    ("os", "getenv"), ("os", "getpid"), ("os", "cpu_count"),
    ("os", "fdopen"),
    ("os", "getcwd"), ("os", "unlink"), ("os", "remove"),
    ("os", "replace"), ("os", "rename"),
    ("os", "open"), ("os", "close"), ("os", "write"), ("os", "fsync"),
    ("os", "getuid"), ("os", "kill"), ("os", "killpg"), ("os", "access"),
    ("os", "chmod"), ("os", "stat"), ("os", "makedirs"), ("os", "listdir"),
    ("os", "scandir"), ("os", "walk"), ("os", "lstat"), ("os", "fspath"),
    ("os.path", "join"), ("os.path", "exists"), ("os.path", "isfile"),
    ("os.path", "isdir"), ("os.path", "basename"), ("os.path", "dirname"),
    ("os.path", "abspath"), ("os.path", "splitext"), ("os.path", "isabs"),
    ("os.path", "normpath"), ("os.path", "getsize"),
    ("sys", "exit"),
    ("sys.path", "insert"), ("sys.path", "append"),
    ("shlex", "quote"), ("shlex", "join"), ("shlex", "split"),
    ("os.environ", "get"), ("os.environ", "pop"), ("os.environ", "clear"),
    ("sys.stderr", "write"), ("sys.stdout", "write"),
    ("sys.stdin", "isatty"), ("sys.stdout", "isatty"),
    ("sys.stdin", "read"), ("sys.stdin", "readline"),
    ("sys.stdin", "fileno"), ("sys.stdin.buffer", "read"),
    ("sys.stdout", "flush"), ("sys.stderr", "flush"),
    ("sys.platform", "startswith"), ("sys.platform", "endswith"),
    ("os.path", "expanduser"), ("os.path", "normcase"), ("os.path", "realpath"),
    ("time", "strftime"), ("hashlib", "sha256"), ("datetime", "fromisoformat"),
    ("datetime.datetime", "fromisoformat"),
    ("datetime", "now"), ("datetime", "fromtimestamp"),
    ("datetime.datetime", "now"), ("datetime.datetime", "fromtimestamp"),
    ("socket", "socket"), ("socket", "create_connection"),
    ("socket", "getaddrinfo"), ("socket", "gethostname"),
    ("socket", "gethostbyname"),
    ("sqlite3", "connect"), ("hmac", "new"), ("hmac", "compare_digest"),
    ("argparse", "ArgumentParser"), ("argparse", "Namespace"),
    ("contextvars", "ContextVar"), ("contextvars", "copy_context"),
    ("contextvars", "Context"),
    ("base64", "b64encode"), ("base64", "b64decode"),
    ("base64", "urlsafe_b64encode"), ("base64", "urlsafe_b64decode"),
    ("base64", "standard_b64encode"), ("base64", "standard_b64decode"),
    ("base64", "b32encode"), ("base64", "b32decode"),
    ("platform", "system"), ("platform", "machine"), ("platform", "release"),
    ("platform", "python_version"), ("platform", "platform"),
    ("math", "isfinite"), ("math", "isnan"), ("math", "isinf"),
    ("math", "ceil"), ("math", "floor"), ("math", "sqrt"),
    ("math", "sin"), ("math", "cos"), ("math", "tan"),
    ("math", "radians"), ("math", "degrees"), ("math", "log"), ("math", "exp"),
    ("subprocess", "run"), ("subprocess", "Popen"), ("subprocess", "check_output"),
    ("subprocess", "check_call"), ("subprocess", "call"),
    ("collections", "Counter"), ("collections", "deque"),
    ("collections", "defaultdict"), ("collections", "OrderedDict"),
    ("dataclasses", "replace"), ("dataclasses", "asdict"),
    ("dataclasses", "is_dataclass"), ("dataclasses", "fields"),
    ("dataclasses", "astuple"),
    ("dataclasses", "field"),
    ("typing", "get_args"), ("typing", "get_origin"), ("typing", "get_type_hints"),
    ("urllib.parse", "urlparse"), ("urllib.parse", "urlsplit"),
    ("urllib.parse", "quote"), ("urllib.parse", "unquote"),
    ("urllib.parse", "urlencode"), ("urllib.parse", "parse_qs"),
    ("urllib.parse", "parse_qsl"), ("urllib.parse", "urljoin"),
    ("urllib.parse", "urlunsplit"), ("urllib.parse", "urlunparse"),
    ("urllib.request", "urlopen"), ("urllib.request", "Request"),
    ("threading", "Lock"), ("threading", "RLock"), ("threading", "Event"),
    ("threading", "local"), ("threading", "current_thread"),
    ("threading", "main_thread"), ("threading", "get_ident"),
    ("threading", "active_count"), ("threading", "Condition"),
    ("threading", "Barrier"), ("threading", "Semaphore"),
    ("threading", "BoundedSemaphore"), ("threading", "Thread"),
    ("tempfile", "TemporaryDirectory"), ("tempfile", "mkdtemp"),
    ("tempfile", "gettempdir"), ("tempfile", "NamedTemporaryFile"),
    ("tempfile", "TemporaryFile"),
    ("uuid", "uuid4"), ("uuid", "uuid3"), ("uuid", "uuid5"), ("uuid", "UUID"),
    ("shutil", "which"), ("shutil", "rmtree"), ("shutil", "copy2"),
    ("shutil", "copy"), ("shutil", "copyfile"), ("shutil", "copytree"),
    ("shutil", "move"), ("shutil", "get_terminal_size"), ("shutil", "disk_usage"),
    ("contextlib", "suppress"), ("contextlib", "contextmanager"),
    ("contextlib", "nullcontext"),
    ("contextlib", "closing"), ("contextlib", "redirect_stdout"),
    ("contextlib", "redirect_stderr"), ("contextlib", "ExitStack"),
    ("pathlib", "Path"), ("pathlib", "PurePath"),
    ("pathlib", "PosixPath"), ("pathlib", "PurePosixPath"),
    ("pathlib.Path", "home"), ("pathlib.Path", "cwd"),
    ("logging", "getLogger"), ("logging", "debug"), ("logging", "info"),
    ("logging", "warning"), ("logging", "error"), ("logging", "critical"),
    ("logging", "exception"),
    ("tempfile", "mkstemp"),
    ("copy", "copy"), ("copy", "deepcopy"),
    ("secrets", "token_hex"), ("secrets", "token_urlsafe"),
    ("secrets", "token_bytes"), ("secrets", "choice"),
    ("secrets", "randbelow"), ("secrets", "randbits"),
    ("secrets", "compare_digest"),
    ("stat", "S_ISREG"), ("stat", "S_ISDIR"), ("stat", "S_ISLNK"),
    ("stat", "S_ISFIFO"), ("stat", "S_ISSOCK"), ("stat", "S_ISCHR"),
    ("stat", "S_ISBLK"), ("stat", "S_IMODE"),
    ("types", "SimpleNamespace"), ("types", "MappingProxyType"), ("types", "ModuleType"),
    ("io", "StringIO"), ("io", "BytesIO"),
    ("queue", "Queue"), ("queue", "SimpleQueue"),
    ("itertools", "count"), ("itertools", "pairwise"), ("itertools", "chain"),
    ("itertools", "groupby"), ("itertools", "islice"), ("itertools", "product"),
    ("itertools", "combinations"), ("itertools", "accumulate"),
    ("signal", "signal"), ("signal", "getsignal"), ("signal", "raise_signal"),
    ("signal", "alarm"),
    ("fcntl", "flock"), ("fcntl", "ioctl"), ("fcntl", "fcntl"),
    ("os", "chdir"), ("shutil", "copyfileobj"),
    ("logging", "StreamHandler"), ("os.path", "commonpath"),
    ("importlib", "import_module"), ("importlib", "invalidate_caches"),
    ("importlib.util", "spec_from_file_location"), ("importlib.util", "module_from_spec"),
    ("importlib.util", "find_spec"),
    ("importlib.metadata", "version"), ("importlib.metadata", "distribution"),
    ("importlib.metadata", "packages_distributions"), ("importlib.metadata", "entry_points"),
    ("inspect", "signature"), ("inspect", "Parameter"),
    ("inspect", "isawaitable"), ("inspect", "iscoroutinefunction"),
    ("inspect", "iscoroutine"), ("inspect", "isfunction"), ("inspect", "isclass"),
    ("inspect", "ismodule"), ("inspect", "getattr_static"),
    ("os", "link"), ("os", "waitpid"), ("os", "mkdir"),
    ("logging.handlers", "RotatingFileHandler"),
    ("logging.handlers", "QueueHandler"), ("logging.handlers", "QueueListener"),
    ("concurrent.futures", "ThreadPoolExecutor"), ("concurrent.futures", "ProcessPoolExecutor"),
    ("concurrent.futures", "Future"), ("concurrent.futures", "as_completed"),
    ("concurrent.futures", "wait"),
    ("psutil", "Process"), ("psutil", "pid_exists"), ("psutil", "process_iter"),
    ("psutil", "wait_procs"),
    ("httpx", "Client"), ("httpx", "AsyncClient"), ("httpx", "Response"),
    ("httpx", "Timeout"), ("httpx", "request"),
    ("httpx", "get"), ("httpx", "post"), ("httpx", "put"), ("httpx", "patch"),
    ("httpx", "delete"), ("httpx", "head"),
})

_MODULE_VALUE_TARGETS: dict[tuple[str, str], str] = {
    ("sys", "argv"): "argv",
    ("sys", "platform"): "platform name",
    ("sys", "executable"): "python executable path",
    ("os", "name"): "os name",
    ("os", "sep"): "path separator",
    ("os", "pathsep"): "path list separator",
    ("sys", "modules"): "module table",
    ("urllib.error", "HTTPError"): "http error type",
    ("urllib.error", "URLError"): "url error type",
    ("sys", "path"): "search path entries",
    ("os", "O_CREAT"): "create flag",
    ("os", "O_WRONLY"): "write only flag",
    ("os", "O_RDONLY"): "read only flag",
    ("os", "O_RDWR"): "read write flag",
    ("os", "O_EXCL"): "exclusive flag",
    ("os", "O_TRUNC"): "truncate flag",
    ("os", "O_APPEND"): "append flag",
    ("os", "O_NONBLOCK"): "nonblocking flag",
    ("os", "O_NOFOLLOW"): "no follow flag",
    ("os", "X_OK"): "execute access mode",
    ("os", "R_OK"): "read access mode",
    ("os", "W_OK"): "write access mode",
    ("os", "F_OK"): "exists access mode",
    ("os", "WNOHANG"): "no hang flag",
    ("socket", "AF_INET"): "inet family",
    ("socket", "AF_INET6"): "inet6 family",
    ("socket", "AF_UNIX"): "unix family",
    ("socket", "SOCK_STREAM"): "stream socket",
    ("socket", "SOCK_DGRAM"): "datagram socket",
    ("socket", "SOL_SOCKET"): "socket option level",
    ("socket", "SO_REUSEADDR"): "reuse address option",
    ("socket", "SO_KEEPALIVE"): "keep alive option",
    ("socket", "IPPROTO_TCP"): "tcp protocol",
    ("socket", "INADDR_ANY"): "any address",
    ("sqlite3", "Row"): "database row type",
    ("hashlib", "sha256"): "sha256 constructor",
    ("hashlib", "sha1"): "sha1 constructor",
    ("hashlib", "sha512"): "sha512 constructor",
    ("hashlib", "sha384"): "sha384 constructor",
    ("hashlib", "md5"): "md5 constructor",
    ("argparse", "RawDescriptionHelpFormatter"): "raw description help formatter",
    ("argparse", "ArgumentDefaultsHelpFormatter"): "argument defaults help formatter",
    ("argparse", "SUPPRESS"): "suppress default",
    ("argparse", "REMAINDER"): "remainder option",
    ("concurrent.futures", "TimeoutError"): "future timeout error type",
    ("httpx", "HTTPError"): "httpx error type",
    ("httpx", "HTTPStatusError"): "http status error type",
    ("httpx", "TimeoutException"): "http timeout exception type",
    ("httpx", "RequestError"): "http request error type",
    ("httpx", "ConnectError"): "http connect error type",
    ("httpx", "TransportError"): "http transport error type",
    ("httpx", "Timeout"): "http timeout type",
    ("httpx", "InvalidURL"): "http invalid url error type",
    ("concurrent.futures", "FIRST_COMPLETED"): "first completed wait",
    ("concurrent.futures", "FIRST_EXCEPTION"): "first exception wait",
    ("concurrent.futures", "ALL_COMPLETED"): "all completed wait",
    ("psutil", "Process"): "process class",
    ("psutil", "Error"): "process error type",
    ("psutil", "NoSuchProcess"): "process missing error type",
    ("psutil", "AccessDenied"): "process access error type",
    ("psutil", "TimeoutExpired"): "process timeout error type",
    ("psutil", "STATUS_RUNNING"): "process status running",
    ("psutil", "STATUS_SLEEPING"): "process status sleeping",
    ("psutil", "STATUS_ZOMBIE"): "process status zombie",
    ("psutil", "STATUS_STOPPED"): "process status stopped",
    ("psutil", "STATUS_IDLE"): "process status idle",
    ("psutil", "STATUS_DISK_SLEEP"): "process status disk sleep",
    ("psutil", "STATUS_WAKING"): "process status waking",
    ("inspect", "Parameter"): "parameter class",
    ("inspect.Parameter", "empty"): "parameter empty",
    ("inspect.Parameter", "POSITIONAL_ONLY"): "positional only parameter kind",
    ("inspect.Parameter", "POSITIONAL_OR_KEYWORD"): "positional or keyword parameter kind",
    ("inspect.Parameter", "VAR_POSITIONAL"): "var positional parameter kind",
    ("inspect.Parameter", "KEYWORD_ONLY"): "keyword only parameter kind",
    ("inspect.Parameter", "VAR_KEYWORD"): "var keyword parameter kind",
    ("sys", "stdin"): "input text stream",
    ("sys.stdin", "buffer"): "input bytes stream",
    ("sys", "stdout"): "output text stream",
    ("sys", "__stdout__"): "output text stream",
    ("sys", "stderr"): "error text stream",
    ("sys", "__stderr__"): "error text stream",
    ("sys", "version"): "python version line",
    ("sys", "prefix"): "python prefix",
    ("sys", "base_prefix"): "base python prefix",
    ("types", "FunctionType"): "function type",
    ("types", "MethodType"): "method type",
    ("types", "BuiltinFunctionType"): "builtin function type",
    ("types", "CellType"): "cell type",
    ("types", "MappingProxyType"): "mapping proxy type",
    ("signal", "SIGTERM"): "term signal",
    ("signal", "SIGKILL"): "kill signal",
    ("signal", "SIGINT"): "interrupt signal",
    ("signal", "SIGHUP"): "hangup signal",
    ("signal", "SIGUSR1"): "user one signal",
    ("signal", "SIGUSR2"): "user two signal",
    ("signal", "SIG_IGN"): "ignore signal",
    ("signal", "SIG_DFL"): "default signal",
    ("fcntl", "LOCK_EX"): "exclusive lock flag",
    ("fcntl", "LOCK_SH"): "shared lock flag",
    ("fcntl", "LOCK_UN"): "unlock flag",
    ("fcntl", "LOCK_NB"): "nonblocking lock flag",
    ("fcntl", "F_GETFL"): "get flags command",
    ("fcntl", "F_SETFL"): "set flags command",
    ("fcntl", "F_SETLK"): "set lock command",
    ("fcntl", "F_RDLCK"): "read lock type",
    ("fcntl", "F_WRLCK"): "write lock type",
    ("fcntl", "F_UNLCK"): "unlock lock type",
    ("stat", "S_IRUSR"): "user read mode",
    ("stat", "S_IWUSR"): "user write mode",
    ("stat", "S_IXUSR"): "user execute mode",
    ("stat", "S_IRGRP"): "group read mode",
    ("stat", "S_IWGRP"): "group write mode",
    ("stat", "S_IXGRP"): "group execute mode",
    ("stat", "S_IROTH"): "other read mode",
    ("stat", "S_IWOTH"): "other write mode",
    ("stat", "S_IXOTH"): "other execute mode",
    ("stat", "S_IRWXU"): "user rwx mode",
    ("stat", "S_IRWXG"): "group rwx mode",
    ("stat", "S_IRWXO"): "other rwx mode",
    ("math", "pi"): "pi constant",
    ("math", "e"): "e constant",
    ("math", "inf"): "infinity constant",
    ("math", "nan"): "nan constant",
    ("subprocess", "PIPE"): "pipe option",
    ("subprocess", "DEVNULL"): "devnull option",
    ("subprocess", "STDOUT"): "merged output option",
    ("uuid", "NAMESPACE_URL"): "uuid namespace url",
    ("uuid", "NAMESPACE_DNS"): "uuid namespace dns",
    ("uuid", "NAMESPACE_OID"): "uuid namespace oid",
    ("uuid", "NAMESPACE_X500"): "uuid namespace x500",
    ("datetime", "UTC"): "utc timezone",
    ("datetime", "timezone"): "datetime timezone type",
    ("datetime.timezone", "utc"): "utc timezone",
    ("logging", "NOTSET"): "log level not set",
    ("logging", "DEBUG"): "log level debug",
    ("logging", "INFO"): "log level info",
    ("logging", "WARNING"): "log level warning",
    ("logging", "ERROR"): "log level error",
    ("logging", "CRITICAL"): "log level critical",
}

_COMPILED_PATTERN_NAMES: set[str] = set()

_RE_FLAG_VALUES: dict[str, int] = {
    "IGNORECASE": 2, "I": 2,
    "MULTILINE": 8, "M": 8,
    "DOTALL": 16, "S": 16,
    "UNICODE": 32, "U": 32,
    "VERBOSE": 64, "X": 64,
    "ASCII": 256, "A": 256,
}


def _evaluate_re_flags(node: ast.expr) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(
        node.value, bool
    ):
        return node.value
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        if _MODULE_ALIASES.get(node.value.id) == "re":
            return _RE_FLAG_VALUES.get(node.attr)
        return None
    if isinstance(node, ast.Name) and node.id in _FROM_IMPORTS:
        module_path, attribute = _FROM_IMPORTS[node.id]
        if module_path == "re":
            return _RE_FLAG_VALUES.get(attribute)
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = _evaluate_re_flags(node.left)
        right = _evaluate_re_flags(node.right)
        if left is not None and right is not None:
            return left | right
    return None


def _pattern_method_helper(attribute: str, argument_count: int) -> str | None:
    table = {
        ("search", 1): "pattern search",
        ("match", 1): "pattern match",
        ("fullmatch", 1): "pattern full match",
        ("findall", 1): "pattern find all",
        ("finditer", 1): "pattern find iter",
        ("sub", 2): "pattern replace",
        ("split", 1): "pattern split",
    }
    return table.get((attribute, argument_count))


def _render_dynamic_module_call(module_parts: tuple[str, str], arguments: list[str]) -> str:
    module_name, attribute_name = module_parts
    return (
        "module function using "
        + json.dumps(module_name)
        + " and "
        + json.dumps(attribute_name)
        + " and ["
        + ", ".join(arguments)
        + "]"
    )


def _render_dynamic_module_call_options(
    module_parts: tuple[str, str],
    arguments: list[str],
    options_map: str,
) -> str:
    module_name, attribute_name = module_parts
    return (
        "module function options using "
        + json.dumps(module_name)
        + " and "
        + json.dumps(attribute_name)
        + " and ["
        + ", ".join(arguments)
        + "] and "
        + options_map
    )


def _module_call_shape(
    module_path: str,
    attribute: str,
    arguments: list[str],
) -> tuple[str, list[str]] | None:
    key = (module_path, attribute)
    count = len(arguments)
    if key == ("time", "time") and count == 0:
        return "unixtime", []
    if key == ("time", "monotonic") and count == 0:
        return "monotonic", []
    if key == ("time", "sleep") and count == 1:
        return "sleep seconds", arguments
    if key == ("json", "dumps") and count == 1:
        return "json text", arguments
    if key == ("json", "loads") and count == 1:
        return "json value from text", arguments
    if key == ("json", "load") and count == 1:
        return "json value from file", arguments
    if key == ("re", "search") and count == 2:
        return "search regular expression", [arguments[1], arguments[0]]
    if key == ("re", "match") and count == 2:
        return "match regular expression", [arguments[1], arguments[0]]
    if key == ("re", "fullmatch") and count == 2:
        return "full match regular expression", [arguments[1], arguments[0]]
    if key == ("re", "findall") and count == 2:
        return "find all regular expression", [arguments[1], arguments[0]]
    if key == ("re", "sub") and count == 3:
        return "replace regular expression", [arguments[2], arguments[0], arguments[1]]
    if key == ("re", "escape") and count == 1:
        return "escape regular expression", arguments
    if key == ("re", "split") and count == 2:
        return "split regular expression", [arguments[1], arguments[0]]
    if key == ("re", "split") and count == 3:
        return "split regular expression limited", [arguments[1], arguments[0], arguments[2]]
    if key == ("re", "finditer") and count == 2:
        return "iterate regular expression", [arguments[1], arguments[0]]
    if key in {("os", "getenv"), ("os.environ", "get")} and count == 1:
        return "environment variable raw", arguments
    if key in {("os", "getenv"), ("os.environ", "get")} and count == 2:
        return "environment variable or", arguments
    if key == ("os", "getpid") and count == 0:
        return "pid", []
    if key == ("os", "cpu_count") and count == 0:
        return "cpu count", []
    if key == ("os.path", "join") and count == 2:
        return "path join", arguments
    if key == ("os.path", "join") and count == 3:
        return "path join three", arguments
    if key == ("os.path", "exists") and count == 1:
        return "path exists", arguments
    if key == ("os.path", "isfile") and count == 1:
        return "path is file", arguments
    if key == ("os.path", "isdir") and count == 1:
        return "path is directory", arguments
    if key == ("os.path", "basename") and count == 1:
        return "path base name", arguments
    if key == ("os.path", "dirname") and count == 1:
        return "path directory name", arguments
    if key == ("os.path", "abspath") and count == 1:
        return "absolute path", arguments
    if key == ("sys.stderr", "write") and count == 1:
        return "write error text", arguments
    if key == ("sys.stdout", "write") and count == 1:
        return "write output text", arguments
    if key == ("shlex", "quote") and count == 1:
        return "shell quote", arguments
    if key == ("shlex", "join") and count == 1:
        return "shell join", arguments
    if key == ("shlex", "split") and count == 1:
        return "split shell words", arguments
    if key == ("sys", "exit") and count == 0:
        return "finish with status", ["0"]
    if key == ("sys", "exit") and count == 1:
        return "finish with status", arguments
    if key == ("os", "getcwd") and count == 0:
        return "current directory", []
    if key in {("os", "unlink"), ("os", "remove")} and count == 1:
        return "delete file", arguments
    if key in {("os", "replace"), ("os", "rename")} and count == 2:
        return "rename path", arguments
    if key == ("os", "open") and count == 2:
        return "open path descriptor", arguments
    if key == ("os", "open") and count == 3:
        return "open path descriptor with mode", arguments
    if key == ("os", "close") and count == 1:
        return "close file descriptor", arguments
    if key == ("os", "write") and count == 2:
        return "write file descriptor data", arguments
    if key == ("os", "fsync") and count == 1:
        return "sync file descriptor", arguments
    if key == ("os", "getuid") and count == 0:
        return "current user id", []
    if key == ("os", "kill") and count == 2:
        return "signal process", arguments
    if key == ("os", "killpg") and count == 2:
        return "signal process group", arguments
    if key == ("os", "access") and count == 2:
        return "path access allowed", arguments
    if key == ("os", "chmod") and count == 2:
        return "change path mode", arguments
    if key == ("os", "stat") and count == 1:
        return "path stat result", arguments
    if key == ("os", "listdir") and count == 0:
        return "list current directory names", []
    if key == ("os", "listdir") and count == 1:
        return "list directory names", arguments
    if key == ("os", "scandir") and count == 1:
        return "scan directory", arguments
    if key == ("os", "lstat") and count == 1:
        return "path link stat result", arguments
    if key == ("os", "fspath") and count == 1:
        return "file system path", arguments
    if key == ("os.path", "splitext") and count == 1:
        return "path split extension", arguments
    if key == ("os.path", "isabs") and count == 1:
        return "path is absolute", arguments
    if key == ("os.path", "normpath") and count == 1:
        return "normalised path", arguments
    if key == ("os.path", "getsize") and count == 1:
        return "path size", arguments
    if key == ("os.environ", "pop") and count == 1:
        return "remove environment variable", arguments
    if key == ("os.environ", "pop") and count == 2 and arguments[1] == "nil":
        return "remove environment variable", [arguments[0]]
    if key == ("os.environ", "clear") and count == 0:
        return "clear environment variables", []
    if key == ("sys.stdin", "isatty") and count == 0:
        return "standard input is terminal", []
    if key == ("sys.stdin", "read") and count == 0:
        return "stdin", []
    if key == ("sys.stdin", "read") and count == 1:
        return "read input stream text", arguments
    if key == ("sys.stdin", "readline") and count == 0:
        return "read input stream line", []
    if key == ("sys.stdin", "readline") and count == 1:
        return "read input stream line limit", arguments
    if key == ("sys.stdin", "fileno") and count == 0:
        return "input stream descriptor", []
    if key == ("sys.stdin.buffer", "read") and count == 0:
        return "read input bytes stream", []
    if key == ("sys.stdin.buffer", "read") and count == 1:
        return "read input bytes stream count", arguments
    if key == ("sys.stdout", "isatty") and count == 0:
        return "standard output is terminal", []
    if key == ("sys.stdout", "flush") and count == 0:
        return "flush output text", []
    if key == ("sys.stderr", "flush") and count == 0:
        return "flush error text", []
    if key == ("sys.platform", "startswith") and count == 1:
        return "text starts with", ["platform name", arguments[0]]
    if key == ("sys.platform", "endswith") and count == 1:
        return "text ends with", ["platform name", arguments[0]]
    if key == ("os.path", "expanduser") and count == 1:
        return "expand user path", arguments
    if key == ("os.path", "normcase") and count == 1:
        return "normalise path case", arguments
    if key == ("os.path", "realpath") and count == 1:
        return "real path", arguments
    if key == ("time", "strftime") and count == 1:
        return "format local time", arguments
    if key in {("datetime", "now"), ("datetime.datetime", "now")} and count == 0:
        return "current local datetime", []
    if key in {("datetime", "now"), ("datetime.datetime", "now")} and count == 1:
        if arguments[0] == "utc timezone":
            return "current utc datetime", []
        return "datetime now in zone", arguments
    if (key in {("datetime", "fromtimestamp"), ("datetime.datetime", "fromtimestamp")}
            and count == 1):
        return "local datetime from unix seconds", arguments
    if (key in {("datetime", "fromtimestamp"), ("datetime.datetime", "fromtimestamp")}
            and count == 2):
        if arguments[1] == "utc timezone":
            return "utc datetime from unix seconds", [arguments[0]]
        return "datetime from unix seconds in zone", arguments
    if key == ("threading", "Lock") and count == 0:
        return "new lock", []
    if key == ("threading", "RLock") and count == 0:
        return "new reentrant lock", []
    if key == ("threading", "Event") and count == 0:
        return "new event", []
    if key == ("threading", "local") and count == 0:
        return "thread local storage", []
    if key == ("threading", "current_thread") and count == 0:
        return "current thread", []
    if key == ("threading", "main_thread") and count == 0:
        return "main thread", []
    if key == ("threading", "get_ident") and count == 0:
        return "thread id", []
    if key == ("threading", "active_count") and count == 0:
        return "active thread count", []
    if key == ("threading", "Condition") and count == 0:
        return "new condition", []
    if key == ("threading", "Condition") and count == 1:
        return "new condition with lock", arguments
    if key == ("threading", "Barrier") and count == 1:
        return "new barrier", arguments
    if key == ("threading", "Semaphore") and count == 1:
        return "new semaphore", arguments
    if key == ("threading", "BoundedSemaphore") and count == 1:
        return "new bounded semaphore", arguments
    if key == ("threading", "Thread") and count == 5:
        return "new thread", arguments
    if key == ("httpx", "Client") and count == 0:
        return "new http client", []
    if key == ("httpx", "AsyncClient") and count == 0:
        return "new async http client", []
    if key == ("httpx", "Response") and count == 0:
        return "new http response", []
    if key == ("httpx", "Timeout") and count == 1:
        return "new http timeout", arguments
    for http_method, http_helper in (
        ("get", "http get"), ("post", "http post"), ("put", "http put"),
        ("patch", "http patch"), ("delete", "http delete"), ("head", "http head"),
    ):
        if key == ("httpx", http_method) and count == 1:
            return http_helper, arguments
    if key == ("httpx", "request") and count == 2:
        return "http request method", arguments
    if key == ("concurrent.futures", "ThreadPoolExecutor") and count == 0:
        return "new thread pool executor", []
    if key == ("concurrent.futures", "ThreadPoolExecutor") and count == 1:
        return "new thread pool executor workers", arguments
    if key == ("concurrent.futures", "ProcessPoolExecutor") and count == 0:
        return "new process pool executor", []
    if key == ("concurrent.futures", "ProcessPoolExecutor") and count == 1:
        return "new process pool executor workers", arguments
    if key == ("concurrent.futures", "Future") and count == 0:
        return "new future", []
    if key == ("concurrent.futures", "as_completed") and count == 1:
        return "completed futures", arguments
    if key == ("concurrent.futures", "wait") and count == 1:
        return "wait futures", arguments
    if key == ("psutil", "Process") and count == 0:
        return "new process handle", []
    if key == ("psutil", "Process") and count == 1:
        return "new process handle by pid", arguments
    if key == ("psutil", "pid_exists") and count == 1:
        return "process id exists", arguments
    if key == ("psutil", "process_iter") and count == 0:
        return "iter processes", []
    if key == ("psutil", "wait_procs") and count == 1:
        return "wait processes", arguments
    if key == ("psutil", "wait_procs") and count == 2:
        return "wait processes timeout", arguments
    if key == ("os", "mkdir") and count == 1:
        return "make directory at path", arguments
    if key == ("os", "link") and count == 2:
        return "link path", arguments
    if key == ("os", "waitpid") and count == 2:
        return "wait process", arguments
    if key == ("logging.handlers", "RotatingFileHandler") and count == 1:
        return "new rotating file handler", arguments
    if key == ("logging.handlers", "QueueHandler") and count == 1:
        return "new queue log handler", arguments
    if key == ("logging.handlers", "QueueListener") and count == 2:
        return "new queue log listener", arguments
    if key == ("importlib", "import_module") and count == 1:
        return "import module", arguments
    if key == ("importlib", "import_module") and count == 2:
        return "import module with package", arguments
    if key == ("importlib", "invalidate_caches") and count == 0:
        return "invalidate import caches", []
    if key == ("importlib.util", "spec_from_file_location") and count == 2:
        return "module spec from file", arguments
    if key == ("importlib.util", "module_from_spec") and count == 1:
        return "module from spec", arguments
    if key == ("importlib.util", "find_spec") and count == 1:
        return "find module spec", arguments
    if key == ("importlib.util", "find_spec") and count == 2:
        return "find module spec in", arguments
    if key == ("importlib.metadata", "version") and count == 1:
        return "package version", arguments
    if key == ("importlib.metadata", "distribution") and count == 1:
        return "package distribution", arguments
    if key == ("importlib.metadata", "packages_distributions") and count == 0:
        return "package distributions", []
    if key == ("importlib.metadata", "entry_points") and count == 0:
        return "import entry points", []
    if key == ("inspect", "signature") and count == 1:
        return "callable signature", arguments
    if key == ("inspect", "Parameter") and count == 2:
        return "new parameter", arguments
    if key == ("inspect", "isawaitable") and count == 1:
        return "is awaitable", arguments
    if key == ("inspect", "iscoroutinefunction") and count == 1:
        return "is coroutine function", arguments
    if key == ("inspect", "iscoroutine") and count == 1:
        return "is coroutine", arguments
    if key == ("inspect", "isfunction") and count == 1:
        return "is function", arguments
    if key == ("inspect", "isclass") and count == 1:
        return "is class", arguments
    if key == ("inspect", "ismodule") and count == 1:
        return "is module", arguments
    if key == ("inspect", "getattr_static") and count == 2:
        return "static attribute", arguments
    if key == ("inspect", "getattr_static") and count == 3:
        return "static attribute or", arguments
    if key == ("logging", "StreamHandler") and count == 0:
        return "new stream handler", []
    if key == ("logging", "StreamHandler") and count == 1:
        return "new stream handler for", arguments
    if key == ("os.path", "commonpath") and count == 1:
        return "common path", arguments
    if key == ("os.path", "commonpath") and count == 2:
        return "common path two", arguments
    if key == ("os", "chdir") and count == 1:
        return "change directory", arguments
    if key == ("shutil", "copyfileobj") and count in (2, 3):
        return "copy file object", arguments
    if key == ("types", "SimpleNamespace") and count == 0:
        return "new simple namespace", []
    if key == ("types", "MappingProxyType") and count == 1:
        return "read only mapping", arguments
    if key == ("types", "ModuleType") and count == 1:
        return "new module object", arguments
    if key == ("io", "StringIO") and count == 0:
        return "new text buffer", []
    if key == ("io", "StringIO") and count == 1:
        return "new text buffer from", arguments
    if key == ("io", "BytesIO") and count == 0:
        return "new bytes buffer", []
    if key == ("io", "BytesIO") and count == 1:
        return "new bytes buffer from", arguments
    if key == ("queue", "Queue") and count == 0:
        return "new queue", []
    if key == ("queue", "Queue") and count == 1:
        return "new queue with size", arguments
    if key == ("queue", "SimpleQueue") and count == 0:
        return "new simple queue", []
    if key == ("itertools", "count") and count == 0:
        return "counting iterator", []
    if key == ("itertools", "count") and count == 1:
        return "counting iterator from", arguments
    if key == ("itertools", "count") and count == 2:
        return "counting iterator step", arguments
    if key == ("itertools", "pairwise") and count == 1:
        return "adjacent pairs", arguments
    if key == ("itertools", "groupby") and count == 1:
        return "grouped items", arguments
    if key == ("itertools", "islice") and count == 2:
        return "limited items", arguments
    if key == ("itertools", "islice") and count == 3:
        return "limited items range", arguments
    if key == ("itertools", "islice") and count == 4:
        return "limited items range step", arguments
    if key == ("itertools", "combinations") and count == 2:
        return "combinations of", arguments
    if key == ("itertools", "accumulate") and count == 1:
        return "running totals", arguments
    if key == ("itertools", "chain"):
        return "chained sequences", ["[" + ", ".join(arguments) + "]"]
    if key == ("itertools", "product"):
        return "cartesian product", ["[" + ", ".join(arguments) + "]"]
    if key == ("signal", "signal") and count == 2:
        return "install signal number handler", arguments
    if key == ("signal", "getsignal") and count == 1:
        return "get signal handler", arguments
    if key == ("signal", "raise_signal") and count == 1:
        return "raise signal number", arguments
    if key == ("signal", "alarm") and count == 1:
        return "alarm signal", arguments
    if key == ("fcntl", "flock") and count == 2:
        return "flock file descriptor", arguments
    if key == ("fcntl", "ioctl") and count == 2:
        return "descriptor ioctl", arguments
    if key == ("fcntl", "ioctl") and count == 3:
        return "descriptor ioctl value", arguments
    if key == ("fcntl", "fcntl") and count == 2:
        return "descriptor fcntl", arguments
    if key == ("fcntl", "fcntl") and count == 3:
        return "descriptor fcntl value", arguments
    if key == ("tempfile", "mkstemp") and count == 0:
        return "temporary file descriptor", []
    if key == ("copy", "copy") and count == 1:
        return "shallow copy", arguments
    if key == ("copy", "deepcopy") and count == 1:
        return "deep copy", arguments
    if key == ("secrets", "token_hex") and count == 1:
        return "secret token hex", arguments
    if key == ("secrets", "token_hex") and count == 0:
        return "secret token hex", ["32"]
    if key == ("secrets", "token_urlsafe") and count == 1:
        return "secret token url safe", arguments
    if key == ("secrets", "token_urlsafe") and count == 0:
        return "secret token url safe", ["32"]
    if key == ("secrets", "token_bytes") and count == 1:
        return "secret token bytes", arguments
    if key == ("secrets", "token_bytes") and count == 0:
        return "secret token bytes", ["32"]
    if key == ("secrets", "choice") and count == 1:
        return "secret choice", arguments
    if key == ("secrets", "randbelow") and count == 1:
        return "secret random below", arguments
    if key == ("secrets", "randbits") and count == 1:
        return "secret random bits", arguments
    if key == ("secrets", "compare_digest") and count == 2:
        return "signature matches", arguments
    if key == ("stat", "S_ISREG") and count == 1:
        return "regular file mode", arguments
    if key == ("stat", "S_ISDIR") and count == 1:
        return "directory mode", arguments
    if key == ("stat", "S_ISLNK") and count == 1:
        return "link mode", arguments
    if key == ("stat", "S_ISFIFO") and count == 1:
        return "fifo mode", arguments
    if key == ("stat", "S_ISSOCK") and count == 1:
        return "socket mode", arguments
    if key == ("stat", "S_ISCHR") and count == 1:
        return "character device mode", arguments
    if key == ("stat", "S_ISBLK") and count == 1:
        return "block device mode", arguments
    if key == ("stat", "S_IMODE") and count == 1:
        return "file mode permissions", arguments
    if key == ("tempfile", "TemporaryDirectory") and count == 0:
        return "temporary directory manager", []
    if key == ("tempfile", "mkdtemp") and count == 0:
        return "temporary directory path", []
    if key == ("tempfile", "gettempdir") and count == 0:
        return "temporary directory base", []
    if key == ("tempfile", "NamedTemporaryFile") and count == 0:
        return "temporary file manager", []
    if key == ("tempfile", "TemporaryFile") and count == 0:
        return "anonymous temporary file", []
    if key == ("uuid", "uuid4") and count == 0:
        return "new uuid", []
    if key == ("uuid", "UUID") and count == 1:
        return "uuid from text", arguments
    if key == ("uuid", "uuid3") and count == 2:
        return "uuid3 namespaced", arguments
    if key == ("uuid", "uuid5") and count == 2:
        return "uuid5 namespaced", arguments
    if key == ("shutil", "which") and count == 1:
        return "find executable path", arguments
    if key == ("shutil", "rmtree") and count == 1:
        return "remove directory", arguments
    if key == ("shutil", "copy2") and count == 2:
        return "copy file", arguments
    if key == ("shutil", "copy") and count == 2:
        return "copy file only", arguments
    if key == ("shutil", "copyfile") and count == 2:
        return "copy file contents", arguments
    if key == ("shutil", "copytree") and count == 2:
        return "copy directory tree", arguments
    if key == ("shutil", "move") and count == 2:
        return "move path", arguments
    if key == ("shutil", "get_terminal_size") and count == 0:
        return "terminal size", []
    if key == ("shutil", "disk_usage") and count == 1:
        return "disk usage", arguments
    if key == ("contextlib", "nullcontext") and count == 0:
        return "null context", []
    if key == ("contextlib", "nullcontext") and count == 1:
        return "null context with result", arguments
    if key == ("contextlib", "closing") and count == 1:
        return "closing context", arguments
    if key == ("contextlib", "redirect_stdout") and count == 1:
        return "redirect output text", arguments
    if key == ("contextlib", "redirect_stderr") and count == 1:
        return "redirect error text", arguments
    if key == ("contextlib", "ExitStack") and count == 0:
        return "exit stack", []
    if key == ("contextlib", "suppress"):
        return "suppress errors", ["[" + ", ".join(arguments) + "]"]
    if key == ("socket", "socket") and count == 0:
        return "new socket", []
    if key == ("socket", "socket") and count == 1:
        return "new socket family", arguments
    if key == ("socket", "socket") and count == 2:
        return "new socket family and kind", arguments
    if key == ("socket", "gethostname") and count == 0:
        return "local host name", []
    if key == ("socket", "gethostbyname") and count == 1:
        return "host address", arguments
    if key == ("hmac", "new") and count in (2, 3):
        return "new message signature", arguments
    if key == ("hmac", "compare_digest") and count == 2:
        return "signature matches", arguments
    if key == ("collections", "Counter") and count == 0:
        return "new counter", []
    if key == ("collections", "Counter") and count == 1:
        return "new counter from", arguments
    if key == ("collections", "deque") and count == 0:
        return "new deque", []
    if key == ("collections", "deque") and count == 1:
        return "new deque from", arguments
    if key == ("collections", "defaultdict") and count == 1:
        return "new default map", arguments
    if key == ("collections", "OrderedDict") and count == 0:
        return "new ordered map", []
    if key == ("collections", "OrderedDict") and count == 1:
        return "new ordered map from", arguments
    if key == ("typing", "get_args") and count == 1:
        return "typing get args", arguments
    if key == ("typing", "get_origin") and count == 1:
        return "typing get origin", arguments
    if key == ("typing", "get_type_hints") and count == 1:
        return "typing get type hints", arguments
    if key == ("typing", "get_type_hints") and count == 2:
        return "typing get type hints with extras", arguments
    if key == ("dataclasses", "asdict") and count == 1:
        return "dataclass as dict", arguments
    if key == ("dataclasses", "is_dataclass") and count == 1:
        return "is dataclass", arguments
    if key == ("dataclasses", "fields") and count == 1:
        return "dataclass fields", arguments
    if key == ("dataclasses", "astuple") and count == 1:
        return "dataclass tuple", arguments
    if key == ("urllib.parse", "urlparse") and count == 1:
        return "parse url", arguments
    if key == ("urllib.parse", "urlparse") and count == 2:
        return "parse url with default scheme", arguments
    if key == ("urllib.parse", "urlsplit") and count == 1:
        return "parse url split", arguments
    if key == ("urllib.parse", "urlsplit") and count == 2:
        return "parse url split with default scheme", arguments
    if key == ("urllib.parse", "quote") and count == 1:
        return "quote url text", arguments
    if key == ("urllib.parse", "quote") and count == 2:
        return "quote url text safe", arguments
    if key == ("urllib.parse", "unquote") and count == 1:
        return "unquote url text", arguments
    if key == ("urllib.parse", "urlencode") and count == 1:
        return "encode url query", arguments
    if key == ("urllib.parse", "parse_qs") and count == 1:
        return "parse url query", arguments
    if key == ("urllib.parse", "parse_qsl") and count == 1:
        return "parse url query list", arguments
    if key == ("urllib.parse", "urljoin") and count == 2:
        return "join url", arguments
    if key == ("urllib.parse", "urlunsplit") and count == 1:
        return "build url split", arguments
    if key == ("urllib.parse", "urlunparse") and count == 1:
        return "build url", arguments
    if key == ("contextvars", "copy_context") and count == 0:
        return "context snapshot", []
    if key == ("contextvars", "Context") and count == 0:
        return "new context", []
    if key in {("base64", "b64encode"), ("base64", "standard_b64encode")} and count == 1:
        return "encode base64", arguments
    if key in {("base64", "b64decode"), ("base64", "standard_b64decode")} and count == 1:
        return "decode base64", arguments
    if key == ("base64", "urlsafe_b64encode") and count == 1:
        return "encode base64 url", arguments
    if key == ("base64", "urlsafe_b64decode") and count == 1:
        return "decode base64 url", arguments
    if key == ("base64", "b32encode") and count == 1:
        return "encode base32", arguments
    if key == ("base64", "b32decode") and count == 1:
        return "decode base32", arguments
    if key == ("platform", "system") and count == 0:
        return "system platform name", []
    if key == ("platform", "machine") and count == 0:
        return "machine platform name", []
    if key == ("platform", "release") and count == 0:
        return "release platform name", []
    if key == ("platform", "python_version") and count == 0:
        return "python version text", []
    if key == ("platform", "platform") and count == 0:
        return "platform description", []
    if key == ("math", "isfinite") and count == 1:
        return "finite number", arguments
    if key == ("math", "isnan") and count == 1:
        return "not a number check", arguments
    if key == ("math", "isinf") and count == 1:
        return "infinite number check", arguments
    if key == ("math", "ceil") and count == 1:
        return "ceiling number", arguments
    if key == ("math", "floor") and count == 1:
        return "floor number", arguments
    if key == ("math", "sqrt") and count == 1:
        return "square root number", arguments
    if key == ("math", "sin") and count == 1:
        return "sine number", arguments
    if key == ("math", "cos") and count == 1:
        return "cosine number", arguments
    if key == ("math", "tan") and count == 1:
        return "tangent number", arguments
    if key == ("math", "radians") and count == 1:
        return "radians from degrees", arguments
    if key == ("math", "degrees") and count == 1:
        return "degrees from radians", arguments
    if key == ("math", "log") and count == 1:
        return "natural logarithm", arguments
    if key == ("math", "exp") and count == 1:
        return "exponential number", arguments
    if key in {("pathlib", "Path"), ("pathlib", "PurePath"),
               ("pathlib", "PosixPath"), ("pathlib", "PurePosixPath")}:
        if count == 0:
            return "path from text", ['"."']
        if count == 1:
            return "path from text", arguments
        if count == 2:
            return "path join", arguments
    if key == ("pathlib.Path", "home") and count == 0:
        return "home path", []
    if key == ("pathlib.Path", "cwd") and count == 0:
        return "current directory", []
    if key == ("logging", "getLogger") and count == 0:
        return "root log channel", []
    if key == ("logging", "getLogger") and count == 1:
        return "log channel", arguments
    if key[0] == "logging" and key[1] in {
        "debug", "info", "warning", "error", "critical", "exception"
    } and count == 1:
        return f"log {key[1]}", arguments
    return None


def _imported_module_path(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        module_alias = _MODULE_ALIASES.get(node.id)
        if module_alias is not None:
            return module_alias
        from_import = _FROM_IMPORTS.get(node.id)
        if from_import is not None:
            from_module, from_attribute = from_import
            if (from_attribute and from_attribute[0].islower()
                    and from_module in {"urllib", "aiohttp", "http"}):
                return f"{from_module}.{from_attribute}"
        return None
    if isinstance(node, ast.Attribute):
        base = _imported_module_path(node.value)
        if base is not None:
            return f"{base}.{node.attr}"
    return None


def _dotted_name_parts(node: ast.expr) -> list[str] | None:
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        base = _dotted_name_parts(node.value)
        if base is None:
            return None
        return [*base, node.attr]
    return None


_PATH_NAMES: set[str] = set()

_SOCKET_NAMES: set[str] = set()


def _socket_call_expression(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Call)
        and _module_call_parts(node) in {
            ("socket", "socket"), ("socket", "create_connection"),
            ("socket", "socketpair"),
        }
    )


def _collect_path_names_in_block(
    statements: list[ast.stmt], base: set[str]
) -> set[str]:
    saved = set(_PATH_NAMES)
    _PATH_NAMES.clear()
    _PATH_NAMES.update(base)
    assignments: list[tuple[str, ast.expr]] = []
    loops: list[tuple[str, ast.expr]] = []

    def visit_node(node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if isinstance(node, ast.FunctionDef) and _annotation_mentions_path(node.returns):
                _PATH_NAMES.add(node.name)
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.append((target.id, node.value))
        elif (isinstance(node, ast.AnnAssign) and node.value is not None
              and isinstance(node.target, ast.Name)):
            assignments.append((node.target.id, node.value))
        elif isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            loops.append((node.target.id, node.iter))
        elif isinstance(node, ast.comprehension) and isinstance(node.target, ast.Name):
            loops.append((node.target.id, node.iter))
        for child in ast.iter_child_nodes(node):
            visit_node(child)

    for statement in statements:
        visit_node(statement)
    path_iterable_names: set[str] = set()
    changed = True
    while changed:
        changed = False
        for name, value in assignments:
            if name in _PATH_NAMES:
                continue
            if _path_like_expression(value):
                _PATH_NAMES.add(name)
                changed = True
        path_iterable_names.update(
            name
            for name, value in assignments
            if _path_iterable_expression(value)
        )
        for name, iterable in loops:
            if name in _PATH_NAMES:
                continue
            if _path_iterable_expression(iterable) or (
                isinstance(iterable, ast.Name)
                and iterable.id in path_iterable_names
            ):
                _PATH_NAMES.add(name)
                changed = True
    non_path_assigned = {
        name for name, value in assignments
        if not _path_like_expression(value)
    }
    non_path_assigned.update(
        name for name, iterable in loops
        if not (
            _path_iterable_expression(iterable)
            or (isinstance(iterable, ast.Name) and iterable.id in path_iterable_names)
        )
    )
    collected = set(_PATH_NAMES) - non_path_assigned
    _PATH_NAMES.clear()
    _PATH_NAMES.update(saved)
    return collected


def _collect_socket_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and _socket_call_expression(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif (isinstance(node, ast.AnnAssign) and node.value is not None
              and isinstance(node.target, ast.Name)
              and _socket_call_expression(node.value)):
            names.add(node.target.id)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if (isinstance(item.optional_vars, ast.Name)
                        and _socket_call_expression(item.context_expr)):
                    names.add(item.optional_vars.id)
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Name):
            pass
    # propagate alias assignments s2 = s1
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Name)
                    and node.value.id in names):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id not in names:
                        names.add(target.id)
                        changed = True
    return names


_SOCKET_METHOD_HELPERS: dict[str, str] = {
    "bind": "bind socket",
    "connect": "connect socket",
    "connect_ex": "connect socket with status",
    "send": "send socket data",
    "sendall": "send all socket data",
    "recv": "receive socket data",
    "getsockname": "socket local name",
    "getpeername": "socket peer name",
}


def _socket_method_call_text(
    attribute: str,
    receiver_text: str,
    positional_texts: list[str],
    keywords: list[ast.keyword],
) -> str | None:
    helper = _SOCKET_METHOD_HELPERS.get(attribute)
    if helper is None:
        return None
    expected = {
        "bind": 1, "connect": 1, "connect_ex": 1, "send": 1, "sendall": 1,
        "recv": 1, "getsockname": 0, "getpeername": 0,
    }[attribute]
    if len(positional_texts) != expected or keywords:
        return None
    if helper == "send socket data to":
        return None
    return helper + " using " + _join_call_arguments([receiver_text, *positional_texts])


_PATH_CALLBACK_REF: str | None = None


def _path_callback_reference() -> str:
    global _PATH_CALLBACK_REF
    if _PATH_CALLBACK_REF is not None:
        return _PATH_CALLBACK_REF
    helper_name = "__ctcall_path"
    _BUILTIN_HELPER_LINES.extend([
        f"To {helper_name}:",
        "  expect value as unknown.",
        "  return path from text using value.",
    ])
    _PATH_CALLBACK_REF = f"callback {helper_name}"
    return _PATH_CALLBACK_REF

_MULTI_ARG_EXCEPTION_NAMES: frozenset[str] = frozenset({
    "ValueError", "TypeError", "RuntimeError", "Exception", "AssertionError",
    "LookupError", "IndexError", "AttributeError", "NotImplementedError",
    "NameError", "ZeroDivisionError", "ArithmeticError", "ReferenceError",
    "UnboundLocalError", "RecursionError", "FloatingPointError", "OverflowError",
})

_TYPING_ONLY_NAMES: set[str] = set()
_TYPING_LITERAL_NAMES: set[str] = set()

_TYPING_CAST_NAMES: set[str] = set()

_TYPING_ANNOTATION_NAMES: frozenset[str] = frozenset({
    "Any", "Optional", "Union", "List", "Dict", "Set", "FrozenSet", "Tuple",
    "Callable", "Iterable", "Iterator", "Sequence", "MutableSequence", "Mapping",
    "MutableMapping", "Literal", "TypeVar", "Generic", "ClassVar", "Final",
    "Awaitable", "Coroutine", "AsyncIterator", "AsyncGenerator", "AsyncIterable",
    "AnyStr", "IO", "BinaryIO", "TextIO", "Pattern", "Match", "overload",
    "no_type_check", "OrderedDict", "DefaultDict", "Deque", "ContextManager",
    "AsyncContextManager", "NewType", "ParamSpec", "Concatenate", "Unpack",
    "TypedDict", "NamedTuple", "Protocol", "Annotated", "Self", "Never",
    "NoReturn", "Required", "NotRequired", "Type", "Text", "Hashable", "Sized",
    "Collection", "Container", "Generator", "AbstractSet", "MutableSet",
    "Reversible", "SupportsInt", "SupportsFloat", "SupportsBytes",
    "SupportsComplex", "SupportsIndex", "SupportsAbs", "SupportsRound",
    "TypeAlias",
})


def _is_key_collection_call(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"keys", "values", "items"}
    )


def _render_prelude_options_map(
    *,
    statement: ast.stmt,
    keywords: list[ast.keyword],
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    prelude: list[str],
    line: int,
    col: int,
    temp_prefix: str,
) -> str | None:
    chunks: list[str] = []
    pending: list[str] = []
    temp_index = 0
    for keyword in keywords:
        if (keyword.arg == "default_factory"
                and isinstance(keyword.value, ast.Name)
                and keyword.value.id in _BUILTIN_VALUE_HELPERS):
            lowered = (
                [],
                _builtin_callback_reference(keyword.value.id),
            )
        else:
            lowered = _render_expression_with_prelude(
                statement=statement, expression=keyword.value, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
        if lowered is None:
            return None
        lowered_prelude, lowered_text = lowered
        prelude.extend(lowered_prelude)
        temp_name = f"__ct_{temp_prefix}_{line}_{col}_{temp_index}"
        temp_index += 1
        prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
        if keyword.arg is None:
            if pending:
                literal_name = f"__ct_{temp_prefix}_{line}_{col}_{temp_index}_kwl"
                temp_index += 1
                prelude.append(
                    f"{prefix}Set {literal_name} to "
                    + "{" + ", ".join(pending) + "}."
                )
                chunks.append(literal_name)
                pending = []
            chunks.append(temp_name)
        else:
            pending.append(f"{json.dumps(keyword.arg)}: {temp_name}")
    if pending:
        literal_name = f"__ct_{temp_prefix}_{line}_{col}_{temp_index}_kwl"
        temp_index += 1
        prelude.append(
            f"{prefix}Set {literal_name} to "
            + "{" + ", ".join(pending) + "}."
        )
        chunks.append(literal_name)
    if not chunks:
        return "{}"
    if len(chunks) == 1:
        return chunks[0]
    merged_name = f"__ct_{temp_prefix}_{line}_{col}_{temp_index}_kwo"
    prelude.append(
        f"{prefix}Set {merged_name} to map merge all using ["
        + ", ".join(chunks) + "]."
    )
    return merged_name


def _render_generic_call_prelude(
    *,
    statement: ast.stmt,
    expression: ast.Call,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    prelude: list[str],
    line: int,
    col: int,
) -> str | None:
    lowered_callable = _render_expression_with_prelude(
        statement=statement, expression=expression.func, prefix=prefix,
        indent=indent, in_function=in_function,
        local_function_signatures=local_function_signatures,
    )
    if lowered_callable is None:
        return None
    callable_prelude, callable_text = lowered_callable
    prelude.extend(callable_prelude)
    callable_temp = f"__ct_callable_{line}_{col}"
    prelude.append(f"{prefix}Set {callable_temp} to {callable_text}.")
    args_temp = f"__ct_exprargs_{line}_{col}"
    prelude.append(f"{prefix}Set {args_temp} to [].")
    for argument_index, argument in enumerate(expression.args):
        starred = isinstance(argument, ast.Starred)
        argument_expression = argument.value if starred else argument
        lowered_argument = _render_expression_with_prelude(
            statement=statement, expression=argument_expression, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_argument is None:
            return None
        argument_prelude, argument_text = lowered_argument
        prelude.extend(argument_prelude)
        argument_temp = f"__ct_exprarg_{line}_{col}_{argument_index}"
        prelude.append(f"{prefix}Set {argument_temp} to {argument_text}.")
        if starred:
            star_list_temp = f"__ct_exprstar_{line}_{col}_{argument_index}"
            prelude.append(
                f"{prefix}Set {star_list_temp} to list from using {argument_temp}."
            )
            prelude.append(
                f"{prefix}Set {args_temp} to list joined using "
                f"{args_temp} and {star_list_temp}."
            )
        else:
            prelude.append(
                f"{prefix}Set {args_temp} to list joined using "
                f"{args_temp} and [{argument_temp}]."
            )
    options = "{}"
    if expression.keywords:
        expression_options = _render_prelude_options_map(
            statement=statement,
            keywords=expression.keywords,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
            prelude=prelude,
            line=line,
            col=col,
            temp_prefix="genopts",
        )
        if expression_options is None:
            return None
        options = expression_options
    return _render_invoke_callback_options(callable_temp, args_temp, options)


def _render_option_map(entries: list[str]) -> str:
    return "{" + ", ".join(entries) + "}"


def _is_type_checking_test(node: ast.expr) -> bool:
    if isinstance(node, ast.Name):
        return node.id == "TYPE_CHECKING"
    if isinstance(node, ast.Attribute):
        return node.attr == "TYPE_CHECKING"
    return False

_PATH_CLASS_KEYS = frozenset({
    ("pathlib", "Path"),
    ("pathlib", "PurePath"),
    ("pathlib", "PosixPath"),
    ("pathlib", "PurePosixPath"),
})

_PATH_ATTRIBUTE_HELPERS: dict[str, str] = {
    "name": "path name",
    "parent": "path parent",
    "parents": "path parents",
    "parts": "path parts",
    "stem": "path stem",
    "suffix": "path suffix",
    "anchor": "path anchor",
    "drive": "path drive",
}


def _annotation_mentions_path(node: ast.expr | None) -> bool:
    if node is None:
        return False
    if isinstance(node, ast.Name):
        return node.id in {"Path", "PurePath", "PosixPath", "PurePosixPath"} or (
            _FROM_IMPORTS.get(node.id) in _PATH_CLASS_KEYS
        )
    if isinstance(node, ast.Attribute):
        return node.attr in {"Path", "PurePath", "PosixPath", "PurePosixPath"}
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.BitOr):
            def is_none_annotation(candidate: ast.expr | None) -> bool:
                if isinstance(candidate, ast.Constant) and candidate.value is None:
                    return True
                if isinstance(candidate, ast.Name) and candidate.id in {"None", "NoneType"}:
                    return True
                return False
            left_path = _annotation_mentions_path(node.left)
            right_path = _annotation_mentions_path(node.right)
            if is_none_annotation(node.left):
                return right_path
            if is_none_annotation(node.right):
                return left_path
            return left_path and right_path
        return _annotation_mentions_path(node.left) or _annotation_mentions_path(node.right)
    if isinstance(node, ast.Subscript):
        if isinstance(node.value, ast.Name) and node.value.id in {
            "Optional", "Union", "Annotated", "Final",
        }:
            if node.value.id in {"Annotated", "Final"}:
                return _annotation_mentions_path(node.slice)
            elements = (
                list(node.slice.elts)
                if isinstance(node.slice, ast.Tuple)
                else [node.slice]
            )
            non_none = [
                element for element in elements
                if not (
                    (isinstance(element, ast.Constant) and element.value is None)
                    or (isinstance(element, ast.Name) and element.id in {"None", "NoneType"})
                )
            ]
            return bool(non_none) and all(
                _annotation_mentions_path(element) for element in non_none
            )
        return False
    if isinstance(node, (ast.Tuple, ast.List)):
        return any(_annotation_mentions_path(element) for element in node.elts)
    return False


def _path_sequence_expression(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "parents"
        and _path_like_expression(node.value)
    )


def _path_iterable_expression(node: ast.expr) -> bool:
    if isinstance(node, (ast.List, ast.Tuple)):
        if not node.elts:
            return False
        for element in node.elts:
            if isinstance(element, ast.Starred):
                if not _path_sequence_expression(element.value):
                    return False
            elif not _path_like_expression(element):
                return False
        return True
    if isinstance(node, ast.Call):
        if (isinstance(node.func, ast.Attribute)
                and node.func.attr in {"glob", "rglob", "iterdir"}
                and _path_like_expression(node.func.value)):
            return True
        if (isinstance(node.func, ast.Name)
                and node.func.id in {"sorted", "list"}
                and node.args
                and _path_iterable_expression(node.args[0])):
            return True
    if isinstance(node, (ast.GeneratorExp, ast.ListComp, ast.SetComp)):
        added: list[str] = []
        for generator in node.generators:
            if (isinstance(generator.target, ast.Name)
                    and _path_iterable_expression(generator.iter)
                    and generator.target.id not in _PATH_NAMES):
                _PATH_NAMES.add(generator.target.id)
                added.append(generator.target.id)
        try:
            return _path_like_expression(node.elt)
        finally:
            for name in added:
                _PATH_NAMES.discard(name)
    return _path_sequence_expression(node)


_PROJECT_PATH_FUNCTION_CACHE: dict[str, set[str]] = {}


def _project_path_function_names(module_path: Path) -> set[str]:
    cache_key = str(module_path)
    cached = _PROJECT_PATH_FUNCTION_CACHE.get(cache_key)
    if cached is not None:
        return cached
    names: set[str] = set()
    try:
        module_tree = ast.parse(module_path.read_text(errors="replace"))
    except (OSError, SyntaxError):
        _PROJECT_PATH_FUNCTION_CACHE[cache_key] = names
        return names
    for node in ast.walk(module_tree):
        if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.returns is not None
                and _annotation_mentions_path(node.returns)):
            names.add(node.name)
    _PROJECT_PATH_FUNCTION_CACHE[cache_key] = names
    return names


def _project_imported_function_returns_path(function_name: str) -> bool:
    for module_path in _PROJECT_MODULES.values():
        if function_name in _project_path_function_names(module_path):
            return True
    return False


def _path_like_expression(node: ast.expr) -> bool:
    if isinstance(node, ast.IfExp):
        if isinstance(node.orelse, ast.Constant) and node.orelse.value is None:
            return _path_like_expression(node.body)
        return _path_like_expression(node.body) and _path_like_expression(node.orelse)
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        return bool(node.values) and all(_path_like_expression(v) for v in node.values)
    if isinstance(node, ast.Name):
        return node.id in _PATH_NAMES
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name):
            if (func.id == "next" and node.args
                    and _path_iterable_expression(node.args[0])):
                return True
            return (_FROM_IMPORTS.get(func.id) in _PATH_CLASS_KEYS
                    or func.id in _PATH_NAMES
                    or (func.id.endswith(("_path", "_dir", "_home"))
                        and _project_imported_function_returns_path(func.id)))
        if isinstance(func, ast.Attribute):
            if (func.attr.endswith(("_path", "_dir", "_home"))
                    and isinstance(func.value, ast.Name)
                    and (func.value.id in _PROJECT_MODULE_BINDINGS
                         or func.value.id in _IMPORTED_MODULE_BINDINGS
                         or func.value.id in _MODULE_ALIASES)):
                return True
            if isinstance(func.value, ast.Name):
                if _FROM_IMPORTS.get(func.value.id) in _PATH_CLASS_KEYS:
                    return func.attr in {"home", "cwd"}
                if _MODULE_ALIASES.get(func.value.id) == "pathlib":
                    return func.attr in {
                        "Path", "PurePath", "PosixPath", "PurePosixPath",
                    }
            if func.attr in {
                "resolve", "expanduser", "absolute", "with_name", "with_suffix",
                "joinpath", "relative_to",
            }:
                return _path_like_expression(func.value)
            module_path = _imported_module_path(func)
            if module_path in {
                "pathlib.Path", "pathlib.PurePath", "pathlib.PosixPath",
                "pathlib.PurePosixPath", "pathlib.Path.home", "pathlib.Path.cwd",
            }:
                return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _path_like_expression(node.left) or _path_like_expression(node.right)
    if isinstance(node, ast.Attribute) and node.attr in {"parent", "parents"}:
        return _path_like_expression(node.value)
    if isinstance(node, ast.Subscript) and _path_like_expression(node.value):
        return True
    return False


def _collect_path_names(tree: ast.Module) -> set[str]:
    saved = set(_PATH_NAMES)
    _PATH_NAMES.clear()
    assignments: list[tuple[str, ast.expr]] = []
    loops: list[tuple[str, ast.expr]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.append((target.id, node.value))
        elif (isinstance(node, ast.AnnAssign) and node.value is not None
                and isinstance(node.target, ast.Name)):
            assignments.append((node.target.id, node.value))
        elif isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            loops.append((node.target.id, node.iter))
        elif (isinstance(node, ast.comprehension)
              and isinstance(node.target, ast.Name)):
            loops.append((node.target.id, node.iter))
        elif isinstance(node, ast.FunctionDef):
            for argument in [
                *node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs
            ]:
                if _annotation_mentions_path(argument.annotation):
                    _PATH_NAMES.add(argument.arg)
            if _annotation_mentions_path(node.returns):
                _PATH_NAMES.add(node.name)
    changed = True
    while changed:
        changed = False
        for name, value in assignments:
            if name in _PATH_NAMES:
                continue
            if _path_like_expression(value):
                _PATH_NAMES.add(name)
                changed = True
        for name, iterable in loops:
            if name in _PATH_NAMES:
                continue
            if _path_iterable_expression(iterable):
                _PATH_NAMES.add(name)
                changed = True
    non_path_assigned = {
        name for name, value in assignments
        if not _path_like_expression(value)
    }
    non_path_assigned.update(
        name for name, iterable in loops
        if not _path_iterable_expression(iterable)
    )
    collected = set(_PATH_NAMES) - non_path_assigned
    _PATH_NAMES.clear()
    _PATH_NAMES.update(saved)
    return collected


def _subscript_put_helper(slice_node: ast.expr) -> str:
    if (isinstance(slice_node, ast.Constant)
            and isinstance(slice_node.value, int)
            and not isinstance(slice_node.value, bool)):
        return "put item"
    return "put entry"


def _lower_subscript_index_expression(
    *,
    statement: ast.stmt,
    index_node: ast.expr,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    prelude: list[str],
) -> tuple[list[str], str] | None:
    rendered_index = _render_expression(index_node, local_function_signatures)
    index_prelude: list[str] = []
    if rendered_index is None or _has_nesting_hazard(rendered_index):
        lowered = _render_expression_with_prelude(
            statement=statement, expression=index_node, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        index_prelude, rendered_index = lowered
    if _has_nesting_hazard(rendered_index) or " " in rendered_index:
        index_temp = f"__ct_sub_index_{statement.lineno}_{statement.col_offset}"
        index_prelude = [
            *index_prelude,
            f"{prefix}Set {index_temp} to {rendered_index}.",
        ]
        rendered_index = index_temp
    return [*prelude, *index_prelude], rendered_index


def _render_keyword_options(keyword_rendered: list[str]) -> str:
    entries: list[str] = []
    for keyword_text in keyword_rendered:
        keyword_name, separator, keyword_value = keyword_text.partition(" as ")
        if not separator:
            return "{}"
        entries.append(f"{json.dumps(keyword_name)}: {keyword_value}")
    return "{" + ", ".join(entries) + "}"


def _path_method_call_text(
    attribute: str,
    receiver_text: str,
    positional_texts: list[str],
    keywords: list[ast.keyword],
    keyword_rendered: list[str] | None = None,
) -> str | None:
    keyword_names = {keyword.arg for keyword in keywords}
    rendered_keywords = keyword_rendered or []

    if attribute == "exists" and not positional_texts and not keywords:
        return f"path exists using {receiver_text}"
    if attribute == "is_file" and not positional_texts and not keywords:
        return f"path is file using {receiver_text}"
    if attribute == "is_dir" and not positional_texts and not keywords:
        return f"path is directory using {receiver_text}"
    if attribute == "is_absolute" and not positional_texts and not keywords:
        return f"path is absolute using {receiver_text}"
    if attribute == "read_bytes" and not positional_texts and not keywords:
        return f"read file as bytes using {receiver_text}"
    if attribute == "write_bytes" and len(positional_texts) == 1 and not keywords:
        return "write bytes to file using " + _join_call_arguments(
            [receiver_text, positional_texts[0]]
        )
    if attribute == "resolve" and not positional_texts and not keywords:
        return f"real path using {receiver_text}"
    if (attribute == "resolve" and not positional_texts and len(keywords) == 1
            and keywords[0].arg == "strict" and len(rendered_keywords) == 1):
        strict_value = rendered_keywords[0].partition(" as ")[2]
        return "resolved path strict using " + _join_call_arguments([receiver_text, strict_value])
    if attribute == "expanduser" and not positional_texts and not keywords:
        return f"expand user path using {receiver_text}"
    if attribute == "absolute" and not positional_texts and not keywords:
        return f"absolute path using {receiver_text}"
    if attribute == "unlink" and not positional_texts and not keywords:
        return f"delete file using {receiver_text}"
    if attribute == "read_text" and not positional_texts and not keywords:
        return f"read file as text using {receiver_text}"
    if attribute == "read_text" and not positional_texts and keywords:
        return (
            "read text file options using "
            + _join_call_arguments([
                receiver_text, _render_keyword_options(rendered_keywords),
            ])
        )
    if attribute == "iterdir" and not positional_texts and not keywords:
        return f"list directory paths using {receiver_text}"
    if attribute == "glob" and len(positional_texts) == 1 and not keywords:
        return f"path glob using {receiver_text} and {positional_texts[0]}"
    if attribute == "rglob" and len(positional_texts) == 1 and not keywords:
        return f"path rglob using {receiver_text} and {positional_texts[0]}"
    if attribute == "relative_to" and len(positional_texts) == 1 and not keywords:
        return f"path relative to using {receiver_text} and {positional_texts[0]}"
    if attribute == "as_posix" and not positional_texts and not keywords:
        return f"path posix text using {receiver_text}"
    if attribute == "as_uri" and not positional_texts and not keywords:
        return f"path as uri using {receiver_text}"
    if attribute == "is_relative_to" and len(positional_texts) == 1 and not keywords:
        return (
            f"path is relative to using {receiver_text} and {positional_texts[0]}"
        )
    if attribute == "touch" and not positional_texts and not keywords:
        return f"touch file path using {receiver_text}"
    if attribute == "is_symlink" and not positional_texts and not keywords:
        return f"path is symlink using {receiver_text}"
    if (attribute == "unlink" and not positional_texts
            and keyword_names == {"missing_ok"}
            and all(
                isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in keywords
            )):
        return f"delete file if exists using {receiver_text}"
    if attribute == "write_text" and len(positional_texts) == 1 and not keywords:
        return f"write text to file using {receiver_text} and {positional_texts[0]}"
    if attribute == "write_text" and len(positional_texts) == 1 and keywords:
        return (
            "write text file options using "
            + _join_call_arguments([
                receiver_text, positional_texts[0],
                _render_keyword_options(rendered_keywords),
            ])
        )
    if attribute == "open":
        if len(positional_texts) > 1:
            return None
        mode_text = positional_texts[0] if positional_texts else '"r"'
        return (
            "open file using "
            + _join_call_arguments([
                receiver_text, mode_text,
                _render_keyword_options(rendered_keywords),
            ])
        )
    if attribute == "with_name" and len(positional_texts) == 1 and not keywords:
        return f"path with name using {receiver_text} and {positional_texts[0]}"
    if attribute == "with_suffix" and len(positional_texts) == 1 and not keywords:
        return f"path with suffix using {receiver_text} and {positional_texts[0]}"
    if attribute == "joinpath" and positional_texts and not keywords:
        if len(positional_texts) == 1:
            return f"path join using {receiver_text} and {positional_texts[0]}"
        return (
            f"path join many using {receiver_text} and ["
            + ", ".join(positional_texts)
            + "]"
        )
    if (attribute == "mkdir" and not positional_texts
            and keyword_names == {"parents", "exist_ok"}
            and all(
                isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in keywords
            )):
        return f"make directory using {receiver_text}"
    if attribute == "mkdir" and not positional_texts and not keywords:
        return f"make single directory using {receiver_text}"
    if attribute == "mkdir" and not positional_texts and keywords:
        return (
            "make directory options using "
            + _join_call_arguments([
                receiver_text, _render_keyword_options(rendered_keywords),
            ])
        )
    if attribute == "stat" and not positional_texts and not keywords:
        return f"path stat result using {receiver_text}"
    if (attribute == "stat" and not positional_texts
            and len(keywords) == 1 and keywords[0].arg == "follow_symlinks"
            and isinstance(keywords[0].value, ast.Constant)
            and keywords[0].value.value is False):
        return f"path link stat result using {receiver_text}"
    if attribute == "samefile" and len(positional_texts) == 1 and not keywords:
        return f"path samefile using {receiver_text} and {positional_texts[0]}"
    if attribute == "rename" and len(positional_texts) == 1 and not keywords:
        return f"path rename using {receiver_text} and {positional_texts[0]}"
    if attribute == "replace" and len(positional_texts) == 1 and not keywords:
        return f"path replace using {receiver_text} and {positional_texts[0]}"
    if attribute == "rmdir" and not positional_texts and not keywords:
        return f"path rmdir using {receiver_text}"
    if attribute == "symlink_to" and len(positional_texts) == 1 and not keywords:
        return f"path symlink to using {receiver_text} and {positional_texts[0]}"
    if attribute == "symlink_to" and len(positional_texts) == 1 and keywords:
        return (
            "path symlink to options using "
            + _join_call_arguments([
                receiver_text, positional_texts[0],
                _render_keyword_options(rendered_keywords),
            ])
        )
    if attribute == "touch" and keywords:
        return (
            "touch file path options using "
            + _join_call_arguments([
                receiver_text, _render_keyword_options(rendered_keywords),
            ])
        )
    if attribute == "lstat" and not positional_texts and not keywords:
        return f"path link stat result using {receiver_text}"
    if attribute == "chmod" and len(positional_texts) == 1 and not keywords:
        return (
            "change path mode using "
            + _join_call_arguments([receiver_text, positional_texts[0]])
        )
    return None


def _module_call_parts(expression: ast.Call) -> tuple[str, str] | None:
    func = expression.func
    if isinstance(func, ast.Name):
        if func.id in _FROM_IMPORTS:
            return _FROM_IMPORTS[func.id]
        return None
    if isinstance(func, ast.Attribute):
        if isinstance(func.value, ast.Name) and func.value.id in _FROM_IMPORTS:
            from_module, from_attribute = _FROM_IMPORTS[func.value.id]
            if (from_module, from_attribute) in _PATH_CLASS_KEYS:
                return (f"{from_module}.{from_attribute}", func.attr)
        module_path = _imported_module_path(func.value)
        if module_path is not None:
            return module_path, func.attr
    return None


_JSON_DUMPS_KEYWORDS: frozenset[str] = frozenset({
    "ensure_ascii", "sort_keys", "indent", "default",
})


def _render_json_dumps_options(
    expression: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
    hoist: tuple[ast.stmt, str, int, bool] | None,
) -> tuple[str, list[str]] | None:
    if len(expression.args) != 1:
        return None
    if any(isinstance(argument, ast.Starred) for argument in expression.args):
        return None
    keyword_names = [keyword.arg for keyword in expression.keywords]
    if any(name is None or name not in _JSON_DUMPS_KEYWORDS for name in keyword_names):
        return None
    prelude: list[str] = []
    rendered_values: dict[str, str] = {}

    def render(node: ast.expr) -> str | None:
        if hoist is None:
            rendered = _render_expression(node, local_function_signatures)
            if rendered is None or _has_nesting_hazard(rendered):
                return None
            return rendered
        statement, prefix, indent, in_function = hoist
        lowered = _render_expression_with_prelude(
            statement=statement, expression=node, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        node_prelude, node_text = lowered
        prelude.extend(node_prelude)
        if _has_nesting_hazard(node_text):
            temp = f"__ct_arg_{expression.lineno}_{expression.col_offset}_{len(rendered_values)}"
            prelude.append(f"{prefix}Set {temp} to {node_text}.")
            node_text = temp
        return node_text

    rendered_value = render(expression.args[0])
    if rendered_value is None:
        return None
    rendered_values["value"] = rendered_value
    for keyword in expression.keywords:
        rendered_keyword = render(keyword.value)
        if rendered_keyword is None:
            return None
        rendered_values[keyword.arg] = rendered_keyword
    call_text = (
        "json text options using "
        + _join_call_arguments([
            rendered_values["value"],
            rendered_values.get("ensure_ascii", "true"),
            rendered_values.get("sort_keys", "false"),
            rendered_values.get("indent", "nil"),
            rendered_values.get("default", "nil"),
        ])
    )
    return call_text, prelude


def _render_json_dumps_generic(
    expression: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
    hoist: tuple[ast.stmt, str, int, bool] | None,
) -> tuple[str, list[str]] | None:
    if len(expression.args) != 1:
        return None
    if any(isinstance(argument, ast.Starred) for argument in expression.args):
        return None
    if any(keyword.arg is None for keyword in expression.keywords):
        return None
    prelude: list[str] = []

    def render(node: ast.expr) -> str | None:
        if hoist is None:
            rendered = _render_expression(node, local_function_signatures)
            if rendered is None or _has_nesting_hazard(rendered):
                return None
            return rendered
        statement, prefix, indent, in_function = hoist
        lowered = _render_expression_with_prelude(
            statement=statement, expression=node, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        node_prelude, node_text = lowered
        prelude.extend(node_prelude)
        if _has_nesting_hazard(node_text):
            temp = f"__ct_arg_{expression.lineno}_{expression.col_offset}_g{len(prelude)}"
            prelude.append(f"{prefix}Set {temp} to {node_text}.")
            node_text = temp
        return node_text

    rendered_value = render(expression.args[0])
    if rendered_value is None:
        return None
    option_entries: list[str] = []
    for keyword in expression.keywords:
        rendered_keyword = render(keyword.value)
        if rendered_keyword is None:
            return None
        option_entries.append(f"{json.dumps(keyword.arg)}: {rendered_keyword}")
    call_text = "json text with options using " + _join_call_arguments(
        [rendered_value, "{" + ", ".join(option_entries) + "}"]
    )
    return call_text, prelude


def _render_encode_call(
    expression: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
    hoist: tuple[ast.stmt, str, int, bool] | None,
    into: list[str] | None,
) -> tuple[list[str], str] | None:
    if len(expression.args) > 2 or len(expression.keywords) > 1:
        return None
    if any(keyword.arg != "errors" for keyword in expression.keywords):
        return None
    if any(isinstance(argument, ast.Starred) for argument in expression.args):
        return None
    collected: list[str] = []

    def render(node: ast.expr, suffix: int) -> str | None:
        if hoist is None:
            rendered = _render_expression(node, local_function_signatures)
            if rendered is None or _has_nesting_hazard(rendered):
                return None
            return rendered
        statement, prefix, indent, in_function = hoist
        lowered = _render_expression_with_prelude(
            statement=statement, expression=node, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        node_prelude, node_text = lowered
        collected.extend(node_prelude)
        if _has_nesting_hazard(node_text):
            temp = f"__ct_arg_{expression.lineno}_{expression.col_offset}_{suffix}"
            collected.append(f"{prefix}Set {temp} to {node_text}.")
            node_text = temp
        return node_text

    receiver_text = render(expression.func.value, 0)
    if receiver_text is None:
        return None
    positionals: list[str] = []
    for argument_index, argument in enumerate(expression.args):
        rendered_positional = render(argument, argument_index + 1)
        if rendered_positional is None:
            return None
        positionals.append(rendered_positional)
    errors_text: str | None = None
    for keyword in expression.keywords:
        errors_text = render(keyword.value, 3)
        if errors_text is None:
            return None
    encoding_text = positionals[0] if positionals else '"utf-8"'
    if errors_text is None:
        errors_text = positionals[1] if len(positionals) == 2 else '"strict"'
    if into is not None:
        into.extend(collected)
    return collected, (
        f"encode text as using {receiver_text} and {encoding_text} and {errors_text}"
    )


def _chained_module_call(expression: ast.Call) -> tuple[str, ast.expr] | None:
    func = expression.func
    if not isinstance(func, ast.Attribute) or expression.args or expression.keywords:
        return None
    inner = func.value
    if not isinstance(inner, ast.Call):
        return None
    if len(inner.args) != 1 or inner.keywords:
        return None
    if any(isinstance(argument, ast.Starred) for argument in inner.args):
        return None
    parts = _module_call_parts(inner)
    if parts == ("hashlib", "sha256") and func.attr == "hexdigest":
        return "sha256 of bytes", inner.args[0]
    if parts in {("datetime", "fromisoformat"), ("datetime.datetime", "fromisoformat")}:
        if func.attr == "timestamp":
            return "iso datetime seconds", inner.args[0]
    return None


def _render_module_call(shape: tuple[str, list[str]]) -> str:
    helper, ordered = shape
    if not ordered:
        return helper
    return helper + " using " + _join_call_arguments(ordered)


_LAMBDA_HELPERS: list[str] = []


_LAMBDA_SLUG = ""


def _next_lambda_name() -> str:
    global _LAMBDA_COUNTER
    _LAMBDA_COUNTER += 1
    if _LAMBDA_SLUG:
        return f"__ctlambda_{_LAMBDA_SLUG}_{_LAMBDA_COUNTER}"
    return f"__ctlambda{_LAMBDA_COUNTER}"
_LAMBDA_COUNTER = 0

# Builtins used as values (e.g. argparse `type=int`) become small local helpers and
# a `callback` reference, because the reverse helpers are library functions.
_BUILTIN_VALUE_HELPERS: dict[str, tuple[int, str]] = {
    "int": (1, "to integer"),
    "float": (1, "to number"),
    "bool": (1, "to boolean"),
    "str": (1, "text of"),
    "len": (1, "length of"),
    "abs": (1, "absolute of"),
    "sorted": (1, "sorted items"),
    "reversed": (1, "reversed items"),
    "sum": (1, "sum numbers"),
    "any": (1, "check any"),
    "all": (1, "check all"),
    "max": (2, "largest of"),
    "min": (2, "smallest of"),
    "list": (0, "empty list"),
    "dict": (0, "map from using []"),
    "tuple": (0, "tuple from using []"),
}
_BUILTIN_HELPER_LINES: list[str] = []
_BUILTIN_HELPER_REFS: dict[str, str] = {}
_ASSIGNED_NAMES: set[str] = set()
_MODULE_ASSIGNED_NAMES: set[str] = set()
_ACTIVE_ASSIGNED_NAMES: set[str] = set()
_PARAMETER_NAMES: set[str] = set()
_ACTIVE_PARAMETER_NAMES: set[str] = set()
_CLASS_METHOD_NAMES: set[str] = set()
_CELL_NAMES: set[str] = set()
_ACTIVE_CELL_NAMES: set[str] = set()
_LOCAL_CELL_OWNERS: dict[int, set[str]] = {}
_LOCAL_CELL_ACTIVE: dict[int, set[str]] = {}
_CLASS_MEMBER_METHODS: dict[str, set[str]] = {}
_CLASS_MEMBER_FIELDS: dict[str, set[str]] = {}
_RENDERING_CLASS_METHODS: set[str] = set()
_RENDERING_CLASS_FIELDS: set[str] = set()
_METHOD_SIGNATURES: dict[str, LocalFunctionSignature] = {}
_CLASS_METHOD_SIGNATURES: dict[str, dict[str, LocalFunctionSignature]] = {}
_RECEIVER_CLASS_TYPES: dict[str, str] = {}
_CLASS_CONSTRUCTORS: dict[str, LocalFunctionSignature] = {}
_CLASS_NAMES: set[str] = set()
_PROJECT_MODULE_USES: list[str] = []
_PROJECT_MODULES: dict[str, Path] = {}
_PROJECT_MODULE_BINDINGS: dict[str, str] = {}
_PROJECT_IMPORT_RENAMES: dict[str, str] = {}
_PROJECT_MODULE_VALUE_HELPERS: dict[str, str] = {}
_PROJECT_MODULE_VALUE_NAMES: set[str] = set()
_PROJECT_LOCAL_RENAMES: dict[str, str] = {}
_PROJECT_IMPORTED_NAMES: dict[str, list[str]] = {}
_PROJECT_ROOT: Path | None = None
_PROJECT_IMPORTED_CLASS_NAMES: set[str] = set()
_MAPPING_NAMES: set[str] = set()
_RENDERING_EXCEPTION_CLASS = False
_RENDERING_CLASS_NAME: str | None = None
_RENDERING_SELF_NAME: str = "self"
_HANDLER_ERROR_NAME: str | None = None
_IMPORTED_MODULE_NAMES: set[str] = set()
_REBOUND_GLOBALS: bool = False
_TOP_LEVEL_FUNCTION_NAMES: set[str] = set()
_IMPORTED_MODULE_BINDINGS: set[str] = set()
_MODULE_KINDS_CACHE: dict[tuple[str, float], dict[str, str]] = {}
_PROJECT_SIGNATURE_CACHE: dict[tuple[str, int], dict[str, LocalFunctionSignature]] = {}
_PROJECT_REEXPORT_CACHE: dict[
    tuple[str, int, str], dict[str, tuple[str, str]]
] = {}
_MODULE_TRANSPILE_CACHE: dict[
    tuple[str, float, str],
    tuple[
        str,
        tuple[UnsupportedPattern, ...],
        tuple[str, ...],
        dict[str, list[str]],
        dict[str, Path],
    ],
] = {}
_CLASS_LINES: dict[str, int] = {}
_DATACLASS_FIELDS: dict[str, list[tuple[str, ast.expr | None]]] = {}
_MODULE_LEVEL_NAMES: set[str] = set()
_MODULE_STRING_CONSTANTS: dict[str, str] = {}
_ENUM_CLASS_NAMES: set[str] = set()
_STRING_LIKE_NAMES: set[str] = set()
_LOOP_TARGET_NAMES: set[str] = set()


@dataclass(frozen=True)
class UnsupportedPattern:
    line: int
    message: str


@dataclass(frozen=True)
class TranspileModule:
    name: str
    path: str
    scheda: str
    unsupported: tuple[UnsupportedPattern, ...] = ()


@dataclass(frozen=True)
class TranspileResult:
    scheda: str
    unsupported: tuple[UnsupportedPattern, ...]
    modules: tuple[TranspileModule, ...] = ()


def _evaluate_constant_expression(
    node: ast.expr,
    constants: dict[str, str],
) -> object | None:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (str, int)) and not isinstance(node.value, bool):
            return node.value
        return None
    if isinstance(node, ast.Name):
        return constants.get(node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _evaluate_constant_expression(node.left, constants)
        right = _evaluate_constant_expression(node.right, constants)
        if isinstance(left, str) and isinstance(right, str):
            return left + right
        return None
    if isinstance(node, ast.Subscript):
        collection = _evaluate_constant_expression(node.value, constants)
        index = _evaluate_constant_expression(node.slice, constants)
        if isinstance(index, int) and not isinstance(index, bool):
            if isinstance(collection, (str, list)):
                try:
                    return collection[index]
                except IndexError:
                    return None
        return None
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "split" and not node.keywords):
        base = _evaluate_constant_expression(node.func.value, constants)
        if not isinstance(base, str):
            return None
        arguments = [
            _evaluate_constant_expression(argument, constants)
            for argument in node.args
        ]
        if any(argument is None for argument in arguments):
            return None
        if not all(isinstance(argument, (str, int)) for argument in arguments):
            return None
        try:
            return base.split(*arguments)
        except TypeError:
            return None
    return None


@dataclass(frozen=True)
class LocalFunctionSignature:
    parameter_names: tuple[str, ...]
    required_parameter_count: int
    default_values: tuple[ast.expr, ...]
    keyword_defaults: tuple[tuple[str, ast.expr], ...] = ()
    positional_parameter_count: int = 0
    required_positional_count: int = 0
    vararg_name: str | None = None
    kwarg_name: str | None = None


_LOCAL_SIGNATURE_SCOPES: dict[str, list[tuple[int, int, LocalFunctionSignature]]] = {}


class _DescriptorCallUnwrapper(ast.NodeTransformer):
    def visit_Call(self, node: ast.Call) -> ast.expr:
        self.generic_visit(node)
        if (
            isinstance(node.func, ast.Name)
            and node.func.id in {"staticmethod", "classmethod"}
            and len(node.args) == 1
            and not node.keywords
        ):
            return node.args[0]
        return node


def _unwrap_descriptor_calls(tree: ast.Module) -> None:
    _DescriptorCallUnwrapper().visit(tree)
    ast.fix_missing_locations(tree)


def _nested_function_is_self_contained(
    function_def: ast.FunctionDef | ast.AsyncFunctionDef,
    module_names: set[str],
    builtin_names: set[str],
) -> bool:
    parameter_names = {
        argument.arg
        for argument in [
            *function_def.args.posonlyargs,
            *function_def.args.args,
            *function_def.args.kwonlyargs,
        ]
    }
    if function_def.args.vararg is not None:
        parameter_names.add(function_def.args.vararg.arg)
    if function_def.args.kwarg is not None:
        parameter_names.add(function_def.args.kwarg.arg)
    local_names: set[str] = set()

    def add_target(target: ast.expr) -> None:
        if isinstance(target, ast.Name):
            local_names.add(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                add_target(element)

    self_referenced = False
    for node in ast.walk(function_def):
        if isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Store):
                local_names.add(node.id)
        elif isinstance(node, ast.arg):
            local_names.add(node.arg)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                add_target(target)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            add_target(node.target)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local_names.add(node.name)
    for node in ast.walk(function_def):
        if not isinstance(node, ast.Name) or not isinstance(node.ctx, ast.Load):
            continue
        if node.id == function_def.name:
            self_referenced = True
            continue
        if (
            node.id in parameter_names
            or node.id in local_names
            or node.id in module_names
            or node.id in builtin_names
        ):
            continue
        return False
    return self_referenced


def _hoist_branch_functions(tree: ast.Module) -> None:
    def hoist_block(
        block: list[ast.stmt], hoisted: list[ast.stmt], inside: bool
    ) -> list[ast.stmt]:
        rewritten: list[ast.stmt] = []
        for statement in block:
            if inside and isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                hoisted_name = (
                    f"__ct_branch_{statement.name}_{statement.lineno}_"
                    f"{statement.col_offset}"
                )
                hoisted_def = copy.deepcopy(statement)
                hoisted_def.name = hoisted_name

                source_name = statement.name
                target_name = hoisted_name

                class _SelfReferenceRenamer(ast.NodeTransformer):
                    def visit_Name(self, node: ast.Name) -> ast.expr:
                        if (
                            node.id == source_name  # noqa: B023
                            and isinstance(node.ctx, ast.Load)
                        ):
                            return ast.Name(id=target_name, ctx=ast.Load())  # noqa: B023
                        return node

                _SelfReferenceRenamer().visit(hoisted_def)
                ast.fix_missing_locations(hoisted_def)
                if _nested_function_is_self_contained(
                    hoisted_def, module_names, set(dir(_builtins))
                ):
                    module_hoisted.append(hoisted_def)
                else:
                    hoisted.append(hoisted_def)
                assignment = ast.Assign(
                    targets=[ast.Name(id=statement.name, ctx=ast.Store())],
                    value=ast.Name(id=hoisted_name, ctx=ast.Load()),
                )
                ast.copy_location(assignment, statement)
                rewritten.append(assignment)
                continue
            if isinstance(statement, ast.If):
                statement.body = hoist_block(statement.body, hoisted, True)
                statement.orelse = hoist_block(statement.orelse, hoisted, True)
            elif isinstance(statement, (ast.For, ast.AsyncFor, ast.While)):
                statement.body = hoist_block(statement.body, hoisted, True)
                orelse = getattr(statement, "orelse", [])
                if orelse:
                    statement.orelse = hoist_block(orelse, hoisted, True)
            elif isinstance(statement, (ast.With, ast.AsyncWith)):
                statement.body = hoist_block(statement.body, hoisted, True)
            elif isinstance(statement, ast.Try):
                statement.body = hoist_block(statement.body, hoisted, True)
                statement.orelse = hoist_block(statement.orelse, hoisted, True)
                statement.finalbody = hoist_block(statement.finalbody, hoisted, True)
                for handler in statement.handlers:
                    handler.body = hoist_block(handler.body, hoisted, True)
            rewritten.append(statement)
        return rewritten

    import builtins as _builtins

    module_names: set[str] = set(dir(_builtins))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            module_names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                module_names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    module_names.add(target.id)
    module_hoisted: list[ast.stmt] = []
    functions = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    for function_node in functions:
        hoisted: list[ast.stmt] = []
        new_body = hoist_block(function_node.body, hoisted, False)
        if hoisted:
            docstring_count = 0
            if (
                new_body
                and isinstance(new_body[0], ast.Expr)
                and isinstance(new_body[0].value, ast.Constant)
                and isinstance(new_body[0].value.value, str)
            ):
                docstring_count = 1
            function_node.body = [
                *new_body[:docstring_count],
                *hoisted,
                *new_body[docstring_count:],
            ]
            ast.fix_missing_locations(function_node)
    if module_hoisted:
        docstring_count = 0
        if (
            tree.body
            and isinstance(tree.body[0], ast.Expr)
            and isinstance(tree.body[0].value, ast.Constant)
            and isinstance(tree.body[0].value.value, str)
        ):
            docstring_count = 1
        tree.body = [
            *tree.body[:docstring_count],
            *module_hoisted,
            *tree.body[docstring_count:],
        ]


def _hoist_class_staticmethod_aliases(tree: ast.Module) -> None:
    module_aliases: list[ast.stmt] = []
    for class_node in [
        node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)
    ]:
        static_names: set[str] = set()
        for child in class_node.body:
            if (
                isinstance(child, ast.FunctionDef)
                and any(
                    _decorator_target_name(decorator) == "staticmethod"
                    for decorator in child.decorator_list
                )
            ):
                static_names.add(child.name)
        if not static_names:
            continue
        alias_map: dict[str, str] = {}
        for static_name in sorted(static_names):
            alias_name = f"__ct_static_{class_node.name}_{static_name}"
            alias_map[static_name] = alias_name
            for child in class_node.body:
                if isinstance(child, ast.FunctionDef) and child.name == static_name:
                    alias_def = copy.deepcopy(child)
                    alias_def.name = alias_name
                    alias_def.decorator_list = []
                    module_aliases.append(alias_def)
                    break
        alias_lookup = alias_map

        class _StaticAliasRenamer(ast.NodeTransformer):
            def visit_Name(self, node: ast.Name) -> ast.expr:
                if (
                    isinstance(node.ctx, ast.Load)
                    and node.id in alias_lookup  # noqa: B023
                ):
                    return ast.Name(id=alias_lookup[node.id], ctx=ast.Load())  # noqa: B023
                return node

        for child in class_node.body:
            if isinstance(child, ast.Assign):
                child.value = _StaticAliasRenamer().visit(child.value)
            elif isinstance(child, ast.AnnAssign) and child.value is not None:
                child.value = _StaticAliasRenamer().visit(child.value)
    if module_aliases:
        ast.fix_missing_locations(tree)
        tree.body.extend(module_aliases)


def transpile_python_source(
    source: str,
    *,
    verify: bool = False,
    source_path: str | Path | None = None,
    project_root: str | Path | None = None,
    build_modules: bool = True,
    _build_module_files: bool = True,
    _lambda_slug: str = "",
) -> TranspileResult:
    tree = ast.parse(source)
    _hoist_class_body_constructs(tree)
    _hoist_branch_functions(tree)
    _hoist_class_staticmethod_aliases(tree)
    _unwrap_descriptor_calls(tree)
    source_path_obj = Path(source_path) if source_path is not None else None
    project_root_obj = (
        Path(project_root)
        if project_root is not None
        else (_infer_project_root(source_path_obj) if source_path_obj is not None else None)
    )
    _reset_project_state()
    _LOCAL_SIGNATURE_SCOPES.clear()
    _TOP_LEVEL_FUNCTION_NAMES.clear()
    _TOP_LEVEL_FUNCTION_NAMES.update(
        statement.name for statement in tree.body
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    _IMPORTED_MODULE_NAMES.clear()
    _IMPORTED_MODULE_BINDINGS.clear()
    for import_node in ast.walk(tree):
        if isinstance(import_node, ast.Import):
            for import_alias in import_node.names:
                module_binding = (
                    import_alias.asname or import_alias.name.split(".")[0]
                )
                _IMPORTED_MODULE_NAMES.add(module_binding)
                _IMPORTED_MODULE_BINDINGS.add(module_binding)
        elif isinstance(import_node, ast.ImportFrom):
            for import_alias in import_node.names:
                if import_alias.name != "*":
                    _IMPORTED_MODULE_NAMES.add(import_alias.asname or import_alias.name)
    _LAMBDA_HELPERS.clear()
    _BUILTIN_HELPER_LINES.clear()
    global _PATH_CALLBACK_REF
    _PATH_CALLBACK_REF = None
    _BUILTIN_HELPER_REFS.clear()
    global _LAMBDA_COUNTER, _LAMBDA_SLUG
    _LAMBDA_COUNTER = 0
    _LAMBDA_SLUG = _lambda_slug
    _ASSIGNED_NAMES.clear()
    _ASSIGNED_NAMES.update(_collect_assigned_names(tree))
    module_assigned = _collect_scope_assigned_names(tree.body)
    _MODULE_ASSIGNED_NAMES.clear()
    _MODULE_ASSIGNED_NAMES.update(module_assigned)
    _ACTIVE_ASSIGNED_NAMES.clear()
    _ACTIVE_ASSIGNED_NAMES.update(module_assigned)
    _CLASS_METHOD_NAMES.clear()
    _CLASS_MEMBER_METHODS.clear()
    _CLASS_MEMBER_FIELDS.clear()
    _RENDERING_CLASS_METHODS.clear()
    _RENDERING_CLASS_FIELDS.clear()
    for class_node in ast.walk(tree):
        if isinstance(class_node, ast.ClassDef):
            for class_child in class_node.body:
                if isinstance(class_child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    _CLASS_METHOD_NAMES.add(class_child.name)
    _MODULE_LEVEL_NAMES.clear()
    for top_statement in tree.body:
        if isinstance(top_statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            _MODULE_LEVEL_NAMES.add(top_statement.name)
        elif isinstance(top_statement, ast.Assign):
            for top_target in top_statement.targets:
                if isinstance(top_target, ast.Name):
                    _MODULE_LEVEL_NAMES.add(top_target.id)
        elif isinstance(top_statement, ast.AnnAssign) and isinstance(
            top_statement.target, ast.Name
        ):
            _MODULE_LEVEL_NAMES.add(top_statement.target.id)
        elif isinstance(top_statement, ast.Import):
            for top_alias in top_statement.names:
                _MODULE_LEVEL_NAMES.add(top_alias.asname or top_alias.name.split(".")[0])
        elif isinstance(top_statement, ast.ImportFrom):
            for top_alias in top_statement.names:
                _MODULE_LEVEL_NAMES.add(top_alias.asname or top_alias.name)
    _MODULE_STRING_CONSTANTS.clear()
    for constant_statement in tree.body:
        if (isinstance(constant_statement, ast.Assign)
                and len(constant_statement.targets) == 1
                and isinstance(constant_statement.targets[0], ast.Name)):
            evaluated_constant = _evaluate_constant_expression(
                constant_statement.value, _MODULE_STRING_CONSTANTS
            )
            if isinstance(evaluated_constant, str):
                _MODULE_STRING_CONSTANTS[constant_statement.targets[0].id] = (
                    evaluated_constant
                )
    unsupported: list[UnsupportedPattern] = []
    local_function_signatures = _collect_local_function_signatures(tree)
    _DATACLASS_FIELDS.clear()
    _DATACLASS_FIELDS.update(_collect_dataclass_fields(tree))
    class_constructors, class_methods, class_method_maps = _collect_class_signatures(tree)
    _CLASS_METHOD_SIGNATURES.clear()
    _CLASS_METHOD_SIGNATURES.update(class_method_maps)
    _RECEIVER_CLASS_TYPES.clear()
    declared_class_names = {
        class_node.name for class_node in ast.walk(tree)
        if isinstance(class_node, ast.ClassDef)
    }
    for assignment_node in ast.walk(tree):
        if (isinstance(assignment_node, ast.Assign)
                and isinstance(assignment_node.value, ast.Call)
                and isinstance(assignment_node.value.func, ast.Name)
                and assignment_node.value.func.id in declared_class_names):
            for assignment_target in assignment_node.targets:
                if isinstance(assignment_target, ast.Name):
                    _RECEIVER_CLASS_TYPES[assignment_target.id] = assignment_node.value.func.id
        elif (isinstance(assignment_node, ast.AnnAssign)
                and assignment_node.value is not None
                and isinstance(assignment_node.value, ast.Call)
                and isinstance(assignment_node.value.func, ast.Name)
                and assignment_node.value.func.id in declared_class_names
                and isinstance(assignment_node.target, ast.Name)):
            _RECEIVER_CLASS_TYPES[assignment_node.target.id] = assignment_node.value.func.id
    _CLASS_NAMES.clear()
    _CLASS_NAMES.update(
        node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef)
    )
    _CLASS_LINES.clear()
    for class_node in ast.walk(tree):
        if isinstance(class_node, ast.ClassDef):
            _CLASS_LINES.setdefault(class_node.name, class_node.lineno)
    _CLASS_CONSTRUCTORS.clear()
    _CLASS_CONSTRUCTORS.update(
        {
            class_name: constructor_signature
            for class_name, constructor_signature in class_constructors.items()
            if class_name not in local_function_signatures
        }
    )
    for project_dotted, project_names in _PROJECT_IMPORTED_NAMES.items():
        project_module_path = _PROJECT_MODULES.get(project_dotted)
        if project_module_path is None:
            continue
        try:
            imported_module_tree = ast.parse(
                project_module_path.read_text(errors="replace")
            )
        except (OSError, SyntaxError):
            continue
        imported_constructors, _, _ = _collect_class_signatures(imported_module_tree)
        for project_name in project_names:
            if (
                project_name in imported_constructors
                and project_name not in _CLASS_CONSTRUCTORS
            ):
                _CLASS_CONSTRUCTORS[project_name] = imported_constructors[project_name]
    _METHOD_SIGNATURES.clear()
    _METHOD_SIGNATURES.update(class_methods)
    _PARAMETER_NAMES.clear()
    for function_statement in ast.walk(tree):
        if not isinstance(function_statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        _PARAMETER_NAMES.update(
            argument.arg for argument in [
                *function_statement.args.posonlyargs,
                *function_statement.args.args,
                *function_statement.args.kwonlyargs,
            ]
        )
        if function_statement.args.vararg is not None:
            _PARAMETER_NAMES.add(function_statement.args.vararg.arg)
        if function_statement.args.kwarg is not None:
            _PARAMETER_NAMES.add(function_statement.args.kwarg.arg)
    _PARAMETER_NAMES.add("cls")
    imported_libraries = _collect_imported_libraries(
        tree,
        unsupported,
        source_path_obj,
        project_root_obj,
    )
    if _PROJECT_MODULE_USES or _PROJECT_IMPORT_RENAMES:
        tree = _rewrite_project_imports(tree, unsupported)
        for _old_local_name, _new_local_name in _PROJECT_LOCAL_RENAMES.items():
            if _old_local_name in local_function_signatures:
                local_function_signatures[_new_local_name] = (
                    local_function_signatures.pop(_old_local_name)
                )
    for _project_dotted, _project_path in _PROJECT_MODULES.items():
        _project_names = set(_PROJECT_IMPORTED_NAMES.get(_project_dotted, []))
        _project_signatures = _project_module_signatures(_project_path)
        for _imported_sig_name, _imported_sig in _project_signatures.items():
            if _imported_sig_name not in _project_names:
                continue
            local_function_signatures.setdefault(_imported_sig_name, _imported_sig)
    _PROJECT_IMPORTED_CLASS_NAMES.clear()
    _PROJECT_MODULE_VALUE_NAMES.clear()
    for project_dotted, project_names in _PROJECT_IMPORTED_NAMES.items():
        project_module_path = _PROJECT_MODULES.get(project_dotted)
        if project_module_path is None:
            continue
        project_kinds = _module_kinds(project_module_path)
        project_bindings = _module_imported_bindings(project_module_path)
        for project_name in project_names:
            if project_kinds.get(project_name) == "class":
                _PROJECT_IMPORTED_CLASS_NAMES.add(project_name)
                if project_name not in _CLASS_CONSTRUCTORS:
                    try:
                        class_module_tree = ast.parse(
                            project_module_path.read_text(errors="replace")
                        )
                    except (OSError, SyntaxError):
                        class_module_tree = None
                    if class_module_tree is not None:
                        saved_dataclass_fields = dict(_DATACLASS_FIELDS)
                        _DATACLASS_FIELDS.update(
                            _collect_dataclass_fields(class_module_tree)
                        )
                        for class_node in class_module_tree.body:
                            if (isinstance(class_node, ast.ClassDef)
                                    and class_node.name == project_name):
                                imported_fields = _CLASS_MEMBER_FIELDS.setdefault(
                                    project_name, set()
                                )
                                for class_stmt in class_node.body:
                                    if (isinstance(class_stmt, ast.Assign)
                                            and len(class_stmt.targets) == 1
                                            and isinstance(class_stmt.targets[0], ast.Name)):
                                        imported_fields.add(class_stmt.targets[0].id)
                                    elif (isinstance(class_stmt, ast.AnnAssign)
                                            and isinstance(class_stmt.target, ast.Name)):
                                        imported_fields.add(class_stmt.target.id)
                                break
                        imported_constructors, imported_methods, imported_class_methods = (
                            _collect_class_signatures(class_module_tree)
                        )
                        _DATACLASS_FIELDS.clear()
                        _DATACLASS_FIELDS.update(saved_dataclass_fields)
                        if project_name in imported_constructors:
                            _CLASS_CONSTRUCTORS[project_name] = (
                                imported_constructors[project_name]
                            )
                        if project_name in imported_class_methods:
                            _CLASS_METHOD_SIGNATURES.setdefault(
                                project_name, {}
                            ).update(imported_class_methods[project_name])
            elif (project_kinds.get(project_name) == "value"
                  or (project_name not in project_kinds
                      and project_name in project_bindings)):
                _PROJECT_MODULE_VALUE_NAMES.add(project_name)
    for assignment_node in ast.walk(tree):
        if (
            isinstance(assignment_node, ast.Assign)
            and isinstance(assignment_node.value, ast.Call)
            and isinstance(assignment_node.value.func, ast.Name)
            and assignment_node.value.func.id in _PROJECT_IMPORTED_CLASS_NAMES
        ):
            for assignment_target in assignment_node.targets:
                if isinstance(assignment_target, ast.Name):
                    _RECEIVER_CLASS_TYPES[assignment_target.id] = (
                        assignment_node.value.func.id
                    )
    translated_attributes: set[tuple[str, str]] = {
        ("os", "path"), ("os", "environ"),
    }
    allowed_intermediate_attributes: set[int] = set()
    for call_node in ast.walk(tree):
        if not isinstance(call_node, ast.Call):
            continue
        if _is_print_call(call_node):
            for print_keyword in call_node.keywords:
                if print_keyword.arg == "file" and isinstance(
                    print_keyword.value, ast.Attribute
                ):
                    allowed_intermediate_attributes.add(id(print_keyword.value))
            continue
        call_parts = _module_call_parts(call_node)
        if call_parts is None or call_parts not in _MODULE_KNOWN_CALLS:
            continue
        if (isinstance(call_node.func, ast.Attribute)
                and isinstance(call_node.func.value, ast.Attribute)):
            allowed_intermediate_attributes.add(id(call_node.func.value))
    for value_node in ast.walk(tree):
        if not isinstance(value_node, ast.Attribute):
            continue
        value_path = _imported_module_path(value_node)
        if value_path is None or "." not in value_path:
            continue
        value_module, value_attribute = value_path.rsplit(".", 1)
        if ((value_module, value_attribute) in _MODULE_VALUE_TARGETS
                and isinstance(value_node.value, ast.Attribute)):
            allowed_intermediate_attributes.add(id(value_node.value))
    exception_type_nodes: set[int] = set()
    annotation_nodes: set[int] = set()
    decorator_nodes: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                for sub_node in ast.walk(decorator):
                    decorator_nodes.add(id(sub_node))
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            for handler in node.handlers:
                if handler.type is not None:
                    for sub_node in ast.walk(handler.type):
                        exception_type_nodes.add(id(sub_node))
        annotation_expressions: list[ast.expr] = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for annotation_argument in [
                *node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs,
            ]:
                if annotation_argument.annotation is not None:
                    annotation_expressions.append(annotation_argument.annotation)
            if node.args.vararg is not None and node.args.vararg.annotation is not None:
                annotation_expressions.append(node.args.vararg.annotation)
            if node.args.kwarg is not None and node.args.kwarg.annotation is not None:
                annotation_expressions.append(node.args.kwarg.annotation)
            if node.returns is not None:
                annotation_expressions.append(node.returns)
        elif isinstance(node, ast.AnnAssign) and node.annotation is not None:
            annotation_expressions.append(node.annotation)
        for annotation_expression in annotation_expressions:
            for sub_node in ast.walk(annotation_expression):
                annotation_nodes.add(id(sub_node))
    for raise_node in ast.walk(tree):
        if (isinstance(raise_node, ast.Raise)
                and isinstance(raise_node.exc, ast.Call)
                and isinstance(raise_node.exc.func, ast.Attribute)):
            exception_type_nodes.add(id(raise_node.exc.func))
    isinstance_type_nodes: set[int] = set()
    for call_node in ast.walk(tree):
        if (isinstance(call_node, ast.Call)
                and isinstance(call_node.func, ast.Name)
                and call_node.func.id == "isinstance"
                and len(call_node.args) >= 2):
            for type_subnode in ast.walk(call_node.args[1]):
                if isinstance(type_subnode, ast.Attribute):
                    isinstance_type_nodes.add(id(type_subnode))
    for attribute_node in ast.walk(tree):
        if not isinstance(attribute_node, ast.Attribute):
            continue
        if id(attribute_node) in exception_type_nodes:
            continue
        if id(attribute_node) in isinstance_type_nodes:
            continue
        if id(attribute_node) in annotation_nodes:
            continue
        if id(attribute_node) in decorator_nodes:
            continue
        attribute_path = _imported_module_path(attribute_node)
        if attribute_path is None or "." not in attribute_path:
            continue
        module_part, attribute_part = attribute_path.rsplit(".", 1)
        if (module_part, attribute_part) in _MODULE_KNOWN_CALLS:
            continue
        if (module_part, attribute_part) in _MODULE_VALUE_TARGETS:
            continue
        if (module_part, attribute_part) in translated_attributes:
            continue
        if id(attribute_node) in allowed_intermediate_attributes:
            continue
        if module_part in {"re"} and attribute_part in _RE_FLAG_VALUES:
            continue
        if module_part == "errno":
            continue
        if module_part.split(".", 1)[0] in _TRANSLATED_MODULES:
            continue
        _add_unsupported(
            unsupported,
            attribute_node,
            f"Unsupported module attribute: {attribute_path}.",
        )
    _COMPILED_PATTERN_NAMES.clear()
    for pattern_node in ast.walk(tree):
        if isinstance(pattern_node, (ast.Assign, ast.AnnAssign)):
            pattern_value = pattern_node.value
            if pattern_value is None:
                continue
            if not isinstance(pattern_value, ast.Call):
                continue
            if _module_call_parts(pattern_value) != ("re", "compile"):
                continue
            pattern_targets = (
                pattern_node.targets
                if isinstance(pattern_node, ast.Assign)
                else [pattern_node.target]
            )
            for pattern_target in pattern_targets:
                if isinstance(pattern_target, ast.Name):
                    _COMPILED_PATTERN_NAMES.add(pattern_target.id)
    _LOOP_TARGET_NAMES.clear()
    for loop_node in ast.walk(tree):
        if isinstance(loop_node, (ast.For, ast.AsyncFor, ast.comprehension)):
            for target_node in ast.walk(loop_node.target):
                if isinstance(target_node, ast.Name):
                    _LOOP_TARGET_NAMES.add(target_node.id)
    _ENUM_CLASS_NAMES.clear()
    for enum_class in ast.walk(tree):
        if isinstance(enum_class, ast.ClassDef):
            for enum_base in enum_class.bases:
                if ((isinstance(enum_base, ast.Name) and enum_base.id == "Enum")
                        or (isinstance(enum_base, ast.Attribute) and enum_base.attr == "Enum")):
                    _ENUM_CLASS_NAMES.add(enum_class.name)
    _STRING_LIKE_NAMES.clear()
    for string_node in ast.walk(tree):
        if isinstance(string_node, ast.Assign) and _expression_looks_string(string_node.value):
            for string_target in string_node.targets:
                if isinstance(string_target, ast.Name):
                    _STRING_LIKE_NAMES.add(string_target.id)
        elif (isinstance(string_node, ast.AnnAssign)
              and string_node.value is not None
              and isinstance(string_node.target, ast.Name)
              and _expression_looks_string(string_node.value)):
            _STRING_LIKE_NAMES.add(string_node.target.id)
    _PATH_NAMES.clear()
    _PATH_NAMES.update(_collect_path_names_in_block(tree.body, set()))
    path_list_names: set[str] = set()
    for path_node in ast.walk(tree):
        if (
            isinstance(path_node, (ast.Assign, ast.AnnAssign))
            and getattr(path_node, "value", None) is not None
            and isinstance(path_node.value, (ast.List, ast.Tuple))
        ):
            path_targets = (
                path_node.targets if isinstance(path_node, ast.Assign)
                else [path_node.target]
            )
            has_path_element = any(
                isinstance(inner, ast.Call)
                and (
                    (isinstance(inner.func, ast.Name)
                     and (inner.func.id in _PATH_NAMES
                          or _FROM_IMPORTS.get(inner.func.id) in _PATH_CLASS_KEYS))
                    or (isinstance(inner.func, ast.Attribute)
                        and inner.func.attr == "Path")
                )
                for element in path_node.value.elts
                for inner in ast.walk(element)
            )
            if has_path_element:
                for path_target in path_targets:
                    if isinstance(path_target, ast.Name):
                        path_list_names.add(path_target.id)
    for path_node in ast.walk(tree):
        if isinstance(path_node, (ast.For, ast.AsyncFor, ast.comprehension)):
            if (
                isinstance(path_node.iter, ast.Name)
                and path_node.iter.id in path_list_names
                and isinstance(path_node.target, ast.Name)
            ):
                _PATH_NAMES.add(path_node.target.id)
    _MAPPING_NAMES.clear()
    for mapping_node in ast.walk(tree):
        mapping_value = None
        mapping_target = None
        if isinstance(mapping_node, ast.Assign) and len(mapping_node.targets) == 1:
            mapping_target = mapping_node.targets[0]
            mapping_value = mapping_node.value
        elif isinstance(mapping_node, ast.AnnAssign) and mapping_node.value is not None:
            mapping_target = mapping_node.target
            mapping_value = mapping_node.value
        if not isinstance(mapping_target, ast.Name) or mapping_value is None:
            continue
        if isinstance(mapping_value, (ast.Dict, ast.DictComp)):
            _MAPPING_NAMES.add(mapping_target.id)
        elif isinstance(mapping_value, ast.Call):
            mapping_func = mapping_value.func
            if isinstance(mapping_func, ast.Name) and mapping_func.id in {"dict", "defaultdict"}:
                _MAPPING_NAMES.add(mapping_target.id)
            elif isinstance(mapping_func, ast.Attribute) and mapping_func.attr == "defaultdict":
                _MAPPING_NAMES.add(mapping_target.id)
    _SOCKET_NAMES.clear()
    _SOCKET_NAMES.update(_collect_socket_names(tree))
    _CELL_NAMES.clear()
    _CELL_NAMES.update(_collect_global_cell_names(tree))
    module_assigned_names: set[str] = set()
    _collect_module_assigned_names(tree.body, module_assigned_names)
    if _CELL_NAMES - module_assigned_names:
        imported_libraries = tuple(
            sorted(set(imported_libraries) | {"reverse"})
        )
    _analyze_local_nonlocal_cells(tree)
    _ACTIVE_CELL_NAMES.clear()
    _ACTIVE_CELL_NAMES.update(_CELL_NAMES)
    if _needs_reverse_library(tree):
        imported_libraries = tuple(sorted(set(imported_libraries) | {"reverse"}))
    raised_exception_calls = {
        id(raise_node.exc)
        for raise_node in ast.walk(tree)
        if isinstance(raise_node, ast.Raise)
        and isinstance(raise_node.exc, ast.Call)
        and isinstance(raise_node.exc.func, ast.Name)
    }
    uses_stdlib_value = any(
        (isinstance(name_node, ast.Name) and name_node.id in {"__name__", "__file__", "__doc__"})
        or (isinstance(name_node, ast.Subscript)
            and _imported_module_path(name_node.value) == "os.environ")
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id == "dict"
            and any(keyword.arg is not None for keyword in name_node.keywords))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id == "print"
            and any(keyword.arg == "file" for keyword in name_node.keywords))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id == "locals"
            and not name_node.args and not name_node.keywords)
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id == "isinstance"
            and len(name_node.args) == 2
            and _isinstance_helper_names(name_node.args[1]) is None)
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id in local_function_signatures
            and local_function_signatures[name_node.func.id].kwarg_name is not None
            and not local_function_signatures[name_node.func.id].parameter_names
            and any(isinstance(argument, ast.Starred) for argument in name_node.args))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id in local_function_signatures
            and local_function_signatures[name_node.func.id].kwarg_name is not None
            and not name_node.args
            and any(keyword.arg is None for keyword in name_node.keywords))
        or (isinstance(name_node, ast.Name)
            and name_node.id in _BUILTIN_EXCEPTION_BASES
            and isinstance(name_node.ctx, ast.Load)
            and name_node.id not in _ASSIGNED_NAMES
            and name_node.id not in _PARAMETER_NAMES)
        or (isinstance(name_node, ast.Dict)
            and any(key is None for key in name_node.keys))
        or (isinstance(name_node, ast.Slice))
        or (isinstance(name_node, ast.BinOp) and isinstance(name_node.op, ast.Mod)
            and (_is_text_or_bytes_literal(name_node.left)
                 or _is_text_or_bytes_literal(name_node.right)))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id in {"max", "min"}
            and any(isinstance(argument, ast.Starred) for argument in name_node.args))
        or (isinstance(name_node, (ast.For, ast.comprehension))
            and _loop_source_needs_iterate(name_node.iter))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and (name_node.func.id in {"callable", "divmod", "id", "bytes", "bytearray"}
                 or (name_node.func.id in {"max", "min"}
                     and len(name_node.args) == 1)
                 or (name_node.func.id == "round" and len(name_node.args) == 2)
                 or (name_node.func.id == "getattr"
                     and _imported_module_path(name_node.args[0]) is not None
                     if name_node.args else False)))
        or (isinstance(name_node, ast.Subscript)
            and isinstance(name_node.value, ast.Name)
            and (
                name_node.value.id in _TYPING_ONLY_NAMES
                or (
                    name_node.value.id in {
                        "dict", "list", "set", "tuple", "frozenset", "type",
                    }
                    and name_node.value.id not in _ASSIGNED_NAMES
                    and name_node.value.id not in _PARAMETER_NAMES
                )
            ))
        or (isinstance(name_node, ast.Attribute)
            and (dotted_parts := _dotted_name_parts(name_node)) is not None
            and len(dotted_parts) >= 2
            and dotted_parts[0] in _TRANSLATED_MODULES)
        or (isinstance(name_node, ast.Lambda)
            and (name_node.args.vararg is not None
                 or name_node.args.kwarg is not None
                 or name_node.args.kwonlyargs
                 or name_node.args.defaults
                 or name_node.args.posonlyargs))
        or (isinstance(name_node, ast.Call)
            and any(keyword.arg is None for keyword in name_node.keywords))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and (name_node.func.id in {"open", "SystemExit", "__import__", "globals", "vars", "dir", "input", "map", "filter"}
                 or (name_node.func.id in _BUILTIN_EXCEPTION_BASES
                     and id(name_node) not in raised_exception_calls)))
        or (isinstance(name_node, ast.Assign)
            and any(
                isinstance(target, ast.Subscript)
                and isinstance(target.slice, ast.Slice)
                and target.slice.lower is None
                and target.slice.upper is None
                and target.slice.step is None
                for target in name_node.targets
            ))
        or (isinstance(name_node, ast.Name)
            and name_node.id == "StopAsyncIteration")
        or (isinstance(name_node, ast.Raise)
            and name_node.exc is None)
        or (isinstance(name_node, ast.Try)
            and bool(name_node.finalbody))
        or (isinstance(name_node, ast.Name)
            and isinstance(name_node.ctx, ast.Load)
            and (name_node.id in _CLASS_NAMES
                 or name_node.id in _IMPORTED_MODULE_NAMES))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Attribute)
            and (
                any(
                    isinstance(argument, ast.Starred)
                    and not isinstance(argument.value, (ast.List, ast.Tuple))
                    for argument in name_node.args
                )
                or any(
                    keyword.arg is None
                    and not (
                        isinstance(keyword.value, ast.Dict)
                        and all(
                            isinstance(key, ast.Constant)
                            and isinstance(key.value, str)
                            for key in keyword.value.keys
                        )
                    )
                    for keyword in name_node.keywords
                )
            ))
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Name)
            and name_node.func.id == "isinstance"
            and len(name_node.args) >= 2
            and any(
                helper is not None and helper.startswith("__isinstance__:")
                for helper in (_isinstance_helper_names(name_node.args[1]) or [])
            ))
        or (isinstance(name_node, ast.Attribute)
            and isinstance(name_node.value, ast.Name)
            and name_node.value.id == "self")
        or (isinstance(name_node, ast.Call)
            and isinstance(name_node.func, ast.Attribute)
            and isinstance(name_node.func.value, ast.Name)
            and name_node.func.value.id == "self")
        or (isinstance(name_node, ast.ClassDef)
            and _class_requires_stdlib_base(name_node))
        or (isinstance(name_node, ast.ClassDef)
            and any(
                isinstance(child, ast.Assign)
                and isinstance(child.value, ast.Name)
                and (child.value.id in _TYPING_ONLY_NAMES
                     or child.value.id in _TYPING_CAST_NAMES)
                for child in name_node.body
            ))
        for name_node in ast.walk(tree)
    )
    if _needs_bytes_literals(tree) or uses_stdlib_value:
        imported_libraries = tuple(sorted(set(imported_libraries) | {"stdlib"}))
    using_lines = _build_using_lines(imported_libraries)
    module_use_lines = tuple(f"use {name}." for name in _PROJECT_MODULE_USES)
    lines: list[str] = [*using_lines, *module_use_lines, ""]
    for unbound_cell_name in sorted(_CELL_NAMES - module_assigned_names):
        lines.append(f"Set {unbound_cell_name} to [nil].")

    hoisted_constants: list[ast.stmt] = []
    remaining_statements: list[ast.stmt] = []
    forward_assigned_names: set[str] = set()
    seen_definition = False
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            seen_definition = True
            remaining_statements.append(statement)
        elif seen_definition and _is_pure_module_constant(statement):
            hoisted_constants.append(statement)
        else:
            if seen_definition:
                _collect_module_assigned_names([statement], forward_assigned_names)
            remaining_statements.append(statement)
    referenced_in_definitions: set[str] = set()
    for definition_node in tree.body:
        if isinstance(
            definition_node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        ):
            for inner_node in ast.walk(definition_node):
                if isinstance(inner_node, ast.Name) and isinstance(inner_node.ctx, ast.Load):
                    referenced_in_definitions.add(inner_node.id)
    forward_assigned_names &= referenced_in_definitions
    if forward_assigned_names:
        if "reverse" not in imported_libraries:
            imported_libraries = tuple(
                sorted(set(imported_libraries) | {"reverse"})
            )
            using_lines = _build_using_lines(imported_libraries)
            lines = [*using_lines, *module_use_lines, ""]
            for unbound_cell_name in sorted(_CELL_NAMES - module_assigned_names):
                lines.append(f"Set {unbound_cell_name} to [nil].")
        for forward_name in sorted(forward_assigned_names):
            lines.append(f"Set {forward_name} to nil.")
    for statement in [*hoisted_constants, *remaining_statements]:
        rendered = _render_statement(
            statement=statement,
            unsupported=unsupported,
            indent=0,
            in_function=False,
            local_function_signatures=local_function_signatures,
        )
        if rendered is None:
            continue
        lines.extend(rendered)

    if _LAMBDA_HELPERS:
        lines.append("")
        lines.extend(_LAMBDA_HELPERS)
    if _BUILTIN_HELPER_LINES:
        lines.append("")
        lines.extend(_BUILTIN_HELPER_LINES)
    scheda = "\n".join(lines).rstrip() + "\n"
    try:
        scheda = _inject_needs_declarations(scheda)
    except Exception:
        pass
    modules: tuple[TranspileModule, ...] = ()
    if (_build_module_files and build_modules and _PROJECT_MODULE_USES
            and source_path_obj is not None):
        entry_names: set[str] = set()
        for top_node in tree.body:
            if isinstance(top_node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                entry_names.add(top_node.name)
            elif isinstance(top_node, ast.Assign):
                for target_node in top_node.targets:
                    if isinstance(target_node, ast.Name):
                        entry_names.add(target_node.id)
            elif (isinstance(top_node, ast.AnnAssign)
                    and isinstance(top_node.target, ast.Name)):
                entry_names.add(top_node.target.id)
        modules = _build_project_modules(
            project_root=project_root_obj,
            unsupported=unsupported,
            entry_names=entry_names,
        )
    if verify and not unsupported:
        if modules:
            incomplete = [
                module.name for module in modules if module.unsupported
            ]
            if incomplete:
                unsupported.append(
                    UnsupportedPattern(
                        line=1,
                        message=(
                            "Generated Scheda project cannot be verified: imported "
                            "module(s) have unsupported constructs: "
                            + ", ".join(sorted(incomplete))
                            + "."
                        ),
                    )
                )
            else:
                compile_error = _generated_project_error(
                    scheda, source_path_obj, project_root_obj, modules
                )
                if compile_error is not None:
                    unsupported.append(UnsupportedPattern(line=1, message=compile_error))
        elif not _PROJECT_MODULE_USES:
            compile_error = generated_scheda_error(scheda)
            if compile_error is not None:
                unsupported.append(UnsupportedPattern(line=1, message=compile_error))
    return TranspileResult(
        scheda=scheda,
        unsupported=tuple(unsupported),
        modules=modules,
    )


def _format_compile_error(exc: Exception) -> str:
    lines = [part.strip() for part in str(exc).splitlines() if part.strip()]
    span = getattr(exc, "span", None)
    line = getattr(span, "line", None)
    detail = " | ".join(lines[:3]) if lines else str(exc)
    where = f" (line {line})" if line else ""
    return f"Generated Scheda does not compile{where}: {detail}"


def _module_kinds(path: Path) -> dict[str, str]:
    kinds_key = (str(path.resolve()), path.stat().st_mtime)
    kinds = _MODULE_KINDS_CACHE.get(kinds_key)
    if kinds is None:
        module_tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        kinds = {}
        for top in module_tree.body:
            if isinstance(top, ast.FunctionDef):
                kinds.setdefault(top.name, "function")
            elif isinstance(top, ast.ClassDef):
                kinds.setdefault(top.name, "class")
            elif isinstance(top, ast.Assign):
                for target in top.targets:
                    if isinstance(target, ast.Name):
                        kinds.setdefault(target.id, "value")
            elif isinstance(top, ast.AnnAssign) and isinstance(top.target, ast.Name):
                kinds.setdefault(top.target.id, "value")
        _MODULE_KINDS_CACHE[kinds_key] = kinds
    return kinds


def _module_imported_bindings(path: Path) -> dict[str, tuple[str, str | None]]:
    try:
        module_tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return {}
    bindings: dict[str, tuple[str, str | None]] = {}
    for node in module_tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    bindings[alias.asname] = (alias.name, None)
                else:
                    root = alias.name.split(".", 1)[0]
                    bindings[root] = (root, None)
        elif isinstance(node, ast.ImportFrom):
            if node.level != 0 or not node.module:
                continue
            for alias in node.names:
                if alias.name == "*":
                    continue
                local_name = alias.asname or alias.name
                bindings[local_name] = (node.module, alias.name)
    return bindings


def _module_import_binding_expression(
    binding: tuple[str, str | None],
) -> str:
    module_path, attribute = binding
    if attribute is None:
        if "." in module_path:
            options = '{"fromlist": ["*"]}'
            return (
                "import module with options using "
                + json.dumps(module_path)
                + " and "
                + options
            )
        return "import module using " + json.dumps(module_path)
    return (
        "module attribute using "
        + json.dumps(module_path)
        + " and "
        + json.dumps(attribute)
    )


def _module_export_lines(
    dotted: str,
    path: Path,
    requested: list[str],
    unsupported: list[UnsupportedPattern],
) -> list[str]:
    kinds = _module_kinds(path)
    export_lines: list[str] = []
    if not requested:
        # Side-effect import: Scheda modules must export something.
        for name, kind in kinds.items():
            if kind == "function":
                requested = [name]
                break
        if not requested:
            for name, kind in kinds.items():
                if kind == "value":
                    requested = [name]
                    break
    for name in requested:
        kind = kinds.get(name)
        if kind == "function":
            export_lines.append(f"Export {_scheda_function_name(name)}.")
        elif kind == "class":
            export_lines.append(f"Export class {name}.")
        elif kind == "value":
            export_lines.append(f"Export value {name}.")
        else:
            unsupported.append(
                UnsupportedPattern(
                    line=0,
                    message=(
                        f"Imported name `{name}` from module `{dotted}` is not a "
                        "module-level function, class or constant."
                    ),
                )
            )
    return export_lines


def _find_project_import_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        state[node] = 1
        stack.append(node)
        for next_node in graph.get(node, []):
            if next_node not in graph:
                continue
            if state.get(next_node, 0) == 1:
                return [*stack[stack.index(next_node):], next_node]
            if state.get(next_node, 0) == 0:
                found = visit(next_node)
                if found is not None:
                    return found
        stack.pop()
        state[node] = 2
        return None

    for node in graph:
        if state.get(node, 0) == 0:
            found = visit(node)
            if found is not None:
                return found
    return None


def _cached_module_transpile(
    module_path: Path,
    project_root: Path | None,
) -> tuple[
    str,
    tuple[UnsupportedPattern, ...],
    tuple[str, ...],
    dict[str, list[str]],
    dict[str, Path],
    dict[str, str],
]:
    cache_key = (
        str(module_path.resolve()),
        module_path.stat().st_mtime,
        str(project_root),
    )
    cached = _MODULE_TRANSPILE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    module_source = module_path.read_text(encoding="utf-8", errors="replace")
    try:
        relative_module = module_path.resolve().relative_to(project_root.resolve())
    except Exception:
        relative_module = module_path
    lambda_slug = "".join(
        character if character.isalnum() else "_"
        for character in relative_module.with_suffix("").as_posix()
    ).strip("_")
    sub_result = transpile_python_source(
        module_source,
        verify=False,
        source_path=module_path,
        project_root=project_root,
        _build_module_files=False,
        _lambda_slug=lambda_slug[:80],
    )
    record = (
        sub_result.scheda,
        sub_result.unsupported,
        tuple(_PROJECT_MODULE_USES),
        {name: list(values) for name, values in _PROJECT_IMPORTED_NAMES.items()},
        dict(_PROJECT_MODULES),
        dict(_PROJECT_MODULE_VALUE_HELPERS),
    )
    _MODULE_TRANSPILE_CACHE[cache_key] = record
    return record


def _module_namespace_helper_lines(
    dotted: str,
    path: Path,
    helper_name: str,
    names: list[str],
) -> list[str]:
    kinds = _module_kinds(path)
    lines = [f"To {helper_name}:", "  Set ns to {}."]
    class_index = 0
    for name in names:
        kind = kinds.get(name)
        if kind is None:
            continue
        key = json.dumps(name)
        if kind == "function":
            value = f"callback {_scheda_function_name(name)}"
            lines.append(f"  Set ns to map put using ns and {key} and {value}.")
        elif kind == "class":
            temp = f"__ct_module_class_{class_index}"
            class_index += 1
            lines.append(
                f"  Set {temp} to class value using {json.dumps(name)}."
            )
            lines.append(f"  Set ns to map put using ns and {key} and {temp}.")
        elif kind == "value":
            lines.append(f"  Set ns to map put using ns and {key} and {name}.")
    lines.append(
        f'  Set ns to map put using ns and "__name__" and {json.dumps(dotted)}.'
    )
    lines.append(
        f'  Set ns to map put using ns and "__file__" and {json.dumps(str(path))}.'
    )
    lines.append(
        f"  return module namespace using {json.dumps(dotted)} and ns."
    )
    return lines


def _ensure_module_helper_usings(
    body_text: str,
    libraries: tuple[str, ...] = ("stdlib", "reverse"),
) -> str:
    lines = body_text.splitlines()
    insert_index = 0
    for index, line in enumerate(lines):
        if line.startswith("using "):
            insert_index = index + 1
        elif line.strip():
            break
    needed: list[str] = []
    for library in libraries:
        if f"using {library}." not in lines:
            needed.append(f"using {library}.")
    if not needed:
        return body_text
    lines[insert_index:insert_index] = needed
    return "\n".join(lines)


def _build_project_modules(
    *,
    project_root: Path | None,
    unsupported: list[UnsupportedPattern],
    entry_names: set[str] | None = None,
) -> tuple[TranspileModule, ...]:
    requested: dict[str, list[str]] = {
        name: list(values) for name, values in _PROJECT_IMPORTED_NAMES.items()
    }
    claimed_names: set[str] = set(entry_names or set())
    all_requested_names: set[str] = {
        name for values in requested.values() for name in values
    }
    value_helpers: dict[str, str] = dict(_PROJECT_MODULE_VALUE_HELPERS)
    module_paths: dict[str, Path] = dict(_PROJECT_MODULES)
    queue: list[str] = list(_PROJECT_MODULE_USES)
    seen: set[str] = set()
    bodies: dict[str, str] = {}
    module_findings: dict[str, tuple[UnsupportedPattern, ...]] = {}
    graph: dict[str, list[str]] = {}
    while queue:
        dotted = queue.pop(0)
        if dotted in seen:
            continue
        seen.add(dotted)
        module_path = module_paths.get(dotted)
        if module_path is None:
            continue
        try:
            (
                sub_scheda,
                sub_unsupported,
                sub_uses,
                sub_requested,
                sub_paths,
                sub_value_helpers,
            ) = _cached_module_transpile(module_path, project_root)
        except SyntaxError:
            unsupported.append(
                UnsupportedPattern(
                    line=0,
                    message=f"Imported module `{dotted}` is not valid Python.",
                )
            )
            continue
        module_paths.update(sub_paths)
        value_helpers.update(sub_value_helpers)
        graph[dotted] = list(sub_uses)
        if _find_project_import_cycle(graph) is not None:
            break
        for sub_use in sub_uses:
            if sub_use not in seen and sub_use not in queue:
                queue.append(sub_use)
            requested.setdefault(sub_use, [])
        for name, values in sub_requested.items():
            bucket = requested.setdefault(name, [])
            for value in values:
                if value not in bucket:
                    bucket.append(value)
        bodies[dotted] = sub_scheda
        module_findings[dotted] = tuple(sub_unsupported)
    cycle = _find_project_import_cycle(graph)
    if cycle is not None:
        unsupported.append(
            UnsupportedPattern(
                line=0,
                message=(
                    "Cyclic project module import is not supported in transpile subset: "
                    + " -> ".join(cycle)
                    + "."
                ),
            )
        )
    modules: list[TranspileModule] = []
    for dotted in sorted(bodies):
        module_path = module_paths.get(dotted)
        body_text = bodies[dotted].rstrip("\n")
        helper_name = value_helpers.get(dotted)
        requested_names = [
            name for name in requested.get(dotted, [])
            if name != helper_name
        ]
        module_kinds = _module_kinds(module_path) if module_path is not None else {}
        imported_bindings = (
            _module_imported_bindings(module_path)
            if module_path is not None else {}
        )
        synthetic_names = [
            name for name in requested_names
            if name not in module_kinds and name in imported_bindings
        ]
        export_names = [
            name for name in requested_names if name not in synthetic_names
        ]
        synthetic_lines: list[str] = []
        for synthetic_name in synthetic_names:
            binding_expr = _module_import_binding_expression(
                imported_bindings[synthetic_name]
            )
            synthetic_lines.append(
                f"Set {synthetic_name} to {binding_expr}."
            )
            synthetic_lines.append(f"Export value {synthetic_name}.")
        export_lines = (
            _module_export_lines(dotted, module_path, export_names, unsupported)
            if module_path is not None
            else []
        )
        if synthetic_lines:
            body_text = _ensure_module_helper_usings(body_text, ("stdlib",))
            body_text = body_text + "\n\n" + "\n".join(synthetic_lines)
        if helper_name is not None and module_path is not None:
            explicit_names = set(requested_names)
            namespace_names = []
            for name in module_kinds:
                if name == helper_name:
                    continue
                if (name in explicit_names
                        or (name not in claimed_names
                            and name not in all_requested_names)):
                    namespace_names.append(name)
            for namespace_name in namespace_names:
                if namespace_name not in requested_names:
                    requested_names.append(namespace_name)
                claimed_names.add(namespace_name)
                all_requested_names.add(namespace_name)
            module_export_names = [
                name for name in requested_names
                if name not in synthetic_names
            ]
            export_lines = (
                _module_export_lines(
                    dotted, module_path, module_export_names, unsupported
                )
                if module_path is not None
                else []
            )
            helper_lines = _module_namespace_helper_lines(
                dotted, module_path, helper_name, namespace_names
            )
            body_text = _ensure_module_helper_usings(body_text)
            body_text = body_text + "\n\n" + "\n".join(helper_lines)
            export_lines.append(f"Export {helper_name}.")
        if export_lines:
            body_text = body_text + "\n\n" + "\n".join(export_lines)
        modules.append(
            TranspileModule(
                name=dotted,
                path=str(module_path) if module_path is not None else "",
                scheda=body_text.rstrip("\n") + "\n",
                unsupported=module_findings.get(dotted, ()),
            )
        )
    export_owners: dict[str, list[str]] = {}
    for module in modules:
        for export_line in module.scheda.splitlines():
            if export_line.startswith("Export ") and export_line.endswith("."):
                exported_name = export_line[len("Export "):-1].strip()
                export_owners.setdefault(exported_name, []).append(module.name)
    conflicting = {
        name for name, owners in export_owners.items()
        if len(owners) > 1 and " " not in name
    }
    if conflicting:
        renamed_modules: list[TranspileModule] = []
        for module in modules:
            body = module.scheda
            own_exports = {
                line[len("Export "):-1].strip()
                for line in body.splitlines()
                if line.startswith("Export ") and line.endswith(".")
            }
            for name in sorted(conflicting):
                if name in own_exports:
                    body = _rename_scheda_identifier(
                        body, name, _project_unique_export_name(module.name, name)
                    )
                    continue
                dependency_owners = [
                    owner for owner in export_owners.get(name, [])
                    if owner in graph.get(module.name, [])
                ]
                if len(dependency_owners) == 1:
                    body = _rename_scheda_identifier(
                        body,
                        name,
                        _project_unique_export_name(dependency_owners[0], name),
                    )
            renamed_modules.append(
                TranspileModule(
                    name=module.name,
                    path=module.path,
                    scheda=body,
                    unsupported=module.unsupported,
                )
            )
        modules = renamed_modules
    return tuple(modules)


def _generated_project_error(
    scheda: str,
    source_path: Path | None,
    project_root: Path | None,
    modules: tuple[TranspileModule, ...],
) -> str | None:
    import tempfile

    from scheda.compiler import compile_file
    from scheda.errors import SchedaError

    with tempfile.TemporaryDirectory() as temporary:
        temporary_root = Path(temporary)
        for module in modules:
            target = temporary_root.joinpath(*module.name.split(".")).with_suffix(".ct")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(module.scheda, encoding="utf-8")
        relative_entry: Path
        if source_path is not None and project_root is not None:
            try:
                relative_entry = source_path.relative_to(project_root)
            except ValueError:
                relative_entry = Path(source_path.name)
        elif source_path is not None:
            relative_entry = Path(source_path.name)
        else:
            relative_entry = Path("main.ct")
        entry_path = temporary_root / relative_entry.with_suffix(".ct")
        entry_path.parent.mkdir(parents=True, exist_ok=True)
        entry_path.write_text(scheda, encoding="utf-8")
        try:
            compile_file(entry_path, module_root=temporary_root)
        except SchedaError as exc:
            return _format_compile_error(exc)
        except Exception as exc:  # noqa: BLE001
            return f"Generated Scheda does not compile: {type(exc).__name__}: {exc}"
    return None


def _inject_needs_declarations(scheda: str) -> str:
    """Add missing `Needs` lines to generated functions that call capability functions."""
    import dataclasses

    from scheda import ast_nodes as nodes
    from scheda.libraries import list_libraries
    from scheda.parser import parse_source

    capabilities_by_name: dict[str, set[str]] = {}
    for library in list_libraries():
        for function in library.functions:
            required = set(function.capabilities)
            if not required:
                continue
            capabilities_by_name[function.source_name] = required
            for alias in function.aliases:
                capabilities_by_name[alias] = required

    program = parse_source(scheda)
    functions: list[object] = []

    def walk(node: object) -> None:
        if isinstance(node, nodes.FunctionDef):
            functions.append(node)
        if dataclasses.is_dataclass(node) and not isinstance(node, type):
            for item in dataclasses.fields(node):
                walk(getattr(node, item.name))
        elif isinstance(node, (list, tuple)):
            for item in node:
                walk(item)

    walk(program)

    def collect_calls(node: object, found: set[str]) -> None:
        if isinstance(node, nodes.FunctionCall):
            found.add(node.name)
        if dataclasses.is_dataclass(node) and not isinstance(node, type):
            for item in dataclasses.fields(node):
                collect_calls(getattr(node, item.name), found)
        elif isinstance(node, (list, tuple)):
            for item in node:
                collect_calls(item, found)

    lines = scheda.splitlines(keepends=True)
    inserts: list[tuple[int, str]] = []
    for function in functions:
        calls: set[str] = set()
        collect_calls(function.body, calls)
        needed: set[str] = set()
        for name in calls:
            needed.update(capabilities_by_name.get(name, set()))
        if not needed:
            continue
        missing = sorted(needed - set(function.capabilities))
        if not missing:
            continue
        header_index = function.span.line - 1
        if header_index < 0 or header_index >= len(lines):
            continue
        header = lines[header_index]
        indent = header[: len(header) - len(header.lstrip())] + "  "
        newline = "\r\n" if header.endswith("\r\n") else "\n"
        inserts.append(
            (header_index + 1, indent + "Needs " + " and ".join(missing) + "." + newline)
        )
    for index, text in sorted(inserts, reverse=True):
        lines.insert(index, text)
    return "".join(lines)


def generated_scheda_error(scheda: str) -> str | None:
    from scheda.compiler import compile_source
    from scheda.errors import SchedaError

    try:
        compile_source(scheda)
    except SchedaError as exc:
        lines = [part.strip() for part in str(exc).splitlines() if part.strip()]
        span = getattr(exc, "span", None)
        line = getattr(span, "line", None)
        detail = " | ".join(lines[:3]) if lines else str(exc)
        where = f" (line {line})" if line else ""
        return f"Generated Scheda does not compile{where}: {detail}"
    except Exception as exc:  # noqa: BLE001
        return f"Generated Scheda does not compile: {type(exc).__name__}: {exc}"
    return None


_BUILTIN_EXCEPTION_BASES = frozenset({
    "Exception", "BaseException", "RuntimeError", "ValueError", "TypeError",
    "KeyError", "OSError", "IOError", "LookupError", "NotImplementedError",
    "TimeoutError", "PermissionError", "FileNotFoundError", "IndexError",
    "AttributeError", "ZeroDivisionError", "StopIteration", "AssertionError",
    "NameError", "ImportError", "ModuleNotFoundError", "UnicodeError",
    "UnicodeDecodeError", "UnicodeEncodeError", "EOFError", "ArithmeticError",
    "OverflowError", "ConnectionError", "BrokenPipeError", "IsADirectoryError",
    "NotADirectoryError", "KeyboardInterrupt", "SystemExit", "BufferError",
    "FloatingPointError", "MemoryError", "ReferenceError", "SyntaxError",
    "IndentationError", "TabError", "SystemError", "RecursionError",
    "StopAsyncIteration", "ExceptionGroup", "BaseExceptionGroup",
    "ProcessLookupError", "ChildProcessError", "ConnectionAbortedError",
    "ConnectionRefusedError", "ConnectionResetError", "FileExistsError",
    "Warning", "UserWarning", "DeprecationWarning", "SyntaxWarning",
    "RuntimeWarning", "ResourceWarning", "FutureWarning", "PendingDeprecationWarning",
    "ImportWarning", "UnicodeWarning", "BytesWarning", "EncodingWarning",
})


_NOOP_FUNCTION_DECORATORS = frozenset({
    "abstractmethod", "final", "override", "no_type_check",
    "no_type_check_decorator", "runtime_checkable",
})


def _decorator_target_name(decorator: ast.expr) -> str | None:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return target.attr
    return None


def _class_is_exception(node: ast.ClassDef) -> bool:
    return (
        len(node.bases) == 1
        and isinstance(node.bases[0], ast.Name)
        and node.bases[0].id in _BUILTIN_EXCEPTION_BASES
    )


def _class_is_dataclass(node: ast.ClassDef) -> bool:
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Name) and target.id == "dataclass":
            return True
        if isinstance(target, ast.Attribute) and target.attr == "dataclass":
            return True
    return False


def _dataclass_field_default_node(value: ast.expr | None) -> ast.expr | None:
    if value is None:
        return None
    if (isinstance(value, ast.Call)
            and ((isinstance(value.func, ast.Name) and value.func.id == "field")
                 or (isinstance(value.func, ast.Attribute)
                     and value.func.attr == "field"))):
        if value.args:
            return None
        for keyword in value.keywords:
            if keyword.arg == "default":
                return keyword.value
            if keyword.arg == "default_factory":
                factory_name = None
                if isinstance(keyword.value, ast.Name):
                    factory_name = keyword.value.id
                elif isinstance(keyword.value, ast.Attribute):
                    factory_name = keyword.value.attr
                if factory_name == "list":
                    return ast.List(elts=[], ctx=ast.Load())
                if factory_name == "dict":
                    return ast.Dict(keys=[], values=[])
                if factory_name == "set":
                    return ast.Call(
                        func=ast.Name(id="set", ctx=ast.Load()),
                        args=[],
                        keywords=[],
                    )
                factory_call = ast.Call(
                    func=copy.deepcopy(keyword.value),
                    args=[],
                    keywords=[],
                )
                return ast.copy_location(factory_call, keyword.value)
            return None
        return None
    return value


def _dataclass_field_call_without_default(value: ast.expr | None) -> bool:
    if not (isinstance(value, ast.Call)
            and ((isinstance(value.func, ast.Name) and value.func.id == "field")
                 or (isinstance(value.func, ast.Attribute)
                     and value.func.attr == "field"))):
        return False
    if value.args:
        return False
    return not any(
        keyword.arg in {"default", "default_factory"}
        for keyword in value.keywords
    )


def _is_kw_only_annotation(annotation: ast.expr | None) -> bool:
    if isinstance(annotation, ast.Name):
        return annotation.id == "KW_ONLY"
    if isinstance(annotation, ast.Attribute):
        return annotation.attr == "KW_ONLY"
    return False


def _dataclass_annotated_field(child: ast.stmt) -> tuple[str, ast.expr | None] | None:
    if not (isinstance(child, ast.AnnAssign)
            and isinstance(child.target, ast.Name)
            and child.simple != 0):
        return None
    if _is_kw_only_annotation(child.annotation):
        return None
    return (child.target.id, _dataclass_field_default_node(child.value))


def _collect_dataclass_fields(
    tree: ast.Module,
) -> dict[str, list[tuple[str, ast.expr | None]]]:
    result: dict[str, list[tuple[str, ast.expr | None]]] = {}
    class_nodes = sorted(
        (node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)),
        key=lambda node: node.lineno,
    )
    for node in class_nodes:
        if not _class_is_dataclass(node):
            continue
        own: list[tuple[str, ast.expr | None]] = []
        for child in node.body:
            annotated = _dataclass_annotated_field(child)
            if annotated is not None:
                own.append(annotated)
        base_name: str | None = None
        if len(node.bases) == 1 and isinstance(node.bases[0], ast.Name) and node.bases[0].id != "object":
            base_name = node.bases[0].id
        inherited = result.get(base_name, []) if base_name is not None else []
        result[node.name] = inherited + own
    return result


def _is_super_method_call(node: ast.Call) -> bool:
    if not isinstance(node.func, ast.Attribute):
        return False
    receiver = node.func.value
    return (
        isinstance(receiver, ast.Call)
        and isinstance(receiver.func, ast.Name)
        and receiver.func.id == "super"
        and not receiver.args
        and not receiver.keywords
    )


def _render_dataclass_field_default(
    node: ast.expr,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if (isinstance(node, ast.Call)
            and (isinstance(node.func, ast.Name) and node.func.id == "field"
                 or isinstance(node.func, ast.Attribute) and node.func.attr == "field")):
        if node.args:
            return None
        for keyword in node.keywords:
            if keyword.arg == "default":
                return _render_expression(keyword.value, local_function_signatures)
            if keyword.arg == "default_factory":
                factory_name = None
                if isinstance(keyword.value, ast.Name):
                    factory_name = keyword.value.id
                elif isinstance(keyword.value, ast.Attribute):
                    factory_name = keyword.value.attr
                if factory_name == "list":
                    return "[]"
                if factory_name == "dict":
                    return "{}"
                if factory_name == "set":
                    return "set from using []"
                factory_call = ast.Call(
                    func=copy.deepcopy(keyword.value),
                    args=[],
                    keywords=[],
                )
                ast.copy_location(factory_call, keyword.value)
                ast.fix_missing_locations(factory_call)
                return _render_expression(factory_call, local_function_signatures)
            return None
        return None
    return _render_expression(node, local_function_signatures)


def _render_super_method_call_direct(
    expression: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if _RENDERING_CLASS_NAME is None:
        return None
    if any(keyword.arg is None for keyword in expression.keywords):
        return None
    rendered_args: list[str] = []
    for argument in expression.args:
        rendered = _render_expression(argument, local_function_signatures)
        if rendered is None or _has_nesting_hazard(rendered):
            return None
        rendered_args.append(rendered)
    keyword_entries: list[str] = []
    for keyword in expression.keywords:
        rendered = _render_expression(keyword.value, local_function_signatures)
        if rendered is None or _has_nesting_hazard(rendered):
            return None
        keyword_entries.append(f"{json.dumps(keyword.arg)}: {rendered}")
    return (
        "call base method value using "
        + _join_call_arguments([
            _RENDERING_SELF_NAME,
            json.dumps(_RENDERING_CLASS_NAME),
            json.dumps(expression.func.attr),
            "[" + ", ".join(rendered_args) + "]",
            "{" + ", ".join(keyword_entries) + "}",
        ])
    )


def _render_super_method_call_prelude(
    *,
    statement: ast.stmt,
    expression: ast.Call,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    prelude: list[str],
    line: int,
    col: int,
) -> list[str] | None:
    if _RENDERING_CLASS_NAME is None:
        return None
    has_dynamic_spread = (
        any(isinstance(argument, ast.Starred) for argument in expression.args)
        or any(keyword.arg is None for keyword in expression.keywords)
    )
    if has_dynamic_spread:
        temp_index = 0

        def lower_value(node: ast.expr) -> str | None:
            nonlocal temp_index
            lowered = _render_expression_with_prelude(
                statement=statement, expression=node, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            lowered_prelude, lowered_text = lowered
            prelude.extend(lowered_prelude)
            temp_name = f"__ct_super_arg_{line}_{col}_{temp_index}"
            temp_index += 1
            prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
            return temp_name

        args_temp = f"__ct_super_args_{line}_{col}"
        if any(isinstance(argument, ast.Starred) for argument in expression.args):
            prelude.append(f"{prefix}Set {args_temp} to [].")
            for argument in expression.args:
                if isinstance(argument, ast.Starred):
                    star_temp = lower_value(argument.value)
                    if star_temp is None:
                        return None
                    prelude.append(
                        f"{prefix}Set {args_temp} to list joined using {args_temp} and {star_temp}."
                    )
                else:
                    item_temp = lower_value(argument)
                    if item_temp is None:
                        return None
                    prelude.append(
                        f"{prefix}Set {args_temp} to list with using {args_temp} and {item_temp}."
                    )
        else:
            arg_items: list[str] = []
            for argument in expression.args:
                item_temp = lower_value(argument)
                if item_temp is None:
                    return None
                arg_items.append(item_temp)
            prelude.append(
                f"{prefix}Set {args_temp} to [" + ", ".join(arg_items) + "]."
            )
        kwargs_temp = f"__ct_super_kwargs_{line}_{col}"
        mapping_parts: list[str] = []
        explicit_entries: list[str] = []
        for keyword in expression.keywords:
            value_temp = lower_value(keyword.value)
            if value_temp is None:
                return None
            if keyword.arg is None:
                mapping_parts.append(value_temp)
            else:
                explicit_entries.append(f"{json.dumps(keyword.arg)}: {value_temp}")
        if explicit_entries:
            explicit_temp = f"__ct_super_kwm_{line}_{col}"
            prelude.append(
                f"{prefix}Set {explicit_temp} to {{" + ", ".join(explicit_entries) + "}."
            )
            mapping_parts.insert(0, explicit_temp)
        if not mapping_parts:
            prelude.append(f"{prefix}Set {kwargs_temp} to {{}}.")
        elif len(mapping_parts) == 1:
            prelude.append(f"{prefix}Set {kwargs_temp} to {mapping_parts[0]}.")
        else:
            prelude.append(
                f"{prefix}Set {kwargs_temp} to map merge all using ["
                + ", ".join(mapping_parts)
                + "]."
            )
        return [
            "call base method value using "
            + _join_call_arguments([
                _RENDERING_SELF_NAME,
                json.dumps(_RENDERING_CLASS_NAME),
                json.dumps(expression.func.attr),
                args_temp,
                kwargs_temp,
            ])
        ]
    rendered_args: list[str] = []
    temp_index = 0
    for argument in expression.args:
        lowered = _render_expression_with_prelude(
            statement=statement, expression=argument, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        lowered_prelude, lowered_text = lowered
        prelude.extend(lowered_prelude)
        temp_name = f"__ct_arg_{line}_{col}_{temp_index}"
        temp_index += 1
        prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
        rendered_args.append(temp_name)
    keyword_entries: list[str] = []
    for keyword in expression.keywords:
        lowered = _render_expression_with_prelude(
            statement=statement, expression=keyword.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        lowered_prelude, lowered_text = lowered
        prelude.extend(lowered_prelude)
        temp_name = f"__ct_arg_{line}_{col}_{temp_index}"
        temp_index += 1
        prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
        keyword_entries.append(f"{json.dumps(keyword.arg)}: {temp_name}")
    return [
        "call base method value using "
        + _join_call_arguments([
            _RENDERING_SELF_NAME,
            json.dumps(_RENDERING_CLASS_NAME),
            json.dumps(expression.func.attr),
            "[" + ", ".join(rendered_args) + "]",
            "{" + ", ".join(keyword_entries) + "}",
        ])
    ]


def _render_super_helper_statement(
    *,
    statement: ast.Expr,
    call: ast.Call,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    if _RENDERING_CLASS_NAME is None:
        return None
    assert isinstance(call.func, ast.Attribute)
    line = statement.lineno
    col = statement.col_offset
    lines: list[str] = []
    args_temp = f"__ct_super_args_{line}_{col}"

    def lower_value(node: ast.expr, temp_name: str) -> str | None:
        lowered = _render_expression_with_prelude(
            statement=statement, expression=node, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        lowered_prelude, lowered_text = lowered
        lines.extend(lowered_prelude)
        lines.append(f"{prefix}Set {temp_name} to {lowered_text}.")
        return temp_name

    has_starred = any(isinstance(argument, ast.Starred) for argument in call.args)
    if not has_starred:
        items: list[str] = []
        for index, argument in enumerate(call.args):
            temp_name = lower_value(argument, f"__ct_super_arg_{line}_{col}_{index}")
            if temp_name is None:
                return None
            items.append(temp_name)
        lines.append(f"{prefix}Set {args_temp} to [" + ", ".join(items) + "].")
    else:
        lines.append(f"{prefix}Set {args_temp} to [].")
        for index, argument in enumerate(call.args):
            if isinstance(argument, ast.Starred):
                star_temp = lower_value(
                    argument.value, f"__ct_super_star_{line}_{col}_{index}"
                )
                if star_temp is None:
                    return None
                lines.append(
                    f"{prefix}Set {args_temp} to list joined using {args_temp} and {star_temp}."
                )
            else:
                item_temp = lower_value(
                    argument, f"__ct_super_arg_{line}_{col}_{index}"
                )
                if item_temp is None:
                    return None
                lines.append(
                    f"{prefix}Set {args_temp} to list with using {args_temp} and {item_temp}."
                )

    kwargs_temp = f"__ct_super_kwargs_{line}_{col}"
    explicit_entries: list[str] = []
    mapping_parts: list[str] = []
    for index, keyword in enumerate(call.keywords):
        value_temp = lower_value(
            keyword.value, f"__ct_super_kw_{line}_{col}_{index}"
        )
        if value_temp is None:
            return None
        if keyword.arg is None:
            mapping_parts.append(value_temp)
        else:
            explicit_entries.append(f"{json.dumps(keyword.arg)}: {value_temp}")
    if explicit_entries:
        explicit_temp = f"__ct_super_kwm_{line}_{col}"
        lines.append(
            f"{prefix}Set {explicit_temp} to {{" + ", ".join(explicit_entries) + "}."
        )
        mapping_parts.insert(0, explicit_temp)
    if not mapping_parts:
        lines.append(f"{prefix}Set {kwargs_temp} to {{}}.")
    elif len(mapping_parts) == 1:
        lines.append(f"{prefix}Set {kwargs_temp} to {mapping_parts[0]}.")
    else:
        lines.append(
            f"{prefix}Set {kwargs_temp} to map merge all using ["
            + ", ".join(mapping_parts)
            + "]."
        )
    lines.append(
        f"{prefix}Set __ct_super_call_{line}_{col} to call base method value using "
        f"{_RENDERING_SELF_NAME}, {json.dumps(_RENDERING_CLASS_NAME)}, {json.dumps(call.func.attr)}, "
        f"{args_temp}, {kwargs_temp}."
    )
    return lines


def _render_super_call_statement(
    *,
    statement: ast.Expr,
    call: ast.Call,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    assert isinstance(call.func, ast.Attribute)
    method_name = call.func.attr
    if call.keywords or any(isinstance(argument, ast.Starred) for argument in call.args):
        if _RENDERING_EXCEPTION_CLASS:
            if (method_name == "__init__" and not call.keywords
                    and len(call.args) == 1
                    and isinstance(call.args[0], ast.Starred)):
                lowered_star = _render_expression_with_prelude(
                    statement=statement, expression=call.args[0].value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_star is None:
                    return None
                star_lines, star_text = lowered_star
                list_temp = f"__ct_super_exc_list_{statement.lineno}"
                message_temp = f"__ct_super_exc_msg_{statement.lineno}"
                return [
                    *star_lines,
                    f"{prefix}Set {list_temp} to list from using {star_text}.",
                    f"{prefix}Set {message_temp} to first error argument using {list_temp}.",
                    f"{prefix}Set property message on self to {message_temp}.",
                ]
            return None
        return _render_super_helper_statement(
            statement=statement, call=call, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
    lines: list[str] = []
    argument_texts: list[str] = []
    for index, argument in enumerate(call.args):
        rendered = _render_expression(argument, local_function_signatures)
        if rendered is None or _has_nesting_hazard(rendered):
            lowered = _render_expression_with_prelude(
                statement=statement,
                expression=argument,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            prelude_lines, rendered = lowered
            lines.extend(prelude_lines)
            temp_name = f"__ct_super_arg_{statement.lineno}_{index}"
            lines.append(f"{prefix}Set {temp_name} to {rendered}.")
            rendered = temp_name
        argument_texts.append(rendered)
    if _RENDERING_EXCEPTION_CLASS and method_name == "__init__":
        if not argument_texts:
            return lines
        if len(argument_texts) != 1:
            return None
        lines.append(
            f"{prefix}Set property message on self to {argument_texts[0]}."
        )
        return lines
    if _RENDERING_SELF_NAME != "self":
        rendered_args_literal = "[" + ", ".join(argument_texts) + "]"
        call_temp = f"__ct_super_call_{statement.lineno}_{statement.col_offset}"
        lines.append(
            f"{prefix}Set {call_temp} to call base method value using "
            + _join_call_arguments([
                _RENDERING_SELF_NAME,
                json.dumps(_RENDERING_CLASS_NAME) if _RENDERING_CLASS_NAME is not None else "nil",
                json.dumps(method_name),
                rendered_args_literal,
                "{}",
            ])
            + "."
        )
        return lines
    if method_name == "__init__":
        surface = "Call base constructor on self"
    else:
        surface = f"Call base method {method_name} on self"
    if argument_texts:
        surface += " with " + ", ".join(argument_texts)
    lines.append(f"{prefix}{surface}.")
    return lines


def _class_requires_stdlib_base(class_def: ast.ClassDef) -> bool:
    if any(
        isinstance(child, ast.FunctionDef)
        and child.name in {"__new__", "__init_subclass__"}
        for child in class_def.body
    ):
        return True
    for base in class_def.bases:
        if isinstance(base, ast.Name):
            if base.id in {"object", "ABC"} or base.id in _BUILTIN_EXCEPTION_BASES:
                continue
            if base.id in _CLASS_LINES or base.id in _PROJECT_IMPORTED_CLASS_NAMES:
                continue
            return True
        if isinstance(base, ast.Attribute) and base.attr in {"ABC", "ABCMeta"}:
            continue
        return True
    return False


_BUILTIN_CLASS_BASES = frozenset({
    "str", "bytes", "bytearray", "dict", "list", "tuple", "set",
    "frozenset", "int", "float", "complex", "bool", "range", "type",
    "object", "memoryview",
})


def _render_class_base_expression(
    base: ast.expr,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if isinstance(base, ast.Subscript):
        return _render_class_base_expression(base.value, local_function_signatures)
    if isinstance(base, ast.Name):
        if base.id in _BUILTIN_CLASS_BASES:
            return "class value using " + json.dumps(base.id)
        if base.id in _TYPING_ONLY_NAMES:
            return (
                'module attribute using "typing" and ' + json.dumps(base.id)
            )
        rendered = _render_expression(base, local_function_signatures)
        if rendered is not None and rendered != base.id:
            return rendered
        if (base.id in _IMPORTED_MODULE_NAMES
                and base.id not in _ASSIGNED_NAMES
                and base.id not in _PARAMETER_NAMES):
            return "class value using " + json.dumps(base.id)
        if base.id in _ASSIGNED_NAMES or base.id in _PARAMETER_NAMES:
            return "class value from using " + base.id
        return None
    if isinstance(base, ast.Attribute):
        rendered = _render_expression(base, local_function_signatures)
        if rendered is not None:
            return rendered
        dotted = _dotted_name_parts(base)
        if dotted is not None and len(dotted) >= 2:
            return (
                "module attribute using "
                + json.dumps(".".join(dotted[:-1]))
                + " and "
                + json.dumps(dotted[-1])
            )
        return None
    if isinstance(base, ast.IfExp):
        rendered_test = _render_expression(base.test, local_function_signatures)
        rendered_body = _render_class_base_expression(
            base.body, local_function_signatures
        )
        rendered_else = _render_class_base_expression(
            base.orelse, local_function_signatures
        )
        if (rendered_test is None or rendered_body is None
                or rendered_else is None):
            return None
        return (
            "class choose using ["
            + rendered_test + ", " + rendered_body + ", " + rendered_else + "]"
        )
    if isinstance(base, ast.Call):
        rendered = _render_expression(base, local_function_signatures)
        if rendered is not None and " using " in rendered:
            return rendered
        return None
    if isinstance(base, ast.Starred):
        rendered = _render_expression(base.value, local_function_signatures)
        if rendered is not None:
            return "class bases using [" + rendered + "]"
        return None
    return None


def _render_class_statement(
    *,
    statement: ast.ClassDef,
    unsupported: list[UnsupportedPattern],
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    global _RENDERING_CLASS_NAME, _RENDERING_SELF_NAME
    global _RENDERING_EXCEPTION_CLASS, _RENDERING_CLASS_METHODS, _RENDERING_CLASS_FIELDS
    dataclass_mode = False
    class_decorator_lines: list[str] = []
    for decorator in statement.decorator_list:
        decorator_target = decorator.func if isinstance(decorator, ast.Call) else decorator
        decorator_name = None
        if isinstance(decorator_target, ast.Name):
            decorator_name = decorator_target.id
        elif isinstance(decorator_target, ast.Attribute):
            decorator_name = decorator_target.attr
        if decorator_name == "dataclass":
            if isinstance(decorator, ast.Call):
                if decorator.args or any(
                    keyword.arg is None
                    or keyword.arg not in {
                        "frozen", "slots", "eq", "repr", "order",
                        "unsafe_hash", "match_args", "kw_only",
                    }
                    or not isinstance(keyword.value, ast.Constant)
                    or not isinstance(keyword.value.value, bool)
                    for keyword in decorator.keywords
                ):
                    _add_unsupported(
                        unsupported,
                        statement,
                        "`@dataclass` with these arguments is not supported in transpile subset.",
                    )
                    return None
            dataclass_mode = True
            continue
        if decorator_name in {"final", "runtime_checkable"} and not isinstance(decorator, ast.Call):
            continue
        rendered_class_decorator = _render_decorator_expression(
            decorator, local_function_signatures
        )
        if rendered_class_decorator is None:
            _add_unsupported(
                unsupported,
                statement,
                "Class decorators are not supported in transpile subset.",
            )
            return None
        class_decorator_lines.append(f"{prefix}Decorate {rendered_class_decorator}.")
    if statement.keywords:
        _add_unsupported(
            unsupported,
            statement,
            "Class keyword arguments are not supported in transpile subset.",
        )
        return None
    base_name: str | None = None
    exception_base_name: str | None = None
    base_names: list[str] = []
    base_expression_texts: list[str] = []
    ordered_base_texts: list[str] = []
    for base in statement.bases:
        if isinstance(base, ast.Name) and base.id == "object":
            continue
        if isinstance(base, ast.Name) and base.id in {"ABC", "Protocol"}:
            continue
        if (isinstance(base, ast.Attribute)
                and base.attr in {"ABC", "ABCMeta"}):
            continue
        if (isinstance(base, ast.Subscript)
                and (
                    (isinstance(base.value, ast.Name)
                     and base.value.id in {"Generic", "Protocol"})
                    or (isinstance(base.value, ast.Attribute)
                        and base.value.attr in {"Generic", "Protocol"})
                )):
            continue
        if isinstance(base, ast.Name) and base.id in _BUILTIN_EXCEPTION_BASES:
            exception_base_name = base.id
            continue
        if (isinstance(base, ast.Name)
                and (base.id in _CLASS_LINES
                     or base.id in _PROJECT_IMPORTED_CLASS_NAMES)):
            base_names.append(base.id)
            ordered_base_texts.append(base.id)
            continue
        rendered_base = _render_class_base_expression(
            base, local_function_signatures
        )
        if rendered_base is None:
            if isinstance(base, ast.Name):
                message = (
                    f"Class base `{base.id}` is not defined in this module."
                )
            else:
                message = "Class base expression is not in the supported Python subset."
            _add_unsupported(unsupported, statement, message)
            return None
        base_expression_texts.append(rendered_base)
        ordered_base_texts.append(rendered_base)
    if base_names:
        base_name = base_names[0]
    if exception_base_name is not None:
        for child in statement.body:
            if isinstance(child, ast.FunctionDef) and child.name == "message":
                _add_unsupported(
                    unsupported,
                    statement,
                    "Exception subclasses with a method named `message` are not "
                    "supported in transpile subset.",
                )
                return None
    if dataclass_mode and base_expression_texts:
        _add_unsupported(
            unsupported,
            statement,
            "Dataclass inheritance is not supported in transpile subset.",
        )
        return None
    for checked_base_name in base_names:
        if checked_base_name in _CLASS_LINES:
            if _CLASS_LINES[checked_base_name] > statement.lineno:
                _add_unsupported(
                    unsupported,
                    statement,
                    f"Class base `{checked_base_name}` must be defined before `{statement.name}`.",
                )
                return None
        elif checked_base_name not in _PROJECT_IMPORTED_CLASS_NAMES:
            _add_unsupported(
                unsupported,
                statement,
                f"Class base `{checked_base_name}` is not defined in this module.",
            )
            return None

    defaults: dict[str, ast.expr] = {}
    dataclass_defaults: dict[str, str | None] = {}
    field_order: list[str] = []
    field_default_sources: dict[str, ast.expr] = {}
    static_members: set[str] = set()
    property_members: set[str] = set()
    class_method_members: set[str] = set()
    async_members: set[str] = set()

    members: list[ast.FunctionDef] = []
    properties: list[ast.FunctionDef] = []
    class_methods: list[ast.FunctionDef] = []
    custom_decorators: dict[str, list[ast.expr]] = {}
    for child in statement.body:
        if isinstance(child, ast.Pass):
            continue
        if isinstance(child, ast.Expr) and isinstance(child.value, ast.Constant):
            continue
        if (isinstance(child, ast.Delete)
                and all(isinstance(target, ast.Name) for target in child.targets)):
            continue
        if (isinstance(child, ast.Assign)
                and len(child.targets) == 1
                and isinstance(child.targets[0], ast.Name)
                and child.targets[0].id == "__slots__"):
            continue
        if isinstance(child, ast.Assign):
            target_names: list[str] = []
            tuple_target_index: dict[str, int] = {}
            if all(isinstance(target, ast.Name) for target in child.targets):
                target_names = [target.id for target in child.targets]
            elif (len(child.targets) == 1
                  and isinstance(child.targets[0], (ast.Tuple, ast.List))
                  and all(isinstance(element, ast.Name)
                          for element in child.targets[0].elts)):
                target_names = [element.id for element in child.targets[0].elts]
                tuple_target_index = {
                    element.id: index
                    for index, element in enumerate(child.targets[0].elts)
                }
            else:
                _add_unsupported(
                    unsupported,
                    child,
                    "Class attribute assignment is not in the supported Python subset.",
                )
                return None
            for target_name in target_names:
                if target_name.startswith("__") and target_name.endswith("__"):
                    _add_unsupported(
                        unsupported,
                        child,
                        "Class special attributes are not supported in transpile subset.",
                    )
                    return None
            property_lambda_value = None
            if (isinstance(child.value, ast.Call)
                    and isinstance(child.value.func, ast.Name)
                    and child.value.func.id == "property"
                    and len(child.value.args) == 1
                    and not child.value.keywords
                    and isinstance(child.value.args[0], ast.Lambda)):
                property_lambda_value = child.value.args[0]
            lambda_value = (
                child.value if isinstance(child.value, ast.Lambda)
                else property_lambda_value
            )
            lambda_args = lambda_value.args if lambda_value is not None else None
            if (lambda_value is not None
                    and lambda_args is not None
                    and not lambda_args.posonlyargs
                    and not lambda_args.kwonlyargs
                    and lambda_args.vararg is None
                    and lambda_args.kwarg is None
                    and not lambda_args.defaults
                    and len(lambda_args.args) == 1
                    and lambda_args.args[0].arg == "self"):
                for target_name in target_names:
                    method_node = ast.FunctionDef(
                        name=target_name,
                        args=ast.arguments(
                            posonlyargs=[],
                            args=[ast.arg(arg="self")],
                            kwonlyargs=[],
                            kw_defaults=[],
                            defaults=[],
                            vararg=None,
                            kwarg=None,
                        ),
                        body=[ast.Return(value=lambda_value.body)],
                        decorator_list=[],
                        returns=None,
                    )
                    ast.copy_location(method_node, child)
                    ast.fix_missing_locations(method_node)
                    if property_lambda_value is not None:
                        properties.append(method_node)
                        property_members.add(target_name)
                    else:
                        members.append(method_node)
                continue
            for target_name in target_names:
                if target_name not in field_order:
                    field_order.append(target_name)
            if tuple_target_index:
                if (isinstance(child.value, (ast.Tuple, ast.List))
                        and len(child.value.elts) == len(target_names)
                        and not any(
                            isinstance(element, ast.Starred)
                            for element in child.value.elts
                        )):
                    for target_name, index in tuple_target_index.items():
                        defaults[target_name] = child.value.elts[index]
                else:
                    source_temp = f"_ct_class_unpack_{child.lineno}_{child.col_offset}"
                    field_default_sources[source_temp] = child.value
                    for target_name, index in tuple_target_index.items():
                        subscript = ast.Subscript(
                            value=ast.Name(id=source_temp, ctx=ast.Load()),
                            slice=ast.Constant(value=index),
                            ctx=ast.Load(),
                        )
                        ast.copy_location(subscript, child)
                        ast.fix_missing_locations(subscript)
                        defaults[target_name] = subscript
            else:
                for target_name in target_names:
                    defaults[target_name] = child.value
            continue
        if isinstance(child, ast.AnnAssign):
            if not isinstance(child.target, ast.Name) or child.simple == 0:
                _add_unsupported(
                    unsupported,
                    child,
                    "Class attribute annotation is not in the supported Python subset.",
                )
                return None
            target_name = child.target.id
            if dataclass_mode and _is_kw_only_annotation(child.annotation):
                continue
            if target_name not in field_order:
                field_order.append(target_name)
            if dataclass_mode:
                if child.value is not None:
                    default_node = _dataclass_field_default_node(child.value)
                    if (default_node is None
                            and not _dataclass_field_call_without_default(child.value)):
                        _add_unsupported(
                            unsupported,
                            child,
                            "Dataclass field default is not in the supported Python subset.",
                        )
                        return None
                    if default_node is not None:
                        dataclass_defaults[target_name] = None
                continue
            if child.value is not None:
                defaults[target_name] = child.value
            continue
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            property_child = False
            class_method_child = False
            if child.decorator_list:
                static_child = False
                overload_child = False
                custom_nodes: list[ast.expr] = []
                for decorator in child.decorator_list:
                    decorator_name = _decorator_target_name(decorator)
                    if decorator_name == "staticmethod" and not isinstance(decorator, ast.Call):
                        static_child = True
                    elif decorator_name == "property" and not isinstance(decorator, ast.Call):
                        property_child = True
                    elif decorator_name == "classmethod" and not isinstance(decorator, ast.Call):
                        class_method_child = True
                    elif decorator_name == "overload":
                        overload_child = True
                    elif decorator_name in _NOOP_FUNCTION_DECORATORS and not isinstance(decorator, ast.Call):
                        continue
                    else:
                        custom_nodes.append(decorator)
                if custom_nodes:
                    custom_decorators[child.name] = custom_nodes
                if overload_child:
                    continue
                if property_child or class_method_child:
                    if static_child or (property_child and class_method_child):
                        _add_unsupported(
                            unsupported,
                            child,
                            "Function decorators are not supported in transpile subset.",
                        )
                        return None
                    if property_child:
                        properties.append(child)
                        property_members.add(child.name)
                        continue
                    class_methods.append(child)
                    class_method_members.add(child.name)
                    continue
                if static_child:
                    static_members.add(child.name)
            if isinstance(child, ast.AsyncFunctionDef):
                if property_child or class_method_child:
                    _add_unsupported(
                        unsupported,
                        child,
                        "Async class methods and properties are not supported in transpile subset.",
                    )
                    return None
                async_members.add(child.name)
            members.append(child)
            continue
        _add_unsupported(
            unsupported,
            child,
            "Class body statement is not in the supported Python subset.",
        )
        return None

    hook_members: dict[str, ast.FunctionDef] = {}
    for member in list(members):
        if isinstance(member, ast.FunctionDef) and member.name in {
            "__new__", "__init_subclass__",
        }:
            members.remove(member)
            hook_members[member.name] = member

    if "__new__" in hook_members:
        for hook_node in ast.walk(hook_members["__new__"]):
            if (isinstance(hook_node, ast.Attribute)
                    and isinstance(hook_node.ctx, ast.Store)
                    and isinstance(hook_node.value, ast.Name)):
                if hook_node.attr not in field_order:
                    field_order.append(hook_node.attr)

    for property_member in properties:
        property_arguments = property_member.args
        if (property_arguments.posonlyargs
                or len(property_arguments.args) != 1
                or property_arguments.args[0].arg != "self"
                or property_arguments.vararg is not None
                or property_arguments.kwarg is not None
                or property_arguments.kwonlyargs):
            _add_unsupported(
                unsupported,
                property_member,
                "Property getters take only self in transpile subset.",
            )
            return None
    for class_method in class_methods:
        class_method_arguments = class_method.args
        class_method_positional = [
            *class_method_arguments.posonlyargs, *class_method_arguments.args,
        ]
        if not class_method_positional or class_method_positional[0].arg != "cls":
            _add_unsupported(
                unsupported,
                class_method,
                "Class methods must take `cls` as the first parameter in transpile subset.",
            )
            return None
    for member in members:
        arguments = member.args
        if member.name in static_members:
            continue
        positional_arguments = [*arguments.posonlyargs, *arguments.args]
        if not positional_arguments or positional_arguments[0].arg != "self":
            _add_unsupported(
                unsupported,
                member,
                "Methods must take `self` as the first parameter in transpile subset.",
            )
            return None

    for member in members:
        for node in ast.walk(member):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.ctx, ast.Store)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "self"
                    and node.attr not in field_order):
                field_order.append(node.attr)

    synthetic_exception = exception_base_name is not None
    if synthetic_exception and "message" not in field_order:
        field_order.insert(0, "message")
    class_header = f"{prefix}Class {statement.name}"
    if ordered_base_texts:
        class_header += " from " + ", ".join(ordered_base_texts)
    hook_helper_lines: list[str] = []
    generated_hook_decorators: list[str] = []
    for hook_name, hook_member in hook_members.items():
        if (not hook_member.args.args
                or hook_member.args.args[0].arg != "cls"):
            _add_unsupported(
                unsupported,
                hook_member,
                "Methods must take `cls` as the first parameter in transpile subset.",
            )
            return None
        if hook_member.args.posonlyargs or hook_member.args.kwonlyargs:
            _add_unsupported(
                unsupported,
                hook_member,
                "Positional-only method parameters are not supported in transpile subset.",
            )
            return None
        hook_helper_name = (
            f"__ct_{'new' if hook_name == '__new__' else 'init_subclass'}_"
            f"{statement.lineno}_{statement.col_offset}"
        )
        if hook_name == "__new__":
            if hook_member.args.vararg is not None or hook_member.args.kwarg is not None:
                _add_unsupported(
                    unsupported,
                    hook_member,
                    "Variable method parameters are not supported in transpile subset.",
                )
                return None
            helper_args = ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg=argument.arg) for argument in hook_member.args.args],
                kwonlyargs=[],
                kw_defaults=[],
                defaults=[],
                vararg=None,
                kwarg=None,
            )
            helper_body = hook_member.body
            parameter_names = [
                argument.arg for argument in hook_member.args.args[1:]
            ]
            rendered_defaults: list[str] = []
            defaults_ok = True
            for default_node in hook_member.args.defaults:
                rendered_default = _render_expression(
                    default_node, local_function_signatures
                )
                if (rendered_default is None
                        or _has_nesting_hazard(rendered_default)):
                    defaults_ok = False
                    break
                rendered_defaults.append(rendered_default)
            if not defaults_ok:
                _add_unsupported(
                    unsupported,
                    hook_member,
                    "Methods must take `cls` as the first parameter in transpile subset.",
                )
                return None
            helper_node = ast.FunctionDef(
                name=hook_helper_name,
                args=helper_args,
                body=helper_body,
                decorator_list=[],
                returns=None,
            )
            ast.copy_location(helper_node, hook_member)
            ast.fix_missing_locations(helper_node)
            previous_class_name = _RENDERING_CLASS_NAME
            previous_self_name = _RENDERING_SELF_NAME
            _RENDERING_CLASS_NAME = statement.name
            _RENDERING_SELF_NAME = "cls"
            try:
                rendered_helper = _render_statement(
                    statement=helper_node,
                    unsupported=unsupported,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
            finally:
                _RENDERING_CLASS_NAME = previous_class_name
                _RENDERING_SELF_NAME = previous_self_name
            if rendered_helper is None:
                return None
            hook_helper_lines.extend(rendered_helper)
            names_literal = "[" + ", ".join(
                json.dumps(name) for name in parameter_names
            ) + "]"
            defaults_literal = "[" + ", ".join(rendered_defaults) + "]"
            decorator_expression = (
                "install class new using "
                + _join_call_arguments([
                    "callback " + hook_helper_name,
                    names_literal,
                    defaults_literal,
                ])
            )
            generated_hook_decorators.append(
                f"{prefix}Decorate {decorator_expression}."
            )
        else:
            hook_kwarg = hook_member.args.kwarg
            helper_arg_nodes = [ast.arg(arg="cls")]
            if hook_kwarg is not None:
                helper_arg_nodes.append(ast.arg(arg=hook_kwarg.arg))
            helper_args = ast.arguments(
                posonlyargs=[],
                args=helper_arg_nodes,
                kwonlyargs=[],
                kw_defaults=[],
                defaults=[],
                vararg=None,
                kwarg=None,
            )
            helper_node = ast.FunctionDef(
                name=hook_helper_name,
                args=helper_args,
                body=hook_member.body,
                decorator_list=[],
                returns=None,
            )
            ast.copy_location(helper_node, hook_member)
            ast.fix_missing_locations(helper_node)
            previous_class_name = _RENDERING_CLASS_NAME
            previous_self_name = _RENDERING_SELF_NAME
            _RENDERING_CLASS_NAME = statement.name
            _RENDERING_SELF_NAME = "cls"
            try:
                rendered_helper = _render_statement(
                    statement=helper_node,
                    unsupported=unsupported,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
            finally:
                _RENDERING_CLASS_NAME = previous_class_name
                _RENDERING_SELF_NAME = previous_self_name
            if rendered_helper is None:
                return None
            hook_helper_lines.extend(rendered_helper)
            has_kwargs_literal = "true" if hook_kwarg is not None else "false"
            decorator_expression = (
                "install class init subclass using "
                + _join_call_arguments([
                    "callback " + hook_helper_name,
                    has_kwargs_literal,
                ])
            )
            generated_hook_decorators.append(
                f"{prefix}Decorate {decorator_expression}."
            )
    lines = [
        *hook_helper_lines,
        *class_decorator_lines,
        *generated_hook_decorators,
        f"{class_header}:",
    ]
    field_prelude_lines: list[str] = []
    resolved_class_defaults: dict[str, ast.expr] = {}
    member_prefix = prefix + "  "
    inherited_field_names: set[str] = set()
    for checked_base_name in base_names:
        if checked_base_name in _CLASS_MEMBER_FIELDS:
            inherited_field_names |= _CLASS_MEMBER_FIELDS[checked_base_name]
    for source_temp, source_expr in field_default_sources.items():
        lowered_source = _render_expression_with_prelude(
            statement=statement,
            expression=source_expr,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_source is None:
            _add_unsupported(
                unsupported,
                statement,
                "Class attribute assignment is not in the supported Python subset.",
            )
            return None
        source_prelude, source_text = lowered_source
        field_prelude_lines.extend(source_prelude)
        source_value_temp = f"{source_temp}_value"
        field_prelude_lines.append(
            f"{prefix}Set {source_value_temp} to {source_text}."
        )
        field_prelude_lines.append(
            f"{prefix}Set {source_temp} to list from using {source_value_temp}."
        )
    for field_name in field_order:
        field_overrides_inherited = field_name in inherited_field_names
        if field_overrides_inherited:
            if dataclass_mode or field_name not in defaults:
                continue
        if synthetic_exception and field_name == "message":
            lines.append(f'{member_prefix}Field message as unknown, default "".')
            continue
        if dataclass_mode:
            lines.append(f"{member_prefix}Field {field_name} as unknown.")
            continue
        default_node = defaults.get(field_name)
        if default_node is None:
            lines.append(f"{member_prefix}Field {field_name} as unknown.")
            continue
        default_node = _substitute_class_field_defaults(
            default_node, resolved_class_defaults
        )
        resolved_class_defaults[field_name] = default_node
        rendered_default = _render_expression(default_node, local_function_signatures)
        typing_name_default = (
            isinstance(default_node, ast.Name)
            and (default_node.id in _TYPING_ONLY_NAMES
                 or default_node.id in _TYPING_CAST_NAMES)
        )
        if typing_name_default:
            rendered_default = (
                'module attribute using "typing" and '
                + json.dumps(default_node.id)
            )
        if rendered_default is None or (
                not typing_name_default
                and _has_nesting_hazard(rendered_default)):
            lowered_default = _render_expression_with_prelude(
                statement=statement,
                expression=default_node,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_default is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    f"Default value of field `{field_name}` is not in the supported Python subset.",
                )
                return None
            default_prelude, default_text = lowered_default
            default_temp = (
                f"_ct_field_default_{statement.lineno}_"
                + "".join(ch if ch.isalnum() else "_" for ch in field_name)
            )
            field_prelude_lines.extend(default_prelude)
            field_prelude_lines.append(f"{prefix}Set {default_temp} to {default_text}.")
            rendered_default = default_temp
        override_clause = ", override true" if field_overrides_inherited else ""
        lines.append(
            f"{member_prefix}Field {field_name} as unknown{override_clause}, "
            f"default {rendered_default}."
        )

    if field_prelude_lines:
        lines = [*field_prelude_lines, *lines]

    if dataclass_mode:
        if base_name is None or base_name not in _DATACLASS_FIELDS:
            lines.append(f"{member_prefix}Field ct_dataclass_marker as boolean, default true.")
    has_own_post_init = any(member.name == "__post_init__" for member in members)

    constructor = next((member for member in members if member.name == "__init__"), None)
    ordered_members = ([constructor] if constructor is not None else []) + [
        member for member in members if member is not constructor
    ] + list(properties) + list(class_methods)
    if synthetic_exception:
        if constructor is None and not (
            dataclass_mode and _DATACLASS_FIELDS.get(statement.name)
        ):
            lines.append(f"{member_prefix}When created:")
            lines.append(f"{member_prefix}  expect message as unknown.")
            lines.append(
                f"{member_prefix}  Set property message on self to message."
            )
        if not any(member.name == "__str__" for member in members):
            lines.append(f"{member_prefix}To __str__:")
            lines.append(
                f"{member_prefix}  return property message on self."
            )
    if dataclass_mode and constructor is None:
        dataclass_field_names = [
            field_name
            for field_name, _ in _DATACLASS_FIELDS.get(statement.name, [])
        ]
        if dataclass_field_names:
            all_field_names = list(dataclass_field_names)
            lines.append(f"{member_prefix}When created:")
            for field_name in all_field_names:
                lines.append(f"{member_prefix}  expect {field_name} as unknown.")
            for field_name in all_field_names:
                lines.append(
                    f"{member_prefix}  Set property {field_name} on self to {field_name}."
                )
            if has_own_post_init or any(
                checked_base_name in _CLASS_MEMBER_METHODS
                and "__post_init__" in _CLASS_MEMBER_METHODS[checked_base_name]
                for checked_base_name in base_names
            ):
                lines.append(f"{member_prefix}  Call method __post_init__ on self.")
    own_class_methods = {member.name for member in members} | class_method_members
    for checked_base_name in base_names:
        if checked_base_name in _CLASS_MEMBER_METHODS:
            own_class_methods |= _CLASS_MEMBER_METHODS[checked_base_name]
    _CLASS_MEMBER_METHODS[statement.name] = own_class_methods
    own_class_fields = set(field_order) | set(property_members)
    for checked_base_name in base_names:
        if checked_base_name in _CLASS_MEMBER_FIELDS:
            own_class_fields |= _CLASS_MEMBER_FIELDS[checked_base_name]
    _CLASS_MEMBER_FIELDS[statement.name] = own_class_fields
    previous_class_name = _RENDERING_CLASS_NAME
    _RENDERING_CLASS_NAME = statement.name
    previous_class_methods = _RENDERING_CLASS_METHODS
    previous_class_fields = _RENDERING_CLASS_FIELDS
    _RENDERING_CLASS_METHODS = own_class_methods
    _RENDERING_CLASS_FIELDS = own_class_fields
    for member in ordered_members:
        for custom_decorator in custom_decorators.get(member.name, []):
            rendered_decorator = _render_decorator_expression(
                custom_decorator, local_function_signatures
            )
            if rendered_decorator is None:
                _add_unsupported(
                    unsupported,
                    member,
                    "Function decorators are not supported in transpile subset.",
                )
                return None
            lines.append(f"{member_prefix}Decorate {rendered_decorator}.")
        if member.name in property_members:
            lines.append(f"{member_prefix}Property {member.name}:")
        elif member.name in class_method_members:
            lines.append(f"{member_prefix}Class method {member.name}:")
        elif member is constructor:
            lines.append(f"{member_prefix}When created:")
        elif member.name in async_members:
            lines.append(f"{member_prefix}Async to {member.name}:")
        else:
            lines.append(f"{member_prefix}To {member.name}:")
        if member.name not in property_members:
            member_positional = [*member.args.posonlyargs, *member.args.args]
            member_parameters = (
                member_positional if member.name in static_members else member_positional[1:]
            )
            for argument in member_parameters:
                lines.append(f"{member_prefix}  expect {argument.arg} as unknown.")
            if member.args.vararg is not None:
                lines.append(
                    f"{member_prefix}  expect {member.args.vararg.arg} as iterable[unknown]."
                )
            if member.args.kwarg is not None:
                lines.append(
                    f"{member_prefix}  expect {member.args.kwarg.arg} as unknown."
                )
            for argument in member.args.kwonlyargs:
                lines.append(f"{member_prefix}  expect {argument.arg} as unknown.")
        body_lines: list[str] = []
        _RENDERING_EXCEPTION_CLASS = synthetic_exception
        previous_member_cells = set(_ACTIVE_CELL_NAMES)
        _ACTIVE_CELL_NAMES.clear()
        _ACTIVE_CELL_NAMES.update(_function_active_cell_names(member))
        previous_member_parameters = set(_ACTIVE_PARAMETER_NAMES)
        _ACTIVE_PARAMETER_NAMES.clear()
        _ACTIVE_PARAMETER_NAMES.update(
            argument.arg
            for argument in [
                *member.args.posonlyargs,
                *member.args.args,
                *member.args.kwonlyargs,
            ]
        )
        if member.args.vararg is not None:
            _ACTIVE_PARAMETER_NAMES.add(member.args.vararg.arg)
        if member.args.kwarg is not None:
            _ACTIVE_PARAMETER_NAMES.add(member.args.kwarg.arg)
        previous_member_assigned = set(_ACTIVE_ASSIGNED_NAMES)
        _ACTIVE_ASSIGNED_NAMES.update(_collect_scope_assigned_names(member.body))
        body_lines.extend(
            _nonlocal_cell_init_lines(member, member_prefix + "  ")
        )
        try:
            for body_statement in member.body:
                if isinstance(body_statement, ast.Pass):
                    continue
                if (isinstance(body_statement, ast.Expr)
                        and isinstance(body_statement.value, ast.Constant)
                        and isinstance(body_statement.value.value, str)):
                    continue
                rendered_body = _render_statement(
                    statement=body_statement,
                    unsupported=unsupported,
                    indent=indent + 2,
                    in_function=True,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_body is None:
                    continue
                body_lines.extend(rendered_body)
        finally:
            _ACTIVE_CELL_NAMES.clear()
            _ACTIVE_CELL_NAMES.update(previous_member_cells)
            _ACTIVE_PARAMETER_NAMES.clear()
            _ACTIVE_PARAMETER_NAMES.update(previous_member_parameters)
            _ACTIVE_ASSIGNED_NAMES.clear()
            _ACTIVE_ASSIGNED_NAMES.update(previous_member_assigned)
        if not body_lines:
            body_lines.append(f"{member_prefix}  Set __ct_noop_{member.lineno} to 0.")
        lines.extend(body_lines)
    _RENDERING_EXCEPTION_CLASS = False
    _RENDERING_CLASS_METHODS = previous_class_methods
    _RENDERING_CLASS_FIELDS = previous_class_fields
    _RENDERING_CLASS_NAME = previous_class_name
    return lines


def _exception_type_label(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _exception_type_label(node.value)
        if base is None:
            return None
        return f"{base}.{node.attr}"
    if isinstance(node, ast.Tuple):
        labels = [_exception_type_label(element) for element in node.elts]
        if any(label is None for label in labels):
            return None
        return ", ".join(label for label in labels if label is not None)
    return None


def _render_exception_type_expression(
    node: ast.expr,
    prefix: str,
    local_function_signatures: dict[str, LocalFunctionSignature],
    temp_root: str,
    *,
    statement: ast.stmt | None = None,
    indent: int = 0,
    in_function: bool = False,
) -> tuple[list[str], str] | None:
    def lower_value(expression_node: ast.expr, index: int) -> tuple[list[str], str] | None:
        rendered = _render_expression(expression_node, local_function_signatures)
        if rendered is not None and not _has_nesting_hazard(rendered):
            return [], rendered
        if statement is None:
            return None
        lowered = _render_expression_with_prelude(
            statement=statement,
            expression=expression_node,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        value_prelude, value_text = lowered
        if _has_nesting_hazard(value_text):
            temp_name = f"{temp_root}_{index}"
            value_prelude.append(f"{prefix}Set {temp_name} to {value_text}.")
            return value_prelude, temp_name
        return value_prelude, value_text

    if isinstance(node, ast.Tuple):
        has_starred = any(isinstance(element, ast.Starred) for element in node.elts)
        if not has_starred:
            prelude: list[str] = []
            temps: list[str] = []
            for index, element in enumerate(node.elts):
                lowered_element = lower_value(element, index)
                if lowered_element is None:
                    return None
                element_prelude, element_text = lowered_element
                prelude.extend(element_prelude)
                temp_name = f"{temp_root}_{index}"
                prelude.append(f"{prefix}Set {temp_name} to {element_text}.")
                temps.append(temp_name)
            return prelude, "tuple from using [" + ", ".join(temps) + "]"
        prelude = []
        list_temp = f"{temp_root}_list"
        prelude.append(f"{prefix}Set {list_temp} to [].")
        for index, element in enumerate(node.elts):
            if isinstance(element, ast.Starred):
                lowered_starred = lower_value(element.value, index)
                if lowered_starred is None:
                    return None
                starred_prelude, starred_text = lowered_starred
                prelude.extend(starred_prelude)
                star_temp = f"{temp_root}_{index}_star"
                prelude.append(f"{prefix}Set {star_temp} to list from using {starred_text}.")
                prelude.append(
                    f"{prefix}Set {list_temp} to list joined using {list_temp} and {star_temp}."
                )
            else:
                lowered_element = lower_value(element, index)
                if lowered_element is None:
                    return None
                element_prelude, element_text = lowered_element
                prelude.extend(element_prelude)
                element_temp = f"{temp_root}_{index}_item"
                prelude.append(f"{prefix}Set {element_temp} to {element_text}.")
                prelude.append(
                    f"{prefix}Set {list_temp} to list with using {list_temp} and {element_temp}."
                )
        tuple_temp = f"{temp_root}_tuple"
        prelude.append(f"{prefix}Set {tuple_temp} to tuple from using {list_temp}.")
        return prelude, tuple_temp
    if (isinstance(node, ast.Name)
            and node.id in _PROJECT_IMPORTED_CLASS_NAMES):
        return [], "class value using " + json.dumps(node.id)
    rendered_direct = _render_expression(node, local_function_signatures)
    if rendered_direct is not None:
        return [], rendered_direct
    lowered_value = lower_value(node, 0)
    if lowered_value is None:
        return None
    prelude, text = lowered_value
    type_temp = f"{temp_root}_value"
    prelude.append(f"{prefix}Set {type_temp} to {text}.")
    return prelude, type_temp


def _collect_target_names(target: ast.expr, out: set[str]) -> None:
    if isinstance(target, ast.Name):
        out.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            _collect_target_names(element, out)


def _collect_module_assigned_names(statements: list[ast.stmt], out: set[str]) -> None:
    for statement in statements:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(statement, ast.Assign):
            for target in statement.targets:
                _collect_target_names(target, out)
        elif isinstance(statement, ast.AnnAssign):
            _collect_target_names(statement.target, out)
        elif isinstance(statement, (ast.For, ast.AsyncFor)):
            _collect_target_names(statement.target, out)
            _collect_module_assigned_names(statement.body, out)
            _collect_module_assigned_names(statement.orelse, out)
        elif isinstance(statement, ast.If):
            _collect_module_assigned_names(statement.body, out)
            _collect_module_assigned_names(statement.orelse, out)
        elif isinstance(statement, ast.While):
            _collect_module_assigned_names(statement.body, out)
            _collect_module_assigned_names(statement.orelse, out)
        elif isinstance(statement, ast.Try):
            _collect_module_assigned_names(statement.body, out)
            for handler in statement.handlers:
                _collect_module_assigned_names(handler.body, out)
            _collect_module_assigned_names(statement.orelse, out)
            _collect_module_assigned_names(statement.finalbody, out)
        elif isinstance(statement, (ast.With, ast.AsyncWith)):
            for item in statement.items:
                if item.optional_vars is not None:
                    _collect_target_names(item.optional_vars, out)
            _collect_module_assigned_names(statement.body, out)


def _collect_global_cell_names(tree: ast.Module) -> set[str]:
    declared_globals: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Global):
            declared_globals.update(node.names)
    if not declared_globals:
        return set()
    return declared_globals


def _function_active_cell_names(function_node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    declared_globals: set[str] = set()
    assigned: set[str] = set()
    arguments = function_node.args
    for argument in [
        *arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs,
    ]:
        assigned.add(argument.arg)
    if arguments.vararg is not None:
        assigned.add(arguments.vararg.arg)
    if arguments.kwarg is not None:
        assigned.add(arguments.kwarg.arg)

    def walk_statements(statements: list[ast.stmt]) -> None:
        for statement in statements:
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(statement, ast.Global):
                declared_globals.update(statement.names)
                continue
            if isinstance(statement, ast.Assign):
                for target in statement.targets:
                    _collect_target_names(target, assigned)
            elif isinstance(statement, ast.AnnAssign):
                _collect_target_names(statement.target, assigned)
            elif isinstance(statement, ast.AugAssign):
                _collect_target_names(statement.target, assigned)
            elif isinstance(statement, (ast.For, ast.AsyncFor)):
                _collect_target_names(statement.target, assigned)
                walk_statements(statement.body)
                walk_statements(statement.orelse)
            elif isinstance(statement, ast.If):
                walk_statements(statement.body)
                walk_statements(statement.orelse)
            elif isinstance(statement, ast.While):
                walk_statements(statement.body)
                walk_statements(statement.orelse)
            elif isinstance(statement, ast.Try):
                walk_statements(statement.body)
                for handler in statement.handlers:
                    walk_statements(handler.body)
                walk_statements(statement.orelse)
                walk_statements(statement.finalbody)
            elif isinstance(statement, (ast.With, ast.AsyncWith)):
                for item in statement.items:
                    if item.optional_vars is not None:
                        _collect_target_names(item.optional_vars, assigned)
                walk_statements(statement.body)

    walk_statements(function_node.body)
    local_assigned = assigned - declared_globals
    return (
        (declared_globals & _CELL_NAMES)
        | (_CELL_NAMES - local_assigned)
        | _LOCAL_CELL_ACTIVE.get(_function_cell_key(function_node), set())
    )


def _collect_scope_block(
    statements: list[ast.stmt],
    bound: set[str],
    nonlocals: set[str],
    globals_declared: set[str],
    nested_functions: list[ast.FunctionDef | ast.AsyncFunctionDef],
    nested_classes: list[ast.ClassDef],
) -> None:
    def collect_expr_bindings(node: ast.AST) -> None:
        for child in ast.walk(node):
            if isinstance(child, ast.NamedExpr) and isinstance(child.target, ast.Name):
                bound.add(child.target.id)
            elif isinstance(child, (ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef,
                                    ast.ClassDef)):
                continue

    def visit_block(block: list[ast.stmt]) -> None:
        for stmt in block:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nested_functions.append(stmt)
                continue
            if isinstance(stmt, ast.ClassDef):
                nested_classes.append(stmt)
                continue
            if isinstance(stmt, ast.Nonlocal):
                nonlocals.update(stmt.names)
                continue
            if isinstance(stmt, ast.Global):
                globals_declared.update(stmt.names)
                continue
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    _collect_target_names(target, bound)
                collect_expr_bindings(stmt.value)
            elif isinstance(stmt, ast.AnnAssign):
                _collect_target_names(stmt.target, bound)
                if stmt.value is not None:
                    collect_expr_bindings(stmt.value)
            elif isinstance(stmt, ast.AugAssign):
                _collect_target_names(stmt.target, bound)
                collect_expr_bindings(stmt.value)
            elif isinstance(stmt, ast.For):
                _collect_target_names(stmt.target, bound)
                collect_expr_bindings(stmt.iter)
                visit_block(stmt.body)
                visit_block(stmt.orelse)
            elif isinstance(stmt, ast.AsyncFor):
                _collect_target_names(stmt.target, bound)
                collect_expr_bindings(stmt.iter)
                visit_block(stmt.body)
                visit_block(stmt.orelse)
            elif isinstance(stmt, ast.While):
                collect_expr_bindings(stmt.test)
                visit_block(stmt.body)
                visit_block(stmt.orelse)
            elif isinstance(stmt, ast.If):
                collect_expr_bindings(stmt.test)
                visit_block(stmt.body)
                visit_block(stmt.orelse)
            elif isinstance(stmt, ast.Try):
                visit_block(stmt.body)
                for handler in stmt.handlers:
                    if handler.name:
                        bound.add(handler.name)
                    visit_block(handler.body)
                visit_block(stmt.orelse)
                visit_block(stmt.finalbody)
            elif isinstance(stmt, (ast.With, ast.AsyncWith)):
                for item in stmt.items:
                    if item.optional_vars is not None:
                        _collect_target_names(item.optional_vars, bound)
                    collect_expr_bindings(item.context_expr)
                visit_block(stmt.body)
            elif isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    bound.add(alias.asname or alias.name.split(".", 1)[0])
            elif isinstance(stmt, ast.ImportFrom):
                for alias in stmt.names:
                    if alias.name != "*":
                        bound.add(alias.asname or alias.name)
            elif isinstance(stmt, ast.Expr):
                collect_expr_bindings(stmt.value)

    visit_block(statements)


def _collect_mutated_captured_names(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> set[str]:
    mutated: set[str] = set()
    mutating_methods = {
        "append", "extend", "insert", "pop", "remove", "sort", "reverse",
        "clear", "add", "discard", "update", "setdefault", "popitem",
    }

    def walk(node_value: ast.AST) -> None:
        if isinstance(node_value, (ast.FunctionDef, ast.AsyncFunctionDef,
                                    ast.ClassDef, ast.Lambda)):
            return
        if isinstance(node_value, ast.Call):
            func = node_value.func
            if (isinstance(func, ast.Attribute)
                    and func.attr in mutating_methods
                    and isinstance(func.value, ast.Name)):
                mutated.add(func.value.id)
        if isinstance(node_value, ast.Assign):
            for target in node_value.targets:
                if (isinstance(target, ast.Subscript)
                        and isinstance(target.value, ast.Name)):
                    mutated.add(target.value.id)
        if (isinstance(node_value, ast.AugAssign)
                and isinstance(node_value.target, ast.Subscript)
                and isinstance(node_value.target.value, ast.Name)):
            mutated.add(node_value.target.value.id)
        if isinstance(node_value, ast.Delete):
            for target in node_value.targets:
                if (isinstance(target, ast.Subscript)
                        and isinstance(target.value, ast.Name)):
                    mutated.add(target.value.id)
        for child in ast.iter_child_nodes(node_value):
            walk(child)

    for stmt in node.body:
        walk(stmt)
    return mutated


def _function_cell_key(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[str, int, int]:
    return (
        getattr(node, "name", ""),
        getattr(node, "lineno", 0),
        getattr(node, "col_offset", 0),
    )


def _analyze_local_nonlocal_cells(tree: ast.Module) -> None:
    _LOCAL_CELL_OWNERS.clear()
    _LOCAL_CELL_ACTIVE.clear()
    infos: dict[int, dict[str, object]] = {}
    node_by_id: dict[int, ast.FunctionDef | ast.AsyncFunctionDef] = {}

    def analyze_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        bound: set[str] = set()
        arguments = node.args
        for argument in [
            *arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs,
        ]:
            bound.add(argument.arg)
        if arguments.vararg is not None:
            bound.add(arguments.vararg.arg)
        if arguments.kwarg is not None:
            bound.add(arguments.kwarg.arg)
        nonlocals: set[str] = set()
        globals_declared: set[str] = set()
        nested_functions: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
        nested_classes: list[ast.ClassDef] = []
        _collect_scope_block(
            node.body, bound, nonlocals, globals_declared,
            nested_functions, nested_classes,
        )
        bound = (bound - nonlocals) - globals_declared
        infos[id(node)] = {
            "bound": bound, "nonlocals": nonlocals,
            "functions": nested_functions, "classes": nested_classes,
        }
        node_by_id[id(node)] = node

    def walk_class(cls: ast.ClassDef) -> None:
        for stmt in cls.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                analyze_function(stmt)
                walk_nested(stmt, [])
            elif isinstance(stmt, ast.ClassDef):
                walk_class(stmt)

    def walk_nested(node: ast.FunctionDef | ast.AsyncFunctionDef,
                    ancestors: list[ast.FunctionDef | ast.AsyncFunctionDef]) -> None:
        info = infos[id(node)]
        stack = [*ancestors, node]
        for name in info["nonlocals"]:
            owner = None
            for ancestor in reversed(ancestors):
                if name in infos[id(ancestor)]["bound"]:
                    owner = ancestor
                    break
            if owner is not None:
                _LOCAL_CELL_OWNERS.setdefault(_function_cell_key(owner), set()).add(name)
            elif not ancestors:
                pass
        bound_names = info["bound"]
        for name in _collect_mutated_captured_names(node):
            if name in bound_names:
                continue
            for ancestor in reversed(ancestors):
                if name in infos[id(ancestor)]["bound"]:
                    _LOCAL_CELL_OWNERS.setdefault(_function_cell_key(ancestor), set()).add(name)
                    break
        for child in info["functions"]:
            analyze_function(child)
            walk_nested(child, stack)
        for cls in info["classes"]:
            for stmt in cls.body:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    analyze_function(stmt)
                    walk_nested(stmt, stack)
                elif isinstance(stmt, ast.ClassDef):
                    for inner in stmt.body:
                        if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            analyze_function(inner)
                            walk_nested(inner, stack)

    # module-level functions and classes
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            analyze_function(stmt)
            walk_nested(stmt, [])
        elif isinstance(stmt, ast.ClassDef):
            for inner in stmt.body:
                if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    analyze_function(inner)
                    walk_nested(inner, [])

    def assign_active(node: ast.FunctionDef | ast.AsyncFunctionDef,
                      inherited: set[str]) -> None:
        info = infos.get(id(node))
        if info is None:
            return
        own = _LOCAL_CELL_OWNERS.get(_function_cell_key(node), set())
        bound = info["bound"]
        nonlocals = info["nonlocals"]
        shadow = bound - own - nonlocals
        active = (inherited | own | nonlocals) - shadow
        _LOCAL_CELL_ACTIVE[_function_cell_key(node)] = active
        for child in info["functions"]:
            assign_active(child, active)
        for cls in info["classes"]:
            for stmt in cls.body:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    assign_active(stmt, active)
                elif isinstance(stmt, ast.ClassDef):
                    for inner in stmt.body:
                        if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            assign_active(inner, active)

    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assign_active(stmt, set())
        elif isinstance(stmt, ast.ClassDef):
            for inner in stmt.body:
                if isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    assign_active(inner, set())


def _nonlocal_cell_init_lines(
    function_node: ast.FunctionDef | ast.AsyncFunctionDef,
    prefix: str,
) -> list[str]:
    owned = sorted(_LOCAL_CELL_OWNERS.get(_function_cell_key(function_node), set()))
    if not owned:
        return []
    parameter_names = {
        argument.arg
        for argument in [
            *function_node.args.posonlyargs,
            *function_node.args.args,
            *function_node.args.kwonlyargs,
        ]
    }
    if function_node.args.vararg is not None:
        parameter_names.add(function_node.args.vararg.arg)
    if function_node.args.kwarg is not None:
        parameter_names.add(function_node.args.kwarg.arg)
    lines: list[str] = []
    for name in owned:
        if name in parameter_names:
            lines.append(f"{prefix}Set {name} to [{name}].")
        else:
            lines.append(f"{prefix}Set {name} to [0].")
    return lines


def _render_name_assignment_lines(
    name: str,
    expression: str,
    prefix: str,
    in_function: bool,
) -> list[str]:
    if not in_function and name in _CELL_NAMES:
        return [f"{prefix}Set {name} to [{expression}]."]
    if in_function and name in _ACTIVE_CELL_NAMES:
        if _has_nesting_hazard(expression) or " " in expression:
            return [
                f"{prefix}Set __ct_cell_value to {expression}.",
                f"{prefix}Call put entry using {name}, 0, and __ct_cell_value.",
            ]
        return [f"{prefix}Call put entry using {name}, 0, and {expression}."]
    return [f"{prefix}Set {name} to {expression}."]


def _is_simple_assignment_target(target: ast.expr) -> bool:
    if isinstance(target, ast.Name):
        return True
    if isinstance(target, ast.Attribute):
        return isinstance(target.value, ast.Name)
    if isinstance(target, ast.Subscript):
        return isinstance(target.value, ast.Name) and not isinstance(target.slice, ast.Slice)
    return False


def _render_simple_target_assignment(
    *,
    target: ast.expr,
    value_text: str,
    prefix: str,
    local_function_signatures: dict[str, LocalFunctionSignature],
    statement: ast.stmt | None = None,
    indent: int = 0,
    in_function: bool = False,
    counter: list[int] | None = None,
) -> list[str] | None:
    if counter is None:
        counter = [0]
    line = getattr(target, "lineno", 0)

    def next_temp() -> str:
        counter[0] += 1
        return f"__ct_target_{line}_{counter[0]}"

    def resolve_base(expr: ast.expr, lines: list[str]) -> str | None:
        if isinstance(expr, ast.Name):
            if (_REBOUND_GLOBALS
                    and expr.id not in {"self", "cls", "super"}
                    and expr.id not in _ASSIGNED_NAMES
                    and expr.id not in _ACTIVE_PARAMETER_NAMES
                    and expr.id not in _FROM_IMPORTS
                    and expr.id not in _MODULE_ALIASES
                    and expr.id not in _IMPORTED_MODULE_NAMES
                    and expr.id not in _CLASS_NAMES
                    and expr.id not in _PROJECT_IMPORTED_CLASS_NAMES
                    and expr.id not in _FUNCTION_NAME_MAP
                    and expr.id not in _BUILTIN_VALUE_HELPERS
                    and expr.id not in _ISINSTANCE_HELPERS
                    and expr.id not in local_function_signatures):
                temp = f"__ct_target_{line}_{counter[0]}"
                counter[0] += 1
                lines.append(
                    f"{prefix}Set {temp} to global variable using "
                    + json.dumps(expr.id)
                    + "."
                )
                return temp
            return expr.id
        if isinstance(expr, ast.Attribute):
            if _imported_module_path(expr) is not None:
                rendered = _render_expression(expr, local_function_signatures)
                if rendered is not None and not _has_nesting_hazard(rendered):
                    temp = next_temp()
                    lines.append(f"{prefix}Set {temp} to {rendered}.")
                    return temp
            base = resolve_base(expr.value, lines)
            if base is None:
                return None
            temp = next_temp()
            lines.append(f"{prefix}Set {temp} to property {expr.attr} on {base}.")
            return temp
        if isinstance(expr, ast.Subscript):
            base = resolve_base(expr.value, lines)
            if base is None:
                return None
            if isinstance(expr.slice, ast.Constant) and isinstance(expr.slice.value, str):
                key = _json_string_literal(expr.slice.value)
                temp = next_temp()
                lines.append(f"{prefix}Set {temp} to {base}[{key}].")
                return temp
            if isinstance(expr.slice, ast.Slice):
                return None
            if statement is not None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=expr.slice, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                index_prelude, rendered_index = lowered
                lines.extend(index_prelude)
            else:
                rendered_index = _render_expression(
                    expr.slice, local_function_signatures
                )
                if rendered_index is None or _has_nesting_hazard(rendered_index):
                    return None
            if _has_nesting_hazard(rendered_index) or " " in rendered_index:
                index_temp = next_temp()
                lines.append(f"{prefix}Set {index_temp} to {rendered_index}.")
                rendered_index = index_temp
            temp = next_temp()
            lines.append(
                f"{prefix}Set {temp} to item at using {base} and {rendered_index}."
            )
            return temp
        if isinstance(expr, ast.Call):
            if statement is not None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=expr, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                call_prelude, call_text = lowered
                lines.extend(call_prelude)
            else:
                call_text = _render_expression(expr, local_function_signatures)
                if call_text is None:
                    return None
            temp = next_temp()
            lines.append(f"{prefix}Set {temp} to {call_text}.")
            return temp
        return None

    if isinstance(target, ast.Name):
        return [f"{prefix}Set {target.id} to {value_text}."]
    if isinstance(target, ast.Attribute):
        if isinstance(target.value, ast.Name):
            module_alias = _MODULE_ALIASES.get(target.value.id)
            if (module_alias is not None
                    and target.value.id not in _ACTIVE_PARAMETER_NAMES):
                return [
                    f"{prefix}Call set module attribute using "
                    + json.dumps(module_alias)
                    + " and "
                    + json.dumps(target.attr)
                    + f" and {value_text}."
                ]
            return [
                f"{prefix}Set property {target.attr} on {target.value.id} to {value_text}."
            ]
        base_lines: list[str] = []
        base = resolve_base(target.value, base_lines)
        if base is None:
            return None
        base_lines.append(
            f"{prefix}Set property {target.attr} on {base} to {value_text}."
        )
        return base_lines
    if isinstance(target, ast.Subscript):
        if not isinstance(target.value, ast.Name):
            base_lines: list[str] = []
            base = resolve_base(target.value, base_lines)
            if base is None:
                return None
            if isinstance(target.slice, ast.Slice):
                if (target.slice.lower is None and target.slice.upper is None
                        and target.slice.step is None):
                    base_lines.append(
                        f"{prefix}Call replace all entries using {base}, {value_text}."
                    )
                    return base_lines
                return None
            if isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str):
                key = _json_string_literal(target.slice.value)
                base_lines.append(
                    f"{prefix}Call put entry using {base}, {key}, and {value_text}."
                )
                return base_lines
            if statement is not None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=target.slice, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                index_prelude, rendered_index = lowered
                base_lines.extend(index_prelude)
            else:
                rendered_index = _render_expression(
                    target.slice, local_function_signatures
                )
                if rendered_index is None or _has_nesting_hazard(rendered_index):
                    return None
            if _has_nesting_hazard(rendered_index) or " " in rendered_index:
                index_temp = next_temp()
                base_lines.append(f"{prefix}Set {index_temp} to {rendered_index}.")
                rendered_index = index_temp
            base_lines.append(
                f"{prefix}Call put entry using {base}, {rendered_index}, and {value_text}."
            )
            return base_lines
        collection_name = target.value.id
        if isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str):
            key = _json_string_literal(target.slice.value)
            if (in_function
                    and collection_name in _MODULE_ASSIGNED_NAMES
                    and collection_name not in _ACTIVE_PARAMETER_NAMES):
                return [
                    f"{prefix}Call map put using {collection_name}, {key}, and {value_text}."
                ]
            return [
                f"{prefix}Set {collection_name} to map put using {collection_name} "
                f"and {key} and {value_text}."
            ]
        rendered_index = _render_expression(target.slice, local_function_signatures)
        if (rendered_index is None
                or _has_nesting_hazard(rendered_index)
                or " " in rendered_index):
            if statement is not None:
                lowered_index = _lower_subscript_index_expression(
                    statement=statement, index_node=target.slice, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=[],
                )
                if lowered_index is None:
                    return None
                index_prelude, rendered_index = lowered_index
            else:
                if rendered_index is None or _has_nesting_hazard(rendered_index):
                    return None
                index_prelude = []
                if " " in rendered_index:
                    index_temp = next_temp()
                    index_prelude.append(f"{prefix}Set {index_temp} to {rendered_index}.")
                    rendered_index = index_temp
        else:
            index_prelude = []
        put_helper = _subscript_put_helper(target.slice)
        if (in_function
                and collection_name in _MODULE_ASSIGNED_NAMES
                and collection_name not in _ACTIVE_PARAMETER_NAMES):
            return [
                *index_prelude,
                f"{prefix}Call {put_helper} using {collection_name}, "
                f"{rendered_index}, and {value_text}.",
            ]
        return [
            *index_prelude,
            f"{prefix}Set {collection_name} to {put_helper} using {collection_name} "
            f"and {rendered_index} and {value_text}.",
        ]
    return None


def _render_for_target_bindings(
    *,
    target: ast.expr,
    value_text: str,
    prefix: str,
    line: int,
    col: int,
    counter: list[int],
    local_function_signatures: dict[str, LocalFunctionSignature],
    statement: ast.stmt | None = None,
    indent: int = 0,
    in_function: bool = False,
) -> list[str] | None:
    def new_temp(kind: str) -> str:
        counter[0] += 1
        return f"__ct_unpack_{line}_{col}_{counter[0]}_{kind}"

    if isinstance(target, ast.Name):
        return [f"{prefix}Set {target.id} to {value_text}."]
    if isinstance(target, (ast.Attribute, ast.Subscript)):
        temp = new_temp("v")
        assigned = _render_simple_target_assignment(
            target=target,
            value_text=temp,
            prefix=prefix,
            local_function_signatures=local_function_signatures,
            statement=statement,
            indent=indent,
            in_function=in_function,
            counter=counter,
        )
        if assigned is None:
            return None
        return [f"{prefix}Set {temp} to {value_text}.", *assigned]
    if isinstance(target, ast.Starred):
        list_temp = new_temp("l")
        nested = _render_for_target_bindings(
            target=target.value,
            value_text=list_temp,
            prefix=prefix,
            line=line,
            col=col,
            counter=counter,
            local_function_signatures=local_function_signatures,
        )
        if nested is None:
            return None
        return [
            f"{prefix}Set {list_temp} to list from using {value_text}.",
            *nested,
        ]
    if isinstance(target, (ast.Tuple, ast.List)):
        container = new_temp("t")
        lines = [f"{prefix}Set {container} to {value_text}."]
        star_index = None
        for index, element in enumerate(target.elts):
            if isinstance(element, ast.Starred):
                if star_index is not None:
                    return None
                star_index = index
        trailing_count = 0
        if star_index is not None:
            trailing_count = len(target.elts) - star_index - 1
        for index, element in enumerate(target.elts):
            if isinstance(element, ast.Starred):
                if trailing_count:
                    end_text = new_temp("e")
                    lines.append(
                        f"{prefix}Set {end_text} to 0 minus {trailing_count}."
                    )
                else:
                    end_text = "nil"
                slice_temp = new_temp("s")
                lines.append(
                    f"{prefix}Set {slice_temp} to slice of using {container} "
                    f"and {index} and {end_text}."
                )
                list_temp = new_temp("l")
                lines.append(
                    f"{prefix}Set {list_temp} to list from using {slice_temp}."
                )
                nested = _render_for_target_bindings(
                    target=element.value,
                    value_text=list_temp,
                    prefix=prefix,
                    line=line,
                    col=col,
                    counter=counter,
                    local_function_signatures=local_function_signatures,
                )
                if nested is None:
                    return None
                lines.extend(nested)
                continue
            if star_index is not None and index > star_index:
                trailing_offset = index - star_index - 1
                negative_index = trailing_count - trailing_offset
                index_text = new_temp("i")
                lines.append(
                    f"{prefix}Set {index_text} to 0 minus {negative_index}."
                )
            else:
                index_text = str(index)
            item_text = f"item at using {container} and {index_text}"
            nested = _render_for_target_bindings(
                target=element,
                value_text=item_text,
                prefix=prefix,
                line=line,
                col=col,
                counter=counter,
                local_function_signatures=local_function_signatures,
                statement=statement,
                indent=indent,
                in_function=in_function,
            )
            if nested is None:
                return None
            lines.extend(nested)
        return lines
    return None

def _block_has_early_exit(node: ast.AST) -> bool:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return False
    if isinstance(node, (ast.Return, ast.Break, ast.Continue)):
        return True
    return any(_block_has_early_exit(child) for child in ast.iter_child_nodes(node))


def _lower_nested_try_finally_with_exits(
    statements: list[ast.stmt],
    counter: list[int],
) -> list[ast.stmt]:
    result: list[ast.stmt] = []
    for statement in statements:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result.append(statement)
            continue
        if (isinstance(statement, ast.Try)
                and statement.finalbody
                and not statement.handlers
                and not statement.orelse
                and (
                    any(_block_has_early_exit(child) for child in statement.body)
                    or any(_block_has_early_exit(child) for child in statement.finalbody)
                )):
            synthetic_handler = ast.ExceptHandler(
                type=ast.Name(id="BaseException", ctx=ast.Load()),
                name=None,
                body=[
                    *copy.deepcopy(statement.finalbody),
                    ast.Raise(exc=None, cause=None),
                ],
            )
            ast.copy_location(synthetic_handler, statement)
            ast.fix_missing_locations(synthetic_handler)
            synthetic_try = ast.Try(
                body=_inject_finally_exits(
                    copy.deepcopy(statement.body),
                    copy.deepcopy(statement.finalbody),
                    counter,
                ),
                handlers=[synthetic_handler],
                orelse=[],
                finalbody=[],
            )
            ast.copy_location(synthetic_try, statement)
            ast.fix_missing_locations(synthetic_try)
            result.append(synthetic_try)
            result.extend(copy.deepcopy(statement.finalbody))
            continue
        for field_name in ("body", "orelse", "finalbody"):
            child_block = getattr(statement, field_name, None)
            if isinstance(child_block, list) and all(
                isinstance(child, ast.stmt) for child in child_block
            ):
                setattr(
                    statement,
                    field_name,
                    _lower_nested_try_finally_with_exits(child_block, counter),
                )
        for handler in getattr(statement, "handlers", []) or []:
            handler.body = _lower_nested_try_finally_with_exits(handler.body, counter)
        result.append(statement)
    return result


def _inject_finally_exits(
    statements: list[ast.stmt],
    final_stmts: list[ast.stmt],
    counter: list[int],
    loop_depth: int = 0,
) -> list[ast.stmt]:
    result: list[ast.stmt] = []
    for statement in statements:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result.append(statement)
            continue
        if isinstance(statement, ast.Return):
            if statement.value is not None:
                counter[0] += 1
                temp_name = f"__ct_fin_ret_{statement.lineno}_{counter[0]}"
                assign = ast.Assign(
                    targets=[ast.Name(id=temp_name, ctx=ast.Store())],
                    value=statement.value,
                )
                ast.copy_location(assign, statement)
                result.append(assign)
                result.extend(copy.deepcopy(final_stmts))
                returned = ast.Return(value=ast.Name(id=temp_name, ctx=ast.Load()))
                ast.copy_location(returned, statement)
                result.append(returned)
            else:
                result.extend(copy.deepcopy(final_stmts))
                result.append(statement)
            continue
        if isinstance(statement, (ast.Break, ast.Continue)):
            if loop_depth == 0:
                result.extend(copy.deepcopy(final_stmts))
            result.append(statement)
            continue
        if isinstance(statement, (ast.For, ast.While)):
            statement.body = _inject_finally_exits(
                statement.body, final_stmts, counter, loop_depth + 1
            )
            if statement.orelse:
                statement.orelse = _inject_finally_exits(
                    statement.orelse, final_stmts, counter, loop_depth + 1
                )
            result.append(statement)
            continue
        if isinstance(statement, ast.Try) and statement.finalbody:
            result.append(statement)
            continue
        for field_name in ("body", "orelse", "finalbody"):
            child_block = getattr(statement, field_name, None)
            if isinstance(child_block, list) and all(
                isinstance(child, ast.stmt) for child in child_block
            ):
                setattr(
                    statement,
                    field_name,
                    _inject_finally_exits(
                        child_block, final_stmts, counter, loop_depth
                    ),
                )
        for handler in getattr(statement, "handlers", []) or []:
            handler.body = _inject_finally_exits(
                handler.body, final_stmts, counter, loop_depth
            )
        result.append(statement)
    return result


def _typing_only_alias_expression(node: ast.expr) -> bool:
    if isinstance(node, ast.Name):
        return node.id in _TYPING_ONLY_NAMES
    if isinstance(node, ast.Attribute):
        return (
            isinstance(node.value, ast.Name)
            and node.value.id in {"typing", "typing_extensions"}
        )
    if isinstance(node, ast.Subscript):
        if (isinstance(node.value, ast.Name)
                and node.value.id in _TYPING_LITERAL_NAMES):
            return False
        if (isinstance(node.value, ast.Name)
                and node.value.id == "Union"
                and node.value.id in _TYPING_ONLY_NAMES
                and isinstance(node.slice, ast.Tuple)
                and node.slice.elts
                and all(
                    isinstance(elt, ast.Name)
                    and (
                        elt.id in _CLASS_NAMES
                        or elt.id in _PROJECT_IMPORTED_CLASS_NAMES
                        or elt.id in _BUILTIN_CLASS_BASES
                    )
                    for elt in node.slice.elts
                )):
            return False
        if (isinstance(node.value, ast.Name)
                and node.value.id in {"tuple", "list", "dict", "set", "frozenset", "type"}):
            return True
        return _typing_only_alias_expression(node.value)
    if isinstance(node, ast.Call):
        return _typing_only_alias_expression(node.func)
    if isinstance(node, ast.BinOp):
        return (
            _typing_only_alias_expression(node.left)
            or _typing_only_alias_expression(node.right)
        )
    return False


def _is_typing_only_alias_statement(statement: ast.stmt) -> bool:
    if isinstance(statement, ast.Assign):
        if not statement.targets or not all(
            isinstance(target, ast.Name) for target in statement.targets
        ):
            return False
        value = statement.value
    elif isinstance(statement, ast.AnnAssign):
        if not isinstance(statement.target, ast.Name) or statement.value is None:
            return False
        value = statement.value
    else:
        return False
    return _typing_only_alias_expression(value)


def _inject_for_else_break_flags(statements: list[ast.stmt], flag_name: str) -> list[ast.stmt]:
    rewritten: list[ast.stmt] = []
    for child in statements:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            rewritten.append(child)
            continue
        if isinstance(child, ast.Break):
            assign = ast.Assign(
                targets=[ast.Name(id=flag_name, ctx=ast.Store())],
                value=ast.Constant(value=False),
            )
            ast.copy_location(assign, child)
            ast.fix_missing_locations(assign)
            rewritten.append(assign)
            rewritten.append(child)
            continue
        if isinstance(child, (ast.For, ast.AsyncFor, ast.While)):
            rewritten.append(child)
            continue
        for field in ("body", "orelse", "finalbody"):
            value = getattr(child, field, None)
            if value and isinstance(value, list) and isinstance(value[0], ast.stmt):
                setattr(child, field, _inject_for_else_break_flags(value, flag_name))
        handlers = getattr(child, "handlers", None)
        if handlers:
            for handler in handlers:
                if handler.body:
                    handler.body = _inject_for_else_break_flags(handler.body, flag_name)
        rewritten.append(child)
    return rewritten


def _hoist_class_body_constructs(tree: ast.Module) -> None:
    hoisted_imports: list[ast.stmt] = []

    def apply_import_mappings(body: list[ast.stmt], mappings: list[dict[str, str]]) -> None:
        if not mappings:
            return
        combined: dict[str, str] = {}
        for mapping in mappings:
            combined.update(mapping)
        for statement in body:
            for child in ast.walk(statement):
                if isinstance(child, ast.Name) and child.id in combined:
                    child.id = combined[child.id]

    def process_class(node: ast.ClassDef) -> list[ast.stmt]:
        before: list[ast.stmt] = []
        new_body: list[ast.stmt] = []
        mappings: list[dict[str, str]] = []
        helper_candidates: list[ast.FunctionDef] = []
        for child in node.body:
            if (isinstance(child, ast.FunctionDef)
                    and not child.decorator_list
                    and child.args.vararg is None
                    and child.args.kwarg is None
                    and not child.args.kwonlyargs
                    and (not child.args.args
                         or child.args.args[0].arg not in {"self", "cls"})):
                helper_candidates.append(child)
        if helper_candidates:
            called_names: set[str] = set()
            for child in node.body:
                if any(child is helper for helper in helper_candidates):
                    continue
                for walk_node in ast.walk(child):
                    if isinstance(walk_node, ast.Name):
                        called_names.add(walk_node.id)
            helper_mapping: dict[str, str] = {}
            for index, helper in enumerate(helper_candidates):
                if helper.name not in called_names:
                    continue
                unique_name = (
                    f"__ct_class_helper_{helper.lineno}_{index}_{helper.name}"
                )
                helper_mapping[helper.name] = unique_name
            if helper_mapping:
                hoisted_helpers: list[ast.FunctionDef] = []
                hoisted_ids: set[int] = set()
                for helper in helper_candidates:
                    if helper.name not in helper_mapping:
                        continue
                    helper.name = helper_mapping[helper.name]
                    before.append(helper)
                    hoisted_helpers.append(helper)
                    hoisted_ids.add(id(helper))
                    for walk_node in ast.walk(helper):
                        if isinstance(walk_node, ast.Name) and walk_node.id in helper_mapping:
                            walk_node.id = helper_mapping[walk_node.id]
                for child in node.body:
                    if id(child) in hoisted_ids:
                        continue
                    for walk_node in ast.walk(child):
                        if isinstance(walk_node, ast.Name) and walk_node.id in helper_mapping:
                            walk_node.id = helper_mapping[walk_node.id]
                node.body = [child for child in node.body if id(child) not in hoisted_ids]
        for child in node.body:
            if isinstance(child, ast.ClassDef):
                before.extend(process_class(child))
                before.append(child)
                alias_assignment = ast.Assign(
                    targets=[ast.Name(id=child.name, ctx=ast.Store())],
                    value=ast.Name(id=child.name, ctx=ast.Load()),
                )
                ast.copy_location(alias_assignment, child)
                ast.fix_missing_locations(alias_assignment)
                new_body.append(alias_assignment)
                continue
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                mapping: dict[str, str] = {}
                new_aliases: list[ast.alias] = []
                for index, alias in enumerate(child.names):
                    if alias.name == "*":
                        new_aliases.append(alias)
                        continue
                    if isinstance(child, ast.Import):
                        original_name = alias.asname or alias.name.split(".")[0]
                    else:
                        original_name = alias.asname or alias.name
                    if original_name in mapping:
                        unique_name = mapping[original_name]
                    else:
                        clean_name = "".join(
                            character if character.isalnum() or character == "_" else "_"
                            for character in original_name
                        ).lstrip("_") or "name"
                        unique_name = (
                            f"__ct_class_import_{child.lineno}_{index}_{clean_name}"
                        )
                        mapping[original_name] = unique_name
                    new_aliases.append(ast.alias(name=alias.name, asname=unique_name))
                child.names = new_aliases
                mappings.append(mapping)
                hoisted_imports.append(child)
                continue
            new_body.append(child)
        node.body = new_body
        apply_import_mappings(node.body, mappings)
        if not node.body:
            node.body.append(ast.Pass())
        return before

    rewritten_top: list[ast.stmt] = []
    for statement in tree.body:
        if isinstance(statement, ast.ClassDef):
            rewritten_top.extend(process_class(statement))
        rewritten_top.append(statement)
    tree.body = [*hoisted_imports, *rewritten_top]


def _render_expression_statement_fallback(
    *,
    statement: ast.stmt,
    expression: ast.expr,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    unsupported: list[UnsupportedPattern],
) -> list[str] | None:
    line = statement.lineno
    col = statement.col_offset
    if (isinstance(expression, (ast.Tuple, ast.List))
            and not any(isinstance(element, ast.Starred) for element in expression.elts)):
        lines: list[str] = []
        for element in expression.elts:
            if isinstance(element, ast.Constant):
                continue
            element_statement = ast.Expr(value=element)
            ast.copy_location(element_statement, statement)
            rendered_element = _render_statement(
                statement=element_statement,
                unsupported=unsupported,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_element is None:
                return None
            lines.extend(rendered_element)
        return lines
    if (isinstance(expression, (ast.ListComp, ast.SetComp, ast.GeneratorExp))
            and len(expression.generators) == 1):
        comprehension_generator = expression.generators[0]
        if (not comprehension_generator.is_async
                and not comprehension_generator.ifs
                and isinstance(comprehension_generator.target, ast.Name)):
            lowered_iterable = _render_expression_with_prelude(
                statement=statement,
                expression=comprehension_generator.iter,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_iterable is None:
                return None
            iterable_prelude, iterable_text = lowered_iterable
            element_statement = ast.Expr(value=expression.elt)
            ast.copy_location(element_statement, statement)
            body_lines = _render_statement(
                statement=element_statement,
                unsupported=unsupported,
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if body_lines is None:
                return None
            if not body_lines:
                body_lines.append(f"{prefix}  Set __ct_noop_{line}_comp to 0.")
            return [
                *iterable_prelude,
                f"{prefix}Repeat for each {comprehension_generator.target.id} in {iterable_text}:",
                *body_lines,
            ]
    if isinstance(expression, ast.IfExp):
        condition_result = _render_condition_with_prelude(
            statement=statement,
            expression=expression.test,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if condition_result is None:
            return None
        condition_prelude, condition = condition_result
        branch_prefix = prefix + "  "
        then_lines: list[str] = []
        else_lines: list[str] = []
        for branch_expression, target in (
            (expression.body, then_lines),
            (expression.orelse, else_lines),
        ):
            branch_statement = ast.Expr(value=branch_expression)
            ast.copy_location(branch_statement, statement)
            rendered_branch = _render_statement(
                statement=branch_statement,
                unsupported=unsupported,
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_branch is None:
                return None
            target.extend(rendered_branch)
        if not then_lines:
            then_lines.append(f"{branch_prefix}Set __ct_noop_{line}_then to 0.")
        if not else_lines:
            else_lines.append(f"{branch_prefix}Set __ct_noop_{line}_else to 0.")
        return [
            *condition_prelude,
            f"{prefix}If {condition}:",
            *then_lines,
            f"{prefix}Otherwise:",
            *else_lines,
        ]
    if isinstance(expression, ast.BoolOp):
        counter = [0]

        def next_temp() -> str:
            counter[0] += 1
            return f"__ct_bool_{line}_{col}_{counter[0]}"

        def render_value(
            value_expression: ast.expr,
            value_prefix: str,
            value_indent: int,
        ) -> tuple[list[str], str] | None:
            if isinstance(value_expression, ast.BoolOp):
                return render_boolop_value(value_expression, value_prefix, value_indent)
            lowered = _render_expression_with_prelude(
                statement=statement,
                expression=value_expression,
                prefix=value_prefix,
                indent=value_indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            value_prelude, value_text = lowered
            temp = next_temp()
            return [*value_prelude, f"{value_prefix}Set {temp} to {value_text}."], temp

        def render_boolop_value(
            boolop: ast.BoolOp,
            boolop_prefix: str,
            boolop_indent: int,
        ) -> tuple[list[str], str] | None:
            is_or = isinstance(boolop.op, ast.Or)
            result_temp = next_temp()
            first_render = render_value(boolop.values[0], boolop_prefix, boolop_indent)
            if first_render is None:
                return None
            first_lines, first_temp = first_render
            lines = [*first_lines, f"{boolop_prefix}Set {result_temp} to {first_temp}."]
            for value_expression in boolop.values[1:]:
                condition_result = _render_condition_with_prelude(
                    statement=statement,
                    expression=ast.Name(id=result_temp, ctx=ast.Load()),
                    prefix=boolop_prefix,
                    indent=boolop_indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if condition_result is None:
                    return None
                condition_prelude, condition = condition_result
                branch_prefix = boolop_prefix + "  "
                next_render = render_value(
                    value_expression, branch_prefix, boolop_indent + 1
                )
                if next_render is None:
                    return None
                next_lines, next_temp_name = next_render
                assigned = f"{branch_prefix}Set {result_temp} to {next_temp_name}."
                noop = f"{branch_prefix}Set __ct_noop_{line}_{counter[0]} to 0."
                if is_or:
                    lines.extend([
                        *condition_prelude,
                        f"{boolop_prefix}If {condition}:",
                        noop,
                        f"{boolop_prefix}Otherwise:",
                        *next_lines,
                        assigned,
                    ])
                else:
                    lines.extend([
                        *condition_prelude,
                        f"{boolop_prefix}If {condition}:",
                        *next_lines,
                        assigned,
                        f"{boolop_prefix}Otherwise:",
                        noop,
                    ])
            return lines, result_temp

        rendered_boolop = render_boolop_value(expression, prefix, indent)
        if rendered_boolop is None:
            return None
        boolop_lines, _ = rendered_boolop
        return boolop_lines
    lowered = _render_expression_with_prelude(
        statement=statement,
        expression=expression,
        prefix=prefix,
        indent=indent,
        in_function=in_function,
        local_function_signatures=local_function_signatures,
    )
    if lowered is None:
        return None
    prelude, text = lowered
    temp = f"__ct_stmt_{line}_{col}"
    return [*prelude, f"{prefix}Set {temp} to {text}."]


def _render_statement(
    *,
    statement: ast.stmt,
    unsupported: list[UnsupportedPattern],
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    global _HANDLER_ERROR_NAME
    prefix = "  " * indent
    if isinstance(statement, (ast.Import, ast.ImportFrom)):
        return []

    if _is_typing_only_alias_statement(statement):
        return []

    if isinstance(statement, ast.Assign):
        if len(statement.targets) == 1 and isinstance(
            statement.targets[0], (ast.Tuple, ast.List)
        ):
            elements = statement.targets[0].elts
            nested_target = any(
                isinstance(element, (ast.Starred, ast.Tuple, ast.List))
                for element in elements
            )
            expression = _render_expression(statement.value, local_function_signatures)
            prelude: list[str] = []
            if expression is None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=statement.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Assignment value is not in the supported Python subset.",
                    )
                    return None
                prelude, expression = lowered
            temp = f"__ct_unpack_{statement.lineno}"
            lines = [*prelude, f"{prefix}Set {temp} to {expression}."]
            if nested_target:
                unpack_lines = _render_for_target_bindings(
                    target=statement.targets[0],
                    value_text=temp,
                    prefix=prefix,
                    line=statement.lineno,
                    col=statement.col_offset,
                    counter=[0],
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    indent=indent,
                    in_function=in_function,
                )
                if unpack_lines is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Only flat tuple/list assignment targets of simple names are supported.",
                    )
                    return None
                lines.extend(unpack_lines)
                return lines
            for index, element in enumerate(elements):
                if isinstance(element, ast.Name):
                    lines.append(
                        f"{prefix}Set {element.id} to item at using {temp} and {index}."
                    )
                    continue
                value_temp = f"__ct_unpack_{statement.lineno}_{index}"
                lines.append(
                    f"{prefix}Set {value_temp} to item at using {temp} and {index}."
                )
                element_lines = _render_simple_target_assignment(
                    target=element,
                    value_text=value_temp,
                    prefix=prefix,
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    indent=indent,
                    in_function=in_function,
                )
                if element_lines is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Only flat tuple/list assignment targets of simple names are supported.",
                    )
                    return None
                lines.extend(element_lines)
            return lines
        if len(statement.targets) == 1 and isinstance(
            statement.targets[0], ast.Attribute
        ) and isinstance(statement.targets[0].value, ast.Name):
            target = statement.targets[0]
            module_target_path = _imported_module_path(target)
            if module_target_path == "sys.argv":
                expression = _render_expression(statement.value, local_function_signatures)
                prelude: list[str] = []
                if expression is None:
                    lowered = _render_expression_with_prelude(
                        statement=statement, expression=statement.value, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Assignment value is not in the supported Python subset.",
                        )
                        return None
                    prelude, expression = lowered
                if _has_nesting_hazard(expression):
                    value_temp = f"__ct_sub_value_{statement.lineno}_{statement.col_offset}"
                    prelude = [*prelude, f"{prefix}Set {value_temp} to {expression}."]
                    expression = value_temp
                return [
                    *prelude,
                    f"{prefix}Call replace program arguments using {expression}.",
                ]
            if module_target_path in {"sys.stdin", "sys.stdout", "sys.stderr"}:
                expression = _render_expression(statement.value, local_function_signatures)
                prelude: list[str] = []
                if expression is None:
                    lowered = _render_expression_with_prelude(
                        statement=statement, expression=statement.value, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Assignment value is not in the supported Python subset.",
                        )
                        return None
                    prelude, expression = lowered
                if _has_nesting_hazard(expression):
                    value_temp = f"__ct_sub_value_{statement.lineno}_{statement.col_offset}"
                    prelude = [*prelude, f"{prefix}Set {value_temp} to {expression}."]
                    expression = value_temp
                stream_name = module_target_path.rsplit(".", 1)[1]
                return [
                    *prelude,
                    f"{prefix}Call set standard stream using {json.dumps(stream_name)} and {expression}.",
                ]
            object_name = target.value.id
            expression = _render_expression(statement.value, local_function_signatures)
            prelude: list[str] = []
            if expression is None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=statement.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Assignment value is not in the supported Python subset.",
                    )
                    return None
                prelude, expression = lowered
            module_alias = _MODULE_ALIASES.get(object_name)
            if (module_alias is not None
                    and object_name not in _ACTIVE_PARAMETER_NAMES):
                return [
                    *prelude,
                    f"{prefix}Call set module attribute using "
                    + json.dumps(module_alias)
                    + " and "
                    + json.dumps(target.attr)
                    + f" and {expression}.",
                ]
            local_import = _FROM_IMPORTS.get(object_name)
            if (local_import is not None
                    and local_import[0].split(".", 1)[0] in _TRANSLATED_MODULES):
                import_temp = (
                    f"__ct_obj_{statement.lineno}_{statement.col_offset}"
                )
                return [
                    *prelude,
                    f"{prefix}Set {import_temp} to module attribute using "
                    + json.dumps(local_import[0])
                    + " and "
                    + json.dumps(local_import[1])
                    + ".",
                    f"{prefix}Set property {target.attr} on {import_temp} to {expression}.",
                ]
            return [
                *prelude,
                f"{prefix}Set property {target.attr} on {object_name} to {expression}.",
            ]
        if len(statement.targets) == 1 and isinstance(
            statement.targets[0], ast.Subscript
        ) and isinstance(statement.targets[0].value, ast.Name):
            target = statement.targets[0]
            collection_name = target.value.id
            expression = _render_expression(statement.value, local_function_signatures)
            prelude: list[str] = []
            if expression is None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=statement.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Assignment value is not in the supported Python subset.",
                    )
                    return None
                prelude, expression = lowered
            if _has_nesting_hazard(expression):
                value_temp = f"__ct_sub_value_{statement.lineno}_{statement.col_offset}"
                prelude = [
                    *prelude,
                    f"{prefix}Set {value_temp} to {expression}.",
                ]
                expression = value_temp
            if collection_name in _ACTIVE_CELL_NAMES and isinstance(
                target.value, ast.Name
            ):
                cell_base = f"__ct_cell_base_{statement.lineno}_{statement.col_offset}"
                cell_lines = [
                    *prelude,
                    f"{prefix}Set {cell_base} to item at using {collection_name} and 0.",
                ]
                if isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str):
                    key = _json_string_literal(target.slice.value)
                    cell_lines.append(
                        f"{prefix}Call put entry using {cell_base}, {key}, and {expression}."
                    )
                    return cell_lines
                lowered_cell_index = _lower_subscript_index_expression(
                    statement=statement, index_node=target.slice, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=cell_lines,
                )
                if lowered_cell_index is None:
                    return None
                cell_lines, rendered_cell_index = lowered_cell_index
                cell_lines.append(
                    f"{prefix}Call put entry using {cell_base}, {rendered_cell_index}, and {expression}."
                )
                return cell_lines
            if _imported_module_path(target.value) == "os.environ":
                rendered_env_key = json.dumps(
                    target.slice.value, ensure_ascii=False
                ) if isinstance(target.slice, ast.Constant) and isinstance(
                    target.slice.value, str
                ) else None
                if rendered_env_key is None:
                    lowered_env = _lower_subscript_index_expression(
                        statement=statement, index_node=target.slice, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=prelude,
                    )
                    if lowered_env is None:
                        return None
                    prelude, rendered_env_key = lowered_env
                return [
                    *prelude,
                    f"{prefix}Call set environment variable using {rendered_env_key} "
                    f"and {expression}.",
                ]
            if isinstance(target.slice, ast.Constant) and isinstance(
                target.slice.value, str
            ):
                key = _json_string_literal(target.slice.value)
                if (in_function
                        and collection_name in _MODULE_ASSIGNED_NAMES
                        and collection_name not in _ACTIVE_PARAMETER_NAMES):
                    return [
                        *prelude,
                        f"{prefix}Call map put using {collection_name}, {key}, and {expression}.",
                    ]
                return [
                    *prelude,
                    f"{prefix}Set {collection_name} to map put using {collection_name} "
                    f"and {key} and {expression}.",
                ]
            if isinstance(target.slice, ast.Slice):
                if (target.slice.lower is None and target.slice.upper is None
                        and target.slice.step is None):
                    return [
                        *prelude,
                        f"{prefix}Call replace all entries using {collection_name}, {expression}.",
                    ]
                slice_bounds: list[str] = []
                for bound_index, bound_node in enumerate((
                    target.slice.lower, target.slice.upper, target.slice.step,
                )):
                    if bound_node is None:
                        slice_bounds.append("nil")
                        continue
                    rendered_bound = _render_expression(
                        bound_node, local_function_signatures
                    )
                    bound_prelude: list[str] = []
                    if rendered_bound is None or _has_nesting_hazard(rendered_bound):
                        lowered_bound = _render_expression_with_prelude(
                            statement=statement, expression=bound_node,
                            prefix=prefix, indent=indent,
                            in_function=in_function,
                            local_function_signatures=local_function_signatures,
                        )
                        if lowered_bound is None:
                            _add_unsupported(
                                unsupported,
                                statement,
                                "Slice assignment targets are not supported in the Scheda subset.",
                            )
                            return None
                        bound_prelude, rendered_bound = lowered_bound
                    if _has_nesting_hazard(rendered_bound) or " " in rendered_bound:
                        bound_temp = (
                            f"__ct_slice_bound_{statement.lineno}_{statement.col_offset}_{bound_index}"
                        )
                        bound_prelude = [
                            *bound_prelude,
                            f"{prefix}Set {bound_temp} to {rendered_bound}.",
                        ]
                        rendered_bound = bound_temp
                    prelude = [*prelude, *bound_prelude]
                    slice_bounds.append(rendered_bound)
                slice_container = collection_name
                if collection_name in _ACTIVE_CELL_NAMES and collection_name in _CELL_NAMES:
                    cell_base_temp = (
                        f"__ct_cell_base_{statement.lineno}_{statement.col_offset}"
                    )
                    prelude = [
                        *prelude,
                        f"{prefix}Set {cell_base_temp} to item at using {collection_name} and 0.",
                    ]
                    slice_container = cell_base_temp
                return [
                    *prelude,
                    f"{prefix}Call set slice entries using {slice_container}, "
                    + ", ".join(slice_bounds)
                    + f", and {expression}.",
                ]
            lowered_index = _lower_subscript_index_expression(
                statement=statement, index_node=target.slice, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=prelude,
            )
            if lowered_index is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Assignment index is not in the supported Python subset.",
                )
                return None
            prelude, rendered_index = lowered_index
            put_helper = _subscript_put_helper(statement.targets[0].slice)
            if (in_function
                    and collection_name in _MODULE_ASSIGNED_NAMES
                    and collection_name not in _ACTIVE_PARAMETER_NAMES):
                return [
                    *prelude,
                    f"{prefix}Call {put_helper} using {collection_name}, "
                    f"{rendered_index}, and {expression}.",
                ]
            return [
                *prelude,
                f"{prefix}Set {collection_name} to {put_helper} using {collection_name} "
                f"and {rendered_index} and {expression}.",
            ]
        if len(statement.targets) > 1:
            expression = _render_expression(statement.value, local_function_signatures)
            prelude: list[str] = []
            if expression is None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=statement.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Assignment value is not in the supported Python subset.",
                    )
                    return None
                prelude, expression = lowered
            temp = f"__ct_unpack_{statement.lineno}"
            lines = [*prelude, f"{prefix}Set {temp} to {expression}."]
            counter = [0]
            for target in statement.targets:
                if isinstance(target, ast.Name):
                    lines.append(f"{prefix}Set {target.id} to {temp}.")
                    continue
                target_lines = _render_simple_target_assignment(
                    target=target,
                    value_text=temp,
                    prefix=prefix,
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    indent=indent,
                    in_function=in_function,
                    counter=counter,
                )
                if target_lines is None:
                    target_lines = _render_for_target_bindings(
                        target=target,
                        value_text=temp,
                        prefix=prefix,
                        line=statement.lineno,
                        col=statement.col_offset,
                        counter=counter,
                        local_function_signatures=local_function_signatures,
                        statement=statement,
                        indent=indent,
                        in_function=in_function,
                    )
                if target_lines is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Multiple assignment targets must all be simple names.",
                    )
                    return None
                lines.extend(target_lines)
            return lines
        if (
            len(statement.targets) == 1
            and isinstance(statement.targets[0], (ast.Attribute, ast.Subscript))
            and not (
                isinstance(statement.targets[0], ast.Attribute)
                and isinstance(statement.targets[0].value, ast.Name)
            )
            and not (
                isinstance(statement.targets[0], ast.Subscript)
                and isinstance(statement.targets[0].value, ast.Name)
            )
        ):
            nested = _render_nested_target_assignment(
                statement=statement, target=statement.targets[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if nested is not None:
                return nested
        if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
            _add_unsupported(
                unsupported,
                statement,
                "Only single-name assignment targets are supported.",
            )
            return None
        name = statement.targets[0].id
        if isinstance(statement.value, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
            comprehension = _render_comprehension_statement(
                statement=statement,
                expression=statement.value,
                target_prefix=f"Set {name} to ",
                suffix=".",
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if comprehension is not None:
                return comprehension
        if isinstance(statement.value, ast.IfExp):
            conditional = _render_ifexp_statement(
                statement=statement,
                target_prefix=f"Set {name} to ",
                suffix=".",
                expression=statement.value,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
                target_name=name,
            )
            if conditional is not None:
                return conditional
        if (
            isinstance(statement.value, ast.Name)
            and statement.value.id == name
            and name in local_function_signatures
        ):
            return _render_name_assignment_lines(
                name,
                f"callback {_scheda_function_name(name)}",
                prefix,
                in_function,
            )
        expression = _render_expression(statement.value, local_function_signatures)
        if expression is None:
            lowered = _render_expression_with_prelude(
                statement=statement, expression=statement.value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is not None:
                prelude, expression = lowered
                return [
                    *prelude,
                    *_render_name_assignment_lines(name, expression, prefix, in_function),
                ]
            _add_unsupported(
                unsupported,
                statement,
                "Assignment value is not in the supported Python subset.",
            )
            return None
        return _render_name_assignment_lines(name, expression, prefix, in_function)

    if isinstance(statement, ast.AnnAssign):
        if not isinstance(statement.target, ast.Name):
            if statement.value is None:
                return []
            rewritten_assign = ast.Assign(
                targets=[statement.target],
                value=statement.value,
            )
            ast.copy_location(rewritten_assign, statement)
            return _render_statement(
                statement=rewritten_assign,
                unsupported=unsupported,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
        if statement.value is None:
            return []
        if isinstance(statement.value, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
            comprehension = _render_comprehension_statement(
                statement=statement,
                expression=statement.value,
                target_prefix=f"Set {statement.target.id} to ",
                suffix=".",
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if comprehension is not None:
                return comprehension
        if isinstance(statement.value, ast.IfExp):
            conditional = _render_ifexp_statement(
                statement=statement,
                target_prefix=f"Set {statement.target.id} to ",
                suffix=".",
                expression=statement.value,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
                target_name=statement.target.id,
            )
            if conditional is not None:
                return conditional
        expression = _render_expression(statement.value, local_function_signatures)
        if expression is None:
            lowered = _render_expression_with_prelude(
                statement=statement, expression=statement.value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is not None:
                prelude, expression = lowered
                return [
                    *prelude,
                    *_render_name_assignment_lines(
                        statement.target.id, expression, prefix, in_function
                    ),
                ]
            _add_unsupported(
                unsupported,
                statement,
                "Annotated assignment value is not in the supported Python subset.",
            )
            return None
        return _render_name_assignment_lines(
            statement.target.id, expression, prefix, in_function
        )

    if isinstance(statement, ast.AugAssign):
        if isinstance(statement.target, ast.Attribute):
            attribute_target = statement.target
            lines: list[str] = []
            base_text = _render_expression(
                attribute_target.value, local_function_signatures
            )
            if base_text is None:
                lowered_base = _render_expression_with_prelude(
                    statement=statement, expression=attribute_target.value,
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_base is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Augmented assignment target is not in the supported Python subset.",
                    )
                    return None
                base_prelude, base_text = lowered_base
                lines.extend(base_prelude)
            if _has_nesting_hazard(base_text):
                base_temp = f"__ct_aug_base_{statement.lineno}_{statement.col_offset}"
                lines.append(f"{prefix}Set {base_temp} to {base_text}.")
                base_text = base_temp
            current_temp = f"__ct_aug_{statement.lineno}_{statement.col_offset}"
            lines.append(
                f"{prefix}Set {current_temp} to property {attribute_target.attr} "
                f"on {base_text}."
            )
            right_text = _render_expression(statement.value, local_function_signatures)
            if right_text is None or _has_nesting_hazard(right_text):
                lowered_right = _render_expression_with_prelude(
                    statement=statement, expression=statement.value,
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_right is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Augmented assignment value is not in the supported Python subset.",
                    )
                    return None
                right_prelude, right_text = lowered_right
                lines.extend(right_prelude)
                if _has_nesting_hazard(right_text):
                    right_temp = f"__ct_aug_right_{statement.lineno}_{statement.col_offset}"
                    lines.append(f"{prefix}Set {right_temp} to {right_text}.")
                    right_text = right_temp
            operator = _augassign_word(statement.op)
            if operator is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Unsupported augmented assignment operator.",
                )
                return None
            if isinstance(statement.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
                lines.append(
                    f"{prefix}Set {current_temp} to {current_temp} {operator} {right_text}."
                )
            else:
                lines.append(
                    f"{prefix}Set {current_temp} to {operator} using "
                    f"{current_temp} and {right_text}."
                )
            lines.append(
                f"{prefix}Set property {attribute_target.attr} on {base_text} "
                f"to {current_temp}."
            )
            return lines
        if isinstance(statement.target, ast.Subscript):
            subscript_target = statement.target
            if isinstance(subscript_target.slice, ast.Slice):
                aug_slice_lines: list[str] = []
                collection_node = subscript_target.value
                if isinstance(collection_node, ast.Name):
                    slice_base_text = collection_node.id
                    if (collection_node.id in _ACTIVE_CELL_NAMES
                            and collection_node.id in _CELL_NAMES):
                        cell_base_temp = (
                            f"__ct_aug_slice_base_{statement.lineno}_{statement.col_offset}"
                        )
                        aug_slice_lines.append(
                            f"{prefix}Set {cell_base_temp} to item at using {collection_node.id} and 0."
                        )
                        slice_base_text = cell_base_temp
                else:
                    lowered_slice_base = _render_expression_with_prelude(
                        statement=statement, expression=collection_node,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_slice_base is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Augmented assignment slice targets are not in the supported Python subset.",
                        )
                        return None
                    slice_base_prelude, slice_base_text = lowered_slice_base
                    aug_slice_lines.extend(slice_base_prelude)
                    if _has_nesting_hazard(slice_base_text) or " " in slice_base_text:
                        slice_base_temp = (
                            f"__ct_aug_slice_base_{statement.lineno}_{statement.col_offset}"
                        )
                        aug_slice_lines.append(
                            f"{prefix}Set {slice_base_temp} to {slice_base_text}."
                        )
                        slice_base_text = slice_base_temp
                slice_bounds: list[str] = []
                for bound_index, bound_node in enumerate((
                    subscript_target.slice.lower,
                    subscript_target.slice.upper,
                    subscript_target.slice.step,
                )):
                    if bound_node is None:
                        slice_bounds.append("nil")
                        continue
                    lowered_bound = _render_expression_with_prelude(
                        statement=statement, expression=bound_node,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_bound is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Augmented assignment slice targets are not in the supported Python subset.",
                        )
                        return None
                    bound_prelude, rendered_bound = lowered_bound
                    aug_slice_lines.extend(bound_prelude)
                    if _has_nesting_hazard(rendered_bound) or " " in rendered_bound:
                        bound_temp = (
                            f"__ct_aug_slice_bound_{statement.lineno}_{statement.col_offset}_{bound_index}"
                        )
                        aug_slice_lines.append(
                            f"{prefix}Set {bound_temp} to {rendered_bound}."
                        )
                        rendered_bound = bound_temp
                    slice_bounds.append(rendered_bound)
                right_text = _render_expression(statement.value, local_function_signatures)
                if right_text is None or _has_nesting_hazard(right_text):
                    lowered_right = _render_expression_with_prelude(
                        statement=statement, expression=statement.value,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_right is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Augmented assignment value is not in the supported Python subset.",
                        )
                        return None
                    right_prelude, right_text = lowered_right
                    aug_slice_lines.extend(right_prelude)
                    if _has_nesting_hazard(right_text) or " " in right_text:
                        right_temp = (
                            f"__ct_aug_slice_right_{statement.lineno}_{statement.col_offset}"
                        )
                        aug_slice_lines.append(
                            f"{prefix}Set {right_temp} to {right_text}."
                        )
                        right_text = right_temp
                augment_symbols = {
                    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
                    ast.FloorDiv: "//", ast.Mod: "%", ast.Pow: "**", ast.MatMult: "@",
                    ast.BitOr: "|", ast.BitAnd: "&", ast.BitXor: "^",
                    ast.LShift: "<<", ast.RShift: ">>",
                }
                augment_symbol = augment_symbols.get(type(statement.op))
                if augment_symbol is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Unsupported augmented assignment operator.",
                    )
                    return None
                current_temp = f"__ct_aug_slice_{statement.lineno}_{statement.col_offset}"
                aug_slice_lines.append(
                    f"{prefix}Set {current_temp} to slice step of using "
                    f"{slice_base_text}, {slice_bounds[0]}, {slice_bounds[1]}, and {slice_bounds[2]}."
                )
                aug_slice_lines.append(
                    f"{prefix}Set {current_temp} to augment value using "
                    f"{json.dumps(augment_symbol)}, {current_temp}, and {right_text}."
                )
                aug_slice_lines.append(
                    f"{prefix}Call set slice entries using {slice_base_text}, "
                    f"{slice_bounds[0]}, {slice_bounds[1]}, {slice_bounds[2]}, and {current_temp}."
                )
                return aug_slice_lines
            subscript_lines: list[str] = []
            subscript_base = _render_expression(
                subscript_target.value, local_function_signatures
            )
            if subscript_base is None:
                lowered_base = _render_expression_with_prelude(
                    statement=statement, expression=subscript_target.value,
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_base is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Augmented assignment target is not in the supported Python subset.",
                    )
                    return None
                base_prelude, subscript_base = lowered_base
                subscript_lines.extend(base_prelude)
            if _has_nesting_hazard(subscript_base):
                base_temp = f"__ct_aug_base_{statement.lineno}_{statement.col_offset}"
                subscript_lines.append(f"{prefix}Set {base_temp} to {subscript_base}.")
                subscript_base = base_temp
            subscript_index = _render_expression(
                subscript_target.slice, local_function_signatures
            )
            if subscript_index is None or _has_nesting_hazard(subscript_index):
                lowered_index = _render_expression_with_prelude(
                    statement=statement, expression=subscript_target.slice,
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_index is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Augmented assignment target is not in the supported Python subset.",
                    )
                    return None
                index_prelude, subscript_index = lowered_index
                subscript_lines.extend(index_prelude)
                if _has_nesting_hazard(subscript_index):
                    index_temp = f"__ct_aug_index_{statement.lineno}_{statement.col_offset}"
                    subscript_lines.append(f"{prefix}Set {index_temp} to {subscript_index}.")
                    subscript_index = index_temp
            if not subscript_index.isidentifier():
                index_temp = f"__ct_aug_index_{statement.lineno}_{statement.col_offset}"
                subscript_lines.append(f"{prefix}Set {index_temp} to {subscript_index}.")
                subscript_index = index_temp
            current_temp = f"__ct_aug_{statement.lineno}_{statement.col_offset}"
            subscript_lines.append(
                f"{prefix}Set {current_temp} to item at using {subscript_base} "
                f"and {subscript_index}."
            )
            right_text = _render_expression(statement.value, local_function_signatures)
            if right_text is None or _has_nesting_hazard(right_text):
                lowered_right = _render_expression_with_prelude(
                    statement=statement, expression=statement.value,
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_right is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Augmented assignment value is not in the supported Python subset.",
                    )
                    return None
                right_prelude, right_text = lowered_right
                subscript_lines.extend(right_prelude)
                if _has_nesting_hazard(right_text):
                    right_temp = f"__ct_aug_right_{statement.lineno}_{statement.col_offset}"
                    subscript_lines.append(f"{prefix}Set {right_temp} to {right_text}.")
                    right_text = right_temp
            operator = _augassign_word(statement.op)
            if operator is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Unsupported augmented assignment operator.",
                )
                return None
            if isinstance(statement.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
                subscript_lines.append(
                    f"{prefix}Set {current_temp} to {current_temp} {operator} {right_text}."
                )
            else:
                subscript_lines.append(
                    f"{prefix}Set {current_temp} to {operator} using "
                    f"{current_temp} and {right_text}."
                )
            subscript_lines.append(
                f"{prefix}Call put entry using {subscript_base}, {subscript_index}, "
                f"and {current_temp}."
            )
            return subscript_lines
        if not isinstance(statement.target, ast.Name):
            _add_unsupported(
                unsupported,
                statement,
                "Augmented assignment target must be a simple name.",
            )
            return None
        right = _render_expression(statement.value, local_function_signatures)
        prelude: list[str] = []
        if right is None:
            lowered = _render_expression_with_prelude(
                statement=statement, expression=statement.value, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Augmented assignment value is not in the supported Python subset.",
                )
                return None
            prelude, right = lowered
        if _has_nesting_hazard(right):
            right_temp = f"__ct_aug_right_{statement.lineno}_{statement.col_offset}"
            prelude.append(f"{prefix}Set {right_temp} to {right}.")
            right = right_temp
        operator = _augassign_word(statement.op)
        if operator is None:
            _add_unsupported(
                unsupported,
                statement,
                "Unsupported augmented assignment operator.",
            )
            return None
        target_name = statement.target.id
        if target_name in _ACTIVE_CELL_NAMES:
            current_temp = f"__ct_aug_{statement.lineno}_{statement.col_offset}"
            cell_lines = [
                *prelude,
                f"{prefix}Set {current_temp} to item at using {target_name} and 0.",
            ]
            if _has_nesting_hazard(right):
                right_temp = f"__ct_aug_right_{statement.lineno}_{statement.col_offset}"
                cell_lines.append(f"{prefix}Set {right_temp} to {right}.")
                right = right_temp
            if isinstance(statement.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
                cell_lines.append(
                    f"{prefix}Set {current_temp} to {current_temp} {operator} {right}."
                )
            else:
                cell_lines.append(
                    f"{prefix}Set {current_temp} to {operator} using "
                    f"{current_temp} and {right}."
                )
            cell_lines.append(
                f"{prefix}Call put entry using {target_name}, 0, and {current_temp}."
            )
            return cell_lines
        if isinstance(statement.op, ast.Add) and isinstance(
            statement.value, (ast.List, ast.Tuple, ast.ListComp)
        ):
            return [
                *prelude,
                f"{prefix}Set {target_name} to list joined using {target_name} and {right}.",
            ]
        if isinstance(statement.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            return [*prelude, f"{prefix}Set {target_name} to {target_name} {operator} {right}."]
        return [
            *prelude,
            f"{prefix}Set {target_name} to {operator} using {target_name} and {right}.",
        ]

    if isinstance(statement, ast.Expr):
        if isinstance(statement.value, ast.Constant):
            return []
        if (isinstance(statement.value, ast.Call)
                and isinstance(statement.value.func, ast.Attribute)
                and statement.value.func.attr in {"insert", "append"}
                and _imported_module_path(statement.value.func.value) == "sys.path"):
            return []
        if (isinstance(statement.value, ast.Call)
                and _is_super_method_call(statement.value)):
            super_lines = _render_super_call_statement(
                statement=statement,
                call=statement.value,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if super_lines is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "super() call is not in the supported Python subset.",
                )
                return None
            return super_lines
        if isinstance(statement.value, ast.Call) and _is_print_call(statement.value):
            print_line = _render_print_statement(
                call=statement.value,
                local_function_signatures=local_function_signatures,
            )
            if print_line is None:
                fallback_lines = _render_print_lines_with_prelude(
                    statement=statement, call=statement.value, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if fallback_lines is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "print(...) arguments/destinations are not in the supported Python subset.",
                    )
                    return None
                return fallback_lines
            return [f"{prefix}{print_line}"]
        if isinstance(statement.value, (ast.Yield, ast.YieldFrom)):
            lowered_yield_statement = _render_expression_with_prelude(
                statement=statement,
                expression=statement.value,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_yield_statement is not None:
                yield_statement_prelude, yield_statement_text = lowered_yield_statement
                return [*yield_statement_prelude, f"{prefix}Call {yield_statement_text}."]
            _add_unsupported(
                unsupported,
                statement,
                "Call expression statement is not in the supported Python subset.",
            )
            return None
        if isinstance(statement.value, ast.Await):
            lowered_await = _render_expression_with_prelude(
                statement=statement,
                expression=statement.value,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_await is not None:
                await_prelude, await_text = lowered_await
                return [*await_prelude, f"{prefix}Call {await_text}."]
            _add_unsupported(
                unsupported,
                statement,
                "Call expression statement is not in the supported Python subset.",
            )
            return None
        if isinstance(statement.value, ast.Call):
            append_call = statement.value
            if (isinstance(append_call.func, ast.Attribute)
                    and append_call.func.attr in {"sort", "reverse"}
                    and isinstance(append_call.func.value, ast.Name)
                    and not append_call.args):
                receiver_name = append_call.func.value.id
                if append_call.func.attr == "reverse":
                    if append_call.keywords:
                        pass
                    else:
                        return [
                            f"{prefix}Set {receiver_name} to reversed items using "
                            f"{receiver_name}."
                        ]
                else:
                    sort_keywords = {
                        keyword.arg: keyword.value
                        for keyword in append_call.keywords
                        if keyword.arg is not None
                    }
                    if set(sort_keywords) <= {"reverse"} and (
                            "reverse" not in sort_keywords
                            or (isinstance(sort_keywords["reverse"], ast.Constant)
                                and isinstance(sort_keywords["reverse"].value, bool))):
                        reverse_sort = (
                            "reverse" in sort_keywords
                            and sort_keywords["reverse"].value is True
                        )
                        sort_helper = (
                            "sorted items descending"
                            if reverse_sort
                            else "sorted items"
                        )
                        return [
                            f"{prefix}Set {receiver_name} to {sort_helper} using "
                            f"{receiver_name}."
                        ]
            if (isinstance(append_call.func, ast.Attribute)
                    and append_call.func.attr == "extend"
                    and not append_call.keywords
                    and len(append_call.args) == 1
                    and isinstance(append_call.func.value, ast.Name)):
                extend_receiver = append_call.func.value.id
                extended_argument = _render_atomic_expression_with_prelude(
                    statement=statement,
                    expression=append_call.args[0],
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if extended_argument is not None:
                    extend_prelude, extend_text = extended_argument
                    if extend_receiver in _ACTIVE_CELL_NAMES:
                        extend_temp = f"__ct_cell_{statement.lineno}_{statement.col_offset}_old"
                        extend_new = f"__ct_cell_{statement.lineno}_{statement.col_offset}_new"
                        return [
                            *extend_prelude,
                            f"{prefix}Set {extend_temp} to item at using {extend_receiver} and 0.",
                            f"{prefix}Set {extend_new} to list joined using {extend_temp} and {extend_text}.",
                            f"{prefix}Call put entry using {extend_receiver}, 0, and {extend_new}.",
                        ]
                    return [
                        *extend_prelude,
                        f"{prefix}Set {extend_receiver} to list joined using "
                        f"{extend_receiver} and {extend_text}.",
                    ]
            if (isinstance(append_call.func, ast.Attribute)
                    and append_call.func.attr == "append"
                    and not append_call.keywords
                    and len(append_call.args) == 1
                    and isinstance(append_call.func.value, ast.Name)):
                receiver_name = append_call.func.value.id
                lowered_argument = _render_atomic_expression_with_prelude(
                    statement=statement,
                    expression=append_call.args[0],
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_argument is not None:
                    argument_prelude, argument_text = lowered_argument
                    if receiver_name in _ACTIVE_CELL_NAMES:
                        append_temp = f"__ct_cell_{statement.lineno}_{statement.col_offset}_old"
                        append_new = f"__ct_cell_{statement.lineno}_{statement.col_offset}_new"
                        return [
                            *argument_prelude,
                            f"{prefix}Set {append_temp} to item at using {receiver_name} and 0.",
                            f"{prefix}Set {append_new} to list with using {append_temp} and {argument_text}.",
                            f"{prefix}Call put entry using {receiver_name}, 0, and {append_new}.",
                        ]
                    return [
                        *argument_prelude,
                        f"{prefix}Set {receiver_name} to list with using "
                        f"{receiver_name} and {argument_text}.",
                    ]
            rendered = _render_expression(statement.value, local_function_signatures)
            if rendered is None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=statement.value, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is not None:
                    prelude, rendered = lowered
                    return [*prelude, f"{prefix}Call {rendered}."]
                fallback_lines = _render_expression_statement_fallback(
                    statement=statement, expression=statement.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    unsupported=unsupported,
                )
                if fallback_lines is not None:
                    return fallback_lines
                _add_unsupported(
                    unsupported,
                    statement,
                    "Call expression statement is not in the supported Python subset.",
                )
                return None
            return [f"{prefix}Call {rendered}."]

        fallback_lines = _render_expression_statement_fallback(
            statement=statement, expression=statement.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
            unsupported=unsupported,
        )
        if fallback_lines is not None:
            return fallback_lines
        _add_unsupported(
            unsupported,
            statement,
            "Only call expression statements are supported.",
        )
        return None

    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
        decorator_lines: list[str] = []
        decorator_setup_lines: list[str] = []
        if statement.decorator_list:
            skip_overload = False
            custom_decorators = []
            for decorator in statement.decorator_list:
                decorator_name = _decorator_target_name(decorator)
                if decorator_name == "overload":
                    skip_overload = True
                    break
                if (decorator_name in _NOOP_FUNCTION_DECORATORS
                        and not isinstance(decorator, ast.Call)):
                    continue
                custom_decorators.append(decorator)
            if skip_overload:
                return []
            for decorator_index, decorator in enumerate(custom_decorators):
                rendered_decorator = _render_decorator_expression(
                    decorator, local_function_signatures
                )
                if rendered_decorator is None:
                    lowered_decorator = _render_expression_with_prelude(
                        statement=statement, expression=decorator, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_decorator is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Function decorators are not supported in transpile subset.",
                        )
                        return None
                    decorator_prelude, rendered_decorator = lowered_decorator
                    decorator_setup_lines.extend(decorator_prelude)
                    if _has_nesting_hazard(rendered_decorator):
                        decorator_temp = (
                            f"__ct_decorator_{statement.lineno}_{decorator_index}"
                        )
                        decorator_setup_lines.append(
                            f"{prefix}Set {decorator_temp} to {rendered_decorator}."
                        )
                        rendered_decorator = decorator_temp
                decorator_lines.append(f"{prefix}Decorate {rendered_decorator}.")
        function_name = _scheda_function_name(statement.name)
        function_keyword = "Async to" if isinstance(statement, ast.AsyncFunctionDef) else "To"
        lines: list[str] = [
            *decorator_setup_lines,
            *decorator_lines,
            f"{prefix}{function_keyword} {function_name}:",
        ]
        for argument in [*statement.args.posonlyargs, *statement.args.args]:
            lines.append(f"{prefix}  expect {argument.arg} as unknown.")
        if statement.args.vararg is not None:
            lines.append(
                f"{prefix}  expect {statement.args.vararg.arg} as iterable[unknown]."
            )
        if statement.args.kwarg is not None:
            lines.append(
                f"{prefix}  expect {statement.args.kwarg.arg} as unknown."
            )
        for argument in statement.args.kwonlyargs:
            lines.append(f"{prefix}  expect {argument.arg} as unknown.")

        body_lines: list[str] = []
        previous_handler_error = _HANDLER_ERROR_NAME
        _HANDLER_ERROR_NAME = None
        previous_path_names = set(_PATH_NAMES)
        local_path_base = set(_PATH_NAMES)
        for argument in [
            *statement.args.posonlyargs, *statement.args.args,
            *statement.args.kwonlyargs,
        ]:
            if _annotation_mentions_path(argument.annotation):
                local_path_base.add(argument.arg)
            else:
                local_path_base.discard(argument.arg)
        if statement.args.vararg is not None:
            local_path_base.discard(statement.args.vararg.arg)
        if statement.args.kwarg is not None:
            local_path_base.discard(statement.args.kwarg.arg)
        local_path_names = _collect_path_names_in_block(statement.body, local_path_base)
        _PATH_NAMES.clear()
        _PATH_NAMES.update(local_path_names)
        previous_cell_context = set(_ACTIVE_CELL_NAMES)
        _ACTIVE_CELL_NAMES.clear()
        _ACTIVE_CELL_NAMES.update(_function_active_cell_names(statement))
        previous_active_parameters = set(_ACTIVE_PARAMETER_NAMES)
        if not in_function:
            _ACTIVE_PARAMETER_NAMES.clear()
        _ACTIVE_PARAMETER_NAMES.update(
            argument.arg
            for argument in [
                *statement.args.posonlyargs,
                *statement.args.args,
                *statement.args.kwonlyargs,
            ]
        )
        if statement.args.vararg is not None:
            _ACTIVE_PARAMETER_NAMES.add(statement.args.vararg.arg)
        if statement.args.kwarg is not None:
            _ACTIVE_PARAMETER_NAMES.add(statement.args.kwarg.arg)
        previous_assigned_names = set(_ACTIVE_ASSIGNED_NAMES)
        _ACTIVE_ASSIGNED_NAMES.update(_collect_scope_assigned_names(statement.body))
        body_lines.extend(
            _nonlocal_cell_init_lines(statement, prefix + "  ")
        )
        try:
            for child in statement.body:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=True,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                body_lines.extend(rendered_child)
        finally:
            _HANDLER_ERROR_NAME = previous_handler_error
            _PATH_NAMES.clear()
            _PATH_NAMES.update(previous_path_names)
            _ACTIVE_CELL_NAMES.clear()
            _ACTIVE_CELL_NAMES.update(previous_cell_context)
            _ACTIVE_PARAMETER_NAMES.clear()
            _ACTIVE_PARAMETER_NAMES.update(previous_active_parameters)
            _ACTIVE_ASSIGNED_NAMES.clear()
            _ACTIVE_ASSIGNED_NAMES.update(previous_assigned_names)
        if not body_lines:
            body_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
        lines.extend(body_lines)
        return lines

    if isinstance(statement, ast.Return):
        if not in_function:
            _add_unsupported(
                unsupported,
                statement,
                "Top-level return is not supported.",
            )
            return None
        if isinstance(statement.value, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
            comprehension = _render_comprehension_statement(
                statement=statement,
                expression=statement.value,
                target_prefix="return ",
                suffix=".",
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if comprehension is not None:
                return comprehension
        if isinstance(statement.value, ast.IfExp):
            conditional = _render_ifexp_statement(
                statement=statement,
                target_prefix="return ",
                suffix=".",
                expression=statement.value,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if conditional is not None:
                return conditional
        if statement.value is None:
            return [f"{prefix}return nil."]
        rendered = _render_expression(statement.value, local_function_signatures)
        if rendered is None:
            lowered = _render_expression_with_prelude(
                statement=statement, expression=statement.value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is not None:
                prelude, rendered = lowered
                return [*prelude, f"{prefix}return {rendered}."]
            _add_unsupported(
                unsupported,
                statement,
                "Return expression is not in the supported Python subset.",
            )
            return None
        return [f"{prefix}return {rendered}."]

    if isinstance(statement, ast.If):
        if isinstance(statement.test, ast.Name) and statement.test.id == "TYPE_CHECKING":
            return []
        if (isinstance(statement.test, ast.Attribute)
                and statement.test.attr == "TYPE_CHECKING"):
            return []
        condition_result = _render_condition_with_prelude(
            statement=statement,
            expression=statement.test,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if condition_result is None:
            _add_unsupported(
                unsupported,
                statement,
                "If condition is not in the supported Python subset.",
            )
            return None
        condition_prelude, condition = condition_result

        lines = [*condition_prelude, f"{prefix}If {condition}:"]
        then_lines: list[str] = []
        for child in statement.body:
            rendered_child = _render_statement(
                statement=child,
                unsupported=unsupported,
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_child is None:
                continue
            then_lines.extend(rendered_child)
        if not then_lines:
            then_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
        lines.extend(then_lines)

        if statement.orelse:
            lines.append(f"{prefix}Otherwise:")
            else_lines: list[str] = []
            for child in statement.orelse:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                else_lines.extend(rendered_child)
            if not else_lines:
                else_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
            lines.extend(else_lines)
        return lines

    if isinstance(statement, (ast.For, ast.AsyncFor)):
        async_for_prefix = "Async repeat" if isinstance(statement, ast.AsyncFor) else "Repeat"
        unpack_target: ast.expr | None = None
        flat_unpack_names: list[str] | None = None
        if isinstance(statement.target, ast.Name):
            loop_target = statement.target.id
        elif (isinstance(statement.target, (ast.Tuple, ast.List))
              and all(isinstance(element, ast.Name)
                      for element in statement.target.elts)):
            flat_unpack_names = [element.id for element in statement.target.elts]
            loop_target = f"__ct_item_{statement.lineno}"
        else:
            unpack_target = statement.target
            loop_target = f"__ct_item_{statement.lineno}_{statement.col_offset}"
        collection = _render_expression(statement.iter, local_function_signatures)
        loop_prelude: list[str] = []
        if collection is None:
            lowered_iter = _render_expression_with_prelude(
                statement=statement, expression=statement.iter, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_iter is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "For-loop iterable is not in the supported Python subset.",
                )
                return None
            loop_prelude, collection = lowered_iter
        if _loop_source_needs_iterate(statement.iter):
            if _has_nesting_hazard(collection):
                iter_temp = f"__ct_iter_{statement.lineno}_{statement.col_offset}"
                loop_prelude.append(f"{prefix}Set {iter_temp} to {collection}.")
                collection = iter_temp
            collection = f"iterate using {collection}"
        for_else_flag: str | None = None
        lines: list[str] = [*loop_prelude]
        if statement.orelse:
            for_else_flag = f"__ct_for_else_{statement.lineno}_{statement.col_offset}"
            lines.append(f"{prefix}Set {for_else_flag} to true.")
            statement.body = _inject_for_else_break_flags(statement.body, for_else_flag)
        lines.append(f"{prefix}{async_for_prefix} for each {loop_target} in {collection}:")
        body_lines: list[str] = []
        if flat_unpack_names is not None:
            for index, name in enumerate(flat_unpack_names):
                body_lines.append(
                    f"{prefix}  Set {name} to item at using {loop_target} and {index}."
                )
        if unpack_target is not None:
            unpack_lines = _render_for_target_bindings(
                target=unpack_target,
                value_text=loop_target,
                prefix=prefix + "  ",
                line=statement.lineno,
                col=statement.col_offset,
                counter=[0],
                local_function_signatures=local_function_signatures,
                statement=statement,
                indent=indent,
                in_function=in_function,
            )
            if unpack_lines is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Only flat tuple/list for-loop targets of simple names are supported.",
                )
                return None
            body_lines.extend(unpack_lines)
        for child in statement.body:
            rendered_child = _render_statement(
                statement=child,
                unsupported=unsupported,
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_child is None:
                continue
            body_lines.extend(rendered_child)
        if not body_lines:
            body_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
        lines.extend(body_lines)
        if statement.orelse:
            if for_else_flag is None:
                return lines
            guard_expression = ast.Compare(
                left=ast.Name(id=for_else_flag, ctx=ast.Load()),
                ops=[ast.Eq()],
                comparators=[ast.Constant(value=True)],
            )
            ast.copy_location(guard_expression, statement)
            ast.fix_missing_locations(guard_expression)
            guard_result = _render_condition_with_prelude(
                statement=statement,
                expression=guard_expression,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if guard_result is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "For-loop else blocks are not supported.",
                )
                return None
            guard_prelude, guard_condition = guard_result
            lines.extend(guard_prelude)
            lines.append(f"{prefix}If {guard_condition}:")
            else_lines: list[str] = []
            for child in statement.orelse:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                else_lines.extend(rendered_child)
            if not else_lines:
                else_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
            lines.extend(else_lines)
        return lines

    if isinstance(statement, ast.While):
        condition = _render_condition(statement.test, local_function_signatures)
        prelude_lines: list[str] = []
        if condition is None:
            lowered_condition = _render_condition_with_prelude(
                statement=statement,
                expression=statement.test,
                prefix=prefix + "  ",
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_condition is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "While condition is not in the supported Python subset.",
                )
                return None
            prelude_lines, condition = lowered_condition
        while_else_flag: str | None = None
        if statement.orelse:
            while_else_flag = f"__ct_while_else_{statement.lineno}_{statement.col_offset}"
            statement.body = _inject_for_else_break_flags(statement.body, while_else_flag)
        wrapped = bool(prelude_lines)
        body_indent = indent + (2 if wrapped else 1)
        body_prefix = prefix + "  " * (body_indent - indent)
        if while_else_flag is not None:
            lines = [f"{prefix}Set {while_else_flag} to true."]
        else:
            lines = []
        if wrapped:
            lines.extend([
                f"{prefix}Repeat while true:",
                *prelude_lines,
                f"{prefix}  If {condition}:",
            ])
        else:
            lines.append(f"{prefix}Repeat while {condition}:")
        body_lines: list[str] = []
        for child in statement.body:
            rendered_child = _render_statement(
                statement=child,
                unsupported=unsupported,
                indent=body_indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_child is None:
                continue
            body_lines.extend(rendered_child)
        if not body_lines:
            body_lines.append(f"{body_prefix}Set __ct_noop_{statement.lineno} to 0.")
        lines.extend(body_lines)
        if wrapped:
            lines.append(f"{prefix}  Otherwise:")
            lines.append(f"{prefix}    break.")
        if statement.orelse and while_else_flag is not None:
            guard_expression = ast.Compare(
                left=ast.Name(id=while_else_flag, ctx=ast.Load()),
                ops=[ast.Eq()],
                comparators=[ast.Constant(value=True)],
            )
            ast.copy_location(guard_expression, statement)
            ast.fix_missing_locations(guard_expression)
            guard_result = _render_condition_with_prelude(
                statement=statement,
                expression=guard_expression,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if guard_result is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "While-loop else blocks are not supported.",
                )
                return None
            guard_prelude, guard_condition = guard_result
            lines.extend(guard_prelude)
            lines.append(f"{prefix}If {guard_condition}:")
            else_lines: list[str] = []
            for child in statement.orelse:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                else_lines.extend(rendered_child)
            if not else_lines:
                else_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
            lines.extend(else_lines)
        return lines

    if isinstance(statement, ast.Try):
        if not statement.handlers and statement.finalbody:
            if statement.orelse:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Try-else blocks are not supported in the Scheda subset.",
                )
                return None
            def _nested_finally_has_exit(node: ast.AST) -> bool:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    return False
                if isinstance(node, ast.Try) and node.finalbody:
                    return any(
                        _block_has_early_exit(child) for child in node.body
                    ) or any(
                        _block_has_early_exit(child) for child in node.finalbody
                    )
                return any(_nested_finally_has_exit(child) for child in ast.iter_child_nodes(node))

            try_final_body: list[str] = []
            finally_exit_counter = [0]
            prepared_try_body = _lower_nested_try_finally_with_exits(
                copy.deepcopy(statement.body), finally_exit_counter
            )
            transformed_try_body = _inject_finally_exits(
                prepared_try_body, statement.finalbody, finally_exit_counter
            )
            for child in transformed_try_body:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                try_final_body.extend(rendered_child)
            if not try_final_body:
                try_final_body.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
            final_body_lines: list[str] = []
            for child in statement.finalbody:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                final_body_lines.extend(rendered_child)
            handler_final_lines = [
                "  " + line if line else line for line in final_body_lines
            ]
            handler_name = f"__ct_finally_{statement.lineno}"
            message_temp = f"__ct_fin_msg_{statement.lineno}"
            raise_temp = f"__ct_fin_raise_{statement.lineno}"
            lines = [f"{prefix}Try:", *try_final_body]
            lines.append(f"{prefix}Otherwise with {handler_name}:")
            lines.extend(handler_final_lines)
            lines.append(
                f"{prefix}  Set {message_temp} to text of using {handler_name}."
            )
            lines.append(
                f"{prefix}  Set {raise_temp} to halt using {message_temp}."
            )
            lines.extend(final_body_lines)
            return lines
        if statement.finalbody and statement.handlers:
            synthetic_inner = ast.Try(
                body=_inject_finally_exits(
                    copy.deepcopy(statement.body), statement.finalbody, [0]
                ),
                handlers=copy.deepcopy(statement.handlers),
                orelse=(
                    _inject_finally_exits(
                        copy.deepcopy(statement.orelse), statement.finalbody, [0]
                    )
                    if statement.orelse else []
                ),
                finalbody=[],
            )
            ast.copy_location(synthetic_inner, statement)
            for handler_copy in synthetic_inner.handlers:
                handler_copy.body = _inject_finally_exits(
                    handler_copy.body, statement.finalbody, [0]
                )
            ast.fix_missing_locations(synthetic_inner)
            inner_lines = _render_statement(
                statement=synthetic_inner,
                unsupported=unsupported,
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if inner_lines is None:
                return None
            final_body_lines: list[str] = []
            for child in statement.finalbody:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                final_body_lines.extend(rendered_child)
            handler_final_lines = [
                "  " + line if line else line for line in final_body_lines
            ]
            handler_name = f"__ct_finally_{statement.lineno}"
            message_temp = f"__ct_fin_msg_{statement.lineno}"
            raise_temp = f"__ct_fin_raise_{statement.lineno}"
            lines = [f"{prefix}Try:", *inner_lines]
            lines.append(f"{prefix}Otherwise with {handler_name}:")
            lines.extend(handler_final_lines)
            lines.append(
                f"{prefix}  Set {message_temp} to text of using {handler_name}."
            )
            lines.append(
                f"{prefix}  Set {raise_temp} to halt using {message_temp}."
            )
            lines.extend(final_body_lines)
            return lines
        if len(statement.handlers) > 1:
            try_else_flag = (
                f"__ct_try_else_{statement.lineno}" if statement.orelse else None
            )
            lines: list[str] = []
            if try_else_flag:
                lines.append(f"{prefix}Set {try_else_flag} to false.")
            prelude_lines: list[str] = []
            handler_specs: list[
                tuple[str | None, str | None, list[str]]
            ] = []
            for handler_index, handler in enumerate(statement.handlers):
                type_text: str | None = None
                if handler.type is not None:
                    rendered_type = _render_exception_type_expression(
                        handler.type,
                        prefix,
                        local_function_signatures,
                        f"__ct_exc_type_{statement.lineno}_{handler_index}",
                        statement=statement,
                        indent=indent,
                        in_function=in_function,
                    )
                    if rendered_type is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Only simple exception type names are supported in except handlers.",
                        )
                        return None
                    type_prelude, type_text = rendered_type
                    prelude_lines.extend(type_prelude)
                handler_binding = handler.name
                if handler_binding is None and any(
                    isinstance(bare_candidate, ast.Raise)
                    and bare_candidate.exc is None
                    for handler_child in handler.body
                    for bare_candidate in ast.walk(handler_child)
                ):
                    handler_binding = f"__ct_handler_{handler.lineno}"
                handler_lines: list[str] = []
                previous_handler_error = _HANDLER_ERROR_NAME
                _HANDLER_ERROR_NAME = handler_binding
                try:
                    for child in handler.body:
                        rendered_child = _render_statement(
                            statement=child,
                            unsupported=unsupported,
                            indent=indent + 1,
                            in_function=in_function,
                            local_function_signatures=local_function_signatures,
                        )
                        if rendered_child is None:
                            continue
                        handler_lines.extend(rendered_child)
                finally:
                    _HANDLER_ERROR_NAME = previous_handler_error
                if not handler_lines:
                    handler_lines.append(
                        f"{prefix}  Set __ct_noop_{handler.lineno} to 0."
                    )
                handler_specs.append(
                    (type_text, handler_binding, handler_lines)
                )
            lines.extend(prelude_lines)
            try_lines: list[str] = []
            for child in statement.body:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                try_lines.extend(rendered_child)
            if not try_lines:
                try_lines.append(
                    f"{prefix}  Set __ct_noop_{statement.lineno} to 0."
                )
            if try_else_flag:
                try_lines.append(f"{prefix}  Set {try_else_flag} to true.")
            lines.append(f"{prefix}Try:")
            lines.extend(try_lines)
            for type_text, handler_binding, handler_lines in handler_specs:
                if type_text is None:
                    if handler_binding:
                        lines.append(
                            f"{prefix}Otherwise with {handler_binding}:"
                        )
                    else:
                        lines.append(f"{prefix}Otherwise:")
                else:
                    header = f"{prefix}Otherwise on {type_text}"
                    if handler_binding:
                        header += f" with {handler_binding}"
                    lines.append(header + ":")
                lines.extend(handler_lines)
            if try_else_flag:
                lines.append(
                    f"{prefix}If check any using [{try_else_flag}]:"
                )
                else_lines: list[str] = []
                for child in statement.orelse:
                    rendered_child = _render_statement(
                        statement=child,
                        unsupported=unsupported,
                        indent=indent + 1,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if rendered_child is None:
                        continue
                    else_lines.extend(rendered_child)
                if not else_lines:
                    else_lines.append(
                        f"{prefix}  Set __ct_noop_{statement.lineno}_else to 0."
                    )
                lines.extend(else_lines)
            return lines
        if len(statement.handlers) != 1:
            _add_unsupported(
                unsupported,
                statement,
                "Try must have exactly one except handler for Scheda Otherwise.",
            )
            return None
        if statement.finalbody:
            _add_unsupported(
                unsupported,
                statement,
                "Try-finally blocks are not supported in the Scheda subset.",
            )
            return None
        handler = statement.handlers[0]
        handler_comment: str | None = None
        if handler.type is not None:
            type_name = _exception_type_label(handler.type)
            if type_name is None:
                try:
                    type_name = ast.unparse(handler.type)
                except Exception:
                    type_name = "dynamic exception type"
                if not type_name:
                    type_name = "dynamic exception type"
            if type_name not in {"Exception", "BaseException"}:
                handler_comment = (
                    f"{prefix}# Scheda Try catches any error; handler type {type_name} "
                    "is not enforced."
                )
        try_else_flag: str | None = (
            f"__ct_try_else_{statement.lineno}" if statement.orelse else None
        )
        lines = ([handler_comment] if handler_comment is not None else []) + (
            [f"{prefix}Set {try_else_flag} to false."] if try_else_flag else []
        ) + [f"{prefix}Try:"]
        try_lines: list[str] = []
        for child in statement.body:
            rendered_child = _render_statement(
                statement=child,
                unsupported=unsupported,
                indent=indent + 1,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_child is None:
                continue
            try_lines.extend(rendered_child)
        if not try_lines:
            try_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
        if try_else_flag:
            try_lines.append(f"{prefix}  Set {try_else_flag} to true.")
        lines.extend(try_lines)
        handler_binding = handler.name
        if handler_binding is None and any(
            isinstance(bare_candidate, ast.Raise) and bare_candidate.exc is None
            for handler_child in handler.body
            for bare_candidate in ast.walk(handler_child)
        ):
            handler_binding = f"__ct_handler_{handler.lineno}"
        if handler_binding:
            lines.append(f"{prefix}Otherwise with {handler_binding}:")
        else:
            lines.append(f"{prefix}Otherwise:")
        handler_lines: list[str] = []
        previous_handler_error = _HANDLER_ERROR_NAME
        _HANDLER_ERROR_NAME = handler_binding
        try:
            for child in handler.body:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                handler_lines.extend(rendered_child)
        finally:
            _HANDLER_ERROR_NAME = previous_handler_error
        if not handler_lines:
            handler_lines.append(f"{prefix}  Set __ct_noop_{handler.lineno} to 0.")
        lines.extend(handler_lines)
        if try_else_flag:
            lines.append(f"{prefix}If check any using [{try_else_flag}]:")
            else_lines: list[str] = []
            for child in statement.orelse:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                else_lines.extend(rendered_child)
            if not else_lines:
                else_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno}_else to 0.")
            lines.extend(else_lines)
        return lines

    if isinstance(statement, (ast.With, ast.AsyncWith)):
        async_with = isinstance(statement, ast.AsyncWith)
        if not statement.items:
            _add_unsupported(
                unsupported,
                statement,
                "With must have at least one context item.",
            )
            return None
        first_item = statement.items[0]
        if (not async_with
                and len(statement.items) == 1
                and first_item.optional_vars is None
                and isinstance(first_item.context_expr, ast.Call)
                and _module_call_parts(first_item.context_expr) == ("contextlib", "suppress")):
            suppress_call = first_item.context_expr
            suppress_labels: list[str] = []
            for suppress_argument in suppress_call.args:
                if isinstance(suppress_argument, ast.Starred):
                    suppress_labels.append(
                        "*" + getattr(suppress_argument.value, "id", "errors")
                    )
                    continue
                suppress_label = _exception_type_label(suppress_argument)
                if suppress_label is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "With context expression is not in the supported Python subset.",
                    )
                    return None
                suppress_labels.append(suppress_label)
            if not suppress_labels and not suppress_call.args:
                suppress_labels.append("nothing")
            if suppress_call.keywords:
                _add_unsupported(
                    unsupported,
                    statement,
                    "With context expression is not in the supported Python subset.",
                )
                return None
            suppress_comment = (
                f"{prefix}# Scheda Try catches any error; suppressed types "
                f"{', '.join(suppress_labels)} are not enforced."
            )
            suppress_lines: list[str] = [suppress_comment, f"{prefix}Try:"]
            suppress_body: list[str] = []
            for child in statement.body:
                rendered_child = _render_statement(
                    statement=child,
                    unsupported=unsupported,
                    indent=indent + 1,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_child is None:
                    continue
                suppress_body.extend(rendered_child)
            if not suppress_body:
                suppress_body.append(f"{prefix}  Set __ct_noop_{statement.lineno} to 0.")
            suppress_lines.extend(suppress_body)
            suppress_lines.append(f"{prefix}Otherwise:")
            suppress_lines.append(f"{prefix}  Set __ct_noop_{statement.lineno}_caught to 0.")
            return suppress_lines
        if (not async_with
                and len(statement.items) == 1
                and isinstance(first_item.optional_vars, ast.Name)
                and isinstance(first_item.context_expr, ast.Call)
                and _module_call_parts(first_item.context_expr) == ("os", "scandir")
                and len(first_item.context_expr.args) == 1
                and not first_item.context_expr.keywords
                and not isinstance(first_item.context_expr.args[0], ast.Starred)):
            lowered_scandir = _render_expression_with_prelude(
                statement=statement,
                expression=first_item.context_expr.args[0],
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_scandir is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "With context expression is not in the supported Python subset.",
                )
                return None
            scandir_prelude, scandir_path = lowered_scandir
            scandir_lines: list[str] = [*scandir_prelude]
            if _has_nesting_hazard(scandir_path):
                scandir_temp = f"__ct_scandir_{statement.lineno}"
                scandir_lines.append(f"{prefix}Set {scandir_temp} to {scandir_path}.")
                scandir_path = scandir_temp
            scandir_lines.append(
                f"{prefix}Set {first_item.optional_vars.id} to scan directory using {scandir_path}."
            )
            for scandir_child in statement.body:
                rendered_scandir_child = _render_statement(
                    statement=scandir_child,
                    unsupported=unsupported,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_scandir_child is not None:
                    scandir_lines.extend(rendered_scandir_child)
            return scandir_lines
        lines: list[str] = []
        nested_indent = indent
        with_unpack_targets: list[tuple[ast.expr, str]] = []
        for index, item in enumerate(statement.items):
            manager_lines: list[str] = []
            manager = _render_expression(item.context_expr, local_function_signatures)
            if manager is None:
                lowered_manager = _render_expression_with_prelude(
                    statement=statement, expression=item.context_expr,
                    prefix='  ' * nested_indent, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_manager is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "With context expression is not in the supported Python subset.",
                    )
                    return None
                manager_lines, manager = lowered_manager
            if manager is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "With context expression is not in the supported Python subset.",
                )
                return None
            if item.optional_vars is None:
                binding = f"__ct_with_{statement.lineno}_{index}"
            elif isinstance(item.optional_vars, ast.Name):
                binding = item.optional_vars.id
            else:
                binding = f"__ct_with_{statement.lineno}_{index}"
                with_unpack_targets.append((item.optional_vars, binding))
            lines.extend(manager_lines)
            with_keyword = "Async with" if async_with else "With"
            lines.append(f"{'  ' * nested_indent}{with_keyword} {manager} as {binding}:")
            nested_indent += 1
        body_lines: list[str] = []
        for unpack_index, (unpack_target, unpack_binding) in enumerate(with_unpack_targets):
            unpack_lines = _render_for_target_bindings(
                target=unpack_target,
                value_text=unpack_binding,
                prefix="  " * nested_indent,
                line=statement.lineno,
                col=statement.col_offset + unpack_index,
                counter=[0],
                local_function_signatures=local_function_signatures,
            )
            if unpack_lines is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "With context item must bind a simple name.",
                )
                return None
            body_lines.extend(unpack_lines)
        for child in statement.body:
            rendered_child = _render_statement(
                statement=child,
                unsupported=unsupported,
                indent=nested_indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if rendered_child is None:
                continue
            body_lines.extend(rendered_child)
        if not body_lines:
            body_lines.append(f"{'  ' * nested_indent}Set __ct_noop_{statement.lineno} to 0.")
        lines.extend(body_lines)
        return lines

    if isinstance(statement, ast.Assert):
        condition_result = _render_condition_with_prelude(
            statement=statement,
            expression=statement.test,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if condition_result is None:
            _add_unsupported(
                unsupported,
                statement,
                "Assert condition is not in the supported Python subset.",
            )
            return None
        condition_prelude, condition = condition_result
        temp = f"__ct_assert_ok_{statement.lineno}"
        if statement.msg is None:
            message = '"assertion failed"'
            return [
                *condition_prelude,
                f"{prefix}If {condition}:",
                f"{prefix}  Set {temp} to true.",
                f"{prefix}Otherwise:",
                f"{prefix}  Set {temp} to halt using {message}.",
            ]
        if isinstance(statement.msg, ast.Constant) and isinstance(statement.msg.value, str):
            message = _json_string_literal(statement.msg.value)
            return [
                *condition_prelude,
                f"{prefix}If {condition}:",
                f"{prefix}  Set {temp} to true.",
                f"{prefix}Otherwise:",
                f"{prefix}  Set {temp} to halt using {message}.",
            ]
        fail_pad = prefix + "  "
        message_temp = f"__ct_assert_msg_{statement.lineno}"
        lowered_message = _render_expression_with_prelude(
            statement=statement, expression=statement.msg, prefix=fail_pad,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_message is not None:
            message_prelude, message_text = lowered_message
            fail_lines = [
                *message_prelude,
                f"{fail_pad}Set {message_temp} to {message_text}.",
                f"{fail_pad}Set {temp} to halt using {message_temp}.",
            ]
        else:
            direct_message = _render_expression(statement.msg, local_function_signatures)
            if direct_message is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Assert message must be a string literal.",
                )
                return None
            fail_lines = [f"{fail_pad}Set {temp} to halt using {direct_message}."]
        return [
            *condition_prelude,
            f"{prefix}If {condition}:",
            f"{prefix}  Set {temp} to true.",
            f"{prefix}Otherwise:",
            *fail_lines,
        ]

    if isinstance(statement, ast.Pass):
        return []

    if isinstance(statement, ast.Nonlocal):
        if (statement.names
                and all(name in _ACTIVE_CELL_NAMES for name in statement.names)):
            return []
        _add_unsupported(
            unsupported,
            statement,
            "Unsupported statement type: Nonlocal.",
        )
        return None

    if isinstance(statement, ast.Global):
        if statement.names and all(name in _CELL_NAMES for name in statement.names):
            return []
        _add_unsupported(
            unsupported,
            statement,
            "Unsupported statement type: Global.",
        )
        return None

    if isinstance(statement, ast.Raise):
        cause_lines: list[str] = []
        if statement.cause is not None:
            cause_lines.append(
                f"{prefix}# Raise cause is not carried by Scheda; the message is kept."
            )
        if statement.exc is None:
            handler_error = _HANDLER_ERROR_NAME
            temp = f"__ct_raise_{statement.lineno}"
            if handler_error is None:
                return [
                    *cause_lines,
                    f"{prefix}Set {temp} to reraise current error.",
                ]
            message_temp = f"__ct_raise_msg_{statement.lineno}"
            return [
                *cause_lines,
                f"{prefix}Set {message_temp} to text of using {handler_error}.",
                f"{prefix}Set {temp} to halt using {message_temp}.",
            ]
        exc = statement.exc
        if isinstance(exc, ast.Name):
            temp = f"__ct_raise_{statement.lineno}"
            if exc.id == "StopAsyncIteration":
                return [
                    *cause_lines,
                    f"{prefix}Set {temp} to stop async iteration.",
                ]
            if exc.id in _BUILTIN_EXCEPTION_BASES:
                return [
                    *cause_lines,
                    f"{prefix}Set {temp} to halt using {json.dumps(exc.id)}.",
                ]
            message_temp = f"__ct_raise_msg_{statement.lineno}"
            return [
                *cause_lines,
                f"{prefix}Set {message_temp} to text of using {exc.id}.",
                f"{prefix}Set {temp} to halt using {message_temp}.",
            ]
        if (isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name)
                and not exc.keywords and exc.func.id == "SystemExit"
                and len(exc.args) <= 1):
            temp = f"__ct_raise_{statement.lineno}"
            if not exc.args:
                return [
                    *cause_lines,
                    f"{prefix}Set {temp} to exit with value using nil.",
                ]
            exit_value = _render_expression(exc.args[0], local_function_signatures)
            if exit_value is not None and not _has_nesting_hazard(exit_value):
                if exit_value.isidentifier():
                    exit_value_temp = f"__ct_arg_{statement.lineno}_0"
                    return [
                        *cause_lines,
                        f"{prefix}Set {exit_value_temp} to {exit_value}.",
                        f"{prefix}Set {temp} to exit with value using {exit_value_temp}.",
                    ]
                return [
                    *cause_lines,
                    f"{prefix}Set {temp} to exit with value using {exit_value}.",
                ]
            lowered_exit = _render_expression_with_prelude(
                statement=statement, expression=exc.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_exit is None:
                _add_unsupported(
                    unsupported,
                    statement,
                    "Raise message is not in the supported Python subset.",
                )
                return None
            exit_prelude, exit_text = lowered_exit
            if _has_nesting_hazard(exit_text):
                exit_value_temp = f"__ct_arg_{statement.lineno}_0"
                return [
                    *cause_lines,
                    *exit_prelude,
                    f"{prefix}Set {exit_value_temp} to {exit_text}.",
                    f"{prefix}Set {temp} to exit with value using {exit_value_temp}.",
                ]
            return [
                *cause_lines,
                *exit_prelude,
                f"{prefix}Set {temp} to exit with value using {exit_text}.",
            ]
        if (isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name)
                and not exc.keywords
                and len(exc.args) > 1
                and (exc.func.id in _MULTI_ARG_EXCEPTION_NAMES
                     or exc.func.id.endswith(("Error", "Exception", "Warning"))
                     or exc.func.id in _CLASS_NAMES
                     or exc.func.id in _PROJECT_IMPORTED_CLASS_NAMES)):
            rendered_exception_args: list[str] = []
            for exception_argument in exc.args:
                if isinstance(exception_argument, ast.Starred):
                    rendered_exception_args = []
                    break
                rendered_exception_argument = _render_expression(
                    exception_argument, local_function_signatures
                )
                if (rendered_exception_argument is None
                        or _has_nesting_hazard(rendered_exception_argument)):
                    rendered_exception_args = []
                    break
                rendered_exception_args.append(rendered_exception_argument)
            if rendered_exception_args:
                temp = f"__ct_raise_{statement.lineno}"
                message_temp = f"__ct_raise_msg_{statement.lineno}"
                return [
                    *cause_lines,
                    f"{prefix}Set {message_temp} to exception arguments text using "
                    f"[{', '.join(rendered_exception_args)}].",
                    f"{prefix}Set {temp} to halt using {message_temp}.",
                ]
        if (isinstance(exc, ast.Call) and isinstance(exc.func, ast.Attribute)
                and not exc.keywords
                and _module_call_parts(exc) is not None
                and not any(isinstance(argument, ast.Starred)
                            for argument in exc.args)):
            module_exception_temp = f"__ct_raise_{statement.lineno}"
            if not exc.args:
                return [
                    *cause_lines,
                    f"{prefix}Set {module_exception_temp} to halt using \"\".",
                ]
            if len(exc.args) == 1:
                module_message = _render_expression(
                    exc.args[0], local_function_signatures
                )
                if module_message is not None and not _has_nesting_hazard(module_message):
                    return [
                        *cause_lines,
                        f"{prefix}Set {module_exception_temp} to halt using {module_message}.",
                    ]
                lowered_module_message = _render_expression_with_prelude(
                    statement=statement, expression=exc.args[0], prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_module_message is not None:
                    module_message_prelude, module_message_text = lowered_module_message
                    module_message_temp = f"__ct_raise_msg_{statement.lineno}"
                    return [
                        *cause_lines,
                        *module_message_prelude,
                        f"{prefix}Set {module_message_temp} to {module_message_text}.",
                        f"{prefix}Set {module_exception_temp} to halt using {module_message_temp}.",
                    ]
            else:
                rendered_module_args: list[str] = []
                module_args_ok = True
                for module_argument in exc.args:
                    rendered_module_argument = _render_expression(
                        module_argument, local_function_signatures
                    )
                    if (rendered_module_argument is None
                            or _has_nesting_hazard(rendered_module_argument)):
                        module_args_ok = False
                        break
                    rendered_module_args.append(rendered_module_argument)
                if module_args_ok:
                    module_message_temp = f"__ct_raise_msg_{statement.lineno}"
                    return [
                        *cause_lines,
                        f"{prefix}Set {module_message_temp} to exception arguments text using "
                        f"[{', '.join(rendered_module_args)}].",
                        f"{prefix}Set {module_exception_temp} to halt using {module_message_temp}.",
                    ]
        if (isinstance(exc, (ast.Subscript, ast.Attribute, ast.Call))
                and not (isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name))):
            lowered_exception = _render_expression_with_prelude(
                statement=statement, expression=exc, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_exception is not None:
                exception_prelude, exception_text = lowered_exception
                exception_temp = f"__ct_raise_value_{statement.lineno}"
                exception_message_temp = f"__ct_raise_msg_{statement.lineno}"
                exception_raise_temp = f"__ct_raise_{statement.lineno}"
                exception_lines: list[str] = [*cause_lines, *exception_prelude]
                if _has_nesting_hazard(exception_text):
                    exception_lines.append(
                        f"{prefix}Set {exception_temp} to {exception_text}."
                    )
                    exception_text = exception_temp
                exception_lines.append(
                    f"{prefix}Set {exception_message_temp} to text of using {exception_text}."
                )
                exception_lines.append(
                    f"{prefix}Set {exception_raise_temp} to halt using {exception_message_temp}."
                )
                return exception_lines
        if (isinstance(exc, ast.Call)
                and isinstance(exc.func, ast.Name)
                and exc.func.id not in {"SystemExit", "KeyboardInterrupt", "GeneratorExit"}
                and (exc.keywords or any(isinstance(argument, ast.Starred) for argument in exc.args))):
            keyword_raise_lines: list[str] = [*cause_lines]
            has_starred_raise_args = any(
                isinstance(argument, ast.Starred) for argument in exc.args
            )
            if has_starred_raise_args:
                raise_args_temp = f"__ct_raise_args_{statement.lineno}"
                keyword_raise_lines.append(f"{prefix}Set {raise_args_temp} to [].")
                for raise_index, raise_argument in enumerate(exc.args):
                    starred_raise = isinstance(raise_argument, ast.Starred)
                    raise_expression = (
                        raise_argument.value if starred_raise else raise_argument
                    )
                    lowered_raise_argument = _render_expression_with_prelude(
                        statement=statement, expression=raise_expression, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_raise_argument is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Raise message is not in the supported Python subset.",
                        )
                        return None
                    raise_prelude, raise_text = lowered_raise_argument
                    keyword_raise_lines.extend(raise_prelude)
                    raise_temp = f"__ct_raise_arg_{statement.lineno}_{raise_index}"
                    keyword_raise_lines.append(
                        f"{prefix}Set {raise_temp} to {raise_text}."
                    )
                    if starred_raise:
                        star_list_temp = f"__ct_raise_star_{statement.lineno}_{raise_index}"
                        keyword_raise_lines.append(
                            f"{prefix}Set {star_list_temp} to list from using {raise_temp}."
                        )
                        keyword_raise_lines.append(
                            f"{prefix}Set {raise_args_temp} to list joined using "
                            f"{raise_args_temp} and {star_list_temp}."
                        )
                    else:
                        keyword_raise_lines.append(
                            f"{prefix}Set {raise_args_temp} to list joined using "
                            f"{raise_args_temp} and [{raise_temp}]."
                        )
                if exc.keywords:
                    raise_options = _render_prelude_options_map(
                        statement=statement,
                        keywords=exc.keywords,
                        prefix=prefix,
                        indent=indent,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=keyword_raise_lines,
                        line=statement.lineno,
                        col=statement.col_offset,
                        temp_prefix="raisekw",
                    )
                    if raise_options is None:
                        _add_unsupported(
                            unsupported,
                            statement,
                            "Raise message is not in the supported Python subset.",
                        )
                        return None
                    keyword_raise_lines.append(
                        f"{prefix}Set {raise_args_temp} to list joined using "
                        f"{raise_args_temp} and [{raise_options}]."
                    )
                raise_message_temp = f"__ct_raise_msg_{statement.lineno}"
                raise_temp_final = f"__ct_raise_{statement.lineno}"
                keyword_raise_lines.append(
                    f"{prefix}Set {raise_message_temp} to exception arguments text using "
                    f"{raise_args_temp}."
                )
                keyword_raise_lines.append(
                    f"{prefix}Set {raise_temp_final} to halt using {raise_message_temp}."
                )
                return keyword_raise_lines
            rendered_keyword_raise_args: list[str] = []
            for raise_index, raise_argument in enumerate(exc.args):
                lowered_raise_argument = _render_expression_with_prelude(
                    statement=statement, expression=raise_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_raise_argument is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Raise message is not in the supported Python subset.",
                    )
                    return None
                raise_prelude, raise_text = lowered_raise_argument
                keyword_raise_lines.extend(raise_prelude)
                if _has_nesting_hazard(raise_text):
                    raise_temp = f"__ct_raise_arg_{statement.lineno}_{raise_index}"
                    keyword_raise_lines.append(
                        f"{prefix}Set {raise_temp} to {raise_text}."
                    )
                    raise_text = raise_temp
                rendered_keyword_raise_args.append(raise_text)
            if exc.keywords:
                raise_options = _render_prelude_options_map(
                    statement=statement,
                    keywords=exc.keywords,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=keyword_raise_lines,
                    line=statement.lineno,
                    col=statement.col_offset,
                    temp_prefix="raisekw",
                )
                if raise_options is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Raise message is not in the supported Python subset.",
                    )
                    return None
                rendered_keyword_raise_args.append(raise_options)
            raise_message_temp = f"__ct_raise_msg_{statement.lineno}"
            raise_temp_final = f"__ct_raise_{statement.lineno}"
            keyword_raise_lines.append(
                f"{prefix}Set {raise_message_temp} to exception arguments text using "
                f"[{', '.join(rendered_keyword_raise_args)}]."
            )
            keyword_raise_lines.append(
                f"{prefix}Set {raise_temp_final} to halt using {raise_message_temp}."
            )
            return keyword_raise_lines
        if not (
            isinstance(exc, ast.Call)
            and isinstance(exc.func, ast.Name)
            and exc.func.id not in {"SystemExit", "KeyboardInterrupt", "GeneratorExit"}
            and not exc.keywords
        ):
            lowered_raise_expression = _render_expression_with_prelude(
                statement=statement, expression=exc, prefix=prefix, indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_raise_expression is not None:
                raise_prelude, raise_value_text = lowered_raise_expression
                raise_value_temp = f"__ct_raise_value_{statement.lineno}"
                raise_expression_temp = f"__ct_raise_{statement.lineno}"
                expression_raise_lines: list[str] = [*cause_lines, *raise_prelude]
                if _has_nesting_hazard(raise_value_text) or " " in raise_value_text:
                    expression_raise_lines.append(
                        f"{prefix}Set {raise_value_temp} to {raise_value_text}."
                    )
                    raise_value_text = raise_value_temp
                expression_raise_lines.append(
                    f"{prefix}Set {raise_expression_temp} to raise error value using {raise_value_text}."
                )
                return expression_raise_lines
            _add_unsupported(
                unsupported,
                statement,
                "Raise supports exception calls with at most one message argument only.",
            )
            return None
        if len(exc.args) > 1:
            multi_raise_lines: list[str] = [*cause_lines]
            rendered_raise_arguments: list[str] = []
            for raise_index, raise_argument in enumerate(exc.args):
                lowered_raise_argument = _render_expression_with_prelude(
                    statement=statement, expression=raise_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_raise_argument is None:
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Raise message is not in the supported Python subset.",
                    )
                    return None
                raise_prelude, raise_text = lowered_raise_argument
                multi_raise_lines.extend(raise_prelude)
                raise_temp = f"__ct_raise_arg_{statement.lineno}_{raise_index}"
                multi_raise_lines.append(
                    f"{prefix}Set {raise_temp} to {raise_text}."
                )
                rendered_raise_arguments.append(raise_temp)
            multi_message_temp = f"__ct_raise_msg_{statement.lineno}"
            multi_temp = f"__ct_raise_{statement.lineno}"
            multi_raise_lines.append(
                f"{prefix}Set {multi_message_temp} to exception arguments text using ["
                + ", ".join(rendered_raise_arguments)
                + "]."
            )
            multi_raise_lines.append(
                f"{prefix}Set {multi_temp} to halt using {multi_message_temp}."
            )
            return multi_raise_lines
        temp = f"__ct_raise_{statement.lineno}"
        if not exc.args:
            return [
                *cause_lines,
                f"{prefix}Set {temp} to halt using {json.dumps(exc.func.id)}.",
            ]
        message = _render_expression(exc.args[0], local_function_signatures)
        if message is not None and not _has_nesting_hazard(message):
            return [*cause_lines, f"{prefix}Set {temp} to halt using {message}."]
        lowered = _render_expression_with_prelude(
            statement=statement, expression=exc.args[0], prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            _add_unsupported(
                unsupported,
                statement,
                "Raise message is not in the supported Python subset.",
            )
            return None
        message_prelude, message_text = lowered
        message_temp = f"__ct_raise_msg_{statement.lineno}"
        return [
            *cause_lines,
            *message_prelude,
            f"{prefix}Set {message_temp} to {message_text}.",
            f"{prefix}Set {temp} to halt using {message_temp}.",
        ]

    if isinstance(statement, ast.Break):
        return [f"{prefix}break."]

    if isinstance(statement, ast.Continue):
        return [f"{prefix}continue."]

    if isinstance(statement, ast.Delete):
        delete_lines: list[str] = []
        delete_supported = bool(statement.targets)

        def _render_delete_expression(node: ast.expr, tag: str) -> tuple[list[str], str] | None:
            rendered = _render_expression(node, local_function_signatures)
            prelude: list[str] = []
            if rendered is None or _has_nesting_hazard(rendered):
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=node, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                prelude, rendered = lowered
            if _has_nesting_hazard(rendered) or " " in rendered:
                temp = f"__ct_del_{tag}_{statement.lineno}_{node.col_offset}"
                prelude = [*prelude, f"{prefix}Set {temp} to {rendered}."]
                rendered = temp
            return prelude, rendered

        for delete_target in statement.targets:
            if isinstance(delete_target, ast.Name):
                delete_lines.extend(
                    _render_name_assignment_lines(
                        delete_target.id, "nil", prefix, in_function
                    )
                )
                continue
            if isinstance(delete_target, ast.Attribute):
                rendered_object = _render_delete_expression(
                    delete_target.value, "attrbase"
                )
                if rendered_object is None:
                    delete_supported = False
                    break
                object_prelude, object_text = rendered_object
                delete_lines.extend(object_prelude)
                delete_lines.append(
                    f"{prefix}Call delete attribute using {object_text}, "
                    f"{_json_string_literal(delete_target.attr)}."
                )
                continue
            if (isinstance(delete_target, ast.Subscript)
                    and isinstance(delete_target.slice, ast.Slice)):
                rendered_base = _render_delete_expression(
                    delete_target.value, "slicebase"
                )
                if rendered_base is None:
                    delete_supported = False
                    break
                base_prelude, base_text = rendered_base
                delete_lines.extend(base_prelude)
                bounds: list[str] = []
                for bound_name, bound_node in (
                    ("start", delete_target.slice.lower),
                    ("stop", delete_target.slice.upper),
                    ("step", delete_target.slice.step),
                ):
                    if bound_node is None:
                        bounds.append("nil")
                        continue
                    rendered_bound = _render_delete_expression(
                        bound_node, f"slice_{bound_name}"
                    )
                    if rendered_bound is None:
                        delete_supported = False
                        break
                    bound_prelude, bound_text = rendered_bound
                    delete_lines.extend(bound_prelude)
                    bounds.append(bound_text)
                if not delete_supported or len(bounds) != 3:
                    break
                new_temp = f"__ct_del_new_{statement.lineno}_{delete_target.col_offset}"
                delete_lines.append(
                    f"{prefix}Set {new_temp} to remove slice using {base_text} "
                    f"and {bounds[0]} and {bounds[1]} and {bounds[2]}."
                )
                base_target = delete_target.value
                if isinstance(base_target, ast.Name):
                    delete_lines.extend(
                        _render_name_assignment_lines(
                            base_target.id, new_temp, prefix, in_function
                        )
                    )
                else:
                    assigned = _render_simple_target_assignment(
                        target=base_target,
                        value_text=new_temp,
                        prefix=prefix,
                        local_function_signatures=local_function_signatures,
                    )
                    if assigned is None:
                        delete_supported = False
                        break
                    delete_lines.extend(assigned)
                continue
            if isinstance(delete_target, ast.Subscript):
                rendered_base = _render_delete_expression(
                    delete_target.value, "base"
                )
                if rendered_base is None:
                    delete_supported = False
                    break
                base_prelude, delete_base = rendered_base
                delete_lines.extend(base_prelude)
                rendered_index = _render_delete_expression(
                    delete_target.slice, "index"
                )
                if rendered_index is None:
                    delete_supported = False
                    break
                index_prelude, delete_index = rendered_index
                delete_lines.extend(index_prelude)
                delete_lines.append(
                    f"{prefix}Call remove entry using {delete_base}, {delete_index}."
                )
                continue
            delete_supported = False
            break
        if not delete_supported:
            _add_unsupported(
                unsupported,
                statement,
                "Unsupported statement type: Delete.",
            )
            return None
        return delete_lines

    if isinstance(statement, ast.ClassDef):
        previous_handler_error = _HANDLER_ERROR_NAME
        _HANDLER_ERROR_NAME = None
        try:
            return _render_class_statement(
                statement=statement,
                unsupported=unsupported,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
        finally:
            _HANDLER_ERROR_NAME = previous_handler_error

    _add_unsupported(
        unsupported,
        statement,
        f"Unsupported statement type: {statement.__class__.__name__}.",
    )
    return None


def _fold_numeric_expression(node: ast.expr) -> int | float | None:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        return None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _fold_numeric_expression(node.operand)
        if value is None:
            return None
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp):
        left = _fold_numeric_expression(node.left)
        right = _fold_numeric_expression(node.right)
        if left is None or right is None:
            return None
        try:
            if isinstance(node.op, ast.Add):
                result = left + right
            elif isinstance(node.op, ast.Sub):
                result = left - right
            elif isinstance(node.op, ast.Mult):
                result = left * right
            elif isinstance(node.op, ast.Div):
                result = left / right
            elif isinstance(node.op, ast.FloorDiv):
                result = left // right
            elif isinstance(node.op, ast.Mod):
                result = left % right
            elif isinstance(node.op, ast.Pow):
                if abs(right) > 100:
                    return None
                result = left ** right
            elif isinstance(node.op, ast.BitAnd):
                result = int(left) & int(right)
            elif isinstance(node.op, ast.BitOr):
                result = int(left) | int(right)
            elif isinstance(node.op, ast.BitXor):
                result = int(left) ^ int(right)
            elif isinstance(node.op, ast.LShift):
                if int(right) > 64:
                    return None
                result = int(left) << int(right)
            elif isinstance(node.op, ast.RShift):
                result = int(left) >> int(right)
            else:
                return None
        except Exception:
            return None
        if isinstance(result, complex):
            return None
        return result
    return None


def _format_numeric_constant(value: int | float) -> str:
    if isinstance(value, int):
        return str(value)
    rendered_float = repr(value)
    if "e" in rendered_float or "E" in rendered_float:
        rendered_float = format(value, ".17f").rstrip("0")
        if rendered_float.endswith("."):
            rendered_float += "0"
    return rendered_float


def _substitute_class_field_defaults(
    expression: ast.expr,
    class_defaults: dict[str, ast.expr],
) -> ast.expr:
    if not class_defaults:
        return expression

    class _Substituter(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.expr:
            if isinstance(node.ctx, ast.Load) and node.id in class_defaults:
                return copy.deepcopy(class_defaults[node.id])
            return node

    substituted = _Substituter().visit(copy.deepcopy(expression))
    ast.fix_missing_locations(substituted)
    return substituted


def _render_expression(
    expression: ast.expr | None,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if expression is None:
        return None
    if isinstance(expression, ast.Await):
        inner = _render_expression(expression.value, local_function_signatures)
        if inner is not None and not _has_nesting_hazard(inner) and not _has_binary_word_operator(inner):
            return f"await value {inner}"
        return None
    if isinstance(expression, ast.Yield):
        if expression.value is None:
            return "yield nothing"
        inner = _render_expression(expression.value, local_function_signatures)
        if inner is not None and not _has_nesting_hazard(inner) and not _has_binary_word_operator(inner):
            return f"yield value {inner}"
        return None
    if isinstance(expression, ast.YieldFrom):
        inner = _render_expression(expression.value, local_function_signatures)
        if inner is not None and not _has_nesting_hazard(inner) and not _has_binary_word_operator(inner):
            return f"yield all from {inner}"
        return None
    if isinstance(expression, ast.Lambda):
        arguments = expression.args
        if (arguments.vararg is not None or arguments.kwarg is not None
                or arguments.kwonlyargs or arguments.defaults
                or arguments.posonlyargs):
            return None
        parameter_names = [argument.arg for argument in arguments.args]
        parameter_set = set(parameter_names)
        allowed = (
            parameter_set
            | set(local_function_signatures)
            | _MODULE_LEVEL_NAMES
            | {"str", "len", "list", "dict", "set"}
        )
        for node in ast.walk(expression.body):
            if isinstance(node, ast.Name) and node.id not in allowed:
                return None
        body = _render_expression(expression.body, local_function_signatures)
        body_prelude: list[str] = []
        if body is None:
            dummy_statement = ast.Expr(value=expression.body)
            ast.copy_location(dummy_statement, expression)
            lowered_lambda_body = _render_expression_with_prelude(
                statement=dummy_statement,
                expression=expression.body,
                prefix="  ",
                indent=1,
                in_function=True,
                local_function_signatures=local_function_signatures,
            )
            if lowered_lambda_body is None:
                return None
            body_prelude, body = lowered_lambda_body
        name = _next_lambda_name()
        helper_lines = [f"To {name}:"]
        for parameter_name in parameter_names:
            helper_lines.append(f"  expect {parameter_name} as unknown.")
        helper_lines.extend(body_prelude)
        helper_lines.append(f"  return {body}.")
        _LAMBDA_HELPERS.extend(helper_lines)
        return f"callback {name}"

    if isinstance(expression, ast.Constant):
        if isinstance(expression.value, (bytes, bytearray)):
            hex_text = bytes(expression.value).hex()
            return f'bytes from hex using "{hex_text}"'
        if isinstance(expression.value, str):
            return _json_string_literal(expression.value)
        if isinstance(expression.value, bool):
            return "true" if expression.value else "false"
        if isinstance(expression.value, int):
            return str(expression.value)
        if isinstance(expression.value, float):
            rendered_float = repr(expression.value)
            if "e" in rendered_float or "E" in rendered_float:
                rendered_float = format(expression.value, ".17f").rstrip("0")
                if rendered_float.endswith("."):
                    rendered_float += "0"
            return rendered_float
        if expression.value is None or expression.value is Ellipsis:
            return "nil"
        return None

    if isinstance(expression, ast.Name):
        if expression.id in _CLASS_NAMES:
            return "class value using " + json.dumps(expression.id)
        if expression.id in _PROJECT_IMPORTED_CLASS_NAMES:
            return "class value using " + json.dumps(expression.id)
        if (expression.id in _BUILTIN_EXCEPTION_BASES
                and expression.id not in _ASSIGNED_NAMES
                and expression.id not in _PARAMETER_NAMES):
            return "class value using " + json.dumps(expression.id)
        if expression.id == "TYPE_CHECKING":
            return "false"
        if expression.id == "NotImplemented":
            return "not implemented"
        if expression.id == "Ellipsis":
            return "ellipsis value"
        if expression.id == "__doc__":
            return "module documentation"
        if expression.id == "__package__":
            return "nil"
        if expression.id in _RUNTIME_ISINSTANCE_TYPES:
            runtime_name = _RUNTIME_ISINSTANCE_TYPES[expression.id]
            if "." in runtime_name:
                runtime_module, runtime_attribute = runtime_name.rsplit(".", 1)
                return (
                    "module attribute using "
                    + json.dumps(runtime_module)
                    + " and "
                    + json.dumps(runtime_attribute)
                )
            return "class value using " + json.dumps(runtime_name)
        if expression.id in _TYPING_ONLY_NAMES or expression.id in _TYPING_CAST_NAMES:
            if (expression.id in {"Any", "Union", "IO", "TextIO", "BinaryIO"}
                    and expression.id in _TYPING_ONLY_NAMES):
                return 'module attribute using "typing" and ' + json.dumps(expression.id)
            return None
        if expression.id == "__name__":
            return "modulename"
        if expression.id == "__file__":
            return "module file path"
        if (expression.id in _MODULE_ALIASES
                and _MODULE_ALIASES[expression.id] == "datetime"):
            return 'module attribute using "datetime" and "datetime"'
        if expression.id in _FROM_IMPORTS:
            from_module, from_attribute = _FROM_IMPORTS[expression.id]
            if from_module == "errno":
                return f"error code using {json.dumps(from_attribute)}"
            value_target = _MODULE_VALUE_TARGETS.get(_FROM_IMPORTS[expression.id])
            if value_target is not None:
                return value_target
            if _FROM_IMPORTS[expression.id] in _PATH_CLASS_KEYS:
                return _path_callback_reference()
            if from_module.split(".", 1)[0] in _TRANSLATED_MODULES:
                return (
                    "module attribute using "
                    + json.dumps(from_module)
                    + " and "
                    + json.dumps(from_attribute)
                )
        if (expression.id in _BUILTIN_VALUE_HELPERS
                and expression.id not in _ASSIGNED_NAMES):
            return _builtin_callback_reference(expression.id)
        if (expression.id in local_function_signatures
                and expression.id not in _ASSIGNED_NAMES
                and expression.id not in _ACTIVE_PARAMETER_NAMES):
            return f"callback {_scheda_function_name(expression.id)}"
        if (expression.id not in _ACTIVE_PARAMETER_NAMES
                and _is_project_imported_function_name(expression.id)):
            return f"callback {_scheda_function_name(expression.id)}"
        if expression.id in _ACTIVE_CELL_NAMES:
            return f"item at using {expression.id} and 0"
        if (expression.id in _IMPORTED_MODULE_BINDINGS
                and expression.id not in _ACTIVE_PARAMETER_NAMES):
            return "import module using " + json.dumps(expression.id)
        if (_REBOUND_GLOBALS
                and expression.id not in {"self", "cls", "super"}
                and expression.id not in _ASSIGNED_NAMES
                and expression.id not in _ACTIVE_PARAMETER_NAMES
                and expression.id not in _FROM_IMPORTS
                and expression.id not in _MODULE_ALIASES
                and expression.id not in _IMPORTED_MODULE_NAMES
                and expression.id not in _CLASS_NAMES
                and expression.id not in _PROJECT_IMPORTED_CLASS_NAMES
                and expression.id not in _FUNCTION_NAME_MAP
                and expression.id not in _BUILTIN_VALUE_HELPERS
                and expression.id not in _ISINSTANCE_HELPERS
                and expression.id not in local_function_signatures):
            return "global variable using " + json.dumps(expression.id)
        return expression.id

    if isinstance(expression, ast.Attribute):
        if (isinstance(expression.value, ast.Name)
                and expression.value.id == "self"
                and expression.attr in _RENDERING_CLASS_METHODS):
            return (
                "bound method using self and "
                + json.dumps(expression.attr)
            )
        if (isinstance(expression.value, ast.Name)
                and expression.value.id in _RECEIVER_CLASS_TYPES):
            receiver_class = _RECEIVER_CLASS_TYPES[expression.value.id]
            receiver_class_methods = _CLASS_METHOD_SIGNATURES.get(receiver_class, {})
            if expression.attr in receiver_class_methods:
                return (
                    "bound method using " + expression.value.id + " and "
                    + json.dumps(expression.attr)
                )
        if (isinstance(expression.value, ast.Name)
                and expression.value.id == "self"
                and expression.attr not in _RENDERING_CLASS_FIELDS
                and expression.attr not in _RENDERING_CLASS_METHODS):
            return (
                "read attribute using self and "
                + json.dumps(expression.attr)
            )
        type_attribute = _type_attribute_parts(expression)
        if type_attribute is not None:
            helper, type_argument = type_attribute
            rendered_type_argument = _render_expression(
                type_argument, local_function_signatures
            )
            if (rendered_type_argument is not None
                    and not _has_nesting_hazard(rendered_type_argument)):
                return f"{helper} using {rendered_type_argument}"
            return None
        module_path = _imported_module_path(expression)
        if module_path is not None:
            module_path_parts = module_path.rsplit(".", 1)
            if len(module_path_parts) == 2:
                if module_path_parts[0] == "errno" and "." not in module_path_parts[1]:
                    return f"error code using {json.dumps(module_path_parts[1])}"
                value_target = _MODULE_VALUE_TARGETS.get(
                    (module_path_parts[0], module_path_parts[1])
                )
                if value_target is not None:
                    return value_target
                if (module_path_parts[0], module_path_parts[1]) in _PATH_CLASS_KEYS:
                    return _path_callback_reference()
                if module_path_parts[0].split(".", 1)[0] in _TRANSLATED_MODULES:
                    return (
                        "module attribute using "
                        + json.dumps(module_path_parts[0])
                        + " and "
                        + json.dumps(module_path_parts[1])
                    )
        if _path_like_expression(expression.value):
            path_attribute_helper = _PATH_ATTRIBUTE_HELPERS.get(expression.attr)
            if path_attribute_helper is None:
                return None
            rendered_path = _render_expression(
                expression.value, local_function_signatures
            )
            if rendered_path is None or _has_nesting_hazard(rendered_path):
                return None
            return f"{path_attribute_helper} using {rendered_path}"
        dotted_parts = _dotted_name_parts(expression)
        if (dotted_parts is not None and len(dotted_parts) >= 2
                and dotted_parts[0] in _TRANSLATED_MODULES
                and dotted_parts[0] not in _ASSIGNED_NAMES
                and dotted_parts[0] not in _PARAMETER_NAMES):
            return (
                "module attribute using "
                + json.dumps(".".join(dotted_parts[:-1]))
                + " and "
                + json.dumps(dotted_parts[-1])
            )
        if (isinstance(expression.value, ast.Name)
                and expression.value.id == "self"
                and expression.attr not in _RENDERING_CLASS_FIELDS
                and expression.attr not in _RENDERING_CLASS_METHODS):
            return (
                "read attribute using self and "
                + json.dumps(expression.attr)
            )
        rendered_collection = _render_expression(expression.value, local_function_signatures)
        if rendered_collection is None or _has_nesting_hazard(rendered_collection):
            return None
        return f"property {expression.attr} on {rendered_collection}"

    if isinstance(expression, ast.Subscript):
        if (_imported_module_path(expression.value) == "os.environ"
                and isinstance(expression.ctx, ast.Load)):
            rendered_key = _render_expression(expression.slice, local_function_signatures)
            if rendered_key is None or _has_nesting_hazard(rendered_key):
                return None
            return f"environment variable required using {rendered_key}"
        rendered_collection = _render_expression(expression.value, local_function_signatures)
        if rendered_collection is None or _has_nesting_hazard(rendered_collection):
            return None
        if isinstance(expression.slice, ast.Constant) and isinstance(
            expression.slice.value, str
        ):
            key = _json_string_literal(expression.slice.value)
            return f"{rendered_collection}[{key}]"
        if isinstance(expression.slice, ast.Slice):
            return _render_slice_expression(
                rendered_collection=rendered_collection,
                slice_node=expression.slice,
                local_function_signatures=local_function_signatures,
            )
        rendered_index = _render_expression(expression.slice, local_function_signatures)
        if rendered_index is None or _has_nesting_hazard(rendered_index):
            return None
        if isinstance(expression.slice, ast.Tuple):
            return f"map entry at using {rendered_collection} and {rendered_index}"
        return f"item at using {rendered_collection} and {rendered_index}"

    if isinstance(expression, ast.List):
        rendered_items: list[str] = []
        for item in expression.elts:
            rendered = _render_expression(item, local_function_signatures)
            if rendered is None or _has_top_level_comma(rendered):
                return None
            rendered_items.append(rendered)
        return "[" + ", ".join(rendered_items) + "]"

    if isinstance(expression, ast.Tuple):
        rendered_items: list[str] = []
        for item in expression.elts:
            if (isinstance(item, ast.Name)
                    and item.id in _BUILTIN_CLASS_BASES
                    and item.id not in _ASSIGNED_NAMES
                    and item.id not in _PARAMETER_NAMES):
                rendered = "class value using " + json.dumps(item.id)
            else:
                rendered = _render_expression(item, local_function_signatures)
            if rendered is None or _has_top_level_comma(rendered):
                return None
            rendered_items.append(rendered)
        return "tuple from using [" + ", ".join(rendered_items) + "]"

    if isinstance(expression, ast.Dict):
        spread_indexes = [
            index for index, key in enumerate(expression.keys) if key is None
        ]
        if spread_indexes:
            if len(spread_indexes) != 1:
                return None
            spread_index = spread_indexes[0]
            rendered_base = _render_expression(
                expression.values[spread_index], local_function_signatures
            )
            if rendered_base is None or _has_nesting_hazard(rendered_base):
                return None
            named_entries: list[str] = []
            for index, (key, value) in enumerate(zip(expression.keys, expression.values)):
                if index == spread_index:
                    continue
                if key is None:
                    return None
                rendered_key = _render_map_key(key)
                if rendered_key is None:
                    return None
                rendered_value = _render_expression(value, local_function_signatures)
                if rendered_value is None or _has_top_level_comma(rendered_value):
                    return None
                named_entries.append(f"{rendered_key}: {rendered_value}")
            if not named_entries:
                return rendered_base
            return (
                "map from base and named entries using "
                + _join_call_arguments([rendered_base, "{" + ", ".join(named_entries) + "}"])
            )
        rendered_entries: list[str] = []
        for key, value in zip(expression.keys, expression.values):
            if key is None:
                return None
            rendered_key = _render_map_key(key)
            if rendered_key is None:
                return None
            rendered_value = _render_expression(value, local_function_signatures)
            if rendered_value is None or _has_top_level_comma(rendered_value):
                return None
            rendered_entries.append(f"{rendered_key}: {rendered_value}")
        return "{" + ", ".join(rendered_entries) + "}"

    if isinstance(expression, ast.BinOp):
        if isinstance(expression.op, ast.BitOr):
            def _type_union_operand(node: ast.expr) -> str | None:
                if (isinstance(node, ast.Name)
                        and (node.id in _BUILTIN_CLASS_BASES
                             or node.id in _CLASS_NAMES
                             or node.id in _PROJECT_IMPORTED_CLASS_NAMES)
                        and node.id not in _ASSIGNED_NAMES
                        and node.id not in _PARAMETER_NAMES):
                    return "class value using " + json.dumps(node.id)
                return _render_expression(node, local_function_signatures)
            if (isinstance(expression.left, ast.Name)
                    and isinstance(expression.right, ast.Name)
                    and (expression.left.id in _BUILTIN_CLASS_BASES
                         or expression.left.id in _CLASS_NAMES
                         or expression.left.id in _PROJECT_IMPORTED_CLASS_NAMES)
                    and (expression.right.id in _BUILTIN_CLASS_BASES
                         or expression.right.id in _CLASS_NAMES
                         or expression.right.id in _PROJECT_IMPORTED_CLASS_NAMES)):
                return None
        if isinstance(expression.left, ast.BinOp) or isinstance(expression.right, ast.BinOp):
            folded_numeric = _fold_numeric_expression(expression)
            if folded_numeric is not None:
                return _format_numeric_constant(folded_numeric)
        left = _render_expression(expression.left, local_function_signatures)
        right = _render_expression(expression.right, local_function_signatures)
        if left is None or right is None:
            return None
        if _has_nesting_hazard(left) or _has_nesting_hazard(right):
            return None
        if isinstance(expression.op, ast.BitOr) and (
            isinstance(expression.left, (ast.Dict, ast.DictComp))
            or isinstance(expression.right, (ast.Dict, ast.DictComp))
        ):
            return f"map merge using {left} and {right}"
        if isinstance(expression.op, (ast.BitAnd, ast.BitOr)) and (
            _is_key_collection_call(expression.left)
            or _is_key_collection_call(expression.right)
        ):
            key_set_helper = (
                "key set intersection"
                if isinstance(expression.op, ast.BitAnd)
                else "key set union"
            )
            return f"{key_set_helper} using {left} and {right}"
        if isinstance(expression.op, ast.Add) and (
            _is_list_like_expression(expression.left)
            or _is_list_like_expression(expression.right)
        ):
            return f"list join using {left} and {right}"
        if isinstance(expression.op, ast.Div) and (
            _path_like_expression(expression.left)
            or _path_like_expression(expression.right)
        ):
            return f"path join using {left} and {right}"
        if isinstance(expression.op, ast.Mult):
            if _is_textish_literal(expression.left):
                return f"repeat text using {left} and {right}"
            if _is_textish_literal(expression.right):
                return f"repeat text using {right} and {left}"
            if isinstance(expression.left, (ast.List, ast.Tuple)):
                return f"repeat list using {left} and {right}"
        operator = _binop_word(expression.op)
        if operator is None:
            return None
        return f"{left} {operator} {right}"

    if isinstance(expression, ast.JoinedStr):
        rendered_parts: list[str] = []
        for part in expression.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                rendered_parts.append(_json_string_literal(part.value))
                continue
            if isinstance(part, ast.FormattedValue):
                inner = _render_expression(part.value, local_function_signatures)
                if inner is None or _has_nesting_hazard(inner):
                    return None
                format_spec = None
                if part.format_spec is not None:
                    if not isinstance(part.format_spec, ast.JoinedStr):
                        return None
                    spec_parts: list[str] = []
                    for spec_part in part.format_spec.values:
                        if not (isinstance(spec_part, ast.Constant)
                                and isinstance(spec_part.value, str)):
                            return None
                        spec_parts.append(spec_part.value)
                    format_spec = "".join(spec_parts)
                if format_spec is not None:
                    rendered_parts.append(
                        f"format value using {inner} and {_json_string_literal(format_spec)}"
                    )
                elif part.conversion == -1 or part.conversion == 115:
                    rendered_parts.append(f"text of using {inner}")
                elif part.conversion == 114:
                    rendered_parts.append(f"representation of using {inner}")
                else:
                    return None
                continue
            return None
        return f"join text using [{', '.join(rendered_parts)}] and \"\""

    if isinstance(expression, ast.Set):
        rendered_items: list[str] = []
        for item in expression.elts:
            if (isinstance(item, ast.Name)
                    and item.id in _BUILTIN_CLASS_BASES
                    and item.id not in _ASSIGNED_NAMES
                    and item.id not in _PARAMETER_NAMES):
                rendered = "class value using " + json.dumps(item.id)
            else:
                rendered = _render_expression(item, local_function_signatures)
            if rendered is None:
                return None
            rendered_items.append(rendered)
        return f"set from using [{', '.join(rendered_items)}]"

    if isinstance(expression, ast.BoolOp) and len(expression.values) == 2:
        rendered_values: list[str] = []
        for value in expression.values:
            rendered = _render_expression(value, local_function_signatures)
            if rendered is None or _has_nesting_hazard(rendered):
                return None
            rendered_values.append(rendered)
        if isinstance(expression.op, ast.And):
            return f"both value using {rendered_values[0]} and {rendered_values[1]}"
        if isinstance(expression.op, ast.Or):
            return f"either value using {rendered_values[0]} and {rendered_values[1]}"
        return None

    if isinstance(expression, ast.UnaryOp):
        if isinstance(expression.op, ast.Not):
            if isinstance(expression.operand, (ast.Compare, ast.BoolOp)):
                return None
            rendered_operand = _render_expression(expression.operand, local_function_signatures)
            if rendered_operand is None or _has_nesting_hazard(rendered_operand):
                return None
            return f"negate using {rendered_operand}"
        rendered_operand = _render_expression(expression.operand, local_function_signatures)
        if rendered_operand is None:
            return None
        if isinstance(expression.op, ast.UAdd):
            return rendered_operand
        if isinstance(expression.op, ast.USub):
            if _has_nesting_hazard(rendered_operand):
                return None
            return f"0 minus {rendered_operand}"
        return None

    if isinstance(expression, ast.Call):
        if _is_super_method_call(expression):
            super_value = _render_super_method_call_direct(
                expression, local_function_signatures
            )
            if super_value is not None:
                return super_value
            return None
        composition = _render_call_composition(expression, local_function_signatures)
        if composition is not None:
            return composition
        chained = _chained_module_call(expression)
        if chained is not None:
            chained_helper, chained_argument = chained
            rendered_chained = _render_expression(chained_argument, local_function_signatures)
            if rendered_chained is None or _has_nesting_hazard(rendered_chained):
                return None
            return f"{chained_helper} using {rendered_chained}"
        module_parts = _module_call_parts(expression)
        if (module_parts is not None and module_parts[0] == "re"
                and module_parts[1] in {
                    "search", "match", "fullmatch", "findall",
                }
                and not expression.keywords and len(expression.args) == 3):
            if any(isinstance(argument, ast.Starred) for argument in expression.args):
                return None
            rendered_text = _render_expression(expression.args[1], local_function_signatures)
            rendered_pattern = _render_expression(expression.args[0], local_function_signatures)
            flags_value = _evaluate_re_flags(expression.args[2])
            if flags_value is None:
                flags_value = _render_expression(
                    expression.args[2], local_function_signatures
                )
            if (rendered_text is None or rendered_pattern is None
                    or flags_value is None
                    or _has_nesting_hazard(rendered_text)
                    or _has_nesting_hazard(rendered_pattern)
                    or (isinstance(flags_value, str)
                        and _has_nesting_hazard(flags_value))):
                return None
            helper_prefix = {
                "search": "search regular expression",
                "match": "match regular expression",
                "fullmatch": "full match regular expression",
                "findall": "find all regular expression",
            }[module_parts[1]]
            return (
                f"{helper_prefix} with flags using {rendered_text}, "
                f"{rendered_pattern}, and {flags_value}"
            )
        if (module_parts == ("re", "sub") and len(expression.args) == 3
                and len(expression.keywords) == 1
                and expression.keywords[0].arg == "flags"
                and not any(isinstance(argument, ast.Starred)
                            for argument in expression.args)):
            rendered_sub_text = _render_expression(expression.args[2], local_function_signatures)
            rendered_sub_pattern = _render_expression(expression.args[0], local_function_signatures)
            rendered_sub_repl = _render_expression(expression.args[1], local_function_signatures)
            sub_flags_value = _evaluate_re_flags(expression.keywords[0].value)
            if (rendered_sub_text is not None and rendered_sub_pattern is not None
                    and rendered_sub_repl is not None and sub_flags_value is not None
                    and not _has_nesting_hazard(rendered_sub_text)
                    and not _has_nesting_hazard(rendered_sub_pattern)
                    and not _has_nesting_hazard(rendered_sub_repl)):
                return (
                    "replace regular expression with flags using "
                    + _join_call_arguments([
                        rendered_sub_text, rendered_sub_pattern,
                        rendered_sub_repl, str(sub_flags_value),
                    ])
                )
        if (module_parts == ("json", "dumps") and expression.keywords
                and not any(keyword.arg is None for keyword in expression.keywords)):
            json_options = _render_json_dumps_options(
                expression, local_function_signatures, hoist=None
            )
            if json_options is None:
                generic_options = _render_json_dumps_generic(
                    expression, local_function_signatures, hoist=None
                )
                if generic_options is None:
                    return None
                options_arguments, options_prelude = generic_options
                if options_prelude:
                    return None
                return options_arguments
            options_arguments, options_prelude = json_options
            if options_prelude:
                return None
            return options_arguments
        if module_parts == ("re", "compile"):
            flags_node: ast.expr | None = None
            other_keywords = [
                keyword for keyword in expression.keywords
                if keyword.arg != "flags"
            ]
            if other_keywords:
                return None
            for keyword in expression.keywords:
                if keyword.arg == "flags":
                    if flags_node is not None:
                        return None
                    flags_node = keyword.value
            if len(expression.args) not in (1, 2):
                return None
            if any(isinstance(argument, ast.Starred) for argument in expression.args):
                return None
            rendered_pattern = _render_expression(
                expression.args[0], local_function_signatures
            )
            if rendered_pattern is None or _has_nesting_hazard(rendered_pattern):
                return None
            if len(expression.args) == 2:
                if flags_node is not None:
                    return None
                flags_node = expression.args[1]
            if flags_node is None:
                return "compile regular expression using " + rendered_pattern
            flags_value = _evaluate_re_flags(flags_node)
            if flags_value is None:
                return None
            return (
                "compile regular expression with flags using "
                f"{rendered_pattern} and {flags_value}"
            )
        if module_parts in {("argparse", "ArgumentParser"), ("argparse", "Namespace")}:
            argparse_helper = (
                "new argument parser"
                if module_parts[1] == "ArgumentParser"
                else "new argument namespace"
            )
            argparse_positional: list[str] = []
            for argparse_argument in expression.args:
                if isinstance(argparse_argument, ast.Starred):
                    return None
                rendered_argparse_argument = _render_expression(
                    argparse_argument, local_function_signatures
                )
                if (rendered_argparse_argument is None
                        or _has_nesting_hazard(rendered_argparse_argument)):
                    return None
                argparse_positional.append(rendered_argparse_argument)
            argparse_option_entries: list[str] = []
            for argparse_keyword in expression.keywords:
                if argparse_keyword.arg is None:
                    return None
                rendered_argparse_option = _render_expression(
                    argparse_keyword.value, local_function_signatures
                )
                if (rendered_argparse_option is None
                        or _has_nesting_hazard(rendered_argparse_option)):
                    return None
                argparse_option_entries.append(
                    f"{json.dumps(argparse_keyword.arg)}: {rendered_argparse_option}"
                )
            argparse_positional_text = "[" + ", ".join(argparse_positional) + "]"
            argparse_options_text = _render_option_map(argparse_option_entries)
            return argparse_helper + " using " + _join_call_arguments(
                [argparse_positional_text, argparse_options_text]
            )
        if (module_parts in {("socket", "create_connection"), ("socket", "getaddrinfo")}
                and not (module_parts == ("socket", "getaddrinfo")
                         and len(expression.args) != 2)):
            socket_arity = 1 if module_parts[1] == "create_connection" else 2
            if (len(expression.args) != socket_arity
                    or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                return None
            rendered_socket_args: list[str] = []
            for socket_argument in expression.args:
                rendered_socket_argument = _render_expression(
                    socket_argument, local_function_signatures
                )
                if (rendered_socket_argument is None
                        or _has_nesting_hazard(rendered_socket_argument)):
                    return None
                rendered_socket_args.append(rendered_socket_argument)
            socket_option_entries: list[str] = []
            for socket_keyword in expression.keywords:
                if socket_keyword.arg is None:
                    return None
                rendered_socket_option = _render_expression(
                    socket_keyword.value, local_function_signatures
                )
                if (rendered_socket_option is None
                        or _has_nesting_hazard(rendered_socket_option)):
                    return None
                socket_option_entries.append(
                    f"{json.dumps(socket_keyword.arg)}: {rendered_socket_option}"
                )
            socket_helper = (
                "open socket connection"
                if module_parts[1] == "create_connection"
                else "address info"
            )
            return socket_helper + " using " + _join_call_arguments(
                [*rendered_socket_args, _render_option_map(socket_option_entries)]
            )
        if (module_parts == ("shutil", "rmtree") and expression.keywords
                and len(expression.args) == 1
                and not any(isinstance(argument, ast.Starred) for argument in expression.args)
                and all(keyword.arg is not None for keyword in expression.keywords)):
            rendered_rmtree_path = _render_expression(
                expression.args[0], local_function_signatures
            )
            rmtree_entries: list[str] = []
            for rmtree_keyword in expression.keywords:
                rendered_rmtree_option = _render_expression(
                    rmtree_keyword.value, local_function_signatures
                )
                if (rendered_rmtree_option is None
                        or _has_nesting_hazard(rendered_rmtree_option)):
                    rmtree_entries = []
                    break
                rmtree_entries.append(
                    f"{json.dumps(rmtree_keyword.arg)}: {rendered_rmtree_option}"
                )
            if (rendered_rmtree_path is not None
                    and not _has_nesting_hazard(rendered_rmtree_path)
                    and rmtree_entries):
                return "remove directory options using " + _join_call_arguments([
                    rendered_rmtree_path,
                    "{" + ", ".join(rmtree_entries) + "}",
                ])
        if (module_parts in {("urllib.request", "urlopen"), ("urllib.request", "Request")}
                and all(keyword.arg is not None for keyword in expression.keywords)
                and not any(isinstance(argument, ast.Starred) for argument in expression.args)):
            urllib_request_helper = (
                "open url request" if module_parts[1] == "urlopen"
                else "new http request"
            )
            rendered_request_args: list[str] = []
            for request_argument in expression.args:
                rendered_request_arg = _render_expression(
                    request_argument, local_function_signatures
                )
                if (rendered_request_arg is None
                        or _has_nesting_hazard(rendered_request_arg)):
                    rendered_request_args = []
                    break
                rendered_request_args.append(rendered_request_arg)
            request_entries: list[str] = []
            for request_keyword in expression.keywords:
                rendered_request_option = _render_expression(
                    request_keyword.value, local_function_signatures
                )
                if (rendered_request_option is None
                        or _has_nesting_hazard(rendered_request_option)):
                    request_entries = []
                    break
                request_entries.append(
                    f"{json.dumps(request_keyword.arg)}: {rendered_request_option}"
                )
            if rendered_request_args or not expression.args:
                return urllib_request_helper + " using " + _join_call_arguments([
                    "[" + ", ".join(rendered_request_args) + "]",
                    "{" + ", ".join(request_entries) + "}",
                ])
        if (module_parts == ("collections", "deque")
                and len(expression.args) in (0, 1) and expression.keywords
                and all(keyword.arg is not None for keyword in expression.keywords)
                and not any(isinstance(argument, ast.Starred) for argument in expression.args)):
            deque_args: list[str] = []
            for deque_argument in expression.args:
                rendered_deque_arg = _render_expression(deque_argument, local_function_signatures)
                if rendered_deque_arg is None or _has_nesting_hazard(rendered_deque_arg):
                    deque_args = []
                    break
                deque_args.append(rendered_deque_arg)
            deque_entries: list[str] = []
            for deque_keyword in expression.keywords:
                rendered_deque_option = _render_expression(deque_keyword.value, local_function_signatures)
                if rendered_deque_option is None or _has_nesting_hazard(rendered_deque_option):
                    deque_entries = []
                    break
                deque_entries.append(f"{json.dumps(deque_keyword.arg)}: {rendered_deque_option}")
            if (not deque_args or deque_args) and deque_entries:
                return "new deque options using " + _join_call_arguments([
                    "[" + ", ".join(deque_args) + "]",
                    "{" + ", ".join(deque_entries) + "}",
                ])
        if (module_parts == ("collections", "defaultdict")
                and len(expression.args) == 1
                and not expression.keywords
                and isinstance(expression.args[0], ast.Name)
                and expression.args[0].id in {"list", "dict", "set", "int", "float", "str", "tuple"}):
            return (
                "new default map from builtin using "
                + json.dumps(expression.args[0].id)
            )
        if (module_parts in {("urllib.parse", "urlencode"), ("urllib.parse", "parse_qs"), ("urllib.parse", "parse_qsl")}
                and len(expression.args) == 1 and expression.keywords
                and all(keyword.arg is not None for keyword in expression.keywords)):
            urllib_helper_name = {
                ("urllib.parse", "urlencode"): "encode url query options",
                ("urllib.parse", "parse_qs"): "parse url query options",
                ("urllib.parse", "parse_qsl"): "parse url query list options",
            }[module_parts]
            rendered_url_value = _render_expression(expression.args[0], local_function_signatures)
            urllib_entries: list[str] = []
            for urllib_keyword in expression.keywords:
                rendered_urllib_option = _render_expression(urllib_keyword.value, local_function_signatures)
                if rendered_urllib_option is None or _has_nesting_hazard(rendered_urllib_option):
                    urllib_entries = []
                    break
                urllib_entries.append(f"{json.dumps(urllib_keyword.arg)}: {rendered_urllib_option}")
            if (rendered_url_value is not None
                    and not _has_nesting_hazard(rendered_url_value)
                    and urllib_entries):
                return urllib_helper_name + " using " + _join_call_arguments([
                    rendered_url_value,
                    "{" + ", ".join(urllib_entries) + "}",
                ])
        if (module_parts == ("types", "SimpleNamespace")
                and not expression.args
                and any(keyword.arg is None for keyword in expression.keywords)):
            namespace_chunks: list[str] = []
            namespace_pending: list[str] = []
            for namespace_keyword in expression.keywords:
                rendered_namespace = _render_expression(
                    namespace_keyword.value, local_function_signatures
                )
                if (rendered_namespace is None
                        or _has_nesting_hazard(rendered_namespace)):
                    return None
                if namespace_keyword.arg is None:
                    if namespace_pending:
                        namespace_chunks.append(
                            "{" + ", ".join(namespace_pending) + "}"
                        )
                        namespace_pending = []
                    namespace_chunks.append(rendered_namespace)
                else:
                    namespace_pending.append(
                        f"{json.dumps(namespace_keyword.arg)}: {rendered_namespace}"
                    )
            if namespace_pending:
                namespace_chunks.append("{" + ", ".join(namespace_pending) + "}")
            return None
        if (module_parts in {
            ("os", "makedirs"), ("json", "dump"), ("os", "walk"),
            ("dataclasses", "replace"),
        } or (module_parts is not None
              and module_parts in {
                  ("types", "SimpleNamespace"), ("queue", "Queue"),
                  ("inspect", "Parameter"),
                  ("importlib.util", "spec_from_file_location"),
                  ("importlib.metadata", "entry_points"),
                  ("inspect", "signature"),
                  ("logging.handlers", "RotatingFileHandler"),
                  ("concurrent.futures", "ThreadPoolExecutor"),
                  ("concurrent.futures", "ProcessPoolExecutor"),
                  ("concurrent.futures", "as_completed"),
                  ("concurrent.futures", "wait"),
                  ("httpx", "Client"), ("httpx", "AsyncClient"),
                  ("httpx", "Response"), ("httpx", "Timeout"),
                  ("httpx", "get"), ("httpx", "post"), ("httpx", "put"),
                  ("httpx", "patch"), ("httpx", "delete"), ("httpx", "head"),
                  ("httpx", "request"),
              }
              and bool(expression.keywords)
              and not (module_parts == ("httpx", "Timeout") and bool(expression.args))
              and not (module_parts in {
                  ("concurrent.futures", "ThreadPoolExecutor"),
                  ("concurrent.futures", "ProcessPoolExecutor"),
              } and bool(expression.args)))
            or (module_parts is not None
              and module_parts[0] == "tempfile"
              and bool(expression.keywords)
              and not expression.args
              and module_parts in {
                  ("tempfile", "TemporaryDirectory"), ("tempfile", "mkdtemp"),
                  ("tempfile", "NamedTemporaryFile"), ("tempfile", "TemporaryFile"),
                  ("tempfile", "mkstemp"),
              })):
            helper_name = {
                ("os", "makedirs"): "make directories",
                ("json", "dump"): "write json value to file",
                ("os", "walk"): "walk directory",
                ("dataclasses", "replace"): "replace dataclass fields",
                ("tempfile", "TemporaryDirectory"): "temporary directory manager options",
                ("tempfile", "mkdtemp"): "temporary directory path options",
                ("tempfile", "NamedTemporaryFile"): "temporary file manager options",
                ("tempfile", "TemporaryFile"): "anonymous temporary file options",
                ("tempfile", "mkstemp"): "temporary file descriptor options",
                ("types", "SimpleNamespace"): "new simple namespace options",
                ("queue", "Queue"): "new queue options",
                ("inspect", "Parameter"): "new parameter options",
                ("importlib.util", "spec_from_file_location"): "module spec from file options",
                ("importlib.metadata", "entry_points"): "import entry points options",
                ("inspect", "signature"): "callable signature options",
                ("logging.handlers", "RotatingFileHandler"): "new rotating file handler options",
                ("concurrent.futures", "ThreadPoolExecutor"): "new thread pool executor options",
                ("concurrent.futures", "ProcessPoolExecutor"): "new process pool executor options",
                ("concurrent.futures", "as_completed"): "completed futures options",
                ("concurrent.futures", "wait"): "wait futures options",
                ("httpx", "Client"): "new http client options",
                ("httpx", "AsyncClient"): "new async http client options",
                ("httpx", "Response"): "new http response options",
                ("httpx", "Timeout"): "new http timeout options",
                ("httpx", "get"): "http get options",
                ("httpx", "post"): "http post options",
                ("httpx", "put"): "http put options",
                ("httpx", "patch"): "http patch options",
                ("httpx", "delete"): "http delete options",
                ("httpx", "head"): "http head options",
                ("httpx", "request"): "http request method options",
            }[module_parts]
            required_count = {
                ("json", "dump"): 2, ("os", "makedirs"): 1,
                ("os", "walk"): 1, ("dataclasses", "replace"): 1,
                ("inspect", "Parameter"): 2,
                ("importlib.util", "spec_from_file_location"): 2,
                ("inspect", "signature"): 1,
                ("logging.handlers", "RotatingFileHandler"): 1,
                ("concurrent.futures", "as_completed"): 1,
                ("concurrent.futures", "wait"): 1,
                ("httpx", "get"): 1, ("httpx", "post"): 1, ("httpx", "put"): 1,
                ("httpx", "patch"): 1, ("httpx", "delete"): 1, ("httpx", "head"): 1,
                ("httpx", "request"): 2,
            }.get(module_parts, 0)
            if (len(expression.args) != required_count
                    or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                return None
            positional_rendered: list[str] = []
            for option_argument in expression.args:
                rendered_option_argument = _render_expression(
                    option_argument, local_function_signatures
                )
                if (rendered_option_argument is None
                        or _has_nesting_hazard(rendered_option_argument)):
                    return None
                positional_rendered.append(rendered_option_argument)
            option_entries: list[str] = []
            for option_keyword in expression.keywords:
                if option_keyword.arg is None:
                    return None
                rendered_option_value = _render_expression(
                    option_keyword.value, local_function_signatures
                )
                if (rendered_option_value is None
                        or _has_nesting_hazard(rendered_option_value)):
                    return None
                option_entries.append(
                    f"{json.dumps(option_keyword.arg)}: {rendered_option_value}"
                )
            return helper_name + " using " + _join_call_arguments(
                [*positional_rendered, _render_option_map(option_entries)]
            )
        if module_parts == ("sqlite3", "connect"):
            if (len(expression.args) != 1
                    or isinstance(expression.args[0], ast.Starred)):
                return None
            rendered_db_path = _render_expression(
                expression.args[0], local_function_signatures
            )
            if rendered_db_path is None or _has_nesting_hazard(rendered_db_path):
                return None
            db_option_entries: list[str] = []
            for db_keyword in expression.keywords:
                if db_keyword.arg is None:
                    return None
                rendered_db_option = _render_expression(
                    db_keyword.value, local_function_signatures
                )
                if (rendered_db_option is None
                        or _has_nesting_hazard(rendered_db_option)):
                    return None
                db_option_entries.append(
                    f"{json.dumps(db_keyword.arg)}: {rendered_db_option}"
                )
            return "open database using " + _join_call_arguments(
                [rendered_db_path, _render_option_map(db_option_entries)]
            )
        if module_parts == ("os", "fdopen"):
            if (len(expression.args) not in (1, 2)
                    or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                return None
            rendered_fdopen_fd = _render_expression(
                expression.args[0], local_function_signatures
            )
            if rendered_fdopen_fd is None or _has_nesting_hazard(rendered_fdopen_fd):
                return None
            if len(expression.args) == 2:
                rendered_fdopen_mode = _render_expression(
                    expression.args[1], local_function_signatures
                )
                if (rendered_fdopen_mode is None
                        or _has_nesting_hazard(rendered_fdopen_mode)):
                    return None
            else:
                rendered_fdopen_mode = '"r"'
            fdopen_option_entries: list[str] = []
            for fdopen_keyword in expression.keywords:
                if fdopen_keyword.arg is None:
                    return None
                rendered_fdopen_option = _render_expression(
                    fdopen_keyword.value, local_function_signatures
                )
                if (rendered_fdopen_option is None
                        or _has_nesting_hazard(rendered_fdopen_option)):
                    return None
                fdopen_option_entries.append(
                    f"{json.dumps(fdopen_keyword.arg)}: {rendered_fdopen_option}"
                )
            return "open file descriptor using " + _join_call_arguments(
                [rendered_fdopen_fd, rendered_fdopen_mode,
                 _render_option_map(fdopen_option_entries)]
            )
        if module_parts == ("contextvars", "ContextVar"):
            if not expression.args or len(expression.args) != 1 or isinstance(expression.args[0], ast.Starred):
                return None
            rendered_context_name = _render_expression(
                expression.args[0], local_function_signatures
            )
            if (rendered_context_name is None
                    or _has_nesting_hazard(rendered_context_name)):
                return None
            if not expression.keywords:
                return (
                    "new context variable using " + rendered_context_name
                )
            if (len(expression.keywords) != 1
                    or expression.keywords[0].arg != "default"):
                return None
            rendered_context_default = _render_expression(
                expression.keywords[0].value, local_function_signatures
            )
            if (rendered_context_default is None
                    or _has_nesting_hazard(rendered_context_default)):
                return None
            return (
                "new context variable with default using "
                + _join_call_arguments(
                    [rendered_context_name, rendered_context_default]
                )
            )
        if module_parts in {
            ("subprocess", "run"), ("subprocess", "Popen"),
            ("subprocess", "check_output"), ("subprocess", "check_call"),
            ("subprocess", "call"),
        }:
            subprocess_helper = {
                "run": "run process",
                "Popen": "start process",
                "check_output": "command output",
                "check_call": "check command",
                "call": "call command",
            }[module_parts[1]]
            if expression.args:
                if len(expression.args) != 1 or isinstance(expression.args[0], ast.Starred):
                    return None
                rendered_subprocess_command = _render_expression(
                    expression.args[0], local_function_signatures
                )
                if (rendered_subprocess_command is None
                        or _has_nesting_hazard(rendered_subprocess_command)):
                    return None
            else:
                rendered_subprocess_command = "nil"
            subprocess_option_entries: list[str] = []
            for subprocess_keyword in expression.keywords:
                if subprocess_keyword.arg is None:
                    return None
                rendered_subprocess_option = _render_expression(
                    subprocess_keyword.value, local_function_signatures
                )
                if (rendered_subprocess_option is None
                        or _has_nesting_hazard(rendered_subprocess_option)):
                    return None
                subprocess_option_entries.append(
                    f"{json.dumps(subprocess_keyword.arg)}: {rendered_subprocess_option}"
                )
            subprocess_options = "{" + ", ".join(subprocess_option_entries) + "}"
            return subprocess_helper + " using " + _join_call_arguments(
                [rendered_subprocess_command, subprocess_options]
            )
        if module_parts == ("threading", "Thread"):
            thread_keywords: dict[str, str] = {}
            thread_positional: str | None = None
            if expression.args:
                if len(expression.args) != 1 or isinstance(expression.args[0], ast.Starred):
                    return None
                rendered_thread_target = _render_expression(
                    expression.args[0], local_function_signatures
                )
                if (rendered_thread_target is None
                        or _has_nesting_hazard(rendered_thread_target)):
                    return None
                thread_positional = rendered_thread_target
            for thread_keyword in expression.keywords:
                if (thread_keyword.arg not in {"target", "args", "kwargs", "daemon", "name"}
                        or thread_keyword.arg in thread_keywords):
                    return None
                rendered_thread_value = _render_expression(
                    thread_keyword.value, local_function_signatures
                )
                if (rendered_thread_value is None
                        or _has_nesting_hazard(rendered_thread_value)):
                    return None
                thread_keywords[thread_keyword.arg] = rendered_thread_value
            if thread_positional is not None and "target" in thread_keywords:
                return None
            thread_ordered = [
                thread_keywords.get("target", thread_positional or "nil"),
                thread_keywords.get("args", "[]"),
                thread_keywords.get("kwargs", "{}"),
                thread_keywords.get("daemon", "nil"),
                thread_keywords.get("name", "nil"),
            ]
            return "new thread using " + _join_call_arguments(thread_ordered)
        if module_parts is not None:
            tz_keyword_text: str | None = None
            if expression.keywords:
                if (module_parts in {
                        ("datetime", "now"), ("datetime", "fromtimestamp"),
                        ("datetime.datetime", "now"), ("datetime.datetime", "fromtimestamp"),
                    }
                        and len(expression.keywords) == 1
                        and expression.keywords[0].arg == "tz"):
                    rendered_tz_keyword = _render_expression(
                        expression.keywords[0].value, local_function_signatures
                    )
                    if (rendered_tz_keyword is None
                            or _has_nesting_hazard(rendered_tz_keyword)):
                        return None
                    tz_keyword_text = rendered_tz_keyword
                elif (module_parts == ("typing", "get_type_hints")
                        and len(expression.keywords) == 1
                        and expression.keywords[0].arg == "include_extras"):
                    rendered_tz_keyword = _render_expression(
                        expression.keywords[0].value, local_function_signatures
                    )
                    if (rendered_tz_keyword is None
                            or _has_nesting_hazard(rendered_tz_keyword)):
                        return None
                    tz_keyword_text = rendered_tz_keyword
                else:
                    return None
            module_arguments: list[str] = []
            for module_argument in expression.args:
                if isinstance(module_argument, ast.Starred):
                    return None
                rendered_module_argument = _render_expression(
                    module_argument, local_function_signatures
                )
                if (rendered_module_argument is None
                        or _has_nesting_hazard(rendered_module_argument)):
                    return None
                module_arguments.append(rendered_module_argument)
            if tz_keyword_text is not None:
                if (module_parts in {("datetime", "now"), ("datetime.datetime", "now")}
                        and not module_arguments):
                    module_arguments.append(tz_keyword_text)
                elif (module_parts in {
                        ("datetime", "fromtimestamp"), ("datetime.datetime", "fromtimestamp"),
                    } and len(module_arguments) == 1):
                    module_arguments.append(tz_keyword_text)
                elif (module_parts == ("typing", "get_type_hints")
                        and len(module_arguments) == 1):
                    module_arguments.append(tz_keyword_text)
                else:
                    return None
            module_shape = _module_call_shape(
                module_parts[0], module_parts[1], module_arguments
            )
            if module_shape is not None:
                return _render_module_call(module_shape)
            if (module_parts[0].split(".", 1)[0] in _TRANSLATED_MODULES
                    and not expression.keywords):
                return _render_dynamic_module_call(module_parts, module_arguments)
            return None
        if isinstance(expression.func, ast.Name):
            function_id = expression.func.id
            if (function_id in {"compile", "exec", "eval"}
                    and function_id not in local_function_signatures):
                return None
            if function_id == "open":
                if (len(expression.args) not in (1, 2)
                        or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                    return None
                rendered_open_path = _render_expression(
                    expression.args[0], local_function_signatures
                )
                if (rendered_open_path is None
                        or _has_nesting_hazard(rendered_open_path)):
                    return None
                if len(expression.args) == 2:
                    rendered_open_mode = _render_expression(
                        expression.args[1], local_function_signatures
                    )
                    if (rendered_open_mode is None
                            or _has_nesting_hazard(rendered_open_mode)):
                        return None
                else:
                    rendered_open_mode = '"r"'
                open_option_entries: list[str] = []
                for open_keyword in expression.keywords:
                    if open_keyword.arg is None:
                        return None
                    rendered_open_option = _render_expression(
                        open_keyword.value, local_function_signatures
                    )
                    if (rendered_open_option is None
                            or _has_nesting_hazard(rendered_open_option)):
                        return None
                    open_option_entries.append(
                        f"{json.dumps(open_keyword.arg)}: {rendered_open_option}"
                    )
                return "open file using " + _join_call_arguments(
                    [rendered_open_path, rendered_open_mode,
                     _render_option_map(open_option_entries)]
                )
            if function_id == "locals" and not expression.args and not expression.keywords:
                return "current locals"
            if function_id == "super" and len(expression.args) == 2 and not expression.keywords:
                rendered_cls = _render_expression(expression.args[0], local_function_signatures)
                rendered_inst = _render_expression(expression.args[1], local_function_signatures)
                if (rendered_cls is not None and rendered_inst is not None
                        and not _has_nesting_hazard(rendered_cls)
                        and not _has_nesting_hazard(rendered_inst)):
                    return f"super object using {rendered_cls} and {rendered_inst}"
            if (function_id in _TYPING_CAST_NAMES
                    or (function_id == "cast"
                        and function_id not in _PARAMETER_NAMES
                        and function_id not in _ASSIGNED_NAMES)):
                if expression.keywords or len(expression.args) != 2:
                    return None
                rendered_cast = _render_expression(
                    expression.args[1], local_function_signatures
                )
                if rendered_cast is None or _has_nesting_hazard(rendered_cast):
                    return None
                return rendered_cast
            if function_id in _TYPING_ONLY_NAMES:
                return None
            if function_id in {"list", "dict", "set", "frozenset"} and not expression.args and not expression.keywords:
                if function_id == "list":
                    return "[]"
                if function_id == "dict":
                    return "{}"
                return "set from using []"
            if (function_id == "isinstance" and not expression.keywords
                    and len(expression.args) == 2):
                helpers = _isinstance_helper_names(expression.args[1])
                rendered_value = _render_expression(expression.args[0], local_function_signatures)
                if (helpers is None or rendered_value is None
                        or _has_nesting_hazard(rendered_value)):
                    return None
                return _join_isinstance_helpers(helpers, rendered_value)
            if (function_id == "dict" and len(expression.args) <= 1
                    and expression.keywords
                    and any(keyword.arg is None for keyword in expression.keywords)):
                if any(isinstance(argument, ast.Starred) for argument in expression.args):
                    return None
                dict_chunks: list[str] = []
                if expression.args:
                    rendered_base = _render_expression(
                        expression.args[0], local_function_signatures
                    )
                    if rendered_base is None or _has_nesting_hazard(rendered_base):
                        return None
                    dict_chunks.append(rendered_base)
                dict_pending: list[str] = []
                for dict_keyword in expression.keywords:
                    rendered_dict_value = _render_expression(
                        dict_keyword.value, local_function_signatures
                    )
                    if (rendered_dict_value is None
                            or _has_nesting_hazard(rendered_dict_value)):
                        return None
                    if dict_keyword.arg is None:
                        if dict_pending:
                            dict_chunks.append("{" + ", ".join(dict_pending) + "}")
                            dict_pending = []
                        dict_chunks.append(rendered_dict_value)
                    else:
                        dict_pending.append(
                            f"{json.dumps(dict_keyword.arg)}: {rendered_dict_value}"
                        )
                if dict_pending:
                    dict_chunks.append("{" + ", ".join(dict_pending) + "}")
                if not dict_chunks:
                    return "{}"
                return "map merge all using [" + ", ".join(dict_chunks) + "]"
            if function_id == "dict" and not expression.args and expression.keywords:
                dict_entries: list[str] = []
                for keyword in expression.keywords:
                    if keyword.arg is None:
                        return None
                    rendered = _render_expression(keyword.value, local_function_signatures)
                    if rendered is None or _has_top_level_comma(rendered):
                        return None
                    dict_entries.append(f"{json.dumps(keyword.arg)}: {rendered}")
                return "{" + ", ".join(dict_entries) + "}"
            if (function_id == "getattr" and not expression.keywords
                    and len(expression.args) in (2, 3)):
                module_getattr = _render_module_getattr_expression(
                    expression, local_function_signatures
                )
                if module_getattr is not None:
                    return module_getattr
                rendered_arguments: list[str] = []
                for argument in expression.args:
                    rendered_argument = _render_expression(argument, local_function_signatures)
                    if rendered_argument is None or _has_nesting_hazard(rendered_argument):
                        return None
                    rendered_arguments.append(rendered_argument)
                helper = "attribute of" if len(rendered_arguments) == 2 else "attribute of or"
                return helper + " using " + _join_call_arguments(rendered_arguments)
            if (function_id == "next" and not expression.keywords
                    and len(expression.args) == 2
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                rendered_arguments = []
                for argument in expression.args:
                    rendered_argument = _render_expression(argument, local_function_signatures)
                    if rendered_argument is None or _has_nesting_hazard(rendered_argument):
                        return None
                    rendered_arguments.append(rendered_argument)
                return "next item using " + _join_call_arguments(rendered_arguments)
            if (function_id == "hasattr" and not expression.keywords
                    and len(expression.args) == 2):
                rendered_arguments = []
                for argument in expression.args:
                    rendered_argument = _render_expression(argument, local_function_signatures)
                    if rendered_argument is None or _has_nesting_hazard(rendered_argument):
                        return None
                    rendered_arguments.append(rendered_argument)
                return "has attribute using " + _join_call_arguments(rendered_arguments)
            if (function_id in _BUILTIN_EXCEPTION_BASES
                    and not expression.keywords
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                rendered_error_arguments: list[str] = []
                error_args_ok = True
                for error_argument in expression.args:
                    rendered_error_argument = _render_expression(
                        error_argument, local_function_signatures
                    )
                    if (rendered_error_argument is None
                            or _has_nesting_hazard(rendered_error_argument)):
                        error_args_ok = False
                        break
                    rendered_error_arguments.append(rendered_error_argument)
                if error_args_ok:
                    return "new named error using " + _join_call_arguments([
                        json.dumps(function_id),
                        "[" + ", ".join(rendered_error_arguments) + "]",
                    ])
            if (function_id == "dict" and len(expression.args) <= 1
                    and expression.keywords
                    and all(keyword.arg is not None for keyword in expression.keywords)
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                dict_option_entries: list[str] = []
                for keyword in expression.keywords:
                    rendered_dict_value = _render_expression(
                        keyword.value, local_function_signatures
                    )
                    if (rendered_dict_value is None
                            or _has_nesting_hazard(rendered_dict_value)):
                        dict_option_entries = []
                        break
                    dict_option_entries.append(
                        f"{json.dumps(keyword.arg)}: {rendered_dict_value}"
                    )
                if dict_option_entries:
                    if not expression.args:
                        return (
                            "map from named entries using {"
                            + ", ".join(dict_option_entries)
                            + "}"
                        )
                    rendered_dict_base = _render_expression(
                        expression.args[0], local_function_signatures
                    )
                    if (rendered_dict_base is not None
                            and not _has_nesting_hazard(rendered_dict_base)):
                        return (
                            "map from base and named entries using "
                            + _join_call_arguments([
                                rendered_dict_base,
                                "{" + ", ".join(dict_option_entries) + "}",
                            ])
                        )
            if function_id == "__import__" and expression.keywords:
                if (len(expression.args) != 1
                        or any(isinstance(argument, ast.Starred) for argument in expression.args)
                        or any(keyword.arg is None for keyword in expression.keywords)):
                    return None
                rendered_import_name = _render_expression(
                    expression.args[0], local_function_signatures
                )
                import_option_entries: list[str] = []
                for keyword in expression.keywords:
                    rendered_import_option = _render_expression(
                        keyword.value, local_function_signatures
                    )
                    if (rendered_import_option is None
                            or _has_nesting_hazard(rendered_import_option)):
                        import_option_entries = []
                        break
                    import_option_entries.append(
                        f"{json.dumps(keyword.arg)}: {rendered_import_option}"
                    )
                if (rendered_import_name is not None
                        and not _has_nesting_hazard(rendered_import_name)
                        and import_option_entries):
                    return (
                        "import module with options using "
                        + _join_call_arguments([
                            rendered_import_name,
                            "{" + ", ".join(import_option_entries) + "}",
                        ])
                    )
            if (function_id == "input" and not expression.keywords
                    and len(expression.args) <= 1
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                if not expression.args:
                    return "read input line"
                rendered_prompt = _render_expression(
                    expression.args[0], local_function_signatures
                )
                if (rendered_prompt is not None
                        and not _has_nesting_hazard(rendered_prompt)):
                    return "read input line with prompt using " + rendered_prompt
            if (function_id == "zip"
                    and len(expression.args) == 1
                    and isinstance(expression.args[0], ast.Starred)
                    and not expression.keywords):
                rendered_zip = _render_expression(
                    expression.args[0].value, local_function_signatures
                )
                if (rendered_zip is not None
                        and not _has_nesting_hazard(rendered_zip)):
                    return f"zipped from using {rendered_zip}"
            if _is_callback_call_name(function_id, local_function_signatures):
                if expression.keywords:
                    return None
                callback_arguments: list[str] = []
                for argument in expression.args:
                    if isinstance(argument, ast.Starred):
                        return None
                    rendered_argument = _render_expression(argument, local_function_signatures)
                    if rendered_argument is None or _has_nesting_hazard(rendered_argument):
                        return None
                    callback_arguments.append(rendered_argument)
                return _render_invoke_callback(function_id, callback_arguments)
            if (_is_unresolved_global_call(function_id, local_function_signatures)
                    and not expression.keywords
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                if expression.keywords or any(
                    isinstance(argument, ast.Starred) for argument in expression.args
                ):
                    return None
                global_arguments: list[str] = []
                for argument in expression.args:
                    rendered_argument = _render_expression(
                        argument, local_function_signatures
                    )
                    if (rendered_argument is None
                            or _has_nesting_hazard(rendered_argument)):
                        return None
                    global_arguments.append(rendered_argument)
                return (
                    "call global function using "
                    + json.dumps(function_id)
                    + " and ["
                    + ", ".join(global_arguments)
                    + "]"
                )
            if (_is_unresolved_global_call(function_id, local_function_signatures)
                    and expression.keywords
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                direct_global_args: list[str] = []
                for global_argument in expression.args:
                    rendered_global = _render_expression(
                        global_argument, local_function_signatures
                    )
                    if (rendered_global is None
                            or _has_nesting_hazard(rendered_global)):
                        direct_global_args = []
                        break
                    direct_global_args.append(rendered_global)
                direct_global_entries: list[str] = []
                if direct_global_args or not expression.args:
                    for global_keyword in expression.keywords:
                        if global_keyword.arg is None:
                            direct_global_entries = []
                            break
                        rendered_option = _render_expression(
                            global_keyword.value, local_function_signatures
                        )
                        if (rendered_option is None
                                or _has_nesting_hazard(rendered_option)):
                            direct_global_entries = []
                            break
                        direct_global_entries.append(
                            f"{json.dumps(global_keyword.arg)}: {rendered_option}"
                        )
                    if direct_global_entries:
                        return (
                            "call global function options using "
                            + json.dumps(function_id)
                            + " and ["
                            + ", ".join(direct_global_args)
                            + "] and {"
                            + ", ".join(direct_global_entries)
                            + "}"
                        )
            function_name = _rendered_call_function_name(function_id, expression)
            variadic_signature = _lookup_call_signature(
                local_function_signatures, function_id, expression
            )
            if (variadic_signature is not None
                    and (variadic_signature.vararg_name is not None
                         or variadic_signature.kwarg_name is not None)):
                variadic_texts = _render_variadic_call_direct(
                    expression, variadic_signature, local_function_signatures
                )
                if variadic_texts is None:
                    return None
                if not variadic_texts:
                    return function_name
                return function_name + " using " + _join_call_arguments(variadic_texts)
            rendered_args: list[str] = []
            for arg in expression.args:
                rendered = _render_expression(arg, local_function_signatures)
                if rendered is None or _has_nesting_hazard(rendered):
                    return None
                rendered_args.append(rendered)
            if function_id in {"max", "min"} and expression.keywords:
                if len(expression.keywords) != 1 or expression.keywords[0].arg != "key":
                    return None
                if len(rendered_args) != 1:
                    return None
                key_node = expression.keywords[0].value
                if isinstance(key_node, ast.Attribute):
                    key_node = _bound_method_lambda(key_node) or key_node
                rendered_key = _render_expression(key_node, local_function_signatures)
                if rendered_key is None:
                    return None
                helper = "largest item by" if function_id == "max" else "smallest item by"
                return f"{helper} using {rendered_args[0]}, and {rendered_key}"
            if function_id == "sorted" and expression.keywords:
                keyword_names = [keyword.arg for keyword in expression.keywords]
                if not all(name in {"key", "reverse"} for name in keyword_names):
                    return None
                if len(rendered_args) != 1:
                    return None
                reverse_flag = False
                key_text: str | None = None
                for sorted_keyword in expression.keywords:
                    if sorted_keyword.arg == "reverse":
                        sorted_flag = sorted_keyword.value
                        if not (isinstance(sorted_flag, ast.Constant)
                                and isinstance(sorted_flag.value, bool)):
                            return None
                        reverse_flag = sorted_flag.value
                    else:
                        key_node = sorted_keyword.value
                        if isinstance(key_node, ast.Attribute):
                            key_node = _bound_method_lambda(key_node) or key_node
                        rendered_key = _render_expression(
                            key_node, local_function_signatures
                        )
                        if rendered_key is None:
                            return None
                        key_text = rendered_key
                if key_text is not None:
                    helper = ("sorted items descending by" if reverse_flag
                              else "sorted items by")
                    return f"{helper} using {rendered_args[0]}, and {key_text}"
                helper = "sorted items descending" if reverse_flag else "sorted items"
                return f"{helper} using {rendered_args[0]}"
            if expression.keywords:
                if function_id == "range":
                    return None
                for keyword in expression.keywords:
                    if keyword.arg is None:
                        return None
                    rendered = _render_expression(keyword.value, local_function_signatures)
                    if rendered is None or _has_nesting_hazard(rendered):
                        return None
                    rendered_args.append(f"{keyword.arg} as {rendered}")
                signature = _lookup_call_signature(local_function_signatures, function_id, expression)
                if signature is not None:
                    keyword_expanded = _apply_local_keyword_defaults(
                        signature=signature,
                        rendered_args=rendered_args,
                        provided_names={
                            keyword.arg for keyword in expression.keywords if keyword.arg
                        },
                        local_function_signatures=local_function_signatures,
                    )
                    if keyword_expanded is None:
                        return None
                    rendered_args = keyword_expanded
            if (function_id == "int" and len(rendered_args) == 2
                    and not expression.keywords):
                function_name = "integer from base"
            if (function_id == "iter" and len(rendered_args) == 2
                    and not expression.keywords):
                function_name = "iterator from with sentinel"
            if (function_id == "enumerate"
                    and not expression.args == []
                    and [keyword.arg for keyword in expression.keywords] == ["start"]):
                function_name = "indexed items from"
                rendered_args = [
                    rendered_argument.partition(" as ")[2]
                    if rendered_argument.startswith("start as ")
                    else rendered_argument
                    for rendered_argument in rendered_args
                ]
            if function_id == "pow" and len(rendered_args) == 3 and not expression.keywords:
                function_name = "power modulus"
            if (function_id == "Counter"
                    and function_id not in _CLASS_NAMES
                    and function_id not in local_function_signatures
                    and not expression.keywords):
                if not rendered_args:
                    function_name = "new counter"
                elif len(rendered_args) == 1:
                    function_name = "counted items"
            if function_id == "property":
                if len(rendered_args) >= 4:
                    function_name = "make property using getter setter deleter and doc"
                elif len(rendered_args) >= 2 or expression.keywords:
                    function_name = "make property using getter and doc"
                    if len(rendered_args) == 1:
                        rendered_args.append("nil")
                else:
                    function_name = "make property using getter"
            if function_id == "range":
                if len(rendered_args) == 1:
                    function_name = "range numbers step"
                    rendered_args = ["0", rendered_args[0], "1"]
                elif len(rendered_args) == 2:
                    function_name = "range numbers step"
                    rendered_args = [rendered_args[0], rendered_args[1], "1"]
                elif len(rendered_args) == 3:
                    function_name = "range numbers step"
                else:
                    return None
            signature = _lookup_call_signature(local_function_signatures, function_id, expression)
            if signature is not None and not expression.keywords:
                rendered_args = _apply_local_function_defaults(
                    signature=signature,
                    rendered_args=rendered_args,
                    local_function_signatures=local_function_signatures,
                )
                if rendered_args is None:
                    return None
                rendered_args = _apply_local_keyword_defaults(
                    signature=signature,
                    rendered_args=rendered_args,
                    provided_names=set(),
                    local_function_signatures=local_function_signatures,
                )
                if rendered_args is None:
                    return None
            if any(_has_nesting_hazard(arg) for arg in rendered_args):
                return None
            if not rendered_args:
                return function_name
            return function_name + " using " + _join_call_arguments(rendered_args)
        if isinstance(expression.func, ast.Attribute):
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id == "object"
                    and expression.func.value.id not in _ASSIGNED_NAMES
                    and expression.func.value.id not in _ACTIVE_PARAMETER_NAMES
                    and not expression.keywords):
                object_protocol_args: list[str] = []
                for object_arg in expression.args:
                    if isinstance(object_arg, ast.Starred):
                        object_protocol_args = []
                        break
                    rendered_object_arg = _render_expression(
                        object_arg, local_function_signatures
                    )
                    if (rendered_object_arg is None
                            or _has_nesting_hazard(rendered_object_arg)):
                        object_protocol_args = []
                        break
                    object_protocol_args.append(rendered_object_arg)
                if (expression.func.attr == "__setattr__"
                        and len(object_protocol_args) == 3):
                    return (
                        "set property using "
                        + _join_call_arguments(object_protocol_args)
                    )
                if (expression.func.attr == "__getattribute__"
                        and len(object_protocol_args) == 2):
                    return (
                        "attribute of using "
                        + _join_call_arguments(object_protocol_args)
                    )
            formatted = _str_format_to_joined_str(expression)
            if formatted is not None:
                return _render_expression(formatted, local_function_signatures)
            if expression.func.attr == "encode":
                encoded_call = _render_encode_call(
                    expression, local_function_signatures, hoist=None, into=None
                )
                if encoded_call is not None:
                    return encoded_call[1]
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id in {"bytes", "bytearray"}
                    and expression.func.attr == "fromhex"
                    and len(expression.args) == 1
                    and not expression.keywords):
                rendered_hex = _render_expression(
                    expression.args[0], local_function_signatures
                )
                if rendered_hex is not None and not _has_nesting_hazard(rendered_hex):
                    return f"bytes from hex using {rendered_hex}"
            rendered_collection = _render_expression(
                expression.func.value, local_function_signatures
            )
            if rendered_collection is None or _has_nesting_hazard(rendered_collection):
                return None
            method_variadic_signature = _method_signature_for_call(expression)
            if (method_variadic_signature is not None
                    and (method_variadic_signature.vararg_name is not None
                         or method_variadic_signature.kwarg_name is not None)):
                variadic_method_texts = _render_variadic_call_direct(
                    expression, method_variadic_signature,
                    local_function_signatures,
                )
                if variadic_method_texts is None:
                    return None
                if not variadic_method_texts:
                    return f"method {expression.func.attr} on {rendered_collection}"
                return (
                    f"method {expression.func.attr} on {rendered_collection} with "
                    + _join_call_arguments(variadic_method_texts)
                )
            rendered_args: list[str] = []
            for arg in expression.args:
                rendered = _render_expression(arg, local_function_signatures)
                if rendered is None or _has_nesting_hazard(rendered):
                    return None
                rendered_args.append(rendered)
            for keyword in expression.keywords:
                if keyword.arg is None:
                    return None
                rendered = _render_expression(keyword.value, local_function_signatures)
                if rendered is None or _has_nesting_hazard(rendered):
                    return None
                rendered_args.append(f"{keyword.arg} as {rendered}")
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id in _SOCKET_NAMES):
                socket_call = _socket_method_call_text(
                    expression.func.attr,
                    rendered_collection,
                    rendered_args[:len(expression.args)],
                    expression.keywords,
                )
                if socket_call is not None:
                    return socket_call
                if expression.func.attr in {
                    "bind", "connect", "connect_ex", "send", "sendall",
                    "sendto", "recv", "recvfrom", "accept",
                }:
                    return None
            if _path_like_expression(expression.func.value):
                path_call = _path_method_call_text(
                    expression.func.attr,
                    rendered_collection,
                    rendered_args[:len(expression.args)],
                    expression.keywords,
                    rendered_args[len(expression.args):],
                )
                if path_call is None:
                    string_fallback = _render_string_method_call(
                        expression.func.attr,
                        rendered_collection,
                        rendered_args,
                    )
                    if string_fallback is not None:
                        return string_fallback
                    return None
                return path_call
            method_signature = _method_signature_for_call(expression)
            if method_signature is not None:
                if not expression.keywords:
                    expanded_method_args = _apply_local_function_defaults(
                        signature=method_signature,
                        rendered_args=rendered_args,
                        local_function_signatures=local_function_signatures,
                    )
                    if expanded_method_args is None:
                        return None
                    rendered_args = expanded_method_args
                keyword_method_args = _apply_local_keyword_defaults(
                    signature=method_signature,
                    rendered_args=rendered_args,
                    provided_names={
                        keyword.arg for keyword in expression.keywords if keyword.arg
                    },
                    local_function_signatures=local_function_signatures,
                )
                if keyword_method_args is None:
                    return None
                rendered_args = keyword_method_args
                if any(_has_nesting_hazard(arg) for arg in rendered_args):
                    return None
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id == "self"
                    and expression.func.attr not in _RENDERING_CLASS_METHODS):
                self_positional = rendered_args[:len(expression.args)]
                self_keyword_entries: list[str] = []
                self_keywords_ok = True
                for self_keyword_text in rendered_args[len(expression.args):]:
                    self_keyword_name, self_keyword_sep, self_keyword_value = (
                        self_keyword_text.partition(" as ")
                    )
                    if not self_keyword_sep:
                        self_keywords_ok = False
                        break
                    self_keyword_entries.append(
                        f"{json.dumps(self_keyword_name)}: {self_keyword_value}"
                    )
                if self_keywords_ok:
                    if not self_keyword_entries:
                        return (
                            "call method using self, "
                            + json.dumps(expression.func.attr)
                            + ", [" + ", ".join(self_positional) + "]"
                        )
                    return (
                        "call method with options using "
                        + _join_call_arguments([
                            "self",
                            json.dumps(expression.func.attr),
                            "[" + ", ".join(self_positional) + "]",
                            "{" + ", ".join(self_keyword_entries) + "}",
                        ])
                    )
            if not expression.keywords and expression.func.attr not in _CLASS_METHOD_NAMES:
                if (isinstance(expression.func.value, ast.Name)
                        and expression.func.value.id in _COMPILED_PATTERN_NAMES):
                    pattern_helper = _pattern_method_helper(
                        expression.func.attr, len(rendered_args)
                    )
                    if pattern_helper is not None:
                        return (
                            pattern_helper + " using "
                            + _join_call_arguments(
                                [expression.func.value.id, *rendered_args]
                            )
                        )
                if (expression.func.attr in {"startswith", "endswith"}
                        and len(rendered_args) == 1
                        and len(expression.args) == 1
                        and isinstance(expression.args[0], (ast.Tuple, ast.List))):
                    helper = (
                        "text starts with any" if expression.func.attr == "startswith"
                        else "text ends with any"
                    )
                    return (
                        f"{helper} using {rendered_collection} and {rendered_args[0]}"
                    )
                lowered_method = _render_string_method_call(
                    expression.func.attr, rendered_collection, rendered_args,
                    isinstance(expression.func.value, ast.Constant)
                    and isinstance(expression.func.value.value, (bytes, bytearray)),
                )
                if lowered_method is not None:
                    return lowered_method
                if (expression.func.attr in {
                    "search", "match", "fullmatch", "findall", "finditer", "sub",
                } and expression.func.attr not in _CLASS_METHOD_NAMES):
                    pattern_helper = _pattern_method_helper(
                        expression.func.attr, len(rendered_args)
                    )
                    if pattern_helper is not None:
                        return (
                            pattern_helper + " using "
                            + _join_call_arguments([rendered_collection, *rendered_args])
                        )
                if (isinstance(expression.func.value, ast.Name)
                        and expression.func.value.id == "dict"
                        and expression.func.attr == "fromkeys"
                        and len(rendered_args) in (1, 2)):
                    fromkeys_args = (
                        rendered_args if len(rendered_args) == 2
                        else [*rendered_args, "nil"]
                    )
                    return "map from keys using " + _join_call_arguments(fromkeys_args)
            if not rendered_args:
                return f"method {expression.func.attr} on {rendered_collection}"
            return (
                f"method {expression.func.attr} on {rendered_collection} with "
                + _join_call_arguments(rendered_args)
            )
        return None

    if isinstance(expression, ast.Compare):
        return _render_condition(expression, local_function_signatures)

    return None


def _binop_word(operator: ast.operator) -> str | None:
    if isinstance(operator, ast.Add):
        return "plus"
    if isinstance(operator, ast.Sub):
        return "minus"
    if isinstance(operator, ast.Mult):
        return "times"
    if isinstance(operator, ast.Div):
        return "divided by"
    return None


def _augassign_word(operator: ast.operator) -> str | None:
    if isinstance(operator, (ast.Add, ast.Sub, ast.Mult, ast.Div)) or isinstance(
        operator, (ast.Mod, ast.FloorDiv, ast.Pow, ast.MatMult, ast.BitAnd, ast.BitOr,
                   ast.BitXor, ast.LShift, ast.RShift)
    ):
        basic = {
            ast.Add: "plus", ast.Sub: "minus", ast.Mult: "times", ast.Div: "divided by",
            ast.Mod: "modulo", ast.FloorDiv: "floor divide", ast.Pow: "power of",
            ast.MatMult: "matrix multiply",
            ast.BitAnd: "bitwise and", ast.BitOr: "bitwise or",
            ast.BitXor: "bitwise xor", ast.LShift: "shift left",
            ast.RShift: "shift right",
        }
        return basic[type(operator)]
    return None


def _needs_bytes_literals(tree: ast.Module) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (bytes, bytearray)):
            return True
    return False


def _needs_reverse_library(tree: ast.Module) -> bool:
    if _LOCAL_CELL_OWNERS:
        return True
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "hasattr"):
            return True
        if (isinstance(node, ast.Name) and node.id in _BUILTIN_VALUE_HELPERS
                and node.id not in _ASSIGNED_NAMES):
            return True
        if isinstance(node, (ast.Assert, ast.BoolOp, ast.Raise)):
            return True
        if (isinstance(node, (ast.If, ast.While, ast.IfExp))
                and isinstance(node.test, (ast.Name, ast.Attribute))):
            return True
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return True
        if isinstance(node, ast.Compare):
            if any(isinstance(op, (ast.NotEq, ast.LtE, ast.GtE, ast.Is, ast.IsNot, ast.In, ast.NotIn)) for op in node.ops):
                return True
        if isinstance(node, ast.Assign):
            if len(node.targets) > 1:
                return True
            if len(node.targets) == 1 and isinstance(node.targets[0], (ast.Tuple, ast.List)):
                return True
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Subscript):
                return True
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Attribute):
                return True
        if isinstance(node, ast.Try) and node.finalbody:
            return True
        if (isinstance(node, ast.AugAssign)
                and isinstance(node.target, ast.Subscript)
                and isinstance(node.target.slice, ast.Slice)):
            return True
        if isinstance(node, ast.For) and isinstance(node.target, (ast.Tuple, ast.List)):
            return True
        if isinstance(node, ast.Constant) and (node.value is None or node.value is Ellipsis):
            return True
        if isinstance(node, ast.BinOp) and not isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)
        ):
            return True
        if isinstance(node, ast.AugAssign) and not isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)
        ):
            return True
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return True
        if isinstance(node, ast.JoinedStr):
            return True
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                return True
            if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str):
                return True
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if isinstance(node.left, (ast.List, ast.Tuple, ast.ListComp)):
                return True
            if isinstance(node.right, (ast.List, ast.Tuple, ast.ListComp)):
                return True
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            if isinstance(node.left, (ast.Dict, ast.DictComp)):
                return True
            if isinstance(node.right, (ast.Dict, ast.DictComp)):
                return True
        if isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
            return True
        if isinstance(node, ast.NamedExpr):
            return True
        if isinstance(node, (ast.If, ast.While)) and isinstance(node.test, ast.Call):
            return True
        if isinstance(node, ast.Dict) and any(
            key is None
            or not (isinstance(key, ast.Constant) and isinstance(key.value, str))
            for key in node.keys
        ):
            return True
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)) and any(
            isinstance(element, ast.Starred) for element in node.elts
        ):
            return True
        if isinstance(node, ast.Set):
            return True
        if (isinstance(node, ast.Call)
                and not isinstance(node.func, (ast.Name, ast.Attribute))):
            return True
        if isinstance(node, ast.Tuple):
            return True
        if isinstance(node, ast.Starred):
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "print" and (
                len(node.args) > 1
                or any(keyword.arg in {"sep", "end"} for keyword in node.keywords)
            ):
                return True
            if node.func.id in {
                "str", "len", "list", "dict", "set", "frozenset", "sum", "any", "all",
                "int", "float", "bool", "max", "min", "abs", "sorted", "isinstance",
                "round", "enumerate", "zip", "next", "setattr", "object", "getattr",
                "tuple",
            }:
                return True
            if (node.func.id in _ASSIGNED_NAMES or node.func.id in _PARAMETER_NAMES) and (
                node.func.id not in _FUNCTION_NAME_MAP
                and node.func.id not in _BUILTIN_VALUE_HELPERS
            ):
                return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in {
                "strip", "lstrip", "rstrip", "lower", "upper", "startswith", "endswith",
                "split", "replace", "join", "find", "rfind", "append", "fromkeys",
                "format", "extend", "rsplit", "count", "index",
                "removeprefix", "removesuffix", "encode",
            }:
                return True
        if isinstance(node, ast.IfExp):
            return True
        if (isinstance(node, ast.Call) and node.keywords
                and _module_call_parts(node) == ("json", "dumps")):
            return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "print"):
            for print_keyword in node.keywords:
                if (print_keyword.arg == "file"
                        and _imported_module_path(print_keyword.value) == "sys.stderr"):
                    return True
        if isinstance(node, ast.Attribute) and node.attr in {"__name__", "__module__"}:
            if (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                    and node.value.func.id == "type"):
                return True
        if isinstance(node, ast.Subscript) and not isinstance(node.ctx, (ast.Store, ast.Del)):
            if not (isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str)):
                return True
    return False


def _render_nested_target_assignment(
    *,
    statement: ast.stmt,
    target: ast.Attribute | ast.Subscript,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    line = getattr(target, "lineno", getattr(statement, "lineno", 1))
    counter = [0]
    if (isinstance(target, ast.Subscript)
            and _imported_module_path(target.value) == "os.environ"):
        rendered_env_key = None
        env_key_prelude: list[str] = []
        if isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str):
            rendered_env_key = _json_string_literal(target.slice.value)
        else:
            lowered_env_key = _render_expression_with_prelude(
                statement=statement, expression=target.slice, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_env_key is None:
                return None
            env_key_prelude, rendered_env_key = lowered_env_key
            if _has_nesting_hazard(rendered_env_key) or " " in rendered_env_key:
                env_key_temp = f"__ct_target_{line}_key"
                env_key_prelude = [
                    *env_key_prelude,
                    f"{prefix}Set {env_key_temp} to {rendered_env_key}.",
                ]
                rendered_env_key = env_key_temp
        lowered_env_value = _render_expression_with_prelude(
            statement=statement, expression=statement.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered_env_value is None:
            return None
        env_prelude, env_value = lowered_env_value
        env_prelude = [*env_key_prelude, *env_prelude]
        if _has_nesting_hazard(env_value):
            env_temp = f"__ct_target_{line}_0"
            env_prelude = [*env_prelude, f"{prefix}Set {env_temp} to {env_value}."]
            env_value = env_temp
        return [
            *env_prelude,
            f"{prefix}Call set environment variable using {rendered_env_key} and {env_value}.",
        ]

    def resolve_base(expr: ast.expr, lines: list[str]) -> str | None:
        if isinstance(expr, ast.Name):
            if (_REBOUND_GLOBALS
                    and expr.id not in {"self", "cls", "super"}
                    and expr.id not in _ASSIGNED_NAMES
                    and expr.id not in _ACTIVE_PARAMETER_NAMES
                    and expr.id not in _FROM_IMPORTS
                    and expr.id not in _MODULE_ALIASES
                    and expr.id not in _IMPORTED_MODULE_NAMES
                    and expr.id not in _CLASS_NAMES
                    and expr.id not in _PROJECT_IMPORTED_CLASS_NAMES
                    and expr.id not in _FUNCTION_NAME_MAP
                    and expr.id not in _BUILTIN_VALUE_HELPERS
                    and expr.id not in _ISINSTANCE_HELPERS
                    and expr.id not in local_function_signatures):
                temp = f"__ct_target_{line}_{counter[0]}"
                counter[0] += 1
                lines.append(
                    f"{prefix}Set {temp} to global variable using "
                    + json.dumps(expr.id)
                    + "."
                )
                return temp
            return expr.id
        if isinstance(expr, ast.Call):
            lowered_call = _render_expression_with_prelude(
                statement=statement, expression=expr, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_call is None:
                return None
            call_prelude, call_text = lowered_call
            lines.extend(call_prelude)
            temp = f"__ct_target_{line}_{counter[0]}"
            counter[0] += 1
            lines.append(f"{prefix}Set {temp} to {call_text}.")
            return temp
        if isinstance(expr, ast.Attribute):
            module_value_path = _imported_module_path(expr)
            if module_value_path is not None:
                rendered_module_value = _render_expression(expr, local_function_signatures)
                if rendered_module_value is not None:
                    temp = f"__ct_target_{line}_{counter[0]}"
                    counter[0] += 1
                    lines.append(f"{prefix}Set {temp} to {rendered_module_value}.")
                    return temp
            base = resolve_base(expr.value, lines)
            if base is None:
                return None
            temp = f"__ct_target_{line}_{counter[0]}"
            counter[0] += 1
            lines.append(f"{prefix}Set {temp} to property {expr.attr} on {base}.")
            return temp
        if isinstance(expr, ast.Subscript):
            base = resolve_base(expr.value, lines)
            if base is None:
                return None
            if isinstance(expr.slice, ast.Constant) and isinstance(expr.slice.value, str):
                key = _json_string_literal(expr.slice.value)
                temp = f"__ct_target_{line}_{counter[0]}"
                counter[0] += 1
                lines.append(f"{prefix}Set {temp} to {base}[{key}].")
                return temp
            if isinstance(expr.slice, ast.Slice):
                return None
            lowered_index = _render_expression_with_prelude(
                statement=statement, expression=expr.slice, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_index is None:
                return None
            index_prelude, index_text = lowered_index
            lines.extend(index_prelude)
            if _has_nesting_hazard(index_text) or " " in index_text:
                index_temp = f"__ct_target_index_{line}_{counter[0]}"
                counter[0] += 1
                lines.append(f"{prefix}Set {index_temp} to {index_text}.")
                index_text = index_temp
            temp = f"__ct_target_{line}_{counter[0]}"
            counter[0] += 1
            lines.append(f"{prefix}Set {temp} to item at using {base} and {index_text}.")
            return temp
        return None

    lines: list[str] = []
    base = resolve_base(target.value, lines)
    if base is None:
        return None
    if isinstance(target, ast.Subscript) and isinstance(target.slice, ast.Slice):
        lowered_slice_value = _render_expression_with_prelude(
            statement=statement, expression=statement.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered_slice_value is None:
            return None
        slice_value_prelude, slice_value_text = lowered_slice_value
        lines.extend(slice_value_prelude)
        if _has_nesting_hazard(slice_value_text):
            slice_value_temp = f"__ct_target_slice_value_{statement.lineno}_{statement.col_offset}"
            lines.append(f"{prefix}Set {slice_value_temp} to {slice_value_text}.")
            slice_value_text = slice_value_temp
        if (target.slice.lower is None and target.slice.upper is None
                and target.slice.step is None):
            lines.append(
                f"{prefix}Call replace all entries using {base}, {slice_value_text}."
            )
            return lines
        slice_bounds: list[str] = []
        for bound_index, bound_node in enumerate((
            target.slice.lower, target.slice.upper, target.slice.step,
        )):
            if bound_node is None:
                slice_bounds.append("nil")
                continue
            rendered_bound = _render_expression(
                bound_node, local_function_signatures
            )
            bound_prelude: list[str] = []
            if rendered_bound is None or _has_nesting_hazard(rendered_bound):
                lowered_bound = _render_expression_with_prelude(
                    statement=statement, expression=bound_node,
                    prefix=prefix, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_bound is None:
                    return None
                bound_prelude, rendered_bound = lowered_bound
            if _has_nesting_hazard(rendered_bound) or " " in rendered_bound:
                bound_temp = (
                    f"__ct_target_slice_bound_{statement.lineno}_{statement.col_offset}_{bound_index}"
                )
                bound_prelude = [
                    *bound_prelude,
                    f"{prefix}Set {bound_temp} to {rendered_bound}.",
                ]
                rendered_bound = bound_temp
            lines.extend(bound_prelude)
            slice_bounds.append(rendered_bound)
        lines.append(
            f"{prefix}Call set slice entries using {base}, "
            + ", ".join(slice_bounds)
            + f", and {slice_value_text}."
        )
        return lines
    lowered_value = _render_expression_with_prelude(
        statement=statement, expression=statement.value, prefix=prefix, indent=indent,
        in_function=in_function, local_function_signatures=local_function_signatures,
    )
    if lowered_value is None:
        return None
    value_prelude, value_text = lowered_value
    lines.extend(value_prelude)
    if _has_nesting_hazard(value_text):
        value_temp = f"__ct_target_value_{statement.lineno}_{statement.col_offset}"
        lines.append(f"{prefix}Set {value_temp} to {value_text}.")
        value_text = value_temp
    if isinstance(target, ast.Attribute):
        lines.append(
            f"{prefix}Set property {target.attr} on {base} to {value_text}."
        )
        return lines
    if isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str):
        key = _json_string_literal(target.slice.value)
        lines.append(
            f"{prefix}Call put entry using {base}, {key}, and {value_text}."
        )
        return lines
    if isinstance(target.slice, ast.Slice):
        return None
    lowered_index = _render_expression_with_prelude(
        statement=statement, expression=target.slice, prefix=prefix, indent=indent,
        in_function=in_function, local_function_signatures=local_function_signatures,
    )
    if lowered_index is None:
        return None
    index_prelude, index_text = lowered_index
    lines.extend(index_prelude)
    if " " in index_text:
        index_temp = f"__ct_target_index_{statement.lineno}_{counter[0]}"
        counter[0] += 1
        lines.append(f"{prefix}Set {index_temp} to {index_text}.")
        index_text = index_temp
    lines.append(
        f"{prefix}Call put entry using {base}, {index_text}, and {value_text}."
    )
    return lines


def _expression_looks_string(value: ast.expr) -> bool:
    if isinstance(value, ast.Constant):
        return isinstance(value.value, str)
    if isinstance(value, ast.JoinedStr):
        return True
    if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Add):
        return _expression_looks_string(value.left) or _expression_looks_string(value.right)
    if isinstance(value, ast.Call):
        if isinstance(value.func, ast.Name) and value.func.id in {"str", "repr", "chr", "format", "input"}:
            return True
        if isinstance(value.func, ast.Attribute):
            if value.func.attr in {
                "join", "strip", "lstrip", "rstrip", "replace", "format",
                "lower", "upper", "casefold", "removeprefix", "removesuffix",
                "decode", "center", "ljust", "rjust", "zfill",
            }:
                if value.func.attr == "join":
                    return (isinstance(value.func.value, ast.Constant)
                            and isinstance(value.func.value.value, str))
                return True
    if isinstance(value, ast.IfExp):
        return (_expression_looks_string(value.body)
                and _expression_looks_string(value.orelse))
    return False


def _is_pure_module_constant(statement: ast.stmt) -> bool:
    if isinstance(statement, ast.Assign):
        if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
            return False
        value = statement.value
    elif isinstance(statement, ast.AnnAssign):
        if not isinstance(statement.target, ast.Name) or statement.value is None:
            return False
        value = statement.value
    else:
        return False
    def literal(node: ast.expr) -> bool:
        if isinstance(node, ast.Constant):
            return True
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return all(literal(element) for element in node.elts)
        if isinstance(node, ast.Dict):
            return all(
                (key is None or literal(key)) and literal(item)
                for key, item in zip(node.keys, node.values)
            )
        return False
    return literal(value)


def _loop_source_needs_iterate(node: ast.expr) -> bool:
    if isinstance(node, ast.BinOp):
        return True
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr in {
            "keys", "values", "items", "fromkeys",
        }:
            return True
        if (isinstance(node.func, ast.Name) and node.func.id == "dict"
                and not node.args and node.keywords):
            return True
    if isinstance(node, ast.Name):
        return (
            node.id in _ENUM_CLASS_NAMES
            or node.id in _STRING_LIKE_NAMES
            or node.id in _PROJECT_IMPORTED_CLASS_NAMES
            or node.id in _CLASS_NAMES
            or node.id in _LOOP_TARGET_NAMES
            or node.id in _MAPPING_NAMES
        )
    if isinstance(node, ast.Attribute):
        return False
    return False


def _render_comprehension_statement(
    *,
    statement: ast.stmt,
    expression: ast.ListComp | ast.DictComp | ast.SetComp | ast.GeneratorExp,
    target_prefix: str,
    suffix: str,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    acc_name: str | None = None,
) -> list[str] | None:
    if not expression.generators:
        return None
    acc = acc_name or f"__ct_comp_{statement.lineno}"
    is_dict = isinstance(expression, ast.DictComp)
    is_set = isinstance(expression, ast.SetComp)
    initial = "{}" if is_dict else ("set from using []" if is_set else "[]")
    lines = [f"{prefix}Set {acc} to {initial}."]

    unpack_counter = 0

    def emit_unpack_target(target: ast.expr, value_text: str, pad: str) -> bool:
        nonlocal unpack_counter
        if isinstance(target, ast.Name):
            lines.append(f"{pad}Set {target.id} to {value_text}.")
            return True
        if isinstance(target, (ast.Tuple, ast.List)):
            unpack_counter += 1
            base_temp = f"__ct_unpack_{statement.lineno}_{unpack_counter}"
            lines.append(f"{pad}Set {base_temp} to {value_text}.")
            star_positions = [
                index for index, element in enumerate(target.elts)
                if isinstance(element, ast.Starred)
            ]
            if len(star_positions) > 1:
                return False
            if star_positions:
                star_index = star_positions[0]
                trailing = len(target.elts) - star_index - 1
                length_temp = f"__ct_unpack_len_{statement.lineno}_{unpack_counter}"
                if trailing:
                    lines.append(
                        f"{pad}Set {length_temp} to length of using {base_temp}."
                    )
                for item_index, element in enumerate(target.elts):
                    if isinstance(element, ast.Starred):
                        if trailing:
                            unpack_counter += 1
                            end_temp = f"__ct_unpack_end_{statement.lineno}_{unpack_counter}"
                            lines.append(
                                f"{pad}Set {end_temp} to {length_temp} minus {trailing}."
                            )
                            item_value = (
                                f"slice of using {base_temp} and {star_index} and {end_temp}"
                            )
                        else:
                            item_value = (
                                f"slice of using {base_temp} and {star_index} and nil"
                            )
                        inner = element.value
                        if isinstance(inner, (ast.Tuple, ast.List)):
                            unpack_counter += 1
                            inner_temp = f"__ct_unpack_{statement.lineno}_{unpack_counter}"
                            lines.append(f"{pad}Set {inner_temp} to {item_value}.")
                            item_value = inner_temp
                        if not emit_unpack_target(inner, item_value, pad):
                            return False
                        continue
                    if item_index < star_index:
                        item_value = f"item at using {base_temp} and {item_index}"
                    else:
                        unpack_counter += 1
                        index_temp = f"__ct_unpack_idx_{statement.lineno}_{unpack_counter}"
                        offset = len(target.elts) - item_index
                        lines.append(
                            f"{pad}Set {index_temp} to {length_temp} minus {offset}."
                        )
                        item_value = f"item at using {base_temp} and {index_temp}"
                    if isinstance(element, (ast.Tuple, ast.List)):
                        unpack_counter += 1
                        item_temp = f"__ct_unpack_{statement.lineno}_{unpack_counter}"
                        lines.append(f"{pad}Set {item_temp} to {item_value}.")
                        item_value = item_temp
                    if not emit_unpack_target(element, item_value, pad):
                        return False
                return True
            for item_index, element in enumerate(target.elts):
                item_value = f"item at using {base_temp} and {item_index}"
                if isinstance(element, (ast.Tuple, ast.List)):
                    unpack_counter += 1
                    item_temp = f"__ct_unpack_{statement.lineno}_{unpack_counter}"
                    lines.append(f"{pad}Set {item_temp} to {item_value}.")
                    item_value = item_temp
                if not emit_unpack_target(element, item_value, pad):
                    return False
            return True
        return False

    def emit_generator(index: int, pad: str) -> bool:
        generator = expression.generators[index]
        if isinstance(generator.target, ast.Name):
            loop_target = generator.target.id
            unpack_needed = False
        elif isinstance(generator.target, (ast.Tuple, ast.List)):
            loop_target = f"__ct_item_{statement.lineno}"
            if index > 0:
                loop_target += f"_{index}"
            unpack_needed = True
        else:
            return False
        collection = _render_expression(generator.iter, local_function_signatures)
        if collection is None:
            collected = _render_expression_with_prelude(
                statement=statement, expression=generator.iter, prefix=pad, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if collected is None:
                return False
            collection_prelude, collection = collected
            lines.extend(collection_prelude)
        if _loop_source_needs_iterate(generator.iter):
            if _has_nesting_hazard(collection):
                iter_temp = f"__ct_iter_{statement.lineno}_{index}"
                lines.append(f"{pad}Set {iter_temp} to {collection}.")
                collection = iter_temp
            collection = f"iterate using {collection}"
        repeat_keyword = "Async repeat" if generator.is_async else "Repeat"
        lines.append(f"{pad}{repeat_keyword} for each {loop_target} in {collection}:")
        body_pad = pad + "  "
        if unpack_needed and not emit_unpack_target(generator.target, loop_target, body_pad):
            return False
        condition_pad = body_pad
        for condition_expression in generator.ifs:
            condition_result = _render_condition_with_prelude(
                statement=statement, expression=condition_expression, prefix=condition_pad,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if condition_result is None:
                return False
            condition_prelude, condition = condition_result
            lines.extend(condition_prelude)
            lines.append(f"{condition_pad}If {condition}:")
            condition_pad += "  "
        if index + 1 < len(expression.generators):
            return emit_generator(index + 1, condition_pad)
        if is_dict:
            lowered_key = _render_atomic_expression_with_prelude(
                statement=statement, expression=expression.key, prefix=condition_pad,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_key is None:
                return False
            key_prelude, key = lowered_key
            lowered_value = _render_atomic_expression_with_prelude(
                statement=statement, expression=expression.value, prefix=condition_pad,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_value is None:
                return False
            value_prelude, value = lowered_value
            lines.extend(key_prelude)
            lines.extend(value_prelude)
            lines.append(
                f"{condition_pad}Set {acc} to map with using {acc} and {key} and {value}."
            )
        else:
            lowered_item = _render_atomic_expression_with_prelude(
                statement=statement, expression=expression.elt, prefix=condition_pad,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_item is None:
                return False
            item_prelude, item = lowered_item
            helper = "set with" if is_set else "list with"
            lines.extend(item_prelude)
            lines.append(
                f"{condition_pad}Set {acc} to {helper} using {acc} and {item}."
            )
        return True

    if not emit_generator(0, prefix):
        return None
    lines.append(f"{prefix}{target_prefix}{acc}{suffix}")
    return lines

def _render_atomic_expression_with_prelude(
    *,
    statement: ast.stmt,
    expression: ast.expr,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> tuple[list[str], str] | None:
    rendered = _render_expression(expression, local_function_signatures)
    if rendered is not None and not _has_nesting_hazard(rendered):
        return [], rendered
    lowered = _render_expression_with_prelude(
        statement=statement, expression=expression, prefix=prefix, indent=indent,
        in_function=in_function, local_function_signatures=local_function_signatures,
    )
    if lowered is None:
        return None
    prelude, text = lowered
    if not _has_nesting_hazard(text):
        return prelude, text
    temp = f"__ct_atom_{getattr(expression, 'lineno', 1)}_{getattr(expression, 'col_offset', 0)}"
    prelude.append(f"{prefix}Set {temp} to {text}.")
    return prelude, temp


def _render_dynamic_method_call_prelude(
    *,
    statement: ast.stmt,
    expression: ast.Call,
    recv_temp: str,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    prelude: list[str],
    line: int,
    col: int,
) -> str | None:
    nonliteral_starred = any(
        isinstance(argument, ast.Starred)
        and not isinstance(argument.value, (ast.List, ast.Tuple))
        for argument in expression.args
    )
    expanded_arguments: list[ast.expr] = []
    if not nonliteral_starred:
        for argument in expression.args:
            if isinstance(argument, ast.Starred):
                expanded_arguments.extend(argument.value.elts)
            else:
                expanded_arguments.append(argument)
    temp_index = 0

    def hoist(node: ast.expr) -> str | None:
        nonlocal temp_index
        lowered = _render_expression_with_prelude(
            statement=statement, expression=node, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        lowered_prelude, lowered_text = lowered
        prelude.extend(lowered_prelude)
        temp_name = f"__ct_arg_{line}_{col}_{temp_index}"
        temp_index += 1
        prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
        return temp_name

    if nonliteral_starred:
        positional_temps = [f"__ct_margs_{line}_{col}"]
        positional_list_text = positional_temps[0]
        prelude.append(f"{prefix}Set {positional_temps[0]} to [].")
        for argument in expression.args:
            starred_argument = isinstance(argument, ast.Starred)
            argument_expression = argument.value if starred_argument else argument
            hoisted = hoist(argument_expression)
            if hoisted is None:
                return None
            if starred_argument:
                star_list_temp = f"__ct_starlist_{line}_{col}_{temp_index}"
                temp_index += 1
                prelude.append(
                    f"{prefix}Set {star_list_temp} to list from using {hoisted}."
                )
                prelude.append(
                    f"{prefix}Set {positional_temps[0]} to list joined using "
                    f"{positional_temps[0]} and {star_list_temp}."
                )
            else:
                prelude.append(
                    f"{prefix}Set {positional_temps[0]} to list joined using "
                    f"{positional_temps[0]} and [{hoisted}]."
                )
    else:
        positional_temps = []
        for argument in expanded_arguments:
            hoisted = hoist(argument)
            if hoisted is None:
                return None
            positional_temps.append(hoisted)
        positional_list_text = "[" + ", ".join(positional_temps) + "]"
    chunks: list[str] = []
    pending: list[str] = []
    for keyword in expression.keywords:
        hoisted = hoist(keyword.value)
        if hoisted is None:
            return None
        if keyword.arg is None:
            if pending:
                literal_temp = f"__ct_arg_{line}_{col}_{temp_index}_kwl"
                temp_index += 1
                prelude.append(
                    f"{prefix}Set {literal_temp} to "
                    + "{" + ", ".join(pending) + "}."
                )
                chunks.append(literal_temp)
                pending = []
            chunks.append(hoisted)
        else:
            pending.append(f"{json.dumps(keyword.arg)}: {hoisted}")
    if pending:
        literal_temp = f"__ct_arg_{line}_{col}_{temp_index}_kwl"
        temp_index += 1
        prelude.append(
            f"{prefix}Set {literal_temp} to "
            + "{" + ", ".join(pending) + "}."
        )
        chunks.append(literal_temp)
    if not chunks:
        options_text = "{}"
    elif len(chunks) == 1:
        options_text = chunks[0]
    else:
        merged_temp = f"__ct_arg_{line}_{col}_{temp_index}_kwo"
        prelude.append(
            f"{prefix}Set {merged_temp} to map merge all using ["
            + ", ".join(chunks) + "]."
        )
        options_text = merged_temp
    return "call method with options using " + _join_call_arguments([
        recv_temp,
        json.dumps(expression.func.attr),
        positional_list_text,
        options_text,
    ])


def _render_format_spec_prelude(
    *,
    spec: ast.JoinedStr | None,
    statement: ast.stmt,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    temp_prefix: str,
) -> tuple[list[str], str] | None:
    if spec is None:
        return None
    if not isinstance(spec, ast.JoinedStr):
        return None
    prelude: list[str] = []
    pieces: list[str] = []
    raw_constants: list[str] = []
    has_expression = False
    for index, part in enumerate(spec.values):
        if isinstance(part, ast.Constant) and isinstance(part.value, str):
            pieces.append(_json_string_literal(part.value))
            raw_constants.append(part.value)
            continue
        if not isinstance(part, ast.FormattedValue):
            return None
        has_expression = True
        lowered = _render_expression_with_prelude(
            statement=statement,
            expression=part.value,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        part_prelude, part_text = lowered
        prelude.extend(part_prelude)
        temp_name = f"{temp_prefix}_{index}"
        prelude.append(f"{prefix}Set {temp_name} to {part_text}.")
        if part.conversion in (-1, 115):
            pieces.append(f"text of using {temp_name}")
        elif part.conversion == 114:
            pieces.append(f"representation of using {temp_name}")
        else:
            return None
    if not has_expression:
        return [], _json_string_literal("".join(raw_constants))
    return prelude, f'join text using [{", ".join(pieces)}] and ""'


def _render_project_value_call_with_prelude(
    *,
    statement: ast.stmt,
    expression: ast.Call,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    line: int,
    col: int,
) -> tuple[list[str], str] | None:
    prelude: list[str] = []
    callable_temp = f"__ct_callable_{line}_{col}"
    prelude.append(
        f"{prefix}Set {callable_temp} to {expression.func.id}."
    )
    args_temp = f"__ct_exprargs_{line}_{col}"
    prelude.append(f"{prefix}Set {args_temp} to [].")
    for index, argument in enumerate(expression.args):
        starred = isinstance(argument, ast.Starred)
        argument_expression = argument.value if starred else argument
        lowered = _render_expression_with_prelude(
            statement=statement,
            expression=argument_expression,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        argument_prelude, argument_text = lowered
        prelude.extend(argument_prelude)
        argument_temp = f"__ct_exprarg_{line}_{col}_{index}"
        prelude.append(f"{prefix}Set {argument_temp} to {argument_text}.")
        if starred:
            star_temp = f"__ct_exprstar_{line}_{col}_{index}"
            prelude.append(
                f"{prefix}Set {star_temp} to list from using {argument_temp}."
            )
            prelude.append(
                f"{prefix}Set {args_temp} to list joined using {args_temp} and {star_temp}."
            )
        else:
            prelude.append(
                f"{prefix}Set {args_temp} to list joined using {args_temp} and [{argument_temp}]."
            )
    if expression.keywords:
        options_text = _render_prelude_options_map(
            statement=statement,
            keywords=expression.keywords,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
            prelude=prelude,
            line=line,
            col=col,
            temp_prefix="expropt",
        )
        if options_text is None:
            return None
    else:
        options_text = "{}"
    return prelude, _render_invoke_callback_options(
        callable_temp, args_temp, options_text
    )


def _method_signature_for_call(expression: ast.Call) -> LocalFunctionSignature | None:
    if not isinstance(expression.func, ast.Attribute):
        return None
    receiver = expression.func.value
    method_name = expression.func.attr
    if isinstance(receiver, ast.Name):
        if receiver.id in {"self", "cls"}:
            if _RENDERING_CLASS_NAME is not None:
                class_map = _CLASS_METHOD_SIGNATURES.get(_RENDERING_CLASS_NAME)
                if class_map and method_name in class_map:
                    return class_map[method_name]
            return _METHOD_SIGNATURES.get(method_name)
        receiver_class = _RECEIVER_CLASS_TYPES.get(receiver.id)
        if receiver_class is not None:
            class_map = _CLASS_METHOD_SIGNATURES.get(receiver_class)
            if class_map and method_name in class_map:
                return class_map[method_name]
    matching_signatures = [
        class_map[method_name]
        for class_map in _CLASS_METHOD_SIGNATURES.values()
        if method_name in class_map
    ]
    provided_keywords = {
        keyword.arg for keyword in expression.keywords if keyword.arg is not None
    }
    viable_signatures = [
        signature for signature in matching_signatures
        if (len(expression.args) >= signature.required_positional_count
            and len(expression.args) <= signature.positional_parameter_count
            and provided_keywords <= set(signature.parameter_names))
    ]
    if viable_signatures and all(
        signature == viable_signatures[0] for signature in viable_signatures
    ):
        return viable_signatures[0]
    return None


def _render_expression_with_prelude(
    *,
    statement: ast.stmt,
    expression: ast.expr,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> tuple[list[str], str] | None:
    if (isinstance(expression, ast.Call)
            and isinstance(expression.func, ast.Name)
            and expression.func.id in _PROJECT_MODULE_VALUE_NAMES
            and expression.func.id not in local_function_signatures):
        call_line = getattr(expression, "lineno", getattr(statement, "lineno", 1))
        call_col = getattr(expression, "col_offset", 0)
        return _render_project_value_call_with_prelude(
            statement=statement,
            expression=expression,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
            line=call_line,
            col=call_col,
        )
    rendered = _render_expression(expression, local_function_signatures)
    if rendered is not None:
        return [], rendered
    if isinstance(expression, ast.Await):
        lowered_inner = _render_expression_with_prelude(
            statement=statement, expression=expression.value, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_inner is None:
            return None
        inner_prelude, inner_text = lowered_inner
        inner_temp = f"__ct_await_{getattr(expression, 'lineno', 1)}_{getattr(expression, 'col_offset', 0)}"
        prelude = [*inner_prelude, f"{prefix}Set {inner_temp} to {inner_text}."]
        return prelude, f"await value {inner_temp}"
    if isinstance(expression, (ast.Yield, ast.YieldFrom)):
        if isinstance(expression, ast.Yield) and expression.value is None:
            return [], "yield nothing"
        yield_inner_node = expression.value
        lowered_yield = _render_expression_with_prelude(
            statement=statement, expression=yield_inner_node, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_yield is None:
            return None
        yield_prelude, yield_text = lowered_yield
        yield_temp = f"__ct_yield_{getattr(expression, 'lineno', 1)}_{getattr(expression, 'col_offset', 0)}"
        prelude = [*yield_prelude, f"{prefix}Set {yield_temp} to {yield_text}."]
        yield_keyword = "yield all from" if isinstance(expression, ast.YieldFrom) else "yield value"
        return prelude, f"{yield_keyword} {yield_temp}"
    line = getattr(expression, "lineno", getattr(statement, "lineno", 1))
    col = getattr(expression, "col_offset", 0)
    temp = f"__ct_val_{line}_{col}"
    if isinstance(expression, ast.Lambda):
        arguments = expression.args
        positional_names = [
            argument.arg
            for argument in [*arguments.posonlyargs, *arguments.args]
        ]
        kwonly_names = [argument.arg for argument in arguments.kwonlyargs]
        has_adapter = bool(
            arguments.posonlyargs or arguments.defaults or arguments.kwonlyargs
            or arguments.vararg is not None or arguments.kwarg is not None
        )
        body_prefix = prefix + "  "
        lowered_body = _render_expression_with_prelude(
            statement=statement,
            expression=expression.body,
            prefix=body_prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_body is None:
            return None
        body_prelude, body_text = lowered_body
        lambda_name = _next_lambda_name()
        lambda_lines = [f"{prefix}To {lambda_name}:"]
        for parameter_name in positional_names:
            lambda_lines.append(f"{prefix}  expect {parameter_name} as unknown.")
        if arguments.vararg is not None:
            lambda_lines.append(
                f"{prefix}  expect {arguments.vararg.arg} as iterable[unknown]."
            )
        if arguments.kwarg is not None:
            lambda_lines.append(
                f"{prefix}  expect {arguments.kwarg.arg} as unknown."
            )
        for parameter_name in kwonly_names:
            lambda_lines.append(f"{prefix}  expect {parameter_name} as unknown.")
        lambda_lines.extend(body_prelude)
        lambda_lines.append(f"{prefix}  return {body_text}.")
        if not has_adapter:
            return lambda_lines, f"callback {lambda_name}"
        spec_prelude: list[str] = []
        temp_index = 0

        def lower_spec_value(node: ast.expr) -> str | None:
            nonlocal temp_index
            lowered = _render_expression_with_prelude(
                statement=statement, expression=node, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            value_prelude, value_text = lowered
            spec_prelude.extend(value_prelude)
            temp_name = f"__ct_lambda_spec_{line}_{col}_{temp_index}"
            temp_index += 1
            spec_prelude.append(f"{prefix}Set {temp_name} to {value_text}.")
            return temp_name

        defaults_map: dict[str, str] = {}
        if arguments.defaults:
            default_offset = len(positional_names) - len(arguments.defaults)
            for offset, default_node in enumerate(arguments.defaults):
                name = positional_names[default_offset + offset]
                rendered_default = lower_spec_value(default_node)
                if rendered_default is None:
                    return None
                defaults_map[name] = rendered_default
        kwonly_defaults_map: dict[str, str] = {}
        for name, default_node in zip(kwonly_names, arguments.kw_defaults):
            if default_node is None:
                continue
            rendered_default = lower_spec_value(default_node)
            if rendered_default is None:
                return None
            kwonly_defaults_map[name] = rendered_default
        spec_entries: list[str] = [
            '"positional": [' + ", ".join(json.dumps(name) for name in positional_names) + "]",
            '"defaults": {' + ", ".join(
                f"{json.dumps(name)}: {value}" for name, value in defaults_map.items()
            ) + "}",
            '"vararg": ' + (
                json.dumps(arguments.vararg.arg) if arguments.vararg is not None else "nil"
            ),
            '"kwarg": ' + (
                json.dumps(arguments.kwarg.arg) if arguments.kwarg is not None else "nil"
            ),
            '"kwonly": [' + ", ".join(json.dumps(name) for name in kwonly_names) + "]",
            '"kwonly_defaults": {' + ", ".join(
                f"{json.dumps(name)}: {value}"
                for name, value in kwonly_defaults_map.items()
            ) + "}",
        ]
        spec_temp = f"__ct_lambda_spec_{line}_{col}_map"
        spec_prelude.append(
            f"{prefix}Set {spec_temp} to " + "{" + ", ".join(spec_entries) + "}."
        )
        return [
            *lambda_lines, *spec_prelude,
        ], f"callback adapter using callback {lambda_name} and {spec_temp}"
    if isinstance(expression, ast.NamedExpr):
        if not isinstance(expression.target, ast.Name):
            return None
        lowered = _render_expression_with_prelude(
            statement=statement, expression=expression.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        named_prelude, named_text = lowered
        named_prelude.append(f"{prefix}Set {expression.target.id} to {named_text}.")
        return named_prelude, expression.target.id
    if isinstance(expression, ast.IfExp):
        condition_result = _render_condition_with_prelude(
            statement=statement,
            expression=expression.test,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if condition_result is None:
            return None
        cond_prelude, condition = condition_result
        branch_pad = prefix + "  "
        then_value = _render_expression(expression.body, local_function_signatures)
        then_prelude: list[str] = []
        if then_value is None:
            lowered_then = _render_expression_with_prelude(
                statement=statement, expression=expression.body, prefix=branch_pad,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_then is None:
                return None
            then_prelude, then_value = lowered_then
        else_value = _render_expression(expression.orelse, local_function_signatures)
        else_prelude: list[str] = []
        if else_value is None:
            lowered_else = _render_expression_with_prelude(
                statement=statement, expression=expression.orelse, prefix=branch_pad,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_else is None:
                return None
            else_prelude, else_value = lowered_else
        return [
            *cond_prelude,
            f"{prefix}Set {temp} to nil.",
            f"{prefix}If {condition}:",
            *then_prelude,
            f"{branch_pad}Set {temp} to {then_value}.",
            f"{prefix}Otherwise:",
            *else_prelude,
            f"{branch_pad}Set {temp} to {else_value}.",
        ], temp
    if isinstance(expression, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
        lines = _render_comprehension_statement(
            statement=statement,
            expression=expression,
            target_prefix=f"Set {temp} to ",
            suffix=".",
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
            acc_name=temp,
        )
        if lines is None:
            return None
        return lines, temp
    if isinstance(expression, ast.Attribute):
        if (isinstance(expression.value, ast.Name)
                and expression.value.id == "self"
                and expression.attr in _RENDERING_CLASS_METHODS):
            return prelude, (
                "bound method using self and "
                + json.dumps(expression.attr)
            )
        if (isinstance(expression.value, ast.Name)
                and expression.value.id == "self"
                and expression.attr not in _RENDERING_CLASS_FIELDS
                and expression.attr not in _RENDERING_CLASS_METHODS):
            return prelude, (
                "read attribute using self and "
                + json.dumps(expression.attr)
            )
        type_attribute = _type_attribute_parts(expression)
        if type_attribute is not None:
            helper, type_argument = type_attribute
            lowered_type_argument = _render_expression_with_prelude(
                statement=statement, expression=type_argument, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_type_argument is None:
                return None
            type_prelude, type_text = lowered_type_argument
            if _has_nesting_hazard(type_text):
                type_temp = f"__ct_attr_{line}_{col}"
                type_prelude = [
                    *type_prelude,
                    f"{prefix}Set {type_temp} to {type_text}.",
                ]
                type_text = type_temp
            return type_prelude, f"{helper} using {type_text}"
        if _path_like_expression(expression.value):
            path_attribute_helper = _PATH_ATTRIBUTE_HELPERS.get(expression.attr)
            lowered_path = _render_expression_with_prelude(
                statement=statement, expression=expression.value, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_path is None:
                return None
            path_prelude, path_text = lowered_path
            if _has_nesting_hazard(path_text):
                path_temp = f"__ct_attr_{line}_{col}"
                path_prelude = [
                    *path_prelude,
                    f"{prefix}Set {path_temp} to {path_text}.",
                ]
                path_text = path_temp
            if path_attribute_helper is not None:
                return path_prelude, f"{path_attribute_helper} using {path_text}"
            path_reference_helper = _path_method_call_text(
                expression.attr, path_text, [], []
            )
            if path_reference_helper is not None:
                lambda_name = _next_lambda_name()
                lambda_lines = [
                    f"{prefix}To {lambda_name}:",
                    f"{prefix}  return {path_reference_helper}.",
                ]
                return [*path_prelude, *lambda_lines], f"callback {lambda_name}"
            return None
        base = _render_expression_with_prelude(
            statement=statement, expression=expression.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if base is None:
            return None
        base_prelude, base_text = base
        base_temp = f"__ct_attr_{line}_{col}"
        return [
            *base_prelude,
            f"{prefix}Set {base_temp} to {base_text}.",
        ], f"property {expression.attr} on {base_temp}"
    if isinstance(expression, ast.Subscript):
        if (isinstance(expression.value, ast.Name)
                and (
                    expression.value.id in _TYPING_ONLY_NAMES
                    or (
                        expression.value.id in {
                            "dict", "list", "set", "tuple", "frozenset", "type",
                        }
                        and expression.value.id not in _ASSIGNED_NAMES
                        and expression.value.id not in _PARAMETER_NAMES
                    )
                )
                and isinstance(expression.ctx, ast.Load)):
            typing_arg_nodes = (
                list(expression.slice.elts)
                if isinstance(expression.slice, ast.Tuple)
                else [expression.slice]
            )
            typing_args: list[str] = []
            typing_lines: list[str] = []
            for typing_index, typing_node in enumerate(typing_arg_nodes):
                if (isinstance(typing_node, ast.Name)
                        and typing_node.id in {
                            "int", "float", "str", "bytes", "bool",
                            "list", "dict", "set", "tuple", "object", "type",
                        }):
                    typing_text = "class value using " + json.dumps(typing_node.id)
                elif (isinstance(typing_node, ast.Name)
                      and (typing_node.id in _TYPING_ONLY_NAMES
                           or typing_node.id in _TYPING_CAST_NAMES)):
                    typing_text = (
                        'module attribute using "typing" and '
                        + json.dumps(typing_node.id)
                    )
                else:
                    lowered_typing = _render_expression_with_prelude(
                        statement=statement, expression=typing_node, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_typing is None:
                        return None
                    typing_prelude, typing_text = lowered_typing
                    typing_lines.extend(typing_prelude)
                typing_temp = f"__ct_typing_{line}_{col}_{typing_index}"
                typing_lines.append(f"{prefix}Set {typing_temp} to {typing_text}.")
                typing_args.append(typing_temp)
            return typing_lines, (
                "typing generic using "
                + json.dumps(expression.value.id)
                + " and ["
                + ", ".join(typing_args)
                + "]"
            )
        if (_imported_module_path(expression.value) == "os.environ"
                and isinstance(expression.ctx, ast.Load)):
            lowered_key = _render_expression_with_prelude(
                statement=statement, expression=expression.slice, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_key is None:
                return None
            key_prelude, key_text = lowered_key
            if _has_nesting_hazard(key_text):
                key_temp = f"__ct_arg_{line}_{col}_0"
                key_prelude = [*key_prelude, f"{prefix}Set {key_temp} to {key_text}."]
                key_text = key_temp
            return key_prelude, f"environment variable required using {key_text}"
        collection = _render_expression_with_prelude(
            statement=statement, expression=expression.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if collection is None:
            return None
        coll_prelude, coll_text = collection
        coll_temp = f"__ct_sub_{line}_{col}_c"
        lines = [*coll_prelude, f"{prefix}Set {coll_temp} to {coll_text}."]
        if isinstance(expression.slice, ast.Constant) and isinstance(expression.slice.value, str):
            key = _json_string_literal(expression.slice.value)
            return lines, f"{coll_temp}[{key}]"
        if (isinstance(expression.slice, ast.Tuple)
                and any(isinstance(element, ast.Slice) for element in expression.slice.elts)):
            tuple_slice_parts: list[str] = []
            for tuple_index, tuple_element in enumerate(expression.slice.elts):
                if isinstance(tuple_element, ast.Slice):
                    bounds: list[str] = []
                    for bound_suffix, bound_node in (
                        ("lo", tuple_element.lower),
                        ("hi", tuple_element.upper),
                        ("st", tuple_element.step),
                    ):
                        if bound_node is None:
                            bounds.append("nil")
                            continue
                        lowered_bound = _render_expression_with_prelude(
                            statement=statement, expression=bound_node, prefix=prefix,
                            indent=indent, in_function=in_function,
                            local_function_signatures=local_function_signatures,
                        )
                        if lowered_bound is None:
                            return None
                        bound_prelude, bound_text = lowered_bound
                        bound_temp = f"__ct_sub_{line}_{col}_{bound_suffix}{tuple_index}"
                        lines.extend(bound_prelude)
                        lines.append(f"{prefix}Set {bound_temp} to {bound_text}.")
                        bounds.append(bound_temp)
                    slice_temp = f"__ct_sub_{line}_{col}_sl{tuple_index}"
                    lines.append(
                        f"{prefix}Set {slice_temp} to python slice using "
                        f"{bounds[0]} and {bounds[1]} and {bounds[2]}."
                    )
                    tuple_slice_parts.append(slice_temp)
                else:
                    lowered_element = _render_expression_with_prelude(
                        statement=statement, expression=tuple_element, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_element is None:
                        return None
                    element_prelude, element_text = lowered_element
                    element_temp = f"__ct_sub_{line}_{col}_te{tuple_index}"
                    lines.extend(element_prelude)
                    lines.append(f"{prefix}Set {element_temp} to {element_text}.")
                    tuple_slice_parts.append(element_temp)
            tuple_temp = f"__ct_sub_{line}_{col}_tuple"
            lines.append(
                f"{prefix}Set {tuple_temp} to tuple from using ["
                + ", ".join(tuple_slice_parts)
                + "]."
            )
            return lines, f"map entry at using {coll_temp} and {tuple_temp}"
        if isinstance(expression.slice, ast.Slice):
            slice_node = expression.slice
            bound_temps: list[str] = []
            for suffix, bound in (("lo", slice_node.lower), ("hi", slice_node.upper)):
                if bound is None:
                    bound_temps.append("nil")
                    continue
                lowered_bound = _render_expression_with_prelude(
                    statement=statement, expression=bound, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered_bound is None:
                    return None
                bound_prelude, bound_text = lowered_bound
                bound_temp = f"__ct_sub_{line}_{col}_{suffix}"
                lines.extend(bound_prelude)
                lines.append(f"{prefix}Set {bound_temp} to {bound_text}.")
                bound_temps.append(bound_temp)
            if not _slice_step_is_one(slice_node.step):
                lowered_step = _render_expression_with_prelude(
                    statement=statement, expression=slice_node.step, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_step is None:
                    return None
                step_prelude, step_text = lowered_step
                step_temp = f"__ct_sub_{line}_{col}_st"
                lines.extend(step_prelude)
                lines.append(f"{prefix}Set {step_temp} to {step_text}.")
                return lines, (
                    f"slice step of using {coll_temp} and {bound_temps[0]} and "
                    f"{bound_temps[1]} and {step_temp}"
                )
            return lines, (
                f"slice of using {coll_temp} and {bound_temps[0]} and {bound_temps[1]}"
            )
        index = _render_expression_with_prelude(
            statement=statement, expression=expression.slice, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if index is None:
            return None
        idx_prelude, idx_text = index
        idx_temp = f"__ct_sub_{line}_{col}_i"
        lines.extend(idx_prelude)
        lines.append(f"{prefix}Set {idx_temp} to {idx_text}.")
        return lines, f"item at using {coll_temp} and {idx_temp}"
    if isinstance(expression, ast.JoinedStr):
        prelude: list[str] = []
        rendered_parts: list[str] = []
        index = 0
        for part in expression.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                rendered_parts.append(_json_string_literal(part.value))
                continue
            if not isinstance(part, ast.FormattedValue):
                return None
            temp_name = f"__ct_fstr_{line}_{col}_{index}"
            spec_prefix = f"__ct_fspec_{line}_{col}_{index}"
            index += 1
            lowered = _render_expression_with_prelude(
                statement=statement, expression=part.value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            part_prelude, part_text = lowered
            prelude.extend(part_prelude)
            prelude.append(f"{prefix}Set {temp_name} to {part_text}.")
            format_spec = None
            if part.format_spec is not None:
                rendered_spec = _render_format_spec_prelude(
                    spec=part.format_spec,
                    statement=statement,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    temp_prefix=spec_prefix,
                )
                if rendered_spec is None:
                    return None
                spec_prelude, format_spec = rendered_spec
                prelude.extend(spec_prelude)
                if not format_spec.startswith('"'):
                    spec_temp = f"{spec_prefix}_value"
                    prelude.append(f"{prefix}Set {spec_temp} to {format_spec}.")
                    format_spec = spec_temp
            if format_spec is not None:
                rendered_parts.append(
                    f"format value using {temp_name} and {format_spec}"
                )
            elif part.conversion == -1 or part.conversion == 115:
                rendered_parts.append(f"text of using {temp_name}")
            elif part.conversion == 114:
                rendered_parts.append(f"representation of using {temp_name}")
            else:
                return None
        return prelude, f"join text using [{', '.join(rendered_parts)}] and \"\""
    if isinstance(expression, ast.BinOp):
        if isinstance(expression.op, ast.BitOr):
            if (isinstance(expression.left, ast.Name)
                    and isinstance(expression.right, ast.Name)
                    and (expression.left.id in _BUILTIN_CLASS_BASES
                         or expression.left.id in _CLASS_NAMES
                         or expression.left.id in _PROJECT_IMPORTED_CLASS_NAMES)
                    and (expression.right.id in _BUILTIN_CLASS_BASES
                         or expression.right.id in _CLASS_NAMES
                         or expression.right.id in _PROJECT_IMPORTED_CLASS_NAMES)):
                left_temp = f"__ct_type_union_{line}_{col}_l"
                right_temp = f"__ct_type_union_{line}_{col}_r"
                type_union_prelude = [
                    f"{prefix}Set {left_temp} to class value using "
                    + json.dumps(expression.left.id) + ".",
                    f"{prefix}Set {right_temp} to class value using "
                    + json.dumps(expression.right.id) + ".",
                ]
                return type_union_prelude, f"bitwise or using {left_temp} and {right_temp}"
        op_names = {
            ast.Add: "plus", ast.Sub: "minus", ast.Mult: "times", ast.Div: "divided by",
            ast.Mod: "modulo",
            ast.FloorDiv: "floor divide",
            ast.Pow: "power of",
            ast.MatMult: "matrix multiply",
            ast.BitAnd: "bitwise and",
            ast.BitOr: "bitwise or",
            ast.BitXor: "bitwise xor",
            ast.LShift: "shift left",
            ast.RShift: "shift right",
        }
        op_name = op_names.get(type(expression.op))
        if op_name is None:
            return None
        is_percent_formatting = isinstance(expression.op, ast.Mod) and (
            _is_text_or_bytes_literal(expression.left)
            or _is_text_or_bytes_literal(expression.right)
        )
        prelude: list[str] = []
        left_temp = f"__ct_op_{line}_{col}_l"
        right_temp = f"__ct_op_{line}_{col}_r"
        for temp_name, operand in ((left_temp, expression.left), (right_temp, expression.right)):
            lowered = _render_expression_with_prelude(
                statement=statement, expression=operand, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            operand_prelude, operand_text = lowered
            prelude.extend(operand_prelude)
            prelude.append(f"{prefix}Set {temp_name} to {operand_text}.")
        if is_percent_formatting:
            prelude.append(
                f"{prefix}Set {temp} to percent formatting using "
                f"{left_temp} and {right_temp}."
            )
            return prelude, temp
        if isinstance(expression.op, ast.BitOr) and (
            isinstance(expression.left, (ast.Dict, ast.DictComp))
            or isinstance(expression.right, (ast.Dict, ast.DictComp))
        ):
            prelude.append(
                f"{prefix}Set {temp} to map merge using {left_temp} and {right_temp}."
            )
            return prelude, temp
        if isinstance(expression.op, (ast.BitAnd, ast.BitOr)) and (
            _is_key_collection_call(expression.left)
            or _is_key_collection_call(expression.right)
        ):
            key_set_helper = (
                "key set intersection"
                if isinstance(expression.op, ast.BitAnd)
                else "key set union"
            )
            prelude.append(
                f"{prefix}Set {temp} to {key_set_helper} using {left_temp} and {right_temp}."
            )
            return prelude, temp
        if isinstance(expression.op, ast.Add) and (
            _is_list_like_expression(expression.left)
            or _is_list_like_expression(expression.right)
        ):
            prelude.append(
                f"{prefix}Set {temp} to list join using {left_temp} and {right_temp}."
            )
            return prelude, temp
        if isinstance(expression.op, ast.Mult):
            if _is_textish_literal(expression.left):
                prelude.append(
                    f"{prefix}Set {temp} to repeat text using {left_temp} and {right_temp}."
                )
                return prelude, temp
            if _is_textish_literal(expression.right):
                prelude.append(
                    f"{prefix}Set {temp} to repeat text using {right_temp} and {left_temp}."
                )
                return prelude, temp
            if isinstance(expression.left, (ast.List, ast.Tuple)):
                prelude.append(
                    f"{prefix}Set {temp} to repeat list using {left_temp} and {right_temp}."
                )
                return prelude, temp
        if isinstance(expression.op, ast.Div) and (
            _path_like_expression(expression.left)
            or _path_like_expression(expression.right)
        ):
            prelude.append(
                f"{prefix}Set {temp} to path join using {left_temp} and {right_temp}."
            )
            return prelude, temp
        if isinstance(expression.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            prelude.append(
                f"{prefix}Set {temp} to {left_temp} {op_name} {right_temp}."
            )
        else:
            prelude.append(
                f"{prefix}Set {temp} to {op_name} using {left_temp} and {right_temp}."
            )
        return prelude, temp
    if isinstance(expression, ast.UnaryOp) and isinstance(
        expression.op, (ast.UAdd, ast.USub)
    ):
        lowered_operand = _render_expression_with_prelude(
            statement=statement, expression=expression.operand, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered_operand is None:
            return None
        operand_prelude, operand_text = lowered_operand
        if isinstance(expression.op, ast.UAdd):
            return operand_prelude, operand_text
        operand_temp = f"__ct_op_{line}_{col}_x"
        return [
            *operand_prelude,
            f"{prefix}Set {operand_temp} to {operand_text}.",
            f"{prefix}Set {temp} to 0 minus {operand_temp}.",
        ], temp
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Invert):
        prelude: list[str] = []
        operand_temp = f"__ct_op_{line}_{col}_x"
        lowered = _render_expression_with_prelude(
            statement=statement, expression=expression.operand, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        operand_prelude, operand_text = lowered
        prelude.extend(operand_prelude)
        prelude.append(f"{prefix}Set {operand_temp} to {operand_text}.")
        prelude.append(f"{prefix}Set {temp} to bitwise not using {operand_temp}.")
        return prelude, temp
    if isinstance(expression, ast.BoolOp):
        prelude: list[str] = []
        helper = "both value" if isinstance(expression.op, ast.And) else "either value"
        accumulator = f"__ct_val_{line}_{col}"
        lowered_first = _render_expression_with_prelude(
            statement=statement, expression=expression.values[0], prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered_first is None:
            return None
        first_prelude, first_text = lowered_first
        prelude.extend(first_prelude)
        prelude.append(f"{prefix}Set {accumulator} to {first_text}.")
        for index, value in enumerate(expression.values[1:], start=1):
            lowered_value = _render_expression_with_prelude(
                statement=statement, expression=value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_value is None:
                return None
            value_prelude, value_text = lowered_value
            prelude.extend(value_prelude)
            value_temp = f"__ct_val_{line}_{col}_{index}"
            prelude.append(f"{prefix}Set {value_temp} to {value_text}.")
            prelude.append(
                f"{prefix}Set {accumulator} to {helper} using {accumulator} and {value_temp}."
            )
        return prelude, accumulator
    if isinstance(expression, (ast.UnaryOp, ast.Compare)):
        condition_result = _render_condition_with_prelude(
            statement=statement,
            expression=expression,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if condition_result is not None:
            cond_prelude, condition = condition_result
            return cond_prelude, condition
        return None
    if isinstance(expression, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
        prelude: list[str] = []
        if isinstance(expression, ast.Dict) and any(
            key is None
            or not (isinstance(key, ast.Constant) and isinstance(key.value, str))
            for key in expression.keys
        ):
            acc = f"__ct_map_{line}_{col}"
            prelude.append(f"{prefix}Set {acc} to {{}}.")
            index = 0
            for key, value in zip(expression.keys, expression.values):
                el_temp = f"__ct_el_{line}_{col}_{index}"
                index += 1
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=value, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                el_prelude, el_text = lowered
                prelude.extend(el_prelude)
                prelude.append(f"{prefix}Set {el_temp} to {el_text}.")
                if key is None:
                    prelude.append(
                        f"{prefix}Set {acc} to map merge using {acc} and {el_temp}."
                    )
                    continue
                rendered_key = _render_map_key(key)
                if rendered_key is not None:
                    prelude.append(
                        f"{prefix}Set {acc} to map with using {acc} and "
                        f"{rendered_key} and {el_temp}."
                    )
                    continue
                lowered_key = _render_expression_with_prelude(
                    statement=statement, expression=key, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered_key is None:
                    return None
                key_prelude, key_text = lowered_key
                prelude.extend(key_prelude)
                key_temp = f"__ct_key_{line}_{col}_{index}"
                prelude.append(f"{prefix}Set {key_temp} to {key_text}.")
                prelude.append(
                    f"{prefix}Set {acc} to map put key using {acc} and {key_temp} and {el_temp}."
                )
            return prelude, acc
        if isinstance(expression, (ast.List, ast.Tuple, ast.Set)) and any(
            isinstance(element, ast.Starred) for element in expression.elts
        ):
            is_set = isinstance(expression, ast.Set)
            acc = f"__ct_{'set' if is_set else 'list'}_{line}_{col}"
            acc_helper = "set union" if is_set else "list join"
            item_helper = "set with" if is_set else "list with"
            prelude.append(
                f"{prefix}Set {acc} to {'set from using []' if is_set else '[]'}."
            )
            index = 0
            for element in expression.elts:
                el_temp = f"__ct_el_{line}_{col}_{index}"
                index += 1
                if isinstance(element, ast.Starred):
                    operand = element.value
                    helper = acc_helper
                else:
                    operand = element
                    helper = item_helper
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=operand, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                el_prelude, el_text = lowered
                prelude.extend(el_prelude)
                prelude.append(f"{prefix}Set {el_temp} to {el_text}.")
                prelude.append(
                    f"{prefix}Set {acc} to {helper} using {acc} and {el_temp}."
                )
            if isinstance(expression, ast.Tuple):
                return prelude, f"tuple from using {acc}"
            return prelude, acc
        if isinstance(expression, ast.Dict):
            entries: list[str] = []
            index = 0
            for key, value in zip(expression.keys, expression.values):
                if key is None:
                    return None
                rendered_key = _render_map_key(key)
                if rendered_key is None:
                    return None
                el_temp = f"__ct_el_{line}_{col}_{index}"
                index += 1
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=value, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                el_prelude, el_text = lowered
                prelude.extend(el_prelude)
                prelude.append(f"{prefix}Set {el_temp} to {el_text}.")
                entries.append(f"{rendered_key}: {el_temp}")
            return prelude, "{" + ", ".join(entries) + "}"
        elements: list[str] = []
        for index, element in enumerate(expression.elts):
            el_temp = f"__ct_el_{line}_{col}_{index}"
            lowered = _render_expression_with_prelude(
                statement=statement, expression=element, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            el_prelude, el_text = lowered
            prelude.extend(el_prelude)
            prelude.append(f"{prefix}Set {el_temp} to {el_text}.")
            elements.append(el_temp)
        if isinstance(expression, ast.Set):
            return prelude, "set from using [" + ", ".join(elements) + "]"
        if isinstance(expression, ast.Tuple):
            return prelude, "tuple from using [" + ", ".join(elements) + "]"
        return prelude, "[" + ", ".join(elements) + "]"
    if isinstance(expression, ast.Call):
        prelude: list[str] = []
        has_mapping_spread = any(keyword.arg is None for keyword in expression.keywords)
        has_nonliteral_star = any(
            isinstance(argument, ast.Starred)
            and not isinstance(argument.value, (ast.List, ast.Tuple))
            for argument in expression.args
        )
        is_dict_call = (
            isinstance(expression.func, ast.Name) and expression.func.id == "dict"
        )
        local_call_signature = (
            local_function_signatures.get(expression.func.id)
            if isinstance(expression.func, ast.Name)
            else None
        )
        blocked_by_local_signature = (
            local_call_signature is not None
            and (
                (has_mapping_spread and local_call_signature.kwarg_name is not None)
                or (has_nonliteral_star and local_call_signature.vararg_name is not None)
            )
        )
        allow_generic = (
            (has_mapping_spread or has_nonliteral_star)
            and not is_dict_call
            and isinstance(expression.func, ast.Name)
            and not blocked_by_local_signature
            and expression.func.id not in {"open", "print", "isinstance", "super", "max", "min"}
            and _module_call_parts(expression) is None
        )
        if allow_generic:
            generic_text = _render_generic_call_prelude(
                statement=statement,
                expression=expression,
                prefix=prefix,
                indent=indent,
                in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=prelude,
                line=line,
                col=col,
            )
            if generic_text is not None:
                return prelude, generic_text
        if _is_super_method_call(expression):
            super_call_text = _render_super_method_call_prelude(
                statement=statement, expression=expression, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=prelude, line=line, col=col,
            )
            if super_call_text is None:
                return None
            return prelude, super_call_text[0]
        chained = _chained_module_call(expression)
        if chained is not None:
            chained_helper, chained_argument = chained
            lowered_chained = _render_expression_with_prelude(
                statement=statement, expression=chained_argument, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_chained is None:
                return None
            chained_prelude, chained_text = lowered_chained
            if _has_nesting_hazard(chained_text):
                chained_temp = f"__ct_arg_{line}_{col}_0"
                chained_prelude = [
                    *chained_prelude,
                    f"{prefix}Set {chained_temp} to {chained_text}.",
                ]
                chained_text = chained_temp
            return list(chained_prelude), f"{chained_helper} using {chained_text}"
        module_parts = _module_call_parts(expression)
        if (module_parts is not None and module_parts[0] == "re"
                and module_parts[1] in {
                    "search", "match", "fullmatch", "findall",
                }
                and not expression.keywords and len(expression.args) == 3):
            if any(isinstance(argument, ast.Starred) for argument in expression.args):
                return None
            flags_value = _evaluate_re_flags(expression.args[2])
            flags_prelude: list[str] = []
            if flags_value is None:
                lowered_flags = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[2],
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_flags is None:
                    return None
                flags_prelude, flags_text = lowered_flags
                if _has_nesting_hazard(flags_text):
                    flags_temp = f"__ct_arg_{line}_{col}_reflags"
                    flags_prelude.append(f"{prefix}Set {flags_temp} to {flags_text}.")
                    flags_text = flags_temp
                flags_value = flags_text
            lowered_text = _render_expression_with_prelude(
                statement=statement, expression=expression.args[1], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            lowered_pattern = _render_expression_with_prelude(
                statement=statement, expression=expression.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_text is None or lowered_pattern is None:
                return None
            text_prelude, text_value = lowered_text
            pattern_prelude, pattern_value = lowered_pattern
            prelude.extend(flags_prelude)
            prelude.extend(text_prelude)
            prelude.extend(pattern_prelude)
            for index, (key_name, key_text) in enumerate(
                (("text", text_value), ("pattern", pattern_value))
            ):
                if _has_nesting_hazard(key_text):
                    temp = f"__ct_arg_{line}_{col}_{index}"
                    prelude.append(f"{prefix}Set {temp} to {key_text}.")
                    if key_name == "text":
                        text_value = temp
                    else:
                        pattern_value = temp
            helper_prefix = {
                "search": "search regular expression",
                "match": "match regular expression",
                "fullmatch": "full match regular expression",
                "findall": "find all regular expression",
            }[module_parts[1]]
            return prelude, (
                f"{helper_prefix} with flags using {text_value}, "
                f"{pattern_value}, and {flags_value}"
            )
        if (module_parts == ("re", "sub") and len(expression.args) == 3
                and len(expression.keywords) == 1
                and expression.keywords[0].arg == "flags"
                and not any(isinstance(argument, ast.Starred)
                            for argument in expression.args)):
            sub_flag_value = _evaluate_re_flags(expression.keywords[0].value)
            if sub_flag_value is not None:
                sub_prelude: list[str] = []
                sub_texts: list[str] = []
                sub_ok = True
                for sub_index, sub_argument in enumerate(
                    (expression.args[2], expression.args[0], expression.args[1])
                ):
                    lowered_sub = _render_expression_with_prelude(
                        statement=statement, expression=sub_argument, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_sub is None:
                        sub_ok = False
                        break
                    sub_argument_prelude, sub_argument_text = lowered_sub
                    sub_prelude.extend(sub_argument_prelude)
                    if _has_nesting_hazard(sub_argument_text):
                        sub_temp = f"__ct_arg_{line}_{col}_rs{sub_index}"
                        sub_prelude.append(f"{prefix}Set {sub_temp} to {sub_argument_text}.")
                        sub_argument_text = sub_temp
                    sub_texts.append(sub_argument_text)
                if sub_ok:
                    prelude.extend(sub_prelude)
                    return prelude, (
                        "replace regular expression with flags using "
                        + _join_call_arguments([
                            *sub_texts, str(sub_flag_value),
                        ])
                    )
        if (module_parts == ("json", "dumps") and expression.keywords
                and not any(keyword.arg is None for keyword in expression.keywords)):
            json_options = _render_json_dumps_options(
                expression, local_function_signatures, hoist=(statement, prefix, indent, in_function)
            )
            if json_options is None:
                json_options = _render_json_dumps_generic(
                    expression, local_function_signatures,
                    hoist=(statement, prefix, indent, in_function),
                )
            if json_options is None:
                return None
            options_arguments, options_prelude = json_options
            prelude.extend(options_prelude)
            return prelude, options_arguments
        if module_parts == ("re", "compile"):
            flags_node: ast.expr | None = None
            other_keywords = [
                keyword for keyword in expression.keywords
                if keyword.arg != "flags"
            ]
            if other_keywords:
                return None
            for keyword in expression.keywords:
                if keyword.arg == "flags":
                    if flags_node is not None:
                        return None
                    flags_node = keyword.value
            if len(expression.args) not in (1, 2):
                return None
            if any(isinstance(argument, ast.Starred) for argument in expression.args):
                return None
            lowered_pattern = _render_expression_with_prelude(
                statement=statement, expression=expression.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_pattern is None:
                return None
            pattern_prelude, pattern_text = lowered_pattern
            if _has_nesting_hazard(pattern_text):
                pattern_temp = f"__ct_arg_{line}_{col}_0"
                pattern_prelude = [
                    *pattern_prelude,
                    f"{prefix}Set {pattern_temp} to {pattern_text}.",
                ]
                pattern_text = pattern_temp
            if len(expression.args) == 2:
                if flags_node is not None:
                    return None
                flags_node = expression.args[1]
            if flags_node is None:
                return pattern_prelude, "compile regular expression using " + pattern_text
            flags_value = _evaluate_re_flags(flags_node)
            if flags_value is None:
                lowered_flags = _render_expression_with_prelude(
                    statement=statement, expression=flags_node, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_flags is None:
                    return None
                flags_prelude, flags_text = lowered_flags
                flags_temp = f"__ct_arg_{line}_{col}_reflags"
                pattern_prelude = [
                    *pattern_prelude,
                    *flags_prelude,
                    f"{prefix}Set {flags_temp} to {flags_text}.",
                ]
                return pattern_prelude, (
                    "module function using "
                    + json.dumps(module_parts[0])
                    + " and "
                    + json.dumps(module_parts[1])
                    + " and ["
                    + pattern_text
                    + ", "
                    + flags_temp
                    + "]"
                )
            return pattern_prelude, (
                "compile regular expression with flags using "
                f"{pattern_text} and {flags_value}"
            )
        if module_parts in {("argparse", "ArgumentParser"), ("argparse", "Namespace")}:
            argparse_helper = (
                "new argument parser"
                if module_parts[1] == "ArgumentParser"
                else "new argument namespace"
            )
            argparse_prelude: list[str] = []
            argparse_positional: list[str] = []
            argparse_index = 0

            def lower_argparse_expr(node: ast.expr) -> str | None:
                nonlocal argparse_index
                lowered_argparse = _render_expression_with_prelude(
                    statement=statement, expression=node, prefix=prefix, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_argparse is None:
                    return None
                lowered_prelude, lowered_text = lowered_argparse
                argparse_prelude.extend(lowered_prelude)
                argparse_temp = f"__ct_arg_{line}_{col}_{argparse_index}"
                argparse_index += 1
                argparse_prelude.append(f"{prefix}Set {argparse_temp} to {lowered_text}.")
                return argparse_temp

            for argparse_argument in expression.args:
                if isinstance(argparse_argument, ast.Starred):
                    return None
                lowered_argparse_argument = lower_argparse_expr(argparse_argument)
                if lowered_argparse_argument is None:
                    return None
                argparse_positional.append(lowered_argparse_argument)
            argparse_positional_text = "[" + ", ".join(argparse_positional) + "]"
            argparse_options_text = _render_prelude_options_map(
                statement=statement, keywords=expression.keywords, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=argparse_prelude, line=line, col=col,
                temp_prefix="argparse",
            )
            if argparse_options_text is None:
                return None
            prelude.extend(argparse_prelude)
            return prelude, argparse_helper + " using " + _join_call_arguments(
                [argparse_positional_text, argparse_options_text]
            )
        if (module_parts in {("socket", "create_connection"), ("socket", "getaddrinfo")}
                and not (module_parts == ("socket", "getaddrinfo")
                         and len(expression.args) != 2)):
            socket_arity = 1 if module_parts[1] == "create_connection" else 2
            if (len(expression.args) != socket_arity
                    or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                return None
            socket_prelude: list[str] = []
            socket_arg_texts: list[str] = []
            socket_arg_index = 0
            for socket_argument in expression.args:
                lowered_socket_argument = _render_expression_with_prelude(
                    statement=statement, expression=socket_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_socket_argument is None:
                    return None
                socket_arg_prelude, socket_arg_text = lowered_socket_argument
                socket_prelude.extend(socket_arg_prelude)
                socket_temp = f"__ct_arg_{line}_{col}_{socket_arg_index}"
                socket_arg_index += 1
                socket_prelude.append(
                    f"{prefix}Set {socket_temp} to {socket_arg_text}."
                )
                socket_arg_texts.append(socket_temp)
            socket_options_text = _render_prelude_options_map(
                statement=statement, keywords=expression.keywords, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=socket_prelude, line=line, col=col,
                temp_prefix="socket",
            )
            if socket_options_text is None:
                return None
            socket_helper = (
                "open socket connection"
                if module_parts[1] == "create_connection"
                else "address info"
            )
            prelude.extend(socket_prelude)
            return prelude, socket_helper + " using " + _join_call_arguments(
                [*socket_arg_texts, socket_options_text]
            )
        if (module_parts == ("shutil", "rmtree") and expression.keywords
                and len(expression.args) == 1
                and not any(isinstance(argument, ast.Starred) for argument in expression.args)
                and all(keyword.arg is not None for keyword in expression.keywords)):
            rmtree_prelude: list[str] = []
            lowered_rmtree_path = _render_expression_with_prelude(
                statement=statement, expression=expression.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_rmtree_path is None:
                return None
            rmtree_path_prelude, rmtree_path_text = lowered_rmtree_path
            rmtree_prelude.extend(rmtree_path_prelude)
            if _has_nesting_hazard(rmtree_path_text):
                rmtree_path_temp = f"__ct_arg_{line}_{col}_rm0"
                rmtree_prelude.append(f"{prefix}Set {rmtree_path_temp} to {rmtree_path_text}.")
                rmtree_path_text = rmtree_path_temp
            rmtree_entries: list[str] = []
            rmtree_ok = True
            for rmtree_index, rmtree_keyword in enumerate(expression.keywords, start=1):
                lowered_rmtree_option = _render_expression_with_prelude(
                    statement=statement, expression=rmtree_keyword.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_rmtree_option is None:
                    rmtree_ok = False
                    break
                rmtree_option_prelude, rmtree_option_text = lowered_rmtree_option
                rmtree_prelude.extend(rmtree_option_prelude)
                if _has_nesting_hazard(rmtree_option_text):
                    rmtree_option_temp = f"__ct_arg_{line}_{col}_rm{rmtree_index}"
                    rmtree_prelude.append(
                        f"{prefix}Set {rmtree_option_temp} to {rmtree_option_text}."
                    )
                    rmtree_option_text = rmtree_option_temp
                rmtree_entries.append(
                    f"{json.dumps(rmtree_keyword.arg)}: {rmtree_option_text}"
                )
            if rmtree_ok and rmtree_entries:
                prelude.extend(rmtree_prelude)
                return prelude, "remove directory options using " + _join_call_arguments([
                    rmtree_path_text,
                    "{" + ", ".join(rmtree_entries) + "}",
                ])
        if (module_parts in {("urllib.request", "urlopen"), ("urllib.request", "Request")}
                and not any(isinstance(argument, ast.Starred) for argument in expression.args)):
            urllib_request_helper = (
                "open url request" if module_parts[1] == "urlopen"
                else "new http request"
            )
            request_prelude: list[str] = []
            request_arg_texts: list[str] = []
            request_ok = True
            for request_index, request_argument in enumerate(expression.args):
                lowered_request_arg = _render_expression_with_prelude(
                    statement=statement, expression=request_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_request_arg is None:
                    request_ok = False
                    break
                request_arg_prelude, request_arg_text = lowered_request_arg
                request_prelude.extend(request_arg_prelude)
                if _has_nesting_hazard(request_arg_text):
                    request_arg_temp = f"__ct_arg_{line}_{col}_rq{request_index}"
                    request_prelude.append(
                        f"{prefix}Set {request_arg_temp} to {request_arg_text}."
                    )
                    request_arg_text = request_arg_temp
                request_arg_texts.append(request_arg_text)
            request_options_text = _render_prelude_options_map(
                statement=statement, keywords=expression.keywords, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=request_prelude, line=line, col=col, temp_prefix="request",
            )
            if request_options_text is None or not request_ok:
                return None
            prelude.extend(request_prelude)
            return prelude, urllib_request_helper + " using " + _join_call_arguments([
                "[" + ", ".join(request_arg_texts) + "]",
                request_options_text,
            ])
        if (module_parts == ("collections", "deque")
                and len(expression.args) in (0, 1) and expression.keywords
                and not any(isinstance(argument, ast.Starred) for argument in expression.args)):
            deque_prelude: list[str] = []
            deque_arg_texts: list[str] = []
            for deque_index, deque_argument in enumerate(expression.args):
                lowered_deque_arg = _render_expression_with_prelude(
                    statement=statement, expression=deque_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_deque_arg is None:
                    return None
                deque_arg_prelude, deque_arg_text = lowered_deque_arg
                deque_prelude.extend(deque_arg_prelude)
                if _has_nesting_hazard(deque_arg_text):
                    deque_arg_temp = f"__ct_arg_{line}_{col}_dq{deque_index}"
                    deque_prelude.append(f"{prefix}Set {deque_arg_temp} to {deque_arg_text}.")
                    deque_arg_text = deque_arg_temp
                deque_arg_texts.append(deque_arg_text)
            deque_options_text = _render_prelude_options_map(
                statement=statement, keywords=expression.keywords, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=deque_prelude, line=line, col=col, temp_prefix="deque",
            )
            if deque_options_text is None:
                return None
            prelude.extend(deque_prelude)
            return prelude, "new deque options using " + _join_call_arguments([
                "[" + ", ".join(deque_arg_texts) + "]",
                deque_options_text,
            ])
        if (module_parts == ("collections", "defaultdict")
                and len(expression.args) == 1
                and not expression.keywords
                and isinstance(expression.args[0], ast.Name)
                and expression.args[0].id in {"list", "dict", "set", "int", "float", "str", "tuple"}):
            return prelude, (
                "new default map from builtin using "
                + json.dumps(expression.args[0].id)
            )
        if (module_parts in {("urllib.parse", "urlencode"), ("urllib.parse", "parse_qs"), ("urllib.parse", "parse_qsl")}
                and len(expression.args) == 1 and expression.keywords):
            urllib_helper_name = {
                ("urllib.parse", "urlencode"): "encode url query options",
                ("urllib.parse", "parse_qs"): "parse url query options",
                ("urllib.parse", "parse_qsl"): "parse url query list options",
            }[module_parts]
            urllib_prelude: list[str] = []
            lowered_url_value = _render_expression_with_prelude(
                statement=statement, expression=expression.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_url_value is None:
                return None
            url_value_prelude, url_value_text = lowered_url_value
            urllib_prelude.extend(url_value_prelude)
            if _has_nesting_hazard(url_value_text):
                url_value_temp = f"__ct_arg_{line}_{col}_uv"
                urllib_prelude.append(f"{prefix}Set {url_value_temp} to {url_value_text}.")
                url_value_text = url_value_temp
            urllib_options_text = _render_prelude_options_map(
                statement=statement, keywords=expression.keywords, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=urllib_prelude, line=line, col=col, temp_prefix="urllib",
            )
            if urllib_options_text is None:
                return None
            prelude.extend(urllib_prelude)
            return prelude, urllib_helper_name + " using " + _join_call_arguments([
                url_value_text,
                urllib_options_text,
            ])
        if (module_parts == ("types", "SimpleNamespace")
                and not expression.args
                and any(keyword.arg is None for keyword in expression.keywords)):
            ns_prelude: list[str] = []
            ns_chunks: list[str] = []
            ns_pending: list[str] = []
            ns_index = 0
            for ns_keyword in expression.keywords:
                lowered_ns = _render_expression_with_prelude(
                    statement=statement, expression=ns_keyword.value,
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_ns is None:
                    return None
                ns_vprelude, ns_text = lowered_ns
                ns_prelude.extend(ns_vprelude)
                ns_temp = f"__ct_arg_{line}_{col}_ns{ns_index}"
                ns_index += 1
                ns_prelude.append(f"{prefix}Set {ns_temp} to {ns_text}.")
                if ns_keyword.arg is None:
                    if ns_pending:
                        pending_ns_temp = f"__ct_arg_{line}_{col}_nsl{ns_index}"
                        ns_prelude.append(
                            f"{prefix}Set {pending_ns_temp} to "
                            + "{" + ", ".join(ns_pending) + "}."
                        )
                        ns_chunks.append(pending_ns_temp)
                        ns_pending = []
                    ns_chunks.append(ns_temp)
                else:
                    ns_pending.append(f"{json.dumps(ns_keyword.arg)}: {ns_temp}")
            if ns_pending:
                pending_ns_temp = f"__ct_arg_{line}_{col}_nsf"
                ns_prelude.append(
                    f"{prefix}Set {pending_ns_temp} to "
                    + "{" + ", ".join(ns_pending) + "}."
                )
                ns_chunks.append(pending_ns_temp)
            merged_ns = f"__ct_arg_{line}_{col}_nsm"
            ns_prelude.append(
                f"{prefix}Set {merged_ns} to map merge all using ["
                + ", ".join(ns_chunks) + "]."
            )
            prelude.extend(ns_prelude)
            return prelude, f"new simple namespace options using {merged_ns}"
        if (module_parts in {
            ("os", "makedirs"), ("json", "dump"), ("os", "walk"),
            ("dataclasses", "replace"),
        } or (module_parts is not None
              and module_parts in {
                  ("types", "SimpleNamespace"), ("queue", "Queue"),
                  ("inspect", "Parameter"),
                  ("importlib.util", "spec_from_file_location"),
                  ("importlib.metadata", "entry_points"),
                  ("inspect", "signature"),
                  ("logging.handlers", "RotatingFileHandler"),
                  ("concurrent.futures", "ThreadPoolExecutor"),
                  ("concurrent.futures", "ProcessPoolExecutor"),
                  ("concurrent.futures", "as_completed"),
                  ("concurrent.futures", "wait"),
                  ("httpx", "Client"), ("httpx", "AsyncClient"),
                  ("httpx", "Response"), ("httpx", "Timeout"),
                  ("httpx", "get"), ("httpx", "post"), ("httpx", "put"),
                  ("httpx", "patch"), ("httpx", "delete"), ("httpx", "head"),
                  ("httpx", "request"),
              }
              and bool(expression.keywords)
              and not (module_parts == ("httpx", "Timeout") and bool(expression.args))
              and not (module_parts in {
                  ("concurrent.futures", "ThreadPoolExecutor"),
                  ("concurrent.futures", "ProcessPoolExecutor"),
              } and bool(expression.args)))
            or (module_parts is not None
              and module_parts[0] == "tempfile"
              and bool(expression.keywords)
              and not expression.args
              and module_parts in {
                  ("tempfile", "TemporaryDirectory"), ("tempfile", "mkdtemp"),
                  ("tempfile", "NamedTemporaryFile"), ("tempfile", "TemporaryFile"),
                  ("tempfile", "mkstemp"),
              })):
            helper_name = {
                ("os", "makedirs"): "make directories",
                ("json", "dump"): "write json value to file",
                ("os", "walk"): "walk directory",
                ("dataclasses", "replace"): "replace dataclass fields",
                ("tempfile", "TemporaryDirectory"): "temporary directory manager options",
                ("tempfile", "mkdtemp"): "temporary directory path options",
                ("tempfile", "NamedTemporaryFile"): "temporary file manager options",
                ("tempfile", "TemporaryFile"): "anonymous temporary file options",
                ("tempfile", "mkstemp"): "temporary file descriptor options",
                ("types", "SimpleNamespace"): "new simple namespace options",
                ("queue", "Queue"): "new queue options",
                ("inspect", "Parameter"): "new parameter options",
                ("importlib.util", "spec_from_file_location"): "module spec from file options",
                ("importlib.metadata", "entry_points"): "import entry points options",
                ("inspect", "signature"): "callable signature options",
                ("logging.handlers", "RotatingFileHandler"): "new rotating file handler options",
                ("concurrent.futures", "ThreadPoolExecutor"): "new thread pool executor options",
                ("concurrent.futures", "ProcessPoolExecutor"): "new process pool executor options",
                ("concurrent.futures", "as_completed"): "completed futures options",
                ("concurrent.futures", "wait"): "wait futures options",
                ("httpx", "Client"): "new http client options",
                ("httpx", "AsyncClient"): "new async http client options",
                ("httpx", "Response"): "new http response options",
                ("httpx", "Timeout"): "new http timeout options",
                ("httpx", "get"): "http get options",
                ("httpx", "post"): "http post options",
                ("httpx", "put"): "http put options",
                ("httpx", "patch"): "http patch options",
                ("httpx", "delete"): "http delete options",
                ("httpx", "head"): "http head options",
                ("httpx", "request"): "http request method options",
            }[module_parts]
            required_count = {
                ("json", "dump"): 2, ("os", "makedirs"): 1,
                ("os", "walk"): 1, ("dataclasses", "replace"): 1,
                ("inspect", "Parameter"): 2,
                ("importlib.util", "spec_from_file_location"): 2,
                ("inspect", "signature"): 1,
                ("logging.handlers", "RotatingFileHandler"): 1,
                ("concurrent.futures", "as_completed"): 1,
                ("concurrent.futures", "wait"): 1,
                ("httpx", "get"): 1, ("httpx", "post"): 1, ("httpx", "put"): 1,
                ("httpx", "patch"): 1, ("httpx", "delete"): 1, ("httpx", "head"): 1,
                ("httpx", "request"): 2,
            }.get(module_parts, 0)
            if (len(expression.args) != required_count
                    or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                return None
            option_prelude: list[str] = []
            option_texts: list[str] = []
            option_index = 0
            for option_argument in expression.args:
                lowered_option_argument = _render_expression_with_prelude(
                    statement=statement, expression=option_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_option_argument is None:
                    return None
                argument_prelude_lines, argument_text = lowered_option_argument
                option_prelude.extend(argument_prelude_lines)
                option_temp = f"__ct_arg_{line}_{col}_{option_index}"
                option_index += 1
                option_prelude.append(f"{prefix}Set {option_temp} to {argument_text}.")
                option_texts.append(option_temp)
            option_chunks: list[str] = []
            option_pending: list[str] = []
            for option_keyword in expression.keywords:
                lowered_option_value = _render_expression_with_prelude(
                    statement=statement, expression=option_keyword.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_option_value is None:
                    return None
                option_value_prelude, option_value_text = lowered_option_value
                option_prelude.extend(option_value_prelude)
                option_temp = f"__ct_arg_{line}_{col}_{option_index}"
                option_index += 1
                option_prelude.append(f"{prefix}Set {option_temp} to {option_value_text}.")
                if option_keyword.arg is None:
                    if option_pending:
                        option_literal_temp = f"__ct_arg_{line}_{col}_{option_index}_kwl"
                        option_prelude.append(
                            f"{prefix}Set {option_literal_temp} to "
                            + "{" + ", ".join(option_pending) + "}."
                        )
                        option_chunks.append(option_literal_temp)
                        option_pending = []
                    option_chunks.append(option_temp)
                else:
                    option_pending.append(
                        f"{json.dumps(option_keyword.arg)}: {option_temp}"
                    )
            if option_pending:
                option_literal_temp = f"__ct_arg_{line}_{col}_kwl"
                option_prelude.append(
                    f"{prefix}Set {option_literal_temp} to "
                    + "{" + ", ".join(option_pending) + "}."
                )
                option_chunks.append(option_literal_temp)
            if not option_chunks:
                option_map_text = "{}"
            elif len(option_chunks) == 1:
                option_map_text = option_chunks[0]
            else:
                option_merge_temp = f"__ct_arg_{line}_{col}_kwo"
                option_prelude.append(
                    f"{prefix}Set {option_merge_temp} to map merge all using ["
                    + ", ".join(option_chunks) + "]."
                )
                option_map_text = option_merge_temp
            prelude.extend(option_prelude)
            return prelude, helper_name + " using " + _join_call_arguments(
                [*option_texts, option_map_text]
            )
        if module_parts == ("sqlite3", "connect"):
            if (len(expression.args) != 1
                    or isinstance(expression.args[0], ast.Starred)):
                return None
            db_prelude: list[str] = []
            lowered_db_path = _render_expression_with_prelude(
                statement=statement, expression=expression.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_db_path is None:
                return None
            db_path_prelude, db_path_text = lowered_db_path
            db_prelude.extend(db_path_prelude)
            db_path_temp = f"__ct_arg_{line}_{col}_0"
            db_prelude.append(f"{prefix}Set {db_path_temp} to {db_path_text}.")
            db_options_text = _render_prelude_options_map(
                statement=statement, keywords=expression.keywords, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
                prelude=db_prelude, line=line, col=col, temp_prefix="db",
            )
            if db_options_text is None:
                return None
            prelude.extend(db_prelude)
            return prelude, "open database using " + _join_call_arguments(
                [db_path_temp, db_options_text]
            )
        if module_parts == ("os", "fdopen"):
            if (len(expression.args) not in (1, 2)
                    or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                return None
            fdopen_prelude: list[str] = []
            fdopen_index = 0

            def lower_fdopen_expr(node: ast.expr) -> str | None:
                nonlocal fdopen_index
                lowered_fdopen = _render_expression_with_prelude(
                    statement=statement, expression=node, prefix=prefix, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_fdopen is None:
                    return None
                lowered_fdopen_prelude, lowered_fdopen_text = lowered_fdopen
                fdopen_prelude.extend(lowered_fdopen_prelude)
                fdopen_temp = f"__ct_arg_{line}_{col}_{fdopen_index}"
                fdopen_index += 1
                fdopen_prelude.append(f"{prefix}Set {fdopen_temp} to {lowered_fdopen_text}.")
                return fdopen_temp

            lowered_fdopen_fd = lower_fdopen_expr(expression.args[0])
            if lowered_fdopen_fd is None:
                return None
            if len(expression.args) == 2:
                lowered_fdopen_mode = lower_fdopen_expr(expression.args[1])
                if lowered_fdopen_mode is None:
                    return None
            else:
                lowered_fdopen_mode = '"r"'
            fdopen_option_entries: list[str] = []
            for fdopen_keyword in expression.keywords:
                if fdopen_keyword.arg is None:
                    return None
                lowered_fdopen_option = lower_fdopen_expr(fdopen_keyword.value)
                if lowered_fdopen_option is None:
                    return None
                fdopen_option_entries.append(
                    f"{json.dumps(fdopen_keyword.arg)}: {lowered_fdopen_option}"
                )
            prelude.extend(fdopen_prelude)
            return prelude, "open file descriptor using " + _join_call_arguments(
                [lowered_fdopen_fd, lowered_fdopen_mode,
                 _render_option_map(fdopen_option_entries)]
            )
        if module_parts == ("contextvars", "ContextVar"):
            if not expression.args or len(expression.args) != 1 or isinstance(expression.args[0], ast.Starred):
                return None
            context_prelude: list[str] = []
            lowered_context_name = _render_expression_with_prelude(
                statement=statement, expression=expression.args[0], prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_context_name is None:
                return None
            name_prelude, name_text = lowered_context_name
            context_prelude.extend(name_prelude)
            name_temp = f"__ct_arg_{line}_{col}_0"
            context_prelude.append(f"{prefix}Set {name_temp} to {name_text}.")
            if not expression.keywords:
                return context_prelude, "new context variable using " + name_temp
            if (len(expression.keywords) != 1
                    or expression.keywords[0].arg != "default"):
                return None
            lowered_context_default = _render_expression_with_prelude(
                statement=statement, expression=expression.keywords[0].value,
                prefix=prefix, indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_context_default is None:
                return None
            default_prelude, default_text = lowered_context_default
            context_prelude.extend(default_prelude)
            default_temp = f"__ct_arg_{line}_{col}_1"
            context_prelude.append(f"{prefix}Set {default_temp} to {default_text}.")
            return context_prelude, (
                "new context variable with default using "
                + _join_call_arguments([name_temp, default_temp])
            )
        if module_parts in {
            ("subprocess", "run"), ("subprocess", "Popen"),
            ("subprocess", "check_output"), ("subprocess", "check_call"),
            ("subprocess", "call"),
        }:
            subprocess_helper = {
                "run": "run process",
                "Popen": "start process",
                "check_output": "command output",
                "check_call": "check command",
                "call": "call command",
            }[module_parts[1]]
            subprocess_prelude: list[str] = []
            if expression.args:
                if len(expression.args) != 1 or isinstance(expression.args[0], ast.Starred):
                    return None
                lowered_subprocess_command = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[0], prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_subprocess_command is None:
                    return None
                command_prelude, command_text = lowered_subprocess_command
                subprocess_prelude.extend(command_prelude)
                command_temp = f"__ct_arg_{line}_{col}_0"
                subprocess_prelude.append(
                    f"{prefix}Set {command_temp} to {command_text}."
                )
                rendered_subprocess_command = command_temp
            else:
                rendered_subprocess_command = "nil"
            subprocess_chunks: list[str] = []
            subprocess_pending: list[str] = []
            for subprocess_index, subprocess_keyword in enumerate(
                expression.keywords, start=1
            ):
                lowered_subprocess_option = _render_expression_with_prelude(
                    statement=statement, expression=subprocess_keyword.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_subprocess_option is None:
                    return None
                option_prelude, option_text = lowered_subprocess_option
                subprocess_prelude.extend(option_prelude)
                option_temp = f"__ct_arg_{line}_{col}_{subprocess_index}"
                subprocess_prelude.append(
                    f"{prefix}Set {option_temp} to {option_text}."
                )
                if subprocess_keyword.arg is None:
                    if subprocess_pending:
                        literal_temp = f"__ct_arg_{line}_{col}_{subprocess_index}_kwl"
                        subprocess_prelude.append(
                            f"{prefix}Set {literal_temp} to "
                            + "{" + ", ".join(subprocess_pending) + "}."
                        )
                        subprocess_chunks.append(literal_temp)
                        subprocess_pending = []
                    subprocess_chunks.append(option_temp)
                else:
                    subprocess_pending.append(
                        f"{json.dumps(subprocess_keyword.arg)}: {option_temp}"
                    )
            if subprocess_pending:
                literal_temp = f"__ct_arg_{line}_{col}_kwl"
                subprocess_prelude.append(
                    f"{prefix}Set {literal_temp} to "
                    + "{" + ", ".join(subprocess_pending) + "}."
                )
                subprocess_chunks.append(literal_temp)
            if not subprocess_chunks:
                subprocess_options = "{}"
            elif len(subprocess_chunks) == 1:
                subprocess_options = subprocess_chunks[0]
            else:
                merge_temp = f"__ct_arg_{line}_{col}_kwo"
                subprocess_prelude.append(
                    f"{prefix}Set {merge_temp} to map merge all using ["
                    + ", ".join(subprocess_chunks) + "]."
                )
                subprocess_options = merge_temp
            prelude.extend(subprocess_prelude)
            return prelude, subprocess_helper + " using " + _join_call_arguments(
                [rendered_subprocess_command, subprocess_options]
            )
        if module_parts == ("threading", "Thread"):
            thread_prelude: list[str] = []
            thread_values: dict[str, str] = {}
            thread_positional: str | None = None

            def lower_thread_expr(node: ast.expr, index: int) -> str | None:
                lowered_thread = _render_expression_with_prelude(
                    statement=statement, expression=node, prefix=prefix, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_thread is None:
                    return None
                lowered_prelude, lowered_text = lowered_thread
                thread_prelude.extend(lowered_prelude)
                thread_temp = f"__ct_arg_{line}_{col}_{index}"
                thread_prelude.append(f"{prefix}Set {thread_temp} to {lowered_text}.")
                return thread_temp

            if expression.args:
                if len(expression.args) != 1 or isinstance(expression.args[0], ast.Starred):
                    return None
                thread_positional = lower_thread_expr(expression.args[0], 0)
                if thread_positional is None:
                    return None
            for thread_index, thread_keyword in enumerate(expression.keywords, start=1):
                if (thread_keyword.arg not in {"target", "args", "kwargs", "daemon", "name"}
                        or thread_keyword.arg in thread_values):
                    return None
                thread_value = lower_thread_expr(thread_keyword.value, thread_index)
                if thread_value is None:
                    return None
                thread_values[thread_keyword.arg] = thread_value
            if thread_positional is not None and "target" in thread_values:
                return None
            thread_ordered = [
                thread_values.get("target", thread_positional or "nil"),
                thread_values.get("args", "[]"),
                thread_values.get("kwargs", "{}"),
                thread_values.get("daemon", "nil"),
                thread_values.get("name", "nil"),
            ]
            prelude.extend(thread_prelude)
            return prelude, "new thread using " + _join_call_arguments(thread_ordered)
        if module_parts is not None:
            dynamic_module_call = module_parts[0].split(".", 1)[0] in _TRANSLATED_MODULES

            def lower_module_argument(node: ast.expr, index: int) -> str | None:
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=node, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                lowered_prelude, lowered_text = lowered
                prelude.extend(lowered_prelude)
                temp_name = f"__ct_arg_{line}_{col}_{index}"
                prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
                return temp_name

            if any(isinstance(argument, ast.Starred) for argument in expression.args):
                if not dynamic_module_call:
                    return None
                dynargs_temp = f"__ct_dynargs_{line}_{col}"
                prelude.append(f"{prefix}Set {dynargs_temp} to [].")
                for star_index, star_argument in enumerate(expression.args):
                    is_starred = isinstance(star_argument, ast.Starred)
                    star_node = star_argument.value if is_starred else star_argument
                    lowered_star = lower_module_argument(star_node, star_index)
                    if lowered_star is None:
                        return None
                    if is_starred:
                        star_list_temp = f"__ct_dynstar_{line}_{col}_{star_index}"
                        prelude.append(
                            f"{prefix}Set {star_list_temp} to list from using {lowered_star}."
                        )
                        prelude.append(
                            f"{prefix}Set {dynargs_temp} to list joined using "
                            f"{dynargs_temp} and {star_list_temp}."
                        )
                    else:
                        prelude.append(
                            f"{prefix}Set {dynargs_temp} to list joined using "
                            f"{dynargs_temp} and [{lowered_star}]."
                        )
                if expression.keywords:
                    dynamic_options = _render_prelude_options_map(
                        statement=statement,
                        keywords=expression.keywords,
                        prefix=prefix,
                        indent=indent,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=prelude,
                        line=line,
                        col=col,
                        temp_prefix="dynopt",
                    )
                    if dynamic_options is None:
                        return None
                    return prelude, (
                        "module function options using "
                        + json.dumps(module_parts[0])
                        + " and "
                        + json.dumps(module_parts[1])
                        + " and "
                        + dynargs_temp
                        + " and "
                        + dynamic_options
                    )
                return prelude, (
                    "module function using "
                    + json.dumps(module_parts[0])
                    + " and "
                    + json.dumps(module_parts[1])
                    + " and "
                    + dynargs_temp
                )
            special_module_options = (
                (module_parts == ("socket", "getaddrinfo") and len(expression.args) > 2)
                or (module_parts == ("json", "dumps")
                    and any(keyword.arg is None for keyword in expression.keywords))
                or (module_parts == ("httpx", "Timeout")
                    and bool(expression.args) and bool(expression.keywords))
                or (module_parts in {
                    ("concurrent.futures", "ThreadPoolExecutor"),
                    ("concurrent.futures", "ProcessPoolExecutor"),
                } and bool(expression.args) and bool(expression.keywords))
                or (module_parts[0] == "tempfile"
                    and module_parts[1] in {
                        "NamedTemporaryFile", "TemporaryFile",
                        "TemporaryDirectory", "mkdtemp", "mkstemp",
                    }
                    and bool(expression.args) and bool(expression.keywords))
            )
            if special_module_options and dynamic_module_call:
                special_args: list[str] = []
                for special_index, special_argument in enumerate(expression.args):
                    lowered_special = lower_module_argument(special_argument, special_index)
                    if lowered_special is None:
                        return None
                    special_args.append(lowered_special)
                special_args_text = "[" + ", ".join(special_args) + "]"
                if expression.keywords:
                    special_options = _render_prelude_options_map(
                        statement=statement,
                        keywords=expression.keywords,
                        prefix=prefix,
                        indent=indent,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=prelude,
                        line=line,
                        col=col,
                        temp_prefix="modopt",
                    )
                    if special_options is None:
                        return None
                    return prelude, (
                        "module function options using "
                        + json.dumps(module_parts[0])
                        + " and "
                        + json.dumps(module_parts[1])
                        + " and "
                        + special_args_text
                        + " and "
                        + special_options
                    )
                return prelude, (
                    "module function using "
                    + json.dumps(module_parts[0])
                    + " and "
                    + json.dumps(module_parts[1])
                    + " and "
                    + special_args_text
                )
            tz_keyword_index: int | None = None
            if expression.keywords:
                if (module_parts in {
                        ("datetime", "now"), ("datetime", "fromtimestamp"),
                        ("datetime.datetime", "now"), ("datetime.datetime", "fromtimestamp"),
                    }
                        and len(expression.keywords) == 1
                        and expression.keywords[0].arg == "tz"):
                    tz_keyword_index = len(expression.args)
                elif not dynamic_module_call:
                    return None
            module_arguments: list[str] = []
            module_nodes: list[ast.expr] = list(expression.args)
            if tz_keyword_index is not None:
                module_nodes.append(expression.keywords[0].value)
            for module_index, module_argument in enumerate(module_nodes):
                lowered_module_argument = _render_expression_with_prelude(
                    statement=statement, expression=module_argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_module_argument is None:
                    return None
                module_prelude, module_text = lowered_module_argument
                prelude.extend(module_prelude)
                module_temp = f"__ct_arg_{line}_{col}_{module_index}"
                prelude.append(f"{prefix}Set {module_temp} to {module_text}.")
                module_arguments.append(module_temp)
            module_shape = _module_call_shape(
                module_parts[0], module_parts[1], module_arguments
            )
            if module_shape is not None:
                return prelude, _render_module_call(module_shape)
            if dynamic_module_call:
                if expression.keywords:
                    dynamic_options = _render_prelude_options_map(
                        statement=statement,
                        keywords=expression.keywords,
                        prefix=prefix,
                        indent=indent,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=prelude,
                        line=line,
                        col=col,
                        temp_prefix="dynopt",
                    )
                    if dynamic_options is None:
                        return None
                    return prelude, _render_dynamic_module_call_options(
                        module_parts, module_arguments, dynamic_options
                    )
                return prelude, _render_dynamic_module_call(module_parts, module_arguments)
            return None
        if isinstance(expression.func, ast.Name):
            function_id = expression.func.id
            if (function_id in {"max", "min"}
                    and (any(isinstance(argument, ast.Starred)
                            and not isinstance(argument.value, (ast.List, ast.Tuple))
                            for argument in expression.args)
                         or (len(expression.args) > 3 and not expression.keywords))):
                max_args_temp = f"__ct_maxargs_{line}_{col}"
                prelude.append(f"{prefix}Set {max_args_temp} to [].")
                for max_index, max_argument in enumerate(expression.args):
                    max_starred = isinstance(max_argument, ast.Starred)
                    max_node = max_argument.value if max_starred else max_argument
                    lowered_max = _render_expression_with_prelude(
                        statement=statement, expression=max_node, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_max is None:
                        return None
                    max_prelude, max_text = lowered_max
                    prelude.extend(max_prelude)
                    max_temp = f"__ct_arg_{line}_{col}_{max_index}"
                    prelude.append(f"{prefix}Set {max_temp} to {max_text}.")
                    if max_starred:
                        max_star_list = f"__ct_maxstar_{line}_{col}_{max_index}"
                        prelude.append(
                            f"{prefix}Set {max_star_list} to list from using {max_temp}."
                        )
                        prelude.append(
                            f"{prefix}Set {max_args_temp} to list joined using "
                            f"{max_args_temp} and {max_star_list}."
                        )
                    else:
                        prelude.append(
                            f"{prefix}Set {max_args_temp} to list joined using "
                            f"{max_args_temp} and [{max_temp}]."
                        )
                helper_max = "largest of list" if function_id == "max" else "smallest of list"
                return prelude, f"{helper_max} using {max_args_temp}"
            if (function_id in {"compile", "exec", "eval"}
                    and function_id not in local_function_signatures):
                return None
            if function_id == "open":
                if (len(expression.args) not in (1, 2)
                        or any(isinstance(argument, ast.Starred) for argument in expression.args)):
                    return None
                open_prelude: list[str] = []
                open_index = 0

                def lower_open_expr(node: ast.expr) -> str | None:
                    nonlocal open_index
                    lowered_open = _render_expression_with_prelude(
                        statement=statement, expression=node, prefix=prefix, indent=indent,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_open is None:
                        return None
                    lowered_open_prelude, lowered_open_text = lowered_open
                    open_prelude.extend(lowered_open_prelude)
                    open_temp = f"__ct_arg_{line}_{col}_{open_index}"
                    open_index += 1
                    open_prelude.append(f"{prefix}Set {open_temp} to {lowered_open_text}.")
                    return open_temp

                lowered_open_path = lower_open_expr(expression.args[0])
                if lowered_open_path is None:
                    return None
                if len(expression.args) == 2:
                    lowered_open_mode = lower_open_expr(expression.args[1])
                    if lowered_open_mode is None:
                        return None
                else:
                    lowered_open_mode = '"r"'
                open_option_entries: list[str] = []
                for open_keyword in expression.keywords:
                    if open_keyword.arg is None:
                        return None
                    lowered_open_option = lower_open_expr(open_keyword.value)
                    if lowered_open_option is None:
                        return None
                    open_option_entries.append(
                        f"{json.dumps(open_keyword.arg)}: {lowered_open_option}"
                    )
                prelude.extend(open_prelude)
                return prelude, "open file using " + _join_call_arguments(
                    [lowered_open_path, lowered_open_mode,
                     _render_option_map(open_option_entries)]
                )
            if (function_id in _TYPING_CAST_NAMES
                    or (function_id == "cast"
                        and function_id not in _PARAMETER_NAMES
                        and function_id not in _ASSIGNED_NAMES)):
                if expression.keywords or len(expression.args) != 2:
                    return None
                return _render_expression_with_prelude(
                    statement=statement, expression=expression.args[1],
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
            if function_id in _TYPING_ONLY_NAMES:
                return None
            if function_id in {"list", "dict", "set"} and not expression.args and not expression.keywords:
                if function_id == "list":
                    return [], "[]"
                if function_id == "dict":
                    return [], "{}"
                return [], "set from using []"
            if (function_id in _BUILTIN_EXCEPTION_BASES
                    and not expression.keywords
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                error_argument_temps: list[str] = []
                for error_index, error_argument in enumerate(expression.args):
                    lowered_error_argument = _render_expression_with_prelude(
                        statement=statement, expression=error_argument,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_error_argument is None:
                        return None
                    error_argument_prelude, error_argument_text = lowered_error_argument
                    error_argument_temp = f"__ct_arg_{line}_{col}_{error_index}"
                    prelude.extend(error_argument_prelude)
                    prelude.append(
                        f"{prefix}Set {error_argument_temp} to {error_argument_text}."
                    )
                    error_argument_temps.append(error_argument_temp)
                return prelude, "new named error using " + _join_call_arguments([
                    json.dumps(function_id),
                    "[" + ", ".join(error_argument_temps) + "]",
                ])
            if (function_id == "dict" and len(expression.args) <= 1
                    and expression.keywords
                    and any(keyword.arg is None for keyword in expression.keywords)):
                if any(isinstance(argument, ast.Starred) for argument in expression.args):
                    return None
                spread_dict_prelude: list[str] = []
                spread_dict_chunks: list[str] = []
                if expression.args:
                    lowered_base = _render_expression_with_prelude(
                        statement=statement, expression=expression.args[0],
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_base is None:
                        return None
                    base_prelude, base_text = lowered_base
                    spread_dict_prelude.extend(base_prelude)
                    base_temp = f"__ct_map_{line}_{col}_base"
                    spread_dict_prelude.append(f"{prefix}Set {base_temp} to {base_text}.")
                    spread_dict_chunks.append(base_temp)
                spread_pending: list[str] = []
                spread_index = 0
                for spread_keyword in expression.keywords:
                    lowered_spread = _render_expression_with_prelude(
                        statement=statement, expression=spread_keyword.value,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_spread is None:
                        return None
                    spread_prelude, spread_text = lowered_spread
                    spread_dict_prelude.extend(spread_prelude)
                    spread_temp = f"__ct_map_{line}_{col}_{spread_index}"
                    spread_index += 1
                    spread_dict_prelude.append(f"{prefix}Set {spread_temp} to {spread_text}.")
                    if spread_keyword.arg is None:
                        if spread_pending:
                            pending_temp = f"__ct_map_{line}_{col}_lit{spread_index}"
                            spread_dict_prelude.append(
                                f"{prefix}Set {pending_temp} to "
                                + "{" + ", ".join(spread_pending) + "}."
                            )
                            spread_dict_chunks.append(pending_temp)
                            spread_pending = []
                        spread_dict_chunks.append(spread_temp)
                    else:
                        spread_pending.append(
                            f"{json.dumps(spread_keyword.arg)}: {spread_temp}"
                        )
                if spread_pending:
                    pending_temp = f"__ct_map_{line}_{col}_last"
                    spread_dict_prelude.append(
                        f"{prefix}Set {pending_temp} to "
                        + "{" + ", ".join(spread_pending) + "}."
                    )
                    spread_dict_chunks.append(pending_temp)
                prelude.extend(spread_dict_prelude)
                return prelude, "map merge all using [" + ", ".join(spread_dict_chunks) + "]"
            if (function_id == "dict" and len(expression.args) <= 1
                    and expression.keywords
                    and all(keyword.arg is not None for keyword in expression.keywords)
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                dict_kw_prelude: list[str] = []
                dict_kw_entries: list[str] = []
                dict_kw_ok = True
                for keyword_index, keyword in enumerate(expression.keywords):
                    lowered_dict_kw = _render_expression_with_prelude(
                        statement=statement, expression=keyword.value, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_dict_kw is None:
                        dict_kw_ok = False
                        break
                    kw_prelude, kw_text = lowered_dict_kw
                    dict_kw_prelude.extend(kw_prelude)
                    if _has_nesting_hazard(kw_text):
                        kw_temp = f"__ct_arg_{line}_{col}_dk{keyword_index}"
                        dict_kw_prelude.append(f"{prefix}Set {kw_temp} to {kw_text}.")
                        kw_text = kw_temp
                    dict_kw_entries.append(f"{json.dumps(keyword.arg)}: {kw_text}")
                if dict_kw_ok and dict_kw_entries:
                    if expression.args:
                        lowered_dict_base = _render_expression_with_prelude(
                            statement=statement, expression=expression.args[0],
                            prefix=prefix, indent=indent, in_function=in_function,
                            local_function_signatures=local_function_signatures,
                        )
                        if lowered_dict_base is None:
                            return None
                        dict_base_prelude, dict_base_text = lowered_dict_base
                        dict_kw_prelude.extend(dict_base_prelude)
                        if _has_nesting_hazard(dict_base_text):
                            dict_base_temp = f"__ct_arg_{line}_{col}_db"
                            dict_kw_prelude.append(
                                f"{prefix}Set {dict_base_temp} to {dict_base_text}."
                            )
                            dict_base_text = dict_base_temp
                        prelude.extend(dict_kw_prelude)
                        return prelude, (
                            "map from base and named entries using "
                            + _join_call_arguments([
                                dict_base_text,
                                "{" + ", ".join(dict_kw_entries) + "}",
                            ])
                        )
                    prelude.extend(dict_kw_prelude)
                    return prelude, (
                        "map from named entries using {"
                        + ", ".join(dict_kw_entries)
                        + "}"
                    )
            if function_id == "__import__" and expression.keywords:
                if (len(expression.args) != 1
                        or any(isinstance(argument, ast.Starred) for argument in expression.args)
                        or any(keyword.arg is None for keyword in expression.keywords)):
                    return None
                lowered_import_name = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[0], prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_import_name is None:
                    return None
                import_name_prelude, import_name_text = lowered_import_name
                prelude.extend(import_name_prelude)
                import_option_entries: list[str] = []
                import_options_ok = True
                for keyword_index, keyword in enumerate(expression.keywords):
                    lowered_import_option = _render_expression_with_prelude(
                        statement=statement, expression=keyword.value, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_import_option is None:
                        import_options_ok = False
                        break
                    option_prelude, option_text = lowered_import_option
                    prelude.extend(option_prelude)
                    if _has_nesting_hazard(option_text):
                        option_temp = f"__ct_arg_{line}_{col}_im{keyword_index}"
                        prelude.append(f"{prefix}Set {option_temp} to {option_text}.")
                        option_text = option_temp
                    import_option_entries.append(
                        f"{json.dumps(keyword.arg)}: {option_text}"
                    )
                if import_options_ok and import_option_entries:
                    return prelude, (
                        "import module with options using "
                        + _join_call_arguments([
                            import_name_text,
                            "{" + ", ".join(import_option_entries) + "}",
                        ])
                    )
            if (function_id == "sorted" and expression.keywords
                    and len(expression.args) == 1
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)
                    and all(keyword.arg in {"key", "reverse"}
                            for keyword in expression.keywords)):
                sorted_reverse = False
                sorted_key_node: ast.expr | None = None
                sorted_ok = True
                for sorted_keyword in expression.keywords:
                    if sorted_keyword.arg == "reverse":
                        sorted_flag = sorted_keyword.value
                        if not (isinstance(sorted_flag, ast.Constant)
                                and isinstance(sorted_flag.value, bool)):
                            sorted_ok = False
                            break
                        sorted_reverse = sorted_flag.value
                    else:
                        sorted_key_node = sorted_keyword.value
                if sorted_ok:
                    lowered_sorted_items = _render_expression_with_prelude(
                        statement=statement, expression=expression.args[0],
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_sorted_items is None:
                        return None
                    sorted_items_prelude, sorted_items_text = lowered_sorted_items
                    prelude.extend(sorted_items_prelude)
                    if _has_nesting_hazard(sorted_items_text):
                        sorted_items_temp = f"__ct_arg_{line}_{col}_so0"
                        prelude.append(
                            f"{prefix}Set {sorted_items_temp} to {sorted_items_text}."
                        )
                        sorted_items_text = sorted_items_temp
                    if sorted_key_node is not None:
                        sorted_key_target = sorted_key_node
                        if isinstance(sorted_key_target, ast.Attribute):
                            sorted_key_target = (
                                _bound_method_lambda(sorted_key_target)
                                or sorted_key_target
                            )
                        if isinstance(sorted_key_target, ast.Lambda):
                            direct_key_text = _render_expression(
                                sorted_key_target, local_function_signatures
                            )
                            if direct_key_text is not None:
                                sorted_key_text = direct_key_text
                            else:
                                lowered_sorted_key = _render_expression_with_prelude(
                                    statement=statement, expression=sorted_key_target,
                                    prefix=prefix, indent=indent, in_function=in_function,
                                    local_function_signatures=local_function_signatures,
                                )
                                if lowered_sorted_key is None:
                                    return None
                                sorted_key_prelude, sorted_key_text = lowered_sorted_key
                                prelude.extend(sorted_key_prelude)
                        else:
                            lowered_sorted_key = _render_expression_with_prelude(
                                statement=statement, expression=sorted_key_target,
                                prefix=prefix, indent=indent, in_function=in_function,
                                local_function_signatures=local_function_signatures,
                            )
                            if lowered_sorted_key is None:
                                return None
                            sorted_key_prelude, sorted_key_text = lowered_sorted_key
                            prelude.extend(sorted_key_prelude)
                        if _has_nesting_hazard(sorted_key_text):
                            sorted_key_temp = f"__ct_arg_{line}_{col}_so1"
                            prelude.append(
                                f"{prefix}Set {sorted_key_temp} to {sorted_key_text}."
                            )
                            sorted_key_text = sorted_key_temp
                        sorted_helper = (
                            "sorted items descending by" if sorted_reverse
                            else "sorted items by"
                        )
                        return prelude, (
                            f"{sorted_helper} using {sorted_items_text}, "
                            f"and {sorted_key_text}"
                        )
                    sorted_helper = (
                        "sorted items descending" if sorted_reverse
                        else "sorted items"
                    )
                    return prelude, f"{sorted_helper} using {sorted_items_text}"
            if (function_id == "input" and not expression.keywords
                    and len(expression.args) <= 1
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                if not expression.args:
                    return prelude, "read input line"
                lowered_prompt = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[0], prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_prompt is None:
                    return None
                prompt_prelude, prompt_text = lowered_prompt
                prelude.extend(prompt_prelude)
                if _has_nesting_hazard(prompt_text):
                    prompt_temp = f"__ct_arg_{line}_{col}_0"
                    prelude.append(f"{prefix}Set {prompt_temp} to {prompt_text}.")
                    prompt_text = prompt_temp
                return prelude, "read input line with prompt using " + prompt_text
            if (function_id in {"max", "min"}
                    and expression.keywords
                    and len(expression.args) == 1
                    and not isinstance(expression.args[0], ast.Starred)
                    and all(keyword.arg in {"key", "default"}
                            for keyword in expression.keywords)):
                lowered_max_arg = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[0],
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_max_arg is None:
                    return None
                max_arg_prelude, max_arg_text = lowered_max_arg
                prelude.extend(max_arg_prelude)
                max_arg_temp = f"__ct_arg_{line}_{col}_0"
                prelude.append(f"{prefix}Set {max_arg_temp} to {max_arg_text}.")
                keyword_values = {keyword.arg: keyword.value for keyword in expression.keywords}
                max_key_text = None
                max_default_text = None
                if "key" in keyword_values:
                    key_node = keyword_values["key"]
                    if isinstance(key_node, ast.Attribute):
                        key_node = _bound_method_lambda(key_node) or key_node
                    lowered_max_key = _render_expression_with_prelude(
                        statement=statement, expression=key_node,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_max_key is None:
                        return None
                    max_key_prelude, max_key_text = lowered_max_key
                    prelude.extend(max_key_prelude)
                    if _has_nesting_hazard(max_key_text):
                        max_key_temp = f"__ct_arg_{line}_{col}_key"
                        prelude.append(f"{prefix}Set {max_key_temp} to {max_key_text}.")
                        max_key_text = max_key_temp
                if "default" in keyword_values:
                    lowered_max_default = _render_expression_with_prelude(
                        statement=statement, expression=keyword_values["default"],
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_max_default is None:
                        return None
                    max_default_prelude, max_default_text = lowered_max_default
                    prelude.extend(max_default_prelude)
                    if _has_nesting_hazard(max_default_text):
                        max_default_temp = f"__ct_arg_{line}_{col}_default"
                        prelude.append(f"{prefix}Set {max_default_temp} to {max_default_text}.")
                        max_default_text = max_default_temp
                if max_key_text is not None and max_default_text is not None:
                    helper = ("largest item by default" if function_id == "max"
                              else "smallest item by default")
                    return prelude, f"{helper} using {max_arg_temp}, {max_key_text}, and {max_default_text}"
                if max_key_text is not None:
                    helper = "largest item by" if function_id == "max" else "smallest item by"
                    return prelude, f"{helper} using {max_arg_temp}, and {max_key_text}"
                helper = ("largest of list default" if function_id == "max"
                          else "smallest of list default")
                return prelude, f"{helper} using {max_arg_temp}, and {max_default_text}"
            if function_id == "super" and len(expression.args) == 2 and not expression.keywords:
                super_cls = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[0],
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                super_inst = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[1],
                    prefix=prefix, indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if super_cls is not None and super_inst is not None:
                    cls_prelude, cls_text = super_cls
                    inst_prelude, inst_text = super_inst
                    prelude.extend(cls_prelude)
                    prelude.extend(inst_prelude)
                    return prelude, f"super object using {cls_text} and {inst_text}"
            if _is_callback_call_name(function_id, local_function_signatures):
                has_starred = any(
                    isinstance(argument, ast.Starred) for argument in expression.args
                )
                if not expression.keywords and not has_starred:
                    callback_arguments: list[str] = []
                    for callback_index, callback_argument in enumerate(expression.args):
                        lowered_callback_argument = _render_expression_with_prelude(
                            statement=statement, expression=callback_argument, prefix=prefix,
                            indent=indent, in_function=in_function,
                            local_function_signatures=local_function_signatures,
                        )
                        if lowered_callback_argument is None:
                            return None
                        callback_prelude, callback_text = lowered_callback_argument
                        prelude.extend(callback_prelude)
                        callback_temp = f"__ct_arg_{line}_{col}_{callback_index}"
                        prelude.append(f"{prefix}Set {callback_temp} to {callback_text}.")
                        callback_arguments.append(callback_temp)
                    return prelude, _render_invoke_callback(function_id, callback_arguments)
                callback_arguments_temp = f"__ct_cbargs_{line}_{col}"
                prelude.append(f"{prefix}Set {callback_arguments_temp} to [].")
                for callback_index, callback_argument in enumerate(expression.args):
                    starred_argument = isinstance(callback_argument, ast.Starred)
                    argument_expression = (
                        callback_argument.value if starred_argument else callback_argument
                    )
                    lowered_callback_argument = _render_expression_with_prelude(
                        statement=statement, expression=argument_expression, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_callback_argument is None:
                        return None
                    callback_prelude, callback_text = lowered_callback_argument
                    prelude.extend(callback_prelude)
                    callback_temp = f"__ct_arg_{line}_{col}_{callback_index}"
                    prelude.append(f"{prefix}Set {callback_temp} to {callback_text}.")
                    if starred_argument:
                        starred_list_temp = f"__ct_starlist_{line}_{col}_{callback_index}"
                        prelude.append(
                            f"{prefix}Set {starred_list_temp} to list from using {callback_temp}."
                        )
                        prelude.append(
                            f"{prefix}Set {callback_arguments_temp} to list joined using "
                            f"{callback_arguments_temp} and {starred_list_temp}."
                        )
                    else:
                        prelude.append(
                            f"{prefix}Set {callback_arguments_temp} to list joined using "
                            f"{callback_arguments_temp} and [{callback_temp}]."
                        )
                if expression.keywords:
                    callback_options = _render_prelude_options_map(
                        statement=statement,
                        keywords=expression.keywords,
                        prefix=prefix,
                        indent=indent,
                        in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=prelude,
                        line=line,
                        col=col,
                        temp_prefix="cbopt",
                    )
                    if callback_options is None:
                        return None
                else:
                    callback_options = "{}"
                return prelude, _render_invoke_callback_options(
                    function_id, callback_arguments_temp, callback_options
                )
            if (_is_unresolved_global_call(function_id, local_function_signatures)
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                global_prelude: list[str] = []
                global_arguments = []
                global_args_ok = True
                for global_index, argument in enumerate(expression.args):
                    lowered_argument = _render_expression_with_prelude(
                        statement=statement, expression=argument, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_argument is None:
                        global_args_ok = False
                        break
                    argument_prelude, argument_text = lowered_argument
                    global_prelude.extend(argument_prelude)
                    argument_temp = f"__ct_arg_{line}_{col}_{global_index}"
                    global_prelude.append(f"{prefix}Set {argument_temp} to {argument_text}.")
                    global_arguments.append(argument_temp)
                if global_args_ok and expression.keywords:
                    global_options = _render_prelude_options_map(
                        statement=statement, keywords=expression.keywords,
                        prefix=prefix, indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                        prelude=global_prelude, line=line, col=col, temp_prefix="gkw",
                    )
                    if global_options is not None:
                        prelude.extend(global_prelude)
                        return prelude, (
                            "call global function options using "
                            + json.dumps(function_id)
                            + " and ["
                            + ", ".join(global_arguments)
                            + "] and "
                            + global_options
                        )
                if global_args_ok and not expression.keywords:
                    prelude.extend(global_prelude)
                    return prelude, (
                        "call global function using "
                        + json.dumps(function_id)
                        + " and ["
                        + ", ".join(global_arguments)
                        + "]"
                    )
            function_name = _rendered_call_function_name(function_id, expression)
            variadic_signature = _lookup_call_signature(
                local_function_signatures, function_id, expression
            )
            if (variadic_signature is not None
                    and variadic_signature.kwarg_name is not None
                    and not expression.args
                    and any(keyword.arg is None for keyword in expression.keywords)):
                kwmap_options = _render_prelude_options_map(
                    statement=statement, keywords=expression.keywords, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=prelude, line=line, col=col, temp_prefix="kwmap",
                )
                if kwmap_options is None:
                    return None
                kwmap_names = "[" + ", ".join(
                    json.dumps(name) for name in variadic_signature.parameter_names
                ) + "]"
                return prelude, (
                    "call callback keyword map using callback "
                    + _scheda_function_name(function_id)
                    + " and "
                    + kwmap_names
                    + " and true and "
                    + kwmap_options
                )
            if (variadic_signature is not None
                    and variadic_signature.kwarg_name is None
                    and variadic_signature.vararg_name is not None
                    and variadic_signature.keyword_defaults
                    and len(expression.keywords) == 1
                    and expression.keywords[0].arg is None):
                fixed_count = variadic_signature.positional_parameter_count
                kwonly_names = list(
                    variadic_signature.parameter_names[fixed_count:]
                )
                kwonly_defaults = dict(variadic_signature.keyword_defaults)
                if all(name in kwonly_defaults for name in kwonly_names):
                    fixed_nodes: list[ast.expr] = []
                    vararg_nodes: list[ast.expr] = []
                    spread_ok = True
                    for argument_index, argument in enumerate(expression.args):
                        if isinstance(argument, ast.Starred):
                            if argument_index < fixed_count:
                                spread_ok = False
                                break
                            vararg_nodes.append(argument)
                        elif len(fixed_nodes) < fixed_count:
                            fixed_nodes.append(argument)
                        else:
                            vararg_nodes.append(argument)
                    if spread_ok and len(fixed_nodes) < fixed_count:
                        defaults_needed = fixed_count - len(fixed_nodes)
                        if len(variadic_signature.default_values) >= defaults_needed:
                            fixed_nodes.extend(
                                variadic_signature.default_values[-defaults_needed:]
                            )
                        else:
                            spread_ok = False
                    if spread_ok and len(fixed_nodes) == fixed_count:
                        spread_prelude: list[str] = []
                        fixed_temps: list[str] = []
                        fixed_ok = True
                        for fixed_index, fixed_node in enumerate(fixed_nodes):
                            lowered_fixed = _render_expression_with_prelude(
                                statement=statement, expression=fixed_node,
                                prefix=prefix, indent=indent,
                                in_function=in_function,
                                local_function_signatures=local_function_signatures,
                            )
                            if lowered_fixed is None:
                                fixed_ok = False
                                break
                            fixed_prelude, fixed_text = lowered_fixed
                            spread_prelude.extend(fixed_prelude)
                            fixed_temp = f"__ct_vararg_fixed_{line}_{col}_{fixed_index}"
                            spread_prelude.append(
                                f"{prefix}Set {fixed_temp} to {fixed_text}."
                            )
                            fixed_temps.append(fixed_temp)
                        if fixed_ok:
                            varargs_temp = f"__ct_varargs_{line}_{col}"
                            if not vararg_nodes:
                                spread_prelude.append(
                                    f"{prefix}Set {varargs_temp} to []."
                                )
                            else:
                                spread_prelude.append(
                                    f"{prefix}Set {varargs_temp} to []."
                                )
                                varargs_ok = True
                                for vararg_index, vararg_node in enumerate(vararg_nodes):
                                    if isinstance(vararg_node, ast.Starred):
                                        lowered_vararg = _render_expression_with_prelude(
                                            statement=statement, expression=vararg_node.value,
                                            prefix=prefix, indent=indent,
                                            in_function=in_function,
                                            local_function_signatures=local_function_signatures,
                                        )
                                        if lowered_vararg is None:
                                            varargs_ok = False
                                            break
                                        vararg_prelude, vararg_text = lowered_vararg
                                        spread_prelude.extend(vararg_prelude)
                                        vararg_list_temp = (
                                            f"__ct_vararg_part_{line}_{col}_{vararg_index}"
                                        )
                                        spread_prelude.append(
                                            f"{prefix}Set {vararg_list_temp} to list from using {vararg_text}."
                                        )
                                        spread_prelude.append(
                                            f"{prefix}Set {varargs_temp} to list joined using {varargs_temp} and {vararg_list_temp}."
                                        )
                                    else:
                                        lowered_vararg = _render_expression_with_prelude(
                                            statement=statement, expression=vararg_node,
                                            prefix=prefix, indent=indent,
                                            in_function=in_function,
                                            local_function_signatures=local_function_signatures,
                                        )
                                        if lowered_vararg is None:
                                            varargs_ok = False
                                            break
                                        vararg_prelude, vararg_text = lowered_vararg
                                        spread_prelude.extend(vararg_prelude)
                                        vararg_item_temp = (
                                            f"__ct_vararg_item_{line}_{col}_{vararg_index}"
                                        )
                                        spread_prelude.append(
                                            f"{prefix}Set {vararg_item_temp} to {vararg_text}."
                                        )
                                        spread_prelude.append(
                                            f"{prefix}Set {varargs_temp} to list with using {varargs_temp} and {vararg_item_temp}."
                                        )
                                if varargs_ok:
                                    lowered_mapping = _render_expression_with_prelude(
                                        statement=statement,
                                        expression=expression.keywords[0].value,
                                        prefix=prefix, indent=indent,
                                        in_function=in_function,
                                        local_function_signatures=local_function_signatures,
                                    )
                                    if lowered_mapping is not None:
                                        mapping_prelude, mapping_text = lowered_mapping
                                        spread_prelude.extend(mapping_prelude)
                                        mapping_temp = f"__ct_vararg_map_{line}_{col}"
                                        spread_prelude.append(
                                            f"{prefix}Set {mapping_temp} to {mapping_text}."
                                        )
                                        defaults_temps: list[str] = []
                                        defaults_ok = True
                                        for _, kwonly_name in enumerate(kwonly_names):
                                            lowered_default = _render_expression_with_prelude(
                                                statement=statement,
                                                expression=kwonly_defaults[kwonly_name],
                                                prefix=prefix, indent=indent,
                                                in_function=in_function,
                                                local_function_signatures=local_function_signatures,
                                            )
                                            if lowered_default is None:
                                                defaults_ok = False
                                                break
                                            default_prelude, default_text = lowered_default
                                            spread_prelude.extend(default_prelude)
                                            defaults_temps.append(default_text)
                                        if defaults_ok:
                                            prelude.extend(spread_prelude)
                                            names_literal = "[" + ", ".join(
                                                json.dumps(name) for name in kwonly_names
                                            ) + "]"
                                            defaults_literal = "[" + ", ".join(defaults_temps) + "]"
                                            return prelude, (
                                                "call variadic keyword map using "
                                                + _join_call_arguments([
                                                    "callback " + _scheda_function_name(function_id),
                                                    "[" + ", ".join(fixed_temps) + "]",
                                                    varargs_temp,
                                                    names_literal,
                                                    defaults_literal,
                                                    mapping_temp,
                                                ])
                                            )
            if (variadic_signature is not None
                    and variadic_signature.kwarg_name is not None
                    and not variadic_signature.parameter_names
                    and any(isinstance(argument, ast.Starred)
                            for argument in expression.args)):
                kwonly_args_temp = f"__ct_kwargs_{line}_{col}"
                prelude.append(f"{prefix}Set {kwonly_args_temp} to [].")
                for kwonly_index, kwonly_argument in enumerate(expression.args):
                    kwonly_starred = isinstance(kwonly_argument, ast.Starred)
                    kwonly_node = kwonly_argument.value if kwonly_starred else kwonly_argument
                    lowered_kwonly = _render_expression_with_prelude(
                        statement=statement, expression=kwonly_node, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_kwonly is None:
                        return None
                    kwonly_prelude, kwonly_text = lowered_kwonly
                    prelude.extend(kwonly_prelude)
                    kwonly_temp = f"__ct_arg_{line}_{col}_{kwonly_index}"
                    prelude.append(f"{prefix}Set {kwonly_temp} to {kwonly_text}.")
                    if kwonly_starred:
                        kwonly_star_list = f"__ct_starlist_{line}_{col}_{kwonly_index}"
                        prelude.append(
                            f"{prefix}Set {kwonly_star_list} to list from using {kwonly_temp}."
                        )
                        prelude.append(
                            f"{prefix}Set {kwonly_args_temp} to list joined using "
                            f"{kwonly_args_temp} and {kwonly_star_list}."
                        )
                    else:
                        prelude.append(
                            f"{prefix}Set {kwonly_args_temp} to list joined using "
                            f"{kwonly_args_temp} and [{kwonly_temp}]."
                        )
                kwonly_options = _render_prelude_options_map(
                    statement=statement, keywords=expression.keywords, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=prelude, line=line, col=col, temp_prefix="kwonly",
                )
                if kwonly_options is None:
                    return None
                return prelude, (
                    "call keyword only callback using callback "
                    + function_name
                    + " and "
                    + kwonly_args_temp
                    + " and "
                    + kwonly_options
                )
            if (variadic_signature is not None
                    and (variadic_signature.vararg_name is not None
                         or variadic_signature.kwarg_name is not None)):
                variadic_texts = _render_variadic_call_prelude(
                    statement=statement, expression=expression,
                    signature=variadic_signature, prefix=prefix, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=prelude, line=line, col=col,
                )
                if variadic_texts is None:
                    return None
                if not variadic_texts:
                    return prelude, function_name
                return prelude, function_name + " using " + _join_call_arguments(
                    variadic_texts
                )
            if (function_id == "next" and not expression.keywords
                    and len(expression.args) == 2
                    and not any(isinstance(argument, ast.Starred)
                                for argument in expression.args)):
                next_prelude: list[str] = []
                next_arguments: list[str] = []
                for next_index, next_argument in enumerate(expression.args):
                    lowered_next_argument = _render_expression_with_prelude(
                        statement=statement, expression=next_argument, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_next_argument is None:
                        return None
                    next_argument_prelude, next_argument_text = lowered_next_argument
                    next_prelude.extend(next_argument_prelude)
                    next_temp = f"__ct_arg_{line}_{col}_{next_index}"
                    next_prelude.append(f"{prefix}Set {next_temp} to {next_argument_text}.")
                    next_arguments.append(next_temp)
                prelude.extend(next_prelude)
                return prelude, "next item using " + _join_call_arguments(next_arguments)
            if (function_id == "isinstance" and not expression.keywords
                    and len(expression.args) == 2):
                helpers = _isinstance_helper_names(expression.args[1])
                lowered_value = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[0], prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_value is None:
                    return None
                value_prelude, value_text = lowered_value
                value_temp = f"__ct_arg_{line}_{col}_0"
                prelude.extend(value_prelude)
                prelude.append(f"{prefix}Set {value_temp} to {value_text}.")
                if helpers is not None:
                    return prelude, _join_isinstance_helpers(helpers, value_temp)
                lowered_type = _render_expression_with_prelude(
                    statement=statement, expression=expression.args[1], prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_type is None:
                    return None
                type_prelude, type_text = lowered_type
                type_temp = f"__ct_arg_{line}_{col}_1"
                prelude.extend(type_prelude)
                prelude.append(f"{prefix}Set {type_temp} to {type_text}.")
                return prelude, f"isinstance dynamic using {value_temp} and {type_temp}"
            if (function_id == "getattr" and not expression.keywords
                    and len(expression.args) in (2, 3)):
                module_getattr = _render_module_getattr_expression(
                    expression, local_function_signatures
                )
                if module_getattr is not None:
                    return prelude, module_getattr
                getattr_prelude: list[str] = []
                getattr_arguments: list[str] = []
                for argument_index, argument in enumerate(expression.args):
                    lowered_argument = _render_expression_with_prelude(
                        statement=statement, expression=argument, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_argument is None:
                        return None
                    argument_prelude, argument_text = lowered_argument
                    getattr_prelude.extend(argument_prelude)
                    getattr_temp = f"__ct_arg_{line}_{col}_{argument_index}"
                    getattr_prelude.append(f"{prefix}Set {getattr_temp} to {argument_text}.")
                    getattr_arguments.append(getattr_temp)
                helper = "attribute of" if len(getattr_arguments) == 2 else "attribute of or"
                prelude.extend(getattr_prelude)
                return prelude, helper + " using " + _join_call_arguments(getattr_arguments)
            if (function_id == "hasattr" and not expression.keywords
                    and len(expression.args) == 2):
                hasattr_prelude: list[str] = []
                hasattr_arguments: list[str] = []
                for argument_index, argument in enumerate(expression.args):
                    lowered_argument = _render_expression_with_prelude(
                        statement=statement, expression=argument, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_argument is None:
                        return None
                    argument_prelude, argument_text = lowered_argument
                    hasattr_prelude.extend(argument_prelude)
                    hasattr_temp = f"__ct_arg_{line}_{col}_{argument_index}"
                    hasattr_prelude.append(f"{prefix}Set {hasattr_temp} to {argument_text}.")
                    hasattr_arguments.append(hasattr_temp)
                prelude.extend(hasattr_prelude)
                return prelude, "has attribute using " + _join_call_arguments(hasattr_arguments)
            if function_id == "dict" and not expression.args and expression.keywords:
                dict_prelude: list[str] = []
                dict_entries: list[str] = []
                for dict_index, keyword in enumerate(expression.keywords):
                    if keyword.arg is None:
                        return None
                    lowered_kw = _render_expression_with_prelude(
                        statement=statement, expression=keyword.value, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_kw is None:
                        return None
                    kw_prelude, kw_text = lowered_kw
                    dict_prelude.extend(kw_prelude)
                    kw_temp = f"__ct_arg_{line}_{col}_{dict_index}"
                    dict_prelude.append(f"{prefix}Set {kw_temp} to {kw_text}.")
                    dict_entries.append(f"{json.dumps(keyword.arg)}: {kw_temp}")
                prelude.extend(dict_prelude)
                return prelude, "{" + ", ".join(dict_entries) + "}"
            if expression.keywords and function_id == "range":
                return None
            expanded = _expand_call_spreads(expression)
            if expanded is None:
                return None
            expanded_args, expanded_keywords = expanded
            rendered_args: list[str] = []
            arg_index = 0
            for arg in expanded_args:
                arg_temp = f"__ct_arg_{line}_{col}_{arg_index}"
                arg_index += 1
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=arg, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                arg_prelude, arg_text = lowered
                prelude.extend(arg_prelude)
                prelude.append(f"{prefix}Set {arg_temp} to {arg_text}.")
                rendered_args.append(arg_temp)
            for keyword in expanded_keywords:
                kw_temp = f"__ct_arg_{line}_{col}_{arg_index}"
                arg_index += 1
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=keyword.value, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                kw_prelude, kw_text = lowered
                prelude.extend(kw_prelude)
                prelude.append(f"{prefix}Set {kw_temp} to {kw_text}.")
                rendered_args.append(f"{keyword.arg} as {kw_temp}")
            if (function_id == "int" and len(rendered_args) == 2
                    and not expression.keywords):
                function_name = "integer from base"
            if (function_id == "iter" and len(rendered_args) == 2
                    and not expression.keywords):
                function_name = "iterator from with sentinel"
            if (function_id == "enumerate"
                    and not expression.args == []
                    and [keyword.arg for keyword in expression.keywords] == ["start"]):
                function_name = "indexed items from"
                rendered_args = [
                    rendered_argument.partition(" as ")[2]
                    if rendered_argument.startswith("start as ")
                    else rendered_argument
                    for rendered_argument in rendered_args
                ]
            if function_id == "pow" and len(rendered_args) == 3 and not expression.keywords:
                function_name = "power modulus"
            if (function_id == "Counter"
                    and function_id not in _CLASS_NAMES
                    and function_id not in local_function_signatures
                    and not expression.keywords):
                if not rendered_args:
                    function_name = "new counter"
                elif len(rendered_args) == 1:
                    function_name = "counted items"
            if function_id == "property":
                if len(rendered_args) >= 4:
                    function_name = "make property using getter setter deleter and doc"
                elif len(rendered_args) >= 2 or expression.keywords:
                    function_name = "make property using getter and doc"
                    if len(rendered_args) == 1:
                        rendered_args.append("nil")
                else:
                    function_name = "make property using getter"
            if function_id == "range":
                if len(rendered_args) == 1:
                    function_name = "range numbers step"
                    rendered_args = ["0", rendered_args[0], "1"]
                elif len(rendered_args) == 2:
                    function_name = "range numbers step"
                    rendered_args = [rendered_args[0], rendered_args[1], "1"]
                elif len(rendered_args) == 3:
                    function_name = "range numbers step"
                else:
                    return None
            signature = _lookup_call_signature(local_function_signatures, function_id, expression)
            if signature is not None and not expression.keywords:
                rendered_args = _apply_local_function_defaults_with_prelude(
                    signature=signature,
                    rendered_args=rendered_args,
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    prelude=prelude,
                    line=line,
                    col=col,
                )
                if rendered_args is None:
                    return None
                rendered_args = _apply_local_keyword_defaults_with_prelude(
                    signature=signature,
                    rendered_args=rendered_args,
                    provided_names=set(),
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    prelude=prelude,
                    line=line,
                    col=col,
                )
                if rendered_args is None:
                    return None
            if signature is not None and expanded_keywords:
                keyword_expanded = _apply_local_keyword_defaults_with_prelude(
                    signature=signature,
                    rendered_args=rendered_args,
                    provided_names={
                        keyword.arg for keyword in expanded_keywords if keyword.arg
                    },
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    prelude=prelude,
                    line=line,
                    col=col,
                )
                if keyword_expanded is None:
                    return None
                rendered_args = keyword_expanded
            if any(_has_nesting_hazard(arg) for arg in rendered_args):
                hoisted_args: list[str] = []
                for expanded_index, expanded_arg in enumerate(rendered_args):
                    if not _has_nesting_hazard(expanded_arg):
                        hoisted_args.append(expanded_arg)
                        continue
                    hoist_temp = f"__ct_arg_{line}_{col}_d{expanded_index}"
                    if " as " in expanded_arg:
                        arg_name, arg_value = expanded_arg.split(" as ", 1)
                        prelude.append(f"{prefix}Set {hoist_temp} to {arg_value}.")
                        hoisted_args.append(f"{arg_name} as {hoist_temp}")
                    else:
                        prelude.append(f"{prefix}Set {hoist_temp} to {expanded_arg}.")
                        hoisted_args.append(hoist_temp)
                rendered_args = hoisted_args
            if not rendered_args:
                return prelude, function_name
            return prelude, function_name + " using " + _join_call_arguments(rendered_args)
        if isinstance(expression.func, ast.Attribute):
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id == "object"
                    and expression.func.value.id not in _ASSIGNED_NAMES
                    and expression.func.value.id not in _ACTIVE_PARAMETER_NAMES
                    and not expression.keywords):
                object_protocol_args: list[str] = []
                for object_arg in expression.args:
                    if isinstance(object_arg, ast.Starred):
                        object_protocol_args = []
                        break
                    rendered_object_arg = _render_expression(
                        object_arg, local_function_signatures
                    )
                    if (rendered_object_arg is None
                            or _has_nesting_hazard(rendered_object_arg)):
                        object_protocol_args = []
                        break
                    object_protocol_args.append(rendered_object_arg)
                if (expression.func.attr == "__setattr__"
                        and len(object_protocol_args) == 3):
                    return (
                        "set property using "
                        + _join_call_arguments(object_protocol_args)
                    )
                if (expression.func.attr == "__getattribute__"
                        and len(object_protocol_args) == 2):
                    return (
                        "attribute of using "
                        + _join_call_arguments(object_protocol_args)
                    )
            if expression.func.attr == "encode":
                encoded_call = _render_encode_call(
                    expression, local_function_signatures,
                    hoist=(statement, prefix, indent, in_function), into=prelude,
                )
                if encoded_call is not None:
                    return prelude, encoded_call[1]
            if expression.func.attr == "format":
                formatted = _str_format_to_joined_str(expression)
                if formatted is not None:
                    return _render_expression_with_prelude(
                        statement=statement, expression=formatted, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id == "dict"
                    and expression.func.attr == "fromkeys"
                    and not expression.keywords):
                expanded_fromkeys = _expand_call_spreads(expression)
                if expanded_fromkeys is None:
                    return None
                fromkeys_args, fromkeys_keywords = expanded_fromkeys
                if fromkeys_keywords or len(fromkeys_args) not in (1, 2):
                    return None
                rendered_fromkeys: list[str] = []
                for fromkeys_arg in fromkeys_args:
                    lowered_fromkeys_arg = _render_expression_with_prelude(
                        statement=statement, expression=fromkeys_arg, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_fromkeys_arg is None:
                        return None
                    fromkeys_prelude, fromkeys_text = lowered_fromkeys_arg
                    prelude.extend(fromkeys_prelude)
                    fromkeys_temp = f"__ct_arg_{line}_{col}_{len(rendered_fromkeys)}"
                    prelude.append(f"{prefix}Set {fromkeys_temp} to {fromkeys_text}.")
                    rendered_fromkeys.append(fromkeys_temp)
                if len(rendered_fromkeys) == 1:
                    rendered_fromkeys.append("nil")
                return prelude, "map from keys using " + _join_call_arguments(rendered_fromkeys)
            recv_temp = f"__ct_recv_{line}_{col}"
            lowered = _render_expression_with_prelude(
                statement=statement, expression=expression.func.value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            recv_prelude, recv_text = lowered
            prelude.extend(recv_prelude)
            prelude.append(f"{prefix}Set {recv_temp} to {recv_text}.")
            method_variadic_signature = _method_signature_for_call(expression)
            if (method_variadic_signature is not None
                    and (method_variadic_signature.vararg_name is not None
                         or method_variadic_signature.kwarg_name is not None)):
                variadic_method_texts = _render_variadic_call_prelude(
                    statement=statement, expression=expression,
                    signature=method_variadic_signature, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=prelude, line=line, col=col,
                )
                if variadic_method_texts is None:
                    if any(
                        isinstance(argument, ast.Starred)
                        and not isinstance(argument.value, (ast.List, ast.Tuple))
                        for argument in expression.args
                    ) or any(keyword.arg is None for keyword in expression.keywords):
                        dynamic_method_call = _render_dynamic_method_call_prelude(
                            statement=statement, expression=expression,
                            recv_temp=recv_temp, prefix=prefix, indent=indent,
                            in_function=in_function,
                            local_function_signatures=local_function_signatures,
                            prelude=prelude, line=line, col=col,
                        )
                        if dynamic_method_call is None:
                            return None
                        return prelude, dynamic_method_call
                    return None
                if not variadic_method_texts:
                    return prelude, f"method {expression.func.attr} on {recv_temp}"
                return prelude, (
                    f"method {expression.func.attr} on {recv_temp} with "
                    + _join_call_arguments(variadic_method_texts)
                )
            if any(
                isinstance(argument, ast.Starred)
                and not isinstance(argument.value, (ast.List, ast.Tuple))
                for argument in expression.args
            ) or any(
                keyword.arg is None
                and not (
                    isinstance(keyword.value, ast.Dict)
                    and all(
                        isinstance(key, ast.Constant)
                        and isinstance(key.value, str)
                        for key in keyword.value.keys
                    )
                )
                for keyword in expression.keywords
            ):
                dynamic_method_call = _render_dynamic_method_call_prelude(
                    statement=statement, expression=expression,
                    recv_temp=recv_temp, prefix=prefix, indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=prelude, line=line, col=col,
                )
                if dynamic_method_call is None:
                    return None
                return prelude, dynamic_method_call
            expanded = _expand_call_spreads(expression)
            if expanded is None:
                return None
            expanded_args, expanded_keywords = expanded
            rendered_args = []
            arg_index = 0
            for arg in expanded_args:
                arg_temp = f"__ct_arg_{line}_{col}_{arg_index}"
                arg_index += 1
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=arg, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                arg_prelude, arg_text = lowered
                prelude.extend(arg_prelude)
                prelude.append(f"{prefix}Set {arg_temp} to {arg_text}.")
                rendered_args.append(arg_temp)
            for keyword in expanded_keywords:
                kw_temp = f"__ct_arg_{line}_{col}_{arg_index}"
                arg_index += 1
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=keyword.value, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                kw_prelude, kw_text = lowered
                prelude.extend(kw_prelude)
                prelude.append(f"{prefix}Set {kw_temp} to {kw_text}.")
                rendered_args.append(f"{keyword.arg} as {kw_temp}")
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id in _SOCKET_NAMES):
                socket_call = _socket_method_call_text(
                    expression.func.attr,
                    recv_temp,
                    rendered_args[:len(expanded_args)],
                    expanded_keywords,
                )
                if socket_call is not None:
                    return prelude, socket_call
                if expression.func.attr in {
                    "bind", "connect", "connect_ex", "send", "sendall",
                    "sendto", "recv", "recvfrom", "accept",
                }:
                    return None
            if _path_like_expression(expression.func.value):
                path_call = _path_method_call_text(
                    expression.func.attr,
                    recv_temp,
                    rendered_args[:len(expanded_args)],
                    expanded_keywords,
                    rendered_args[len(expanded_args):],
                )
                if path_call is not None:
                    return prelude, path_call
            if (isinstance(expression.func.value, ast.Name)
                    and expression.func.value.id == "self"
                    and expression.func.attr not in _RENDERING_CLASS_METHODS):
                prelude_positional = rendered_args[:len(expanded_args)]
                prelude_keyword_entries: list[str] = []
                prelude_keywords_ok = True
                for prelude_keyword_text in rendered_args[len(expanded_args):]:
                    prelude_keyword_name, prelude_keyword_sep, prelude_keyword_value = (
                        prelude_keyword_text.partition(" as ")
                    )
                    if not prelude_keyword_sep:
                        prelude_keywords_ok = False
                        break
                    prelude_keyword_entries.append(
                        f"{json.dumps(prelude_keyword_name)}: {prelude_keyword_value}"
                    )
                if prelude_keywords_ok:
                    if not prelude_keyword_entries:
                        return prelude, (
                            "call method using self, "
                            + json.dumps(expression.func.attr)
                            + ", [" + ", ".join(prelude_positional) + "]"
                        )
                    return prelude, (
                        "call method with options using "
                        + _join_call_arguments([
                            "self",
                            json.dumps(expression.func.attr),
                            "[" + ", ".join(prelude_positional) + "]",
                            "{" + ", ".join(prelude_keyword_entries) + "}",
                        ])
                    )
            if not expanded_keywords and expression.func.attr not in _CLASS_METHOD_NAMES:
                if (isinstance(expression.func.value, ast.Name)
                        and expression.func.value.id in _COMPILED_PATTERN_NAMES):
                    pattern_helper = _pattern_method_helper(
                        expression.func.attr, len(rendered_args)
                    )
                    if pattern_helper is not None:
                        return prelude, (
                            pattern_helper + " using "
                            + _join_call_arguments([recv_temp, *rendered_args])
                        )
                if (expression.func.attr in {"startswith", "endswith"}
                        and len(rendered_args) == 1
                        and len(expanded_args) == 1
                        and isinstance(expanded_args[0], (ast.Tuple, ast.List))):
                    helper = (
                        "text starts with any" if expression.func.attr == "startswith"
                        else "text ends with any"
                    )
                    return prelude, f"{helper} using {recv_temp} and {rendered_args[0]}"
                lowered_method = _render_string_method_call(
                    expression.func.attr, recv_temp, rendered_args,
                    isinstance(expression.func.value, ast.Constant)
                    and isinstance(expression.func.value.value, (bytes, bytearray)),
                )
                if lowered_method is not None:
                    return prelude, lowered_method
                if expression.func.attr in {
                    "search", "match", "fullmatch", "findall", "finditer", "sub",
                }:
                    pattern_helper = _pattern_method_helper(
                        expression.func.attr, len(rendered_args)
                    )
                    if pattern_helper is not None:
                        return prelude, (
                            pattern_helper + " using "
                            + _join_call_arguments([recv_temp, *rendered_args])
                        )
            method_signature = _method_signature_for_call(expression)
            if method_signature is not None and not expanded_keywords:
                positional_rendered = rendered_args[:len(expanded_args)]
                if len(positional_rendered) < len(method_signature.parameter_names):
                    expanded_method_args = _apply_local_function_defaults(
                        signature=method_signature,
                        rendered_args=positional_rendered,
                        local_function_signatures=local_function_signatures,
                    )
                    if expanded_method_args is not None:
                        rendered_args = [
                            *expanded_method_args,
                            *rendered_args[len(expanded_args):],
                        ]
                        keyword_method_args = _apply_local_keyword_defaults_with_prelude(
                            signature=method_signature,
                            rendered_args=rendered_args,
                            provided_names=set(),
                            local_function_signatures=local_function_signatures,
                            statement=statement,
                            prefix=prefix,
                            indent=indent,
                            in_function=in_function,
                            prelude=prelude,
                            line=line,
                            col=col,
                        )
                        if keyword_method_args is not None:
                            rendered_args = keyword_method_args
            elif method_signature is not None and expanded_keywords:
                provided_keyword_names = {
                    keyword.arg for keyword in expanded_keywords if keyword.arg
                }
                expanded_keyword_method_args = _apply_local_keyword_defaults_with_prelude(
                    signature=method_signature,
                    rendered_args=rendered_args,
                    provided_names=provided_keyword_names,
                    local_function_signatures=local_function_signatures,
                    statement=statement,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    prelude=prelude,
                    line=line,
                    col=col,
                )
                if expanded_keyword_method_args is not None:
                    rendered_args = expanded_keyword_method_args
            if not rendered_args:
                return prelude, f"method {expression.func.attr} on {recv_temp}"
            return prelude, (
                f"method {expression.func.attr} on {recv_temp} with "
                + _join_call_arguments(rendered_args)
            )
        if isinstance(expression, ast.Call):
            lowered_callable = _render_expression_with_prelude(
                statement=statement, expression=expression.func, prefix=prefix,
                indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if lowered_callable is None:
                return None
            callable_prelude, callable_text = lowered_callable
            prelude.extend(callable_prelude)
            callable_temp = f"__ct_callable_{line}_{col}"
            prelude.append(f"{prefix}Set {callable_temp} to {callable_text}.")
            callback_args_temp = f"__ct_exprargs_{line}_{col}"
            prelude.append(f"{prefix}Set {callback_args_temp} to [].")
            for argument_index, argument in enumerate(expression.args):
                starred_argument = isinstance(argument, ast.Starred)
                argument_expression = argument.value if starred_argument else argument
                lowered_argument = _render_expression_with_prelude(
                    statement=statement, expression=argument_expression, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_argument is None:
                    return None
                argument_prelude, argument_text = lowered_argument
                prelude.extend(argument_prelude)
                argument_temp = f"__ct_exprarg_{line}_{col}_{argument_index}"
                prelude.append(f"{prefix}Set {argument_temp} to {argument_text}.")
                if starred_argument:
                    star_list_temp = f"__ct_exprstar_{line}_{col}_{argument_index}"
                    prelude.append(
                        f"{prefix}Set {star_list_temp} to list from using {argument_temp}."
                    )
                    prelude.append(
                        f"{prefix}Set {callback_args_temp} to list joined using "
                        f"{callback_args_temp} and {star_list_temp}."
                    )
                else:
                    prelude.append(
                        f"{prefix}Set {callback_args_temp} to list joined using "
                        f"{callback_args_temp} and [{argument_temp}]."
                    )
            if expression.keywords:
                expression_options = _render_prelude_options_map(
                    statement=statement,
                    keywords=expression.keywords,
                    prefix=prefix,
                    indent=indent,
                    in_function=in_function,
                    local_function_signatures=local_function_signatures,
                    prelude=prelude,
                    line=line,
                    col=col,
                    temp_prefix="expropt",
                )
                if expression_options is None:
                    return None
            else:
                expression_options = "{}"
            return prelude, _render_invoke_callback_options(
                callable_temp, callback_args_temp, expression_options
            )
        return None
    return None


def _render_ifexp_statement(
    *,
    statement: ast.stmt,
    target_prefix: str,
    suffix: str,
    expression: ast.IfExp,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    target_name: str | None = None,
) -> list[str] | None:
    condition_result = _render_condition_with_prelude(
        statement=statement,
        expression=expression.test,
        prefix=prefix,
        indent=indent,
        in_function=in_function,
        local_function_signatures=local_function_signatures,
    )
    if condition_result is None:
        return None
    condition_prelude, condition = condition_result
    branch_prefix = prefix + "  "
    then_lowered = _render_expression_with_prelude(
        statement=statement, expression=expression.body, prefix=branch_prefix,
        indent=indent, in_function=in_function,
        local_function_signatures=local_function_signatures,
    )
    else_lowered = _render_expression_with_prelude(
        statement=statement, expression=expression.orelse, prefix=branch_prefix,
        indent=indent, in_function=in_function,
        local_function_signatures=local_function_signatures,
    )
    if then_lowered is None or else_lowered is None:
        return None
    then_prelude, then_value = then_lowered
    else_prelude, else_value = else_lowered
    if target_name is not None:
        temp = f"__ct_val_{statement.lineno}_{statement.col_offset}"
        return [
            *condition_prelude,
            f"{prefix}Set {temp} to nil.",
            f"{prefix}If {condition}:",
            *then_prelude,
            f"{branch_prefix}Set {temp} to {then_value}.",
            f"{prefix}Otherwise:",
            *else_prelude,
            f"{branch_prefix}Set {temp} to {else_value}.",
            f"{prefix}{target_prefix}{temp}{suffix}",
        ]
    return [
        *condition_prelude,
        f"{prefix}If {condition}:",
        *then_prelude,
        f"{branch_prefix}{target_prefix}{then_value}{suffix}",
        f"{prefix}Otherwise:",
        *else_prelude,
        f"{branch_prefix}{target_prefix}{else_value}{suffix}",
    ]


def _render_condition_with_prelude(
    *,
    statement: ast.stmt,
    expression: ast.expr,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> tuple[list[str], str] | None:
    line = getattr(expression, "lineno", getattr(statement, "lineno", 1))
    col = getattr(expression, "col_offset", 0)
    if isinstance(expression, ast.NamedExpr):
        if not isinstance(expression.target, ast.Name):
            return None
        lowered = _render_expression_with_prelude(
            statement=statement, expression=expression.value, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        named_prelude, named_text = lowered
        named_prelude.append(f"{prefix}Set {expression.target.id} to {named_text}.")
        return named_prelude, f"check any using [{expression.target.id}]"
    bool_compare = _bool_is_parts(expression)
    if bool_compare is not None:
        kind, other, keyword = bool_compare
        rendered_other = _render_expression(other, local_function_signatures)
        if rendered_other is not None and not _has_nesting_hazard(rendered_other):
            if kind == "is":
                return [], f"{rendered_other} is equal to {keyword}"
            temp = f"__ct_cond_{statement.lineno}"
            return [
                f"{prefix}Set {temp} to {rendered_other} is equal to {keyword}.",
                f"{prefix}If {temp}:",
                f"{prefix}  Set {temp} to false.",
                f"{prefix}Otherwise:",
                f"{prefix}  Set {temp} to true.",
            ], temp
    not_in = _not_in_parts(expression, local_function_signatures)
    if not_in is not None:
        rendered_item, rendered_collection = not_in
        if (rendered_item is not None and rendered_collection is not None
                and not _has_nesting_hazard(rendered_collection)
                and not _has_nesting_hazard(rendered_item)):
            return [], f"excludes item using {rendered_collection} and {rendered_item}"
    if isinstance(expression, ast.Compare):
        type_compare = _type_compare_parts(expression)
        if type_compare is not None:
            negated, value_node, helpers = type_compare
            lowered_value = _render_expression_with_prelude(
                statement=statement, expression=value_node, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_value is not None:
                value_prelude, value_text = lowered_value
                if _has_nesting_hazard(value_text):
                    value_temp = f"__ct_val_{line}_{col}"
                    value_prelude = [
                        *value_prelude,
                        f"{prefix}Set {value_temp} to {value_text}.",
                    ]
                    value_text = value_temp
                positive = _join_isinstance_helpers(helpers, value_text)
                if negated:
                    positive = f"{positive} is equal to false"
                return value_prelude, positive
    none_compare = _none_compare_parts(expression)
    if none_compare is not None:
        kind, other = none_compare
        rendered_other = _render_expression(other, local_function_signatures)
        if rendered_other is not None and not _has_nesting_hazard(rendered_other):
            helper = "same cell" if kind == "is" else "different cell"
            return [], f"{helper} using {rendered_other} and nil"
    if isinstance(expression, ast.BoolOp):
        temp = f"__ct_cond_{statement.lineno}"
        first = _render_condition_with_prelude(
            statement=statement, expression=expression.values[0], prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if first is None:
            return None
        first_prelude, first_text = first
        lines = [*first_prelude, f"{prefix}Set {temp} to {first_text}."]
        unit = "  "
        if isinstance(expression.op, ast.And):
            pad = prefix
            for value in expression.values[1:]:
                pad = pad + unit
                nested = _render_condition_with_prelude(
                    statement=statement, expression=value, prefix=pad,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if nested is None:
                    return None
                nested_prelude, nested_text = nested
                parent_pad = pad[:-len(unit)]
                lines.append(f"{parent_pad}If {temp}:")
                lines.extend(nested_prelude)
                lines.append(f"{pad}Set {temp} to {nested_text}.")
        elif isinstance(expression.op, ast.Or):
            for index, value in enumerate(expression.values[1:], start=0):
                pad = prefix + unit * index
                nested = _render_condition_with_prelude(
                    statement=statement, expression=value, prefix=pad + unit,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if nested is None:
                    return None
                nested_prelude, nested_text = nested
                lines.append(f"{pad}If {temp}:")
                lines.append(f"{pad}{unit}Set {temp} to true.")
                lines.append(f"{pad}Otherwise:")
                lines.extend(nested_prelude)
                lines.append(f"{pad}{unit}Set {temp} to {nested_text}.")
        else:
            return None
        return lines, temp
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
        operand = _render_condition_with_prelude(
            statement=statement, expression=expression.operand, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if operand is None:
            return None
        operand_prelude, rendered = operand
        temp = f"__ct_cond_{statement.lineno}"
        lines = [
            *operand_prelude,
            f"{prefix}Set {temp} to {rendered}.",
            f"{prefix}If {temp}:",
            f"{prefix}  Set {temp} to false.",
            f"{prefix}Otherwise:",
            f"{prefix}  Set {temp} to true.",
        ]
        return lines, temp
    rendered = _render_condition(expression, local_function_signatures)
    if rendered is not None and (
        " using " not in rendered or not isinstance(expression, ast.Compare)
    ):
        if rendered.startswith("check any using [") and rendered.endswith("]"):
            inner_condition = rendered[len("check any using ["):-1]
            if "," in inner_condition and " with " in inner_condition:
                condition_temp = f"__ct_cond_{line}"
                return (
                    [f"{prefix}Set {condition_temp} to {inner_condition}."],
                    f"check any using [{condition_temp}]",
                )
        return [], rendered
    if isinstance(expression, ast.Compare):
        if len(expression.ops) > 1 and len(expression.comparators) == len(expression.ops):
            phrase_map = {
                ast.Eq: (False, "is equal to"),
                ast.Gt: (False, "is greater than"),
                ast.Lt: (False, "is less than"),
                ast.NotEq: (True, "differs"),
                ast.LtE: (True, "at most"),
                ast.GtE: (True, "at least"),
            }
            if any(type(op) not in phrase_map for op in expression.ops):
                return None
            operands = [expression.left, *expression.comparators]
            temps: list[str] = []
            prelude: list[str] = []
            for index, operand in enumerate(operands):
                lowered = _render_expression_with_prelude(
                    statement=statement, expression=operand, prefix=prefix, indent=indent,
                    in_function=in_function, local_function_signatures=local_function_signatures,
                )
                if lowered is None:
                    return None
                operand_prelude, operand_text = lowered
                prelude.extend(operand_prelude)
                operand_temp = f"__ct_cmp_{line}_{col}_{index}"
                prelude.append(f"{prefix}Set {operand_temp} to {operand_text}.")
                temps.append(operand_temp)
            chain_temp = f"__ct_chain_{line}_{col}"
            for index, comparator in enumerate(expression.ops):
                is_call, phrase = phrase_map[type(comparator)]
                if is_call:
                    condition_text = f"{phrase} using {temps[index]} and {temps[index + 1]}"
                else:
                    condition_text = f"{temps[index]} {phrase} {temps[index + 1]}"
                part_temp = f"__ct_cmp_{line}_{col}_p{index}"
                prelude.append(f"{prefix}Set {part_temp} to {condition_text}.")
                if index == 0:
                    prelude.append(f"{prefix}Set {chain_temp} to {part_temp}.")
                else:
                    prelude.append(
                        f"{prefix}Set {chain_temp} to conjunction using {chain_temp} and {part_temp}."
                    )
            return prelude, chain_temp
        if len(expression.ops) != 1 or len(expression.comparators) != 1:
            return None
        comparator = expression.ops[0]
        cmp_map = {
            ast.Eq: (False, "is equal to"),
            ast.Gt: (False, "is greater than"),
            ast.Lt: (False, "is less than"),
            ast.NotEq: (True, "differs"),
            ast.LtE: (True, "at most"),
            ast.GtE: (True, "at least"),
            ast.Is: (True, "same cell"),
            ast.IsNot: (True, "different cell"),
        }
        if isinstance(comparator, (ast.In, ast.NotIn)):
            info = (True, "excludes item" if isinstance(comparator, ast.NotIn) else "includes item")
        else:
            info = cmp_map.get(type(comparator))
        if info is None:
            return None
        prelude: list[str] = []
        left_temp = f"__ct_cmp_{line}_{col}_l"
        right_temp = f"__ct_cmp_{line}_{col}_r"
        for temp_name, operand in ((left_temp, expression.left),
                                   (right_temp, expression.comparators[0])):
            lowered = _render_expression_with_prelude(
                statement=statement, expression=operand, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            operand_prelude, operand_text = lowered
            prelude.extend(operand_prelude)
            prelude.append(f"{prefix}Set {temp_name} to {operand_text}.")
        is_call, phrase = info
        if isinstance(comparator, (ast.In, ast.NotIn)):
            return prelude, f"{phrase} using {right_temp} and {left_temp}"
        if not is_call:
            return prelude, f"{left_temp} {phrase} {right_temp}"
        return prelude, f"{phrase} using {left_temp} and {right_temp}"
    if rendered is not None:
        return [], rendered
    if isinstance(expression, ast.Call):
        lowered = _render_expression_with_prelude(
            statement=statement, expression=expression, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        call_prelude, call_text = lowered
        if (
            " using " in call_text
            or "," in call_text
            or " with " in call_text
        ):
            temp_name = f"__ct_cond_{statement.lineno}_{expression.col_offset}"
            call_prelude = [*call_prelude, f"{prefix}Set {temp_name} to {call_text}."]
            return call_prelude, f"check any using [{temp_name}]"
        return call_prelude, f"check any using [{call_text}]"
    if isinstance(expression, (ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Call)):
        return None
    lowered = _render_expression_with_prelude(
        statement=statement, expression=expression, prefix=prefix, indent=indent,
        in_function=in_function, local_function_signatures=local_function_signatures,
    )
    if lowered is None:
        return None
    expr_prelude, expr_text = lowered
    if " using " in expr_text or "," in expr_text or " with " in expr_text:
        temp_name = f"__ct_cond_{statement.lineno}_{expression.col_offset}"
        expr_prelude = [*expr_prelude, f"{prefix}Set {temp_name} to {expr_text}."]
        return expr_prelude, f"check any using [{temp_name}]"
    return expr_prelude, f"check any using [{expr_text}]"


def _bool_is_parts(expression: ast.expr) -> tuple[str, ast.expr, str] | None:
    if not isinstance(expression, ast.Compare):
        return None
    if len(expression.ops) != 1 or len(expression.comparators) != 1:
        return None
    comparator = expression.ops[0]
    if not isinstance(comparator, (ast.Is, ast.IsNot)):
        return None
    left = expression.left
    right = expression.comparators[0]
    other = None
    keyword = None
    if isinstance(left, ast.Constant) and isinstance(left.value, bool):
        other, keyword = right, ("true" if left.value else "false")
    elif isinstance(right, ast.Constant) and isinstance(right.value, bool):
        other, keyword = left, ("true" if right.value else "false")
    if other is None:
        return None
    return ("is" if isinstance(comparator, ast.Is) else "is not", other, keyword)


def _not_in_parts(
    expression: ast.expr,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> tuple[str | None, str | None] | None:
    if not isinstance(expression, ast.Compare):
        return None
    if len(expression.ops) != 1 or len(expression.comparators) != 1:
        return None
    if not isinstance(expression.ops[0], ast.NotIn):
        return None
    return (_render_expression(expression.left, local_function_signatures),
            _render_expression(expression.comparators[0], local_function_signatures))


def _none_compare_parts(expression: ast.expr) -> tuple[str, ast.expr] | None:
    if not isinstance(expression, ast.Compare):
        return None
    if len(expression.ops) != 1 or len(expression.comparators) != 1:
        return None
    comparator = expression.ops[0]
    if not isinstance(comparator, (ast.Is, ast.IsNot)):
        return None
    left = expression.left
    right = expression.comparators[0]
    left_none = isinstance(left, ast.Constant) and left.value is None
    right_none = isinstance(right, ast.Constant) and right.value is None
    if left_none and not right_none:
        other = right
    elif right_none and not left_none:
        other = left
    else:
        return None
    return ("is" if isinstance(comparator, ast.Is) else "is not", other)


def _type_compare_parts(
    expression: ast.Compare,
) -> tuple[bool, ast.expr, list[str]] | None:
    if len(expression.ops) != 1 or len(expression.comparators) != 1:
        return None
    comparator = expression.ops[0]
    if not isinstance(comparator, (ast.Eq, ast.Is, ast.NotEq, ast.IsNot)):
        return None
    negated = isinstance(comparator, (ast.NotEq, ast.IsNot))

    def type_call_argument(node: ast.expr) -> ast.expr | None:
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "type" and len(node.args) == 1
                and not node.keywords and not isinstance(node.args[0], ast.Starred)):
            return node.args[0]
        return None

    right = expression.comparators[0]
    left = expression.left
    value_node = type_call_argument(left)
    if value_node is not None:
        type_node = right
    else:
        value_node = type_call_argument(right)
        if value_node is None:
            return None
        type_node = left
    helpers = _isinstance_helper_names(type_node)
    if helpers is None:
        return None
    return negated, value_node, helpers


def _str_format_to_joined_str(call: ast.Call) -> ast.JoinedStr | None:
    if not isinstance(call.func, ast.Attribute) or call.func.attr != "format":
        return None
    template = call.func.value
    template_text: str | None = None
    if isinstance(template, ast.Constant) and isinstance(template.value, str):
        template_text = template.value
    elif isinstance(template, ast.Name):
        template_text = _MODULE_STRING_CONSTANTS.get(template.id)
    if template_text is None:
        return None
    if any(keyword.arg is None for keyword in call.keywords):
        return None
    if any(isinstance(argument, ast.Starred) for argument in call.args):
        return None
    formatter = _string_formatter()
    try:
        pieces = list(formatter.parse(template_text))
    except ValueError:
        return None
    values: list[ast.expr] = []
    used_arguments: set[int] = set()
    used_keywords: set[str] = set()
    for literal_text, field_name, format_spec, conversion in pieces:
        if literal_text:
            values.append(ast.Constant(value=literal_text))
        if field_name is None:
            continue
        if conversion is not None:
            return None
        if format_spec and "{" in format_spec:
            return None
        if field_name == "":
            index = len(used_arguments)
            if index >= len(call.args):
                return None
            used_arguments.add(index)
            value_node = call.args[index]
        elif field_name.isdigit():
            index = int(field_name)
            if index >= len(call.args):
                return None
            used_arguments.add(index)
            value_node = call.args[index]
        else:
            matches = [
                keyword.value for keyword in call.keywords
                if keyword.arg == field_name
            ]
            if not matches:
                return None
            used_keywords.add(field_name)
            value_node = matches[0]
        spec_node = (
            ast.JoinedStr(values=[ast.Constant(value=format_spec)])
            if format_spec else None
        )
        values.append(
            ast.FormattedValue(value=value_node, conversion=-1, format_spec=spec_node)
        )
    if not values or len(used_arguments) != len(call.args):
        return None
    if used_keywords != {keyword.arg for keyword in call.keywords if keyword.arg}:
        return None
    joined = ast.JoinedStr(values=values)
    ast.copy_location(joined, call)
    return joined


def _string_formatter() -> string.Formatter:
    return string.Formatter()


def _is_unresolved_global_call(
    name: str,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> bool:
    if not _REBOUND_GLOBALS:
        return False
    if name in local_function_signatures:
        return False
    if name in _FUNCTION_NAME_MAP or name in _BUILTIN_VALUE_HELPERS:
        return False
    if name in _CLASS_NAMES or name in _PROJECT_IMPORTED_CLASS_NAMES:
        return False
    if name in _IMPORTED_MODULE_NAMES or name in _MODULE_ALIASES or name in _FROM_IMPORTS:
        return False
    if name in _ACTIVE_PARAMETER_NAMES or name in _ASSIGNED_NAMES:
        return False
    if name in {
        "print", "isinstance", "range", "len", "str", "int", "list", "dict", "set",
        "tuple", "bool", "float", "min", "max", "sum", "any", "all", "sorted",
        "reversed", "enumerate", "zip", "open", "super", "type", "object",
    }:
        return False
    return True


def _is_callback_call_name(
    name: str,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> bool:
    if name in _ACTIVE_PARAMETER_NAMES:
        return True
    if name in local_function_signatures:
        if (name in _ACTIVE_ASSIGNED_NAMES
                and name not in _TOP_LEVEL_FUNCTION_NAMES
                and name not in _IMPORTED_MODULE_NAMES):
            return True
        return False
    if name in _FUNCTION_NAME_MAP or name in _BUILTIN_VALUE_HELPERS:
        return False
    if name in _IMPORTED_MODULE_NAMES:
        return False
    return name in _ASSIGNED_NAMES or name in _PARAMETER_NAMES


def _render_invoke_callback(
    function_id: str,
    rendered_arguments: list[str],
) -> str:
    return (
        f"invoke callback using {function_id} and ["
        + ", ".join(rendered_arguments)
        + "]"
    )


def _render_invoke_callback_options(
    function_id: str,
    arguments_text: str,
    options_text: str,
) -> str:
    return (
        "invoke callback options using "
        + _join_call_arguments([function_id, arguments_text, options_text])
    )


def _decorator_module_call_parts(
    func: ast.expr,
) -> tuple[str, str] | None:
    if isinstance(func, ast.Name):
        mapping = _FROM_IMPORTS.get(func.id)
        if mapping is not None:
            module_path, attribute = mapping
            if module_path.split(".", 1)[0] in _TRANSLATED_MODULES:
                return module_path, attribute
    if isinstance(func, ast.Attribute):
        module_path = _imported_module_path(func)
        if module_path is not None and "." in module_path:
            module, attribute = module_path.rsplit(".", 1)
            if module.split(".", 1)[0] in _TRANSLATED_MODULES:
                return module, attribute
    return None


def _render_decorator_expression(
    expression: ast.expr,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if isinstance(expression, ast.Call):
        module_parts = _decorator_module_call_parts(expression.func)
        if module_parts is not None:
            rendered_args: list[str] = []
            for argument in expression.args:
                if isinstance(argument, ast.Starred):
                    return None
                rendered_argument = _render_expression(
                    argument, local_function_signatures
                )
                if rendered_argument is None:
                    return None
                rendered_args.append(rendered_argument)
            rendered_options: list[str] = []
            for keyword in expression.keywords:
                if keyword.arg is None:
                    return None
                rendered_keyword = _render_expression(
                    keyword.value, local_function_signatures
                )
                if rendered_keyword is None:
                    return None
                rendered_options.append(
                    f"{json.dumps(keyword.arg)}: {rendered_keyword}"
                )
            args_text = "[" + ", ".join(rendered_args) + "]"
            options_text = _render_option_map(rendered_options)
            return (
                "invoke module attribute using "
                + _join_call_arguments([
                    json.dumps(module_parts[0]),
                    json.dumps(module_parts[1]),
                    args_text,
                    options_text,
                ])
            )
        rendered_call = _render_expression(expression, local_function_signatures)
        if rendered_call is not None:
            return rendered_call
        return None
    return _render_expression(expression, local_function_signatures)


def _type_attribute_parts(expression: ast.Attribute) -> tuple[str, ast.expr] | None:
    if expression.attr == "__name__":
        helper = "type name"
    elif expression.attr == "__module__":
        helper = "type module"
    else:
        return None
    value = expression.value
    if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
            and value.func.id == "type" and len(value.args) == 1
            and not value.keywords and not isinstance(value.args[0], ast.Starred)):
        return helper, value.args[0]
    return None


def _is_list_like_expression(node: ast.expr) -> bool:
    if isinstance(node, (ast.List, ast.Tuple, ast.ListComp)):
        return True
    if isinstance(node, ast.IfExp):
        return (_is_list_like_expression(node.body)
                and _is_list_like_expression(node.orelse))
    if isinstance(node, ast.BoolOp):
        return all(_is_list_like_expression(value) for value in node.values)
    return False


def _is_textish_literal(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str)
    if isinstance(node, ast.JoinedStr):
        return True
    return False


def _is_text_or_bytes_literal(node: ast.expr) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, (str, bytes))
    if isinstance(node, ast.JoinedStr):
        return True
    if (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"bytes", "bytearray"}):
        return True
    return False


def _bound_method_lambda(node: ast.Attribute) -> ast.Lambda | None:
    if _imported_module_path(node) is not None:
        return None
    argument_name = "__ct_bound"
    lambda_node = ast.Lambda(
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg=argument_name)],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[],
        ),
        body=ast.Call(
            func=node,
            args=[ast.Name(id=argument_name, ctx=ast.Load())],
            keywords=[],
        ),
    )
    ast.copy_location(lambda_node, node)
    ast.fix_missing_locations(lambda_node)
    return lambda_node


def _render_condition(
    expression: ast.expr,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
        if isinstance(expression.operand, (ast.Compare, ast.BoolOp)):
            return None
        operand = _render_expression(expression.operand, local_function_signatures)
        if operand is None or _has_nesting_hazard(operand):
            return None
        return f"negate using {operand}"
    if isinstance(expression, ast.Compare):
        if len(expression.ops) != 1 or len(expression.comparators) != 1:
            return None
        type_compare = _type_compare_parts(expression)
        if type_compare is not None:
            negated, value_node, helpers = type_compare
            rendered_value = _render_expression(value_node, local_function_signatures)
            if rendered_value is None or _has_nesting_hazard(rendered_value):
                return None
            positive = _join_isinstance_helpers(helpers, rendered_value)
            if negated:
                return f"{positive} is equal to false"
            return positive
        none_compare = _none_compare_parts(expression)
        if none_compare is not None:
            kind, other = none_compare
            rendered_other = _render_expression(other, local_function_signatures)
            if rendered_other is None or _has_nesting_hazard(rendered_other):
                return None
            helper = "same cell" if kind == "is" else "different cell"
            return f"{helper} using {rendered_other} and nil"
        bool_compare = _bool_is_parts(expression)
        if bool_compare is not None:
            kind, other, keyword = bool_compare
            rendered_other = _render_expression(other, local_function_signatures)
            if rendered_other is None or _has_nesting_only(rendered_other):
                return None
            if kind == "is":
                return f"{rendered_other} is equal to {keyword}"
            return f"{rendered_other} is not equal to {keyword}"
        comparator = expression.ops[0]
        if isinstance(comparator, (ast.In, ast.NotIn)):
            rendered_collection = _render_expression(
                expression.comparators[0], local_function_signatures
            )
            rendered_item = _render_expression(expression.left, local_function_signatures)
            if rendered_collection is None or rendered_item is None:
                return None
            if _has_nesting_hazard(rendered_collection) or _has_nesting_hazard(rendered_item):
                return None
            helper = "excludes item" if isinstance(comparator, ast.NotIn) else "includes item"
            return f"{helper} using {rendered_collection} and {rendered_item}"
        left = _render_expression(expression.left, local_function_signatures)
        right = _render_expression(expression.comparators[0], local_function_signatures)
        if left is None or right is None:
            return None
        if (_has_nesting_only(left) or _has_nesting_only(right)
                or _has_top_level_comma(left) or _has_top_level_comma(right)):
            return None
        comparator = expression.ops[0]
        if isinstance(comparator, ast.Eq):
            return f"{left} is equal to {right}"
        if isinstance(comparator, ast.Gt):
            return f"{left} is greater than {right}"
        if isinstance(comparator, ast.Lt):
            return f"{left} is less than {right}"
        if isinstance(comparator, ast.NotEq):
            if _has_nesting_hazard(left) or _has_nesting_hazard(right):
                return None
            return f"differs using {left} and {right}"
        if isinstance(comparator, ast.LtE):
            if _has_nesting_hazard(left) or _has_nesting_hazard(right):
                return None
            return f"at most using {left} and {right}"
        if isinstance(comparator, ast.GtE):
            if _has_nesting_hazard(left) or _has_nesting_hazard(right):
                return None
            return f"at least using {left} and {right}"
        if isinstance(comparator, ast.Is):
            if _has_nesting_hazard(left) or _has_nesting_hazard(right):
                return None
            return f"same cell using {left} and {right}"
        if isinstance(comparator, ast.IsNot):
            if _has_nesting_hazard(left) or _has_nesting_hazard(right):
                return None
            return f"different cell using {left} and {right}"
        return None
    rendered = _render_expression(expression, local_function_signatures)
    if rendered is None:
        return None
    if " using " in rendered:
        return None
    return f"check any using [{rendered}]"


def _is_print_call(call: ast.Call) -> bool:
    return isinstance(call.func, ast.Name) and call.func.id == "print"


def _render_print_statement(
    *,
    call: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    destination = None
    error_output = False
    separator = " "
    for keyword in call.keywords:
        if keyword.arg == "file":
            file_module_path = _imported_module_path(keyword.value)
            if file_module_path == "sys.stdout":
                continue
            if file_module_path == "sys.stderr":
                error_output = True
                continue
            rendered_destination = _render_expression(keyword.value, local_function_signatures)
            if rendered_destination is None:
                return None
            if rendered_destination not in {"console", "terminal", '"console"', '"terminal"'}:
                destination = rendered_destination
        elif keyword.arg == "sep":
            if not (isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str)):
                return None
            separator = keyword.value.value
        elif keyword.arg == "end":
            if not (isinstance(keyword.value, ast.Constant) and keyword.value.value == "\n"):
                return None
        elif keyword.arg == "flush":
            if not (isinstance(keyword.value, ast.Constant)
                    and isinstance(keyword.value.value, bool)):
                return None
        else:
            return None
    if not call.args:
        rendered_value = '""'
    elif len(call.args) == 1:
        rendered_value = _render_expression(call.args[0], local_function_signatures)
        if rendered_value is None:
            return None
    else:
        parts: list[str] = []
        for arg in call.args:
            rendered = _render_expression(arg, local_function_signatures)
            if rendered is None or _has_nesting_hazard(rendered):
                return None
            parts.append(f"text of using {rendered}")
        separator_literal = _json_string_literal(separator)
        rendered_value = (
            "join text using [" + (f", {separator_literal}, ").join(parts) + '] and ""'
        )
    if error_output:
        return None
    if destination is None:
        if len(call.args) <= 1:
            return f"Print {rendered_value}."
        return f"Print {rendered_value}."
    if len(call.args) > 1:
        return None
    return f"Show {rendered_value} in {destination}."

def _render_print_lines_with_prelude(
    *,
    statement: ast.stmt,
    call: ast.Call,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    destination: str | None = None
    destination_is_stream = False
    error_output = False
    separator = " "
    end_text = "\n"
    flush_output = False
    forwarded_kwargs: ast.expr | None = None
    prelude: list[str] = []
    for keyword in call.keywords:
        if keyword.arg is None:
            if forwarded_kwargs is not None:
                return None
            forwarded_kwargs = keyword.value
            continue
        if keyword.arg == "file":
            file_module_path = _imported_module_path(keyword.value)
            if file_module_path == "sys.stdout":
                continue
            if file_module_path == "sys.stderr":
                error_output = True
                continue
            lowered_dest = _render_expression_with_prelude(
                statement=statement, expression=keyword.value, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered_dest is None:
                return None
            dest_prelude, dest_text = lowered_dest
            prelude.extend(dest_prelude)
            if dest_text in {"console", "terminal", '"console"', '"terminal"'}:
                if dest_prelude:
                    return None
                continue
            if _has_nesting_hazard(dest_text) or " " in dest_text:
                dest_temp = f"__ct_print_dest_{statement.lineno}"
                prelude.append(f"{prefix}Set {dest_temp} to {dest_text}.")
                dest_text = dest_temp
            destination = dest_text
            destination_is_stream = True
        elif keyword.arg == "sep":
            if not (isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str)):
                return None
            separator = keyword.value.value
        elif keyword.arg == "end":
            if not (isinstance(keyword.value, ast.Constant) and isinstance(keyword.value.value, str)):
                return None
            end_text = keyword.value.value
        elif keyword.arg == "flush":
            if not (isinstance(keyword.value, ast.Constant)
                    and isinstance(keyword.value.value, bool)):
                return None
            flush_output = keyword.value.value
        else:
            return None
    line = statement.lineno
    if forwarded_kwargs is not None:
        explicit_keywords = [
            keyword for keyword in call.keywords if keyword.arg is not None
        ]
        if any(keyword.arg != "file" for keyword in explicit_keywords):
            return None
        args_temp = f"__ct_print_args_{line}"
        has_starred = any(isinstance(argument, ast.Starred) for argument in call.args)
        if has_starred:
            prelude.append(f"{prefix}Set {args_temp} to [].")
            for arg_index, argument in enumerate(call.args):
                if isinstance(argument, ast.Starred):
                    lowered_star = _render_expression_with_prelude(
                        statement=statement, expression=argument.value, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_star is None:
                        return None
                    star_prelude, star_text = lowered_star
                    prelude.extend(star_prelude)
                    if _has_nesting_hazard(star_text):
                        star_value_temp = f"__ct_print_starval_{line}_{arg_index}"
                        prelude.append(f"{prefix}Set {star_value_temp} to {star_text}.")
                        star_text = star_value_temp
                    star_temp = f"__ct_print_star_{line}_{arg_index}"
                    prelude.append(f"{prefix}Set {star_temp} to list from using {star_text}.")
                    prelude.append(
                        f"{prefix}Set {args_temp} to list joined using {args_temp} and {star_temp}."
                    )
                else:
                    lowered_arg = _render_expression_with_prelude(
                        statement=statement, expression=argument, prefix=prefix,
                        indent=indent, in_function=in_function,
                        local_function_signatures=local_function_signatures,
                    )
                    if lowered_arg is None:
                        return None
                    arg_prelude, arg_text = lowered_arg
                    prelude.extend(arg_prelude)
                    arg_temp = f"__ct_print_{line}_{arg_index}"
                    prelude.append(f"{prefix}Set {arg_temp} to {arg_text}.")
                    prelude.append(
                        f"{prefix}Set {args_temp} to list with using {args_temp} and {arg_temp}."
                    )
        else:
            arg_items: list[str] = []
            for arg_index, argument in enumerate(call.args):
                lowered_arg = _render_expression_with_prelude(
                    statement=statement, expression=argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_arg is None:
                    return None
                arg_prelude, arg_text = lowered_arg
                prelude.extend(arg_prelude)
                arg_temp = f"__ct_print_{line}_{arg_index}"
                prelude.append(f"{prefix}Set {arg_temp} to {arg_text}.")
                arg_items.append(arg_temp)
            prelude.append(
                f"{prefix}Set {args_temp} to [" + ", ".join(arg_items) + "]."
            )
        lowered_kwargs = _render_expression_with_prelude(
            statement=statement, expression=forwarded_kwargs, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_kwargs is None:
            return None
        kwargs_prelude, kwargs_text = lowered_kwargs
        prelude.extend(kwargs_prelude)
        kwargs_temp = f"__ct_print_kwargs_{line}"
        prelude.append(f"{prefix}Set {kwargs_temp} to {kwargs_text}.")
        if destination is None:
            if error_output:
                return None
            return [
                *prelude,
                f"{prefix}Call print forwarded values using {args_temp} and {kwargs_temp}.",
            ]
        return [
            *prelude,
            f"{prefix}Call print forwarded to destination using {args_temp}, {kwargs_temp}, and {destination}.",
        ]
    temps: list[str] = []
    has_starred_args = any(isinstance(argument, ast.Starred) for argument in call.args)
    if has_starred_args:
        parts_temp = f"__ct_print_parts_{line}"
        prelude.append(f"{prefix}Set {parts_temp} to [].")
        for arg_index, argument in enumerate(call.args):
            if isinstance(argument, ast.Starred):
                lowered_star = _render_expression_with_prelude(
                    statement=statement, expression=argument.value, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_star is None:
                    return None
                star_prelude, star_text = lowered_star
                prelude.extend(star_prelude)
                if _has_nesting_hazard(star_text):
                    star_value_temp = f"__ct_print_starval_{line}_{arg_index}"
                    prelude.append(f"{prefix}Set {star_value_temp} to {star_text}.")
                    star_text = star_value_temp
                star_temp = f"__ct_print_star_{line}_{arg_index}"
                prelude.append(f"{prefix}Set {star_temp} to list from using {star_text}.")
                item_temp = f"__ct_print_item_{line}_{arg_index}"
                item_text_temp = f"__ct_print_text_{line}_{arg_index}"
                prelude.append(f"{prefix}Repeat for each {item_temp} in {star_temp}:")
                prelude.append(
                    f"{prefix}  Set {item_text_temp} to text of using {item_temp}."
                )
                prelude.append(
                    f"{prefix}  Set {parts_temp} to list with using {parts_temp} "
                    f"and {item_text_temp}."
                )
            else:
                lowered_arg = _render_expression_with_prelude(
                    statement=statement, expression=argument, prefix=prefix,
                    indent=indent, in_function=in_function,
                    local_function_signatures=local_function_signatures,
                )
                if lowered_arg is None:
                    return None
                arg_prelude, arg_text = lowered_arg
                prelude.extend(arg_prelude)
                arg_temp = f"__ct_print_{line}_{arg_index}"
                arg_text_temp = f"__ct_print_text_{line}_{arg_index}"
                prelude.append(f"{prefix}Set {arg_temp} to {arg_text}.")
                prelude.append(
                    f"{prefix}Set {arg_text_temp} to text of using {arg_temp}."
                )
                prelude.append(
                    f"{prefix}Set {parts_temp} to list with using {parts_temp} "
                    f"and {arg_text_temp}."
                )
        sep_literal = _json_string_literal(separator)
        printed = f"join text using {parts_temp} and {sep_literal}"
    else:
        for index, arg in enumerate(call.args):
            lowered = _render_expression_with_prelude(
                statement=statement, expression=arg, prefix=prefix, indent=indent,
                in_function=in_function, local_function_signatures=local_function_signatures,
            )
            if lowered is None:
                return None
            arg_prelude, arg_text = lowered
            prelude.extend(arg_prelude)
            temp = f"__ct_print_{line}_{index}"
            prelude.append(f"{prefix}Set {temp} to {arg_text}.")
            temps.append(temp)
        if not temps:
            printed = '""'
        elif len(temps) == 1:
            printed = temps[0]
        else:
            if destination is not None:
                return None
            sep_literal = _json_string_literal(separator)
            printed = (
                "join text using ["
                + (f", {sep_literal}, ").join(f"text of using {temp}" for temp in temps)
                + '] and ""'
            )

    def flush_lines() -> list[str]:
        if not flush_output:
            return []
        if error_output:
            return [f"{prefix}Call flush error text."]
        if destination is None or not destination_is_stream:
            return [f"{prefix}Call flush output text."]
        return [f"{prefix}Call flush stream using {destination}."]

    def message_with_end(value_text: str) -> str:
        if end_text == "":
            return value_text
        end_literal = _json_string_literal(end_text)
        return (
            "join text using ["
            + value_text + ", " + end_literal
            + '] and ""'
        )

    if error_output:
        if destination is not None:
            return None
        lines = list(prelude)
        if end_text == "\n":
            message_text = printed
            if _has_nesting_hazard(message_text):
                message_temp = f"__ct_print_msg_{line}"
                lines.append(f"{prefix}Set {message_temp} to {message_text}.")
                message_text = message_temp
            error_temp = f"__ct_print_err_{line}"
            lines.append(
                f'{prefix}Set {error_temp} to join text using '
                f'[{message_text}, "\\n"] and "".'
            )
        else:
            message_text = message_with_end(printed)
            if _has_nesting_hazard(message_text):
                message_temp = f"__ct_print_msg_{line}"
                lines.append(f"{prefix}Set {message_temp} to {message_text}.")
                message_text = message_temp
            error_temp = f"__ct_print_err_{line}"
            lines.append(f"{prefix}Set {error_temp} to {message_text}.")
        lines.append(f"{prefix}Call write error text using {error_temp}.")
        lines.extend(flush_lines())
        return lines
    if destination is None:
        if end_text == "\n":
            lines = [*prelude, f"{prefix}Print {printed}."]
            lines.extend(flush_lines())
            return lines
        lines = list(prelude)
        message_text = message_with_end(printed)
        if _has_nesting_hazard(message_text):
            message_temp = f"__ct_print_msg_{line}"
            lines.append(f"{prefix}Set {message_temp} to {message_text}.")
            message_text = message_temp
        lines.append(f"{prefix}Call write output text using {message_text}.")
        lines.extend(flush_lines())
        return lines
    if destination_is_stream:
        lines = list(prelude)
        message_text = message_with_end(printed)
        if _has_nesting_hazard(message_text):
            message_temp = f"__ct_print_msg_{line}"
            lines.append(f"{prefix}Set {message_temp} to {message_text}.")
            message_text = message_temp
        lines.append(
            f"{prefix}Call write text to stream using {destination} and {message_text}."
        )
        lines.extend(flush_lines())
        return lines
    if end_text != "\n":
        return None
    lines = [*prelude, f"{prefix}Show {printed} in {destination}."]
    lines.extend(flush_lines())
    return lines


def _expand_call_spreads(
    call: ast.Call,
) -> tuple[list[ast.expr], list[ast.keyword]] | None:
    args: list[ast.expr] = []
    keywords: list[ast.keyword] = []
    for arg in call.args:
        if isinstance(arg, ast.Starred):
            if not isinstance(arg.value, (ast.List, ast.Tuple)):
                return None
            args.extend(arg.value.elts)
        else:
            args.append(arg)
    for keyword in call.keywords:
        if keyword.arg is None:
            if not isinstance(keyword.value, ast.Dict):
                return None
            for key, value in zip(keyword.value.keys, keyword.value.values):
                if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
                    return None
                keywords.append(ast.keyword(arg=key.value, value=value))
        else:
            keywords.append(keyword)
    return args, keywords


_COMPOSITION_UNSAFE_FUNCTIONS = {
    "range", "max", "min", "round", "bytes", "bytearray",
    "dict", "set", "frozenset", "sum", "any", "all",
    "enumerate", "zip", "getattr", "isinstance", "next",
}


def _render_call_composition(
    call: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    chain = _flatten_call_chain(call, local_function_signatures)
    if chain is None:
        return None
    seed_expression, step_names = chain
    if len(step_names) < 2:
        return None
    rendered_seed = _render_expression(seed_expression, local_function_signatures)
    if rendered_seed is None:
        return None
    if " using " in rendered_seed or _has_top_level_comma(rendered_seed):
        return None
    return rendered_seed + ", " + ", ".join(step_names)


def _flatten_call_chain(
    call: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> tuple[ast.expr, list[str]] | None:
    if not isinstance(call.func, ast.Name):
        return None
    if call.keywords or len(call.args) != 1:
        return None
    own_signature = local_function_signatures.get(call.func.id)
    if own_signature is not None and len(own_signature.parameter_names) != 1:
        return None
    if call.func.id in _FROM_IMPORTS or call.func.id in _MODULE_ALIASES:
        return None
    if _is_callback_call_name(call.func.id, local_function_signatures):
        return None
    if call.func.id in _COMPOSITION_UNSAFE_FUNCTIONS:
        return None
    current_seed = call.args[0]
    step_names = [_render_function_name(call.func.id)]
    while isinstance(current_seed, ast.Call):
        if not isinstance(current_seed.func, ast.Name):
            return None
        if current_seed.keywords or len(current_seed.args) != 1:
            return None
        step_signature = local_function_signatures.get(current_seed.func.id)
        if step_signature is not None and len(step_signature.parameter_names) != 1:
            return None
        if current_seed.func.id in _FROM_IMPORTS or current_seed.func.id in _MODULE_ALIASES:
            return None
        if _is_callback_call_name(current_seed.func.id, local_function_signatures):
            return None
        if current_seed.func.id in _COMPOSITION_UNSAFE_FUNCTIONS:
            return None
        step_names.append(_render_function_name(current_seed.func.id))
        current_seed = current_seed.args[0]
    step_names.reverse()
    return current_seed, step_names


def _rendered_call_function_name(function_id: str, expression: ast.Call) -> str:
    if (function_id == "type"
            and len(expression.args) == 3
            and not expression.keywords):
        return "class from parts"
    if (function_id in {"max", "min"}
            and len(expression.args) == 1
            and not any(isinstance(argument, ast.Starred)
                        for argument in expression.args)):
        keyword_names = [keyword.arg for keyword in expression.keywords]
        if keyword_names == ["default"]:
            return (
                "largest of list default" if function_id == "max"
                else "smallest of list default"
            )
        if not any(name is not None and name != "key" for name in keyword_names):
            return "largest of list" if function_id == "max" else "smallest of list"
    if (function_id in {"max", "min"}
            and len(expression.args) == 3
            and not expression.keywords
            and not any(isinstance(argument, ast.Starred)
                        for argument in expression.args)):
        return (
            "largest of three" if function_id == "max"
            else "smallest of three"
        )
    if (function_id == "round"
            and len(expression.args) == 2
            and not expression.keywords
            and not any(isinstance(argument, ast.Starred)
                        for argument in expression.args)):
        return "round number places"
    if (function_id == "enumerate"
            and len(expression.args) == 2
            and not expression.keywords):
        return "indexed items from"
    if (function_id == "zip"
            and len(expression.args) == 2
            and [keyword.arg for keyword in expression.keywords] == ["strict"]):
        return "zipped items strict"
    if function_id == "bytes" and not expression.keywords:
        if not expression.args:
            return "empty bytes"
        if len(expression.args) == 1 and not isinstance(expression.args[0], ast.Starred):
            return "bytes value"
    if function_id == "bytearray" and not expression.keywords:
        if not expression.args:
            return "new byte array"
        if len(expression.args) == 1 and not isinstance(expression.args[0], ast.Starred):
            return "bytearray from"
    return _render_function_name(function_id)


def _render_module_getattr_expression(
    expression: ast.Call,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if not isinstance(expression.func, ast.Name) or expression.func.id != "getattr":
        return None
    if expression.keywords or len(expression.args) not in (2, 3):
        return None
    module_path = _imported_module_path(expression.args[0])
    if module_path is None:
        return None
    attribute_node = expression.args[1]
    if not (isinstance(attribute_node, ast.Constant)
            and isinstance(attribute_node.value, str)):
        return None
    if len(expression.args) == 2:
        return (
            "module attribute using " + json.dumps(module_path)
            + " and " + json.dumps(attribute_node.value)
        )
    rendered_default = _render_expression(
        expression.args[2], local_function_signatures
    )
    if rendered_default is None or _has_nesting_hazard(rendered_default):
        return None
    return (
        "module attribute or using " + json.dumps(module_path)
        + ", " + json.dumps(attribute_node.value)
        + ", and " + rendered_default
    )


def _render_function_name(name: str) -> str:
    mapped = _FUNCTION_NAME_MAP.get(name)
    if mapped is not None:
        return mapped
    return _scheda_function_name(name)


def _scheda_function_name(name: str) -> str:
    if name.startswith("_") or name.endswith("_"):
        return name
    return name.replace("_", " ")


def _runtime_used_names(tree: ast.Module) -> set[str]:
    used: set[str] = set()

    def walk(node: ast.AST) -> None:
        if isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load):
                used.add(node.id)
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                walk(decorator)
            for default in node.args.defaults:
                walk(default)
            for default in node.args.kw_defaults:
                if default is not None:
                    walk(default)
            for child in node.body:
                walk(child)
            return
        if isinstance(node, ast.AnnAssign):
            if node.value is not None:
                walk(node.value)
            return
        if isinstance(node, ast.arg):
            return
        for child in ast.iter_child_nodes(node):
            walk(child)

    walk(tree)
    return used


def _reset_project_state() -> None:
    _PROJECT_MODULE_USES.clear()
    _PROJECT_MODULES.clear()
    _PROJECT_MODULE_BINDINGS.clear()
    _PROJECT_IMPORT_RENAMES.clear()
    _PROJECT_MODULE_VALUE_HELPERS.clear()
    _PROJECT_MODULE_VALUE_NAMES.clear()
    _PROJECT_LOCAL_RENAMES.clear()
    _PROJECT_IMPORTED_NAMES.clear()


def _infer_project_root(source_path: Path) -> Path:
    current = source_path.parent
    if not (current / "__init__.py").exists():
        return current
    while current.name and (current / "__init__.py").exists():
        current = current.parent
    return current


def _resolve_project_module(root: Path, dotted: str) -> Path | None:
    parts = dotted.split(".")
    if not all(part.isidentifier() for part in parts):
        return None
    candidate = root.joinpath(*parts).with_suffix(".py")
    if candidate.is_file():
        return candidate
    package_init = root.joinpath(*parts) / "__init__.py"
    if package_init.is_file():
        return package_init
    return None


def _sanitize_module_part(part: str) -> str:
    cleaned = "".join(
        character if (character.isalnum() or character == "_") else "_"
        for character in part
    )
    if not cleaned or cleaned[0].isdigit():
        cleaned = "_" + cleaned
    return cleaned


def _project_namespace_directory(root: Path, dotted: str) -> Path | None:
    parts = dotted.split(".")
    if not all(part.isidentifier() for part in parts):
        return None
    candidate = root.joinpath(*parts)
    if candidate.is_dir():
        return candidate
    return None


def _resolve_sibling_module(base_dir: Path, module_name: str) -> Path | None:
    if not module_name or any(not part.isidentifier() for part in module_name.split(".")):
        return None
    parts = module_name.split(".")
    candidate = base_dir.joinpath(*parts).with_suffix(".py")
    if candidate.is_file():
        return candidate
    package_init = base_dir.joinpath(*parts) / "__init__.py"
    if package_init.is_file():
        return package_init
    return None


def _sibling_module_dotted(
    module_name: str,
    source_path: Path,
    effective_root: Path | None,
) -> str:
    if not module_name or any(not part.isidentifier() for part in module_name.split(".")):
        return ""
    parts: list[str] = []
    if effective_root is not None:
        try:
            relative_parent = source_path.parent.relative_to(effective_root)
            parts.extend(_sanitize_module_part(part) for part in relative_parent.parts)
        except ValueError:
            parts.append(_sanitize_module_part(source_path.parent.name))
    else:
        parts.append(_sanitize_module_part(source_path.parent.name))
    parts.extend(_sanitize_module_part(part) for part in module_name.split("."))
    return ".".join(part for part in parts if part)


def _project_import_dotted(
    statement: ast.ImportFrom,
    source_path: Path,
    root: Path,
) -> str | None:
    if statement.level == 0:
        return statement.module
    base = source_path.parent
    for _ in range(statement.level - 1):
        base = base.parent
    try:
        relative_parts = base.relative_to(root).parts
    except ValueError:
        return None
    parts = [*relative_parts, *((statement.module or "").split(".") if statement.module else [])]
    dotted = ".".join(part for part in parts if part)
    return dotted or None


def _register_project_module(unsupported_holder: list[UnsupportedPattern] | None,
                             dotted: str, path: Path) -> None:
    if dotted not in _PROJECT_MODULE_USES:
        _PROJECT_MODULE_USES.append(dotted)
    _PROJECT_MODULES[dotted] = path


def _module_attribute_names(tree: ast.Module, binding: str) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == binding):
            if node.attr not in names:
                names.append(node.attr)
    return names


def _project_reexport_origins(
    module_path: Path,
    module_dotted: str,
    effective_root: Path,
) -> dict[str, tuple[str, str]]:
    """Map names a project module re-exports to their defining module/name.

    Handles plain `from x import y` re-exports and lazy facade `_EXPORTS`
    dictionaries whose values are tuples of exported names.
    """
    try:
        cache_key = (
            str(module_path.resolve()), module_path.stat().st_mtime_ns, module_dotted
        )
    except OSError:
        return {}
    cached = _PROJECT_REEXPORT_CACHE.get(cache_key)
    if cached is not None:
        return cached
    try:
        module_tree = ast.parse(module_path.read_text(errors="replace"))
    except (OSError, SyntaxError):
        return {}
    origins: dict[str, tuple[str, str]] = {}
    if module_path.name == "__init__.py":
        package = module_dotted
    else:
        package = module_dotted.rsplit(".", 1)[0] if "." in module_dotted else ""
    for statement in module_tree.body:
        if isinstance(statement, ast.ImportFrom):
            if statement.level == 0:
                base = statement.module or ""
            else:
                parts = package.split(".") if package else []
                if statement.level > 1:
                    drop = statement.level - 1
                    if drop > len(parts):
                        continue
                    parts = parts[: len(parts) - drop]
                if statement.module:
                    parts = parts + statement.module.split(".")
                base = ".".join(parts)
            if not base:
                continue
            for alias in statement.names:
                if alias.name == "*":
                    continue
                local_name = alias.asname or alias.name
                origins.setdefault(local_name, (base, alias.name))
        elif isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Dict):
            names_lazy = any(
                isinstance(target, ast.Name) and target.id == "_EXPORTS"
                for target in statement.targets
            )
            if not names_lazy:
                continue
            for key_node, value_node in zip(
                statement.value.keys, statement.value.values
            ):
                if not (isinstance(key_node, ast.Constant) and isinstance(key_node.value, str)):
                    continue
                if not isinstance(value_node, (ast.Tuple, ast.List)):
                    continue
                for element in value_node.elts:
                    if isinstance(element, ast.Constant) and isinstance(element.value, str):
                        origins.setdefault(element.value, (key_node.value, element.value))
    _PROJECT_REEXPORT_CACHE[cache_key] = origins
    return origins


def _is_project_imported_function_name(name: str) -> bool:
    for dotted, names in _PROJECT_IMPORTED_NAMES.items():
        if name not in names:
            continue
        module_path = _PROJECT_MODULES.get(dotted)
        if module_path is None:
            continue
        if _module_kinds(module_path).get(name) == "function":
            return True
    return False


def _project_module_signatures(path: Path) -> dict[str, LocalFunctionSignature]:
    try:
        cache_key = (str(path.resolve()), path.stat().st_mtime_ns)
    except OSError:
        return {}
    cached = _PROJECT_SIGNATURE_CACHE.get(cache_key)
    if cached is not None:
        return cached
    try:
        module_tree = ast.parse(path.read_text(errors="replace"))
    except (OSError, SyntaxError):
        return {}
    signatures = _collect_local_function_signatures(module_tree, record_scopes=False)
    module_constants: dict[str, ast.expr] = {}
    for statement in module_tree.body:
        if (isinstance(statement, ast.Assign)
                and len(statement.targets) == 1
                and isinstance(statement.targets[0], ast.Name)
                and isinstance(statement.value, ast.Constant)):
            module_constants[statement.targets[0].id] = statement.value
    if module_constants:
        class _ConstantSubstituter(ast.NodeTransformer):
            def visit_Name(self, node: ast.Name) -> ast.expr:
                if isinstance(node.ctx, ast.Load) and node.id in module_constants:
                    return copy.deepcopy(module_constants[node.id])
                return node

        def substitute(node: ast.expr) -> ast.expr:
            return _ConstantSubstituter().visit(copy.deepcopy(node))

        replaced_signatures: dict[str, LocalFunctionSignature] = {}
        for name, signature in signatures.items():
            replaced_signatures[name] = LocalFunctionSignature(
                parameter_names=signature.parameter_names,
                required_parameter_count=signature.required_parameter_count,
                default_values=tuple(
                    substitute(default) for default in signature.default_values
                ),
                keyword_defaults=tuple(
                    (key, substitute(default))
                    for key, default in signature.keyword_defaults
                ),
                positional_parameter_count=signature.positional_parameter_count,
                required_positional_count=signature.required_positional_count,
                vararg_name=signature.vararg_name,
                kwarg_name=signature.kwarg_name,
            )
        signatures = replaced_signatures
    _PROJECT_SIGNATURE_CACHE[cache_key] = signatures
    return signatures


def _project_module_value_helper_name(dotted: str) -> str:
    sanitized = "".join(character if character.isalnum() else "_" for character in dotted)
    return f"__ct_module_{sanitized}_namespace__"


def _project_unique_export_name(dotted: str, name: str) -> str:
    sanitized = "".join(
        character if character.isalnum() else "_" for character in dotted
    ).strip("_")
    return f"__ct_export_{sanitized}_{name}"


def _project_conflicting_export_names() -> set[str]:
    exported: dict[str, set[str]] = {}
    for dotted, module_path in _PROJECT_MODULES.items():
        kinds = _module_kinds(module_path)
        requested = set(_PROJECT_IMPORTED_NAMES.get(dotted, []))
        exported[dotted] = {
            name for name in requested if kinds.get(name) == "function"
        }
    counts: dict[str, int] = {}
    for names in exported.values():
        for name in names:
            counts[name] = counts.get(name, 0) + 1
    return {name for name, count in counts.items() if count > 1}


def _rename_scheda_identifier(text: str, old: str, new: str) -> str:
    import re
    if " " in old or old not in text:
        return text
    pattern = re.compile(
        r"(?<![A-Za-z0-9_])"
        + re.escape(old)
        + r"(?=[ \t]*(?::|\.|,|\)|\]|$)|[ \t]+(?:using|and|with|as|in|to|from|on|of|by|is|or)\b)"
    )
    output: list[str] = []
    for line in text.splitlines(keepends=True):
        hash_index = line.find("#")
        comment = ""
        body = line
        if hash_index != -1 and not (hash_index > 0 and line[hash_index - 1] == "\\"):
            body = line[:hash_index]
            comment = line[hash_index:]
        pieces: list[str] = []
        cursor = 0
        segment_start = 0
        in_string = False
        escaped = False
        while cursor < len(body):
            character = body[cursor]
            if in_string:
                if escaped:
                    escaped = False
                elif character == "\\":
                    escaped = True
                elif character == '"':
                    in_string = False
            else:
                if character == '"':
                    pieces.append(pattern.sub(new, body[segment_start:cursor + 1]))
                    segment_start = cursor + 1
                    in_string = True
                elif character == "'":
                    pieces.append(pattern.sub(new, body[segment_start:cursor + 1]))
                    segment_start = cursor + 1
                    c = cursor + 1
                    while c < len(body):
                        if body[c] == "'" and body[c - 1] != "\\":
                            break
                        c += 1
                    segment_start = c + 1
                    cursor = c
            cursor += 1
        pieces.append(pattern.sub(new, body[segment_start:]))
        output.append("".join(pieces) + comment)
    return "".join(output)


def _rewrite_project_imports(
    tree: ast.Module,
    unsupported: list[UnsupportedPattern],
) -> ast.Module:
    project_attributes: set[str] = set()
    for candidate in ast.walk(tree):
        if (isinstance(candidate, ast.Attribute)
                and isinstance(candidate.value, ast.Name)
                and candidate.value.id in _PROJECT_MODULE_BINDINGS):
            project_attributes.add(candidate.attr)
    local_function_names = {
        candidate.name
        for candidate in ast.walk(tree)
        if isinstance(candidate, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    top_level_local_names: set[str] = set()
    for top_local in tree.body:
        if isinstance(top_local, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top_level_local_names.add(top_local.name)
        elif isinstance(top_local, ast.Assign):
            for top_target in top_local.targets:
                if isinstance(top_target, ast.Name):
                    top_level_local_names.add(top_target.id)
        elif (isinstance(top_local, ast.AnnAssign)
              and isinstance(top_local.target, ast.Name)):
            top_level_local_names.add(top_local.target.id)
    imported_project_names = {
        attribute
        for attributes in _PROJECT_IMPORTED_NAMES.values()
        for attribute in attributes
    }
    project_defined_names: set[str] = set()
    for project_module_path in _PROJECT_MODULES.values():
        project_defined_names.update(_module_kinds(project_module_path).keys())
    internal_conflicts = (
        top_level_local_names
        & (project_defined_names - imported_project_names)
    )
    local_conflicts = (local_function_names & project_attributes) | internal_conflicts
    if local_conflicts:
        for conflict_name in sorted(local_conflicts):
            _PROJECT_LOCAL_RENAMES[conflict_name] = f"__ct_local_{conflict_name}"

        class _LocalRenamer(ast.NodeTransformer):
            def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                if node.name in _PROJECT_LOCAL_RENAMES:
                    node.name = _PROJECT_LOCAL_RENAMES[node.name]
                self.generic_visit(node)
                return node

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
                if node.name in _PROJECT_LOCAL_RENAMES:
                    node.name = _PROJECT_LOCAL_RENAMES[node.name]
                self.generic_visit(node)
                return node

            def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
                if node.name in _PROJECT_LOCAL_RENAMES:
                    node.name = _PROJECT_LOCAL_RENAMES[node.name]
                self.generic_visit(node)
                return node

            def visit_Name(self, node: ast.Name) -> ast.AST:
                if node.id in _PROJECT_LOCAL_RENAMES:
                    node.id = _PROJECT_LOCAL_RENAMES[node.id]
                return node

        tree = _LocalRenamer().visit(tree)
        ast.fix_missing_locations(tree)
    conflicting_exports = _project_conflicting_export_names()

    class _Rewriter(ast.NodeTransformer):
        def visit_Attribute(self, node: ast.Attribute) -> ast.expr:
            if (isinstance(node.value, ast.Name)
                    and node.value.id in _PROJECT_MODULE_BINDINGS):
                dotted = _PROJECT_MODULE_BINDINGS[node.value.id]
                if node.attr in conflicting_exports:
                    replacement_id = _project_unique_export_name(dotted, node.attr)
                else:
                    replacement_id = _PROJECT_IMPORT_RENAMES.get(
                        node.attr, node.attr
                    )
                replacement = ast.Name(
                    id=replacement_id,
                    ctx=node.ctx,
                )
                return ast.copy_location(replacement, node)
            self.generic_visit(node)
            return node

        def visit_Name(self, node: ast.Name) -> ast.Name:
            if node.id in _PROJECT_MODULE_BINDINGS and isinstance(node.ctx, ast.Load):
                dotted = _PROJECT_MODULE_BINDINGS[node.id]
                helper_name = _project_module_value_helper_name(dotted)
                _PROJECT_MODULE_VALUE_HELPERS[dotted] = helper_name
                bucket = _PROJECT_IMPORTED_NAMES.setdefault(dotted, [])
                if helper_name not in bucket:
                    bucket.append(helper_name)
                replacement = ast.Name(id=helper_name, ctx=node.ctx)
                return ast.copy_location(replacement, node)
            replacement_name = _PROJECT_IMPORT_RENAMES.get(node.id)
            if replacement_name is None:
                return node
            replacement = ast.Name(id=replacement_name, ctx=node.ctx)
            return ast.copy_location(replacement, node)

    rewritten = _Rewriter().visit(tree)
    ast.fix_missing_locations(rewritten)
    return rewritten


def _collect_imported_libraries(
    tree: ast.Module,
    unsupported: list[UnsupportedPattern],
    source_path: Path | None = None,
    project_root: Path | None = None,
) -> tuple[str, ...]:
    imported: set[str] = set()
    used_names = _runtime_used_names(tree)
    global _REBOUND_GLOBALS
    _MODULE_ALIASES.clear()
    _FROM_IMPORTS.clear()
    _REBOUND_GLOBALS = any(
        isinstance(node, ast.ImportFrom)
        and any(alias.name == "bind_module" for alias in node.names)
        for node in ast.walk(tree)
    )
    _RUNTIME_ISINSTANCE_TYPES.clear()
    _TYPING_ONLY_NAMES.clear()
    _TYPING_LITERAL_NAMES.clear()
    _TYPING_CAST_NAMES.clear()
    effective_root: Path | None = None
    if project_root is not None:
        effective_root = Path(project_root)
    elif source_path is not None:
        effective_root = _infer_project_root(source_path)
    type_checking_imports: set[int] = set()
    for candidate in ast.walk(tree):
        if isinstance(candidate, ast.If) and _is_type_checking_test(candidate.test):
            for guarded in ast.walk(candidate):
                if isinstance(guarded, (ast.Import, ast.ImportFrom)):
                    type_checking_imports.add(id(guarded))
    import_nodes = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        and id(node) not in type_checking_imports
    ]
    import_nodes.sort(key=lambda node: (node.lineno, node.col_offset))
    for statement in import_nodes:
        if isinstance(statement, ast.Import):
            for alias in statement.names:
                root = alias.name.split(".", 1)[0]
                if root == "__future__":
                    continue
                if root == "abc":
                    continue
                if root == "dataclasses":
                    imported.add("stdlib")
                    bound_name = alias.asname or root
                    _MODULE_ALIASES[bound_name] = "dataclasses"
                    continue
                bound_name = alias.asname or root
                if (root in _TRANSLATED_MODULES
                        and alias.asname is None
                        and "." in alias.name):
                    imported.add("stdlib")
                    _MODULE_ALIASES[bound_name] = root
                    continue
                if effective_root is not None:
                    project_path = _resolve_project_module(effective_root, alias.name)
                    if project_path is not None:
                        if alias.asname is None and "." in alias.name:
                            if bound_name in used_names:
                                _add_unsupported(
                                    unsupported,
                                    statement,
                                    f"Unsupported import module: {alias.name}.",
                                )
                            continue
                        reexport_origins = _project_reexport_origins(
                            project_path, alias.name, effective_root
                        )
                        attributes = _module_attribute_names(tree, bound_name)
                        parent_needed = not attributes
                        parent_bucket = _PROJECT_IMPORTED_NAMES.setdefault(alias.name, [])
                        for attribute_name in attributes:
                            origin = reexport_origins.get(attribute_name)
                            if origin is not None:
                                origin_dotted, origin_name = origin
                                origin_path = _resolve_project_module(
                                    effective_root, origin_dotted
                                )
                                if origin_path is not None:
                                    _register_project_module(
                                        unsupported, origin_dotted, origin_path
                                    )
                                    origin_bucket = _PROJECT_IMPORTED_NAMES.setdefault(
                                        origin_dotted, []
                                    )
                                    if origin_name not in origin_bucket:
                                        origin_bucket.append(origin_name)
                                    if origin_name != attribute_name:
                                        _PROJECT_IMPORT_RENAMES[attribute_name] = origin_name
                                    continue
                            parent_needed = True
                            if attribute_name not in parent_bucket:
                                parent_bucket.append(attribute_name)
                        if parent_needed:
                            _register_project_module(unsupported, alias.name, project_path)
                        _PROJECT_MODULE_BINDINGS[bound_name] = alias.name
                        continue
                    if source_path is not None:
                        sibling_path = _resolve_sibling_module(
                            source_path.parent, alias.name
                        )
                        if sibling_path is not None:
                            sibling_dotted = _sibling_module_dotted(
                                alias.name, source_path, effective_root
                            )
                            if sibling_dotted:
                                _register_project_module(
                                    unsupported, sibling_dotted, sibling_path
                                )
                                _PROJECT_MODULE_BINDINGS[bound_name] = sibling_dotted
                                sibling_bucket = _PROJECT_IMPORTED_NAMES.setdefault(
                                    sibling_dotted, []
                                )
                                for attribute_name in _module_attribute_names(tree, bound_name):
                                    if attribute_name not in sibling_bucket:
                                        sibling_bucket.append(attribute_name)
                                continue
                if root in _TRANSLATED_MODULES:
                    imported.add("stdlib")
                    module_path = alias.name if alias.asname else root
                    _MODULE_ALIASES[bound_name] = module_path
                    continue
                mapped = _MODULE_LIBRARY_MAP.get(root)
                if mapped is None:
                    if bound_name not in used_names:
                        continue
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Unsupported import module: {alias.name}.",
                    )
                    continue
                imported.add(mapped)
                if bound_name in used_names:
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Imported module attributes are not translated: {alias.name}.",
                    )
            continue
        if statement.module is None:
            used_aliases = [
                alias for alias in statement.names
                if (alias.asname or alias.name) in used_names
            ]
            relative_ok = False
            if (statement.level > 0
                    and effective_root is not None
                    and source_path is not None):
                project_dotted = _project_import_dotted(
                    statement, source_path, effective_root
                )
                if (project_dotted is not None
                        and _resolve_project_module(
                            effective_root, project_dotted
                        ) is not None):
                    statement.module = project_dotted
                    statement.level = 0
                    relative_ok = True
            if not relative_ok and statement.level > 0 and effective_root is not None and source_path is not None:
                base_dir = source_path.parent
                for _ in range(statement.level - 1):
                    base_dir = base_dir.parent
                try:
                    base_parts = base_dir.relative_to(effective_root).parts
                except ValueError:
                    base_parts = (base_dir.name,)
                def sanitize_part(part: str) -> str:
                    cleaned = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in part)
                    if not cleaned or cleaned[0].isdigit():
                        cleaned = "_" + cleaned
                    return cleaned
                package_dotted = ".".join(sanitize_part(part) for part in base_parts)
                package_init = base_dir / "__init__.py"
                handled_relative = True
                for alias in statement.names:
                    if alias.name == "*":
                        handled_relative = False
                        break
                    sub_path = base_dir / f"{alias.name}.py"
                    if not sub_path.is_file():
                        sub_init = base_dir / alias.name / "__init__.py"
                        sub_path = sub_init if sub_init.is_file() else None
                    if sub_path is not None:
                        sub_dotted = (
                            f"{package_dotted}.{sanitize_part(alias.name)}"
                            if package_dotted else sanitize_part(alias.name)
                        )
                        _register_project_module(unsupported, sub_dotted, sub_path)
                        binding = alias.asname or alias.name
                        _PROJECT_MODULE_BINDINGS[binding] = sub_dotted
                        bucket = _PROJECT_IMPORTED_NAMES.setdefault(sub_dotted, [])
                        for attribute_name in _module_attribute_names(tree, binding):
                            if attribute_name not in bucket:
                                bucket.append(attribute_name)
                        continue
                    if package_init.is_file() and package_dotted:
                        _register_project_module(
                            unsupported, package_dotted, package_init
                        )
                        bucket = _PROJECT_IMPORTED_NAMES.setdefault(
                            package_dotted, []
                        )
                        if alias.name not in bucket:
                            bucket.append(alias.name)
                        if alias.asname and alias.asname != alias.name:
                            _PROJECT_IMPORT_RENAMES[alias.asname] = alias.name
                        continue
                    handled_relative = False
                    break
                if handled_relative:
                    continue
            if not relative_ok:
                if used_aliases or any(alias.name == "*" for alias in statement.names):
                    _add_unsupported(
                        unsupported,
                        statement,
                        "Relative imports are not supported in transpile subset.",
                    )
                continue
        root = statement.module.split(".", 1)[0]
        if root == "__future__":
            continue
        if statement.module == "abc":
            for alias in statement.names:
                local_name = alias.asname or alias.name
                if alias.name in {"abstractmethod", "ABC", "ABCMeta"}:
                    continue
                if local_name in used_names:
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Imported names are not translated: {statement.module}.",
                    )
            continue
        if root == "dataclasses":
            for alias in statement.names:
                local_name = alias.asname or alias.name
                if alias.name in {"dataclass", "field"}:
                    continue
                if alias.name in {"replace", "asdict", "is_dataclass", "fields", "astuple"}:
                    _FROM_IMPORTS[local_name] = ("dataclasses", alias.name)
                    imported.add("stdlib")
                    continue
                if local_name in used_names:
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Imported names are not translated: {statement.module}.",
                    )
            continue
        if statement.module == "collections.abc":
            abc_type_names = {
                "Callable", "Mapping", "MutableMapping", "Sequence",
                "MutableSequence", "Iterable", "Iterator", "Generator",
                "Hashable", "Sized", "Container", "Set", "MutableSet",
                "Awaitable", "Coroutine", "AsyncIterator", "AsyncIterable",
            }
            for alias in statement.names:
                local_name = alias.asname or alias.name
                if alias.name in abc_type_names:
                    _TYPING_ONLY_NAMES.add(local_name)
                    _RUNTIME_ISINSTANCE_TYPES[local_name] = (
                        f"collections.abc.{alias.name}"
                    )
                    continue
                if local_name in used_names:
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Imported names are not translated: {statement.module}.",
                    )
            continue
        if statement.module == "typing":
            if any(alias.name == "*" for alias in statement.names):
                _add_unsupported(
                    unsupported,
                    statement,
                    f"Unsupported import module: {statement.module}.",
                )
                continue
            for alias in statement.names:
                local_name = alias.asname or alias.name
                if alias.name == "TYPE_CHECKING":
                    continue
                if alias.name == "cast":
                    _TYPING_CAST_NAMES.add(local_name)
                    continue
                if alias.name in {"get_args", "get_origin", "get_type_hints"}:
                    _FROM_IMPORTS[local_name] = ("typing", alias.name)
                    imported.add("stdlib")
                    continue
                if alias.name == "runtime_checkable":
                    _TYPING_ONLY_NAMES.add(local_name)
                    continue
                if alias.name in _TYPING_ANNOTATION_NAMES:
                    _TYPING_ONLY_NAMES.add(local_name)
                    if alias.name == "Literal":
                        _TYPING_LITERAL_NAMES.add(local_name)
                    abc_names = {
                        "Callable", "Mapping", "MutableMapping", "Sequence",
                        "MutableSequence", "Iterable", "Iterator", "Generator",
                        "Hashable", "Sized", "Container", "Set", "MutableSet",
                        "Awaitable", "Coroutine", "AsyncIterator", "AsyncIterable",
                    }
                    if alias.name in abc_names:
                        _RUNTIME_ISINSTANCE_TYPES[local_name] = (
                            f"collections.abc.{alias.name}"
                        )
                    continue
                if local_name in used_names:
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Imported names are not translated: {statement.module}.",
                    )
            continue
        if effective_root is not None and source_path is not None:
            project_dotted = _project_import_dotted(statement, source_path, effective_root)
            if project_dotted is not None:
                project_path = _resolve_project_module(effective_root, project_dotted)
                if (project_path is None
                        and _project_namespace_directory(effective_root, project_dotted) is not None):
                    if any(alias.name == "*" for alias in statement.names):
                        _add_unsupported(
                            unsupported,
                            statement,
                            f"Wildcard import from module `{project_dotted}` is not supported in transpile subset.",
                        )
                        continue
                    namespace_handled = True
                    for alias in statement.names:
                        sub_dotted = f"{project_dotted}.{alias.name}"
                        sub_path = _resolve_project_module(effective_root, sub_dotted)
                        if sub_path is None:
                            namespace_handled = False
                            break
                        _register_project_module(unsupported, sub_dotted, sub_path)
                        sub_binding = alias.asname or alias.name
                        _PROJECT_MODULE_BINDINGS[sub_binding] = sub_dotted
                        sub_bucket = _PROJECT_IMPORTED_NAMES.setdefault(sub_dotted, [])
                        for attribute_name in _module_attribute_names(tree, sub_binding):
                            if attribute_name not in sub_bucket:
                                sub_bucket.append(attribute_name)
                    if namespace_handled:
                        continue
                if project_path is None and source_path is not None and statement.module:
                    sibling_path = _resolve_sibling_module(
                        source_path.parent, statement.module
                    )
                    if sibling_path is not None:
                        sibling_dotted = _sibling_module_dotted(
                            statement.module, source_path, effective_root
                        )
                        if sibling_dotted:
                            _register_project_module(
                                unsupported, sibling_dotted, sibling_path
                            )
                            sibling_bucket = _PROJECT_IMPORTED_NAMES.setdefault(
                                sibling_dotted, []
                            )
                            for alias in statement.names:
                                if alias.name == "*":
                                    continue
                                if alias.name not in sibling_bucket:
                                    sibling_bucket.append(alias.name)
                                if alias.asname and alias.asname != alias.name:
                                    _PROJECT_IMPORT_RENAMES[alias.asname] = alias.name
                            continue
                if project_path is not None:
                    if any(alias.name == "*" for alias in statement.names):
                        _add_unsupported(
                            unsupported,
                            statement,
                            f"Wildcard import from module `{project_dotted}` is not supported in transpile subset.",
                        )
                        continue
                    parent_kinds = _module_kinds(project_path)
                    reexport_origins = _project_reexport_origins(
                        project_path, project_dotted, effective_root
                    )
                    plain_names = [
                        alias for alias in statement.names
                        if not (
                            _resolve_project_module(
                                effective_root, f"{project_dotted}.{alias.name}"
                            ) is not None
                            and alias.name not in parent_kinds
                        )
                    ]
                    parent_needed = False
                    for alias in plain_names:
                        origin = reexport_origins.get(alias.name)
                        if origin is not None:
                            origin_dotted, origin_name = origin
                            origin_path = _resolve_project_module(
                                effective_root, origin_dotted
                            )
                            if origin_path is not None:
                                _register_project_module(
                                    unsupported, origin_dotted, origin_path
                                )
                                origin_bucket = _PROJECT_IMPORTED_NAMES.setdefault(
                                    origin_dotted, []
                                )
                                if origin_name not in origin_bucket:
                                    origin_bucket.append(origin_name)
                                if alias.asname and alias.asname != origin_name:
                                    _PROJECT_IMPORT_RENAMES[alias.asname] = origin_name
                                continue
                        parent_needed = True
                        bucket = _PROJECT_IMPORTED_NAMES.setdefault(
                            project_dotted, []
                        )
                        if alias.name not in bucket:
                            bucket.append(alias.name)
                        if alias.asname and alias.asname != alias.name:
                            _PROJECT_IMPORT_RENAMES[alias.asname] = alias.name
                    if parent_needed:
                        _register_project_module(
                            unsupported, project_dotted, project_path
                        )
                    for alias in statement.names:
                        if alias in plain_names:
                            continue
                        sub_dotted = f"{project_dotted}.{alias.name}"
                        sub_path = _resolve_project_module(effective_root, sub_dotted)
                        if sub_path is None:
                            continue
                        _register_project_module(unsupported, sub_dotted, sub_path)
                        sub_binding = alias.asname or alias.name
                        _PROJECT_MODULE_BINDINGS[sub_binding] = sub_dotted
                        sub_bucket = _PROJECT_IMPORTED_NAMES.setdefault(sub_dotted, [])
                        for attribute_name in _module_attribute_names(tree, sub_binding):
                            if attribute_name not in sub_bucket:
                                sub_bucket.append(attribute_name)
                    continue
        if root in _TRANSLATED_MODULES:
            imported.add("stdlib")
            if any(alias.name == "*" for alias in statement.names):
                _add_unsupported(
                    unsupported,
                    statement,
                    f"Unsupported import module: {statement.module}.",
                )
                continue
            module_path = statement.module
            for alias in statement.names:
                local_name = alias.asname or alias.name
                if module_path == "importlib" and alias.name in {
                    "util", "metadata", "machinery",
                }:
                    _MODULE_ALIASES[local_name] = f"importlib.{alias.name}"
                    continue
                if module_path == "inspect" and alias.name == "Parameter":
                    _MODULE_ALIASES[local_name] = "inspect.Parameter"
                if module_path == "datetime" and alias.name == "datetime":
                    _MODULE_ALIASES[local_name] = "datetime"
                    continue
                if (module_path, alias.name) in _MODULE_KNOWN_CALLS or (
                    module_path, alias.name
                ) in _MODULE_VALUE_TARGETS:
                    _FROM_IMPORTS[local_name] = (module_path, alias.name)
                elif module_path == "errno":
                    _FROM_IMPORTS[local_name] = (module_path, alias.name)
                elif module_path.split(".", 1)[0] in _TRANSLATED_MODULES:
                    _FROM_IMPORTS[local_name] = (module_path, alias.name)
                elif local_name in used_names:
                    _add_unsupported(
                        unsupported,
                        statement,
                        f"Imported names are not translated: {statement.module}.",
                    )
            continue
        mapped = _MODULE_LIBRARY_MAP.get(root)
        if mapped is not None:
            imported.add(mapped)
        if any(alias.name == "*" for alias in statement.names):
            _add_unsupported(
                unsupported,
                statement,
                f"Unsupported import module: {statement.module}.",
            )
            continue
        used_aliases = [
            alias for alias in statement.names
            if (alias.asname or alias.name) in used_names
        ]
        if not used_aliases:
            continue
        if mapped is not None:
            _add_unsupported(
                unsupported,
                statement,
                f"Imported names are not translated: {statement.module}.",
            )
        else:
            _add_unsupported(
                unsupported,
                statement,
                f"Unsupported import module: {statement.module}.",
            )
    return tuple(sorted(imported))


def _build_using_lines(imported_libraries: tuple[str, ...]) -> tuple[str, ...]:
    base = ("core", "io")
    ordered = list(base)
    for library in imported_libraries:
        if library not in ordered:
            ordered.append(library)
    return tuple(f"using {library}." for library in ordered)


def _collect_local_function_signatures(tree: ast.Module, *, record_scopes: bool = True) -> dict[str, LocalFunctionSignature]:
    signatures: dict[str, LocalFunctionSignature] = {}

    def visit_statements(
        statements: list[ast.stmt],
        scope: tuple[int, int],
    ) -> None:
        for statement in statements:
            if isinstance(statement, ast.ClassDef):
                for class_child in statement.body:
                    if isinstance(class_child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        visit_statements(
                            class_child.body,
                            (
                                class_child.lineno,
                                class_child.end_lineno or class_child.lineno,
                            ),
                        )
                continue
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                parameter_names = tuple(
                    argument.arg for argument in
                    [*statement.args.posonlyargs, *statement.args.args,
                     *statement.args.kwonlyargs]
                )
                default_values = tuple(statement.args.defaults)
                positional_count = (
                    len(statement.args.posonlyargs) + len(statement.args.args)
                )
                required_kwonly = sum(
                    1 for default in statement.args.kw_defaults if default is None
                )
                required_count = positional_count - len(default_values) + required_kwonly
                keyword_defaults = tuple(
                    (argument.arg, default)
                    for argument, default in zip(
                        statement.args.kwonlyargs, statement.args.kw_defaults
                    )
                    if default is not None
                )
                candidate = LocalFunctionSignature(
                    parameter_names=parameter_names,
                    required_parameter_count=required_count,
                    default_values=default_values,
                    keyword_defaults=keyword_defaults,
                    positional_parameter_count=positional_count,
                    required_positional_count=positional_count - len(default_values),
                    vararg_name=(
                        statement.args.vararg.arg
                        if statement.args.vararg is not None else None
                    ),
                    kwarg_name=(
                        statement.args.kwarg.arg
                        if statement.args.kwarg is not None else None
                    ),
                )
                if record_scopes:
                    _LOCAL_SIGNATURE_SCOPES.setdefault(statement.name, []).append(
                        (scope[0], scope[1], candidate)
                    )
                existing = signatures.get(statement.name)
                if existing is None:
                    signatures[statement.name] = candidate
                elif (
                    candidate.positional_parameter_count
                    >= existing.positional_parameter_count
                    and candidate.required_positional_count
                    <= existing.required_positional_count
                ):
                    signatures[statement.name] = candidate
                visit_statements(
                    statement.body,
                    (statement.lineno, statement.end_lineno or statement.lineno),
                )
                continue
            for attribute_name in ("body", "orelse", "finalbody"):
                child_block = getattr(statement, attribute_name, None)
                if isinstance(child_block, list):
                    visit_statements(child_block, scope)
            for handler in getattr(statement, "handlers", []) or []:
                visit_statements(handler.body, scope)

    visit_statements(tree.body, (0, 10**9))
    return signatures

def _collect_class_signatures(
    tree: ast.Module,
) -> tuple[
    dict[str, LocalFunctionSignature],
    dict[str, LocalFunctionSignature],
    dict[str, dict[str, LocalFunctionSignature]],
]:
    constructors: dict[str, LocalFunctionSignature] = {}
    methods: dict[str, LocalFunctionSignature] = {}
    per_class_methods: dict[str, dict[str, LocalFunctionSignature]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        has_constructor = any(
            isinstance(child, ast.FunctionDef) and child.name == "__init__"
            for child in node.body
        )
        is_dataclass_node = any(
            (decorator.func if isinstance(decorator, ast.Call) else decorator) is not None
            and (
                (isinstance((decorator.func if isinstance(decorator, ast.Call) else decorator), ast.Name)
                 and (decorator.func if isinstance(decorator, ast.Call) else decorator).id == "dataclass")
                or (isinstance((decorator.func if isinstance(decorator, ast.Call) else decorator), ast.Attribute)
                    and (decorator.func if isinstance(decorator, ast.Call) else decorator).attr == "dataclass")
            )
            for decorator in node.decorator_list
        )
        if (_class_is_exception(node)
                and not has_constructor
                and not (is_dataclass_node and _DATACLASS_FIELDS.get(node.name))):
            constructors.setdefault(
                node.name,
                LocalFunctionSignature(
                    parameter_names=("message",),
                    required_parameter_count=0,
                    default_values=(ast.Constant(value=""),),
                    positional_parameter_count=1,
                    required_positional_count=0,
                ),
            )
        if is_dataclass_node and not has_constructor:
            dataclass_field_list = _DATACLASS_FIELDS.get(node.name, [])
            dataclass_names = [field_name for field_name, _ in dataclass_field_list]
            if dataclass_names:
                last_required_index = -1
                for field_index, (_, field_default) in enumerate(dataclass_field_list):
                    if field_default is None:
                        last_required_index = field_index
                required_count = last_required_index + 1
                defaults = tuple(
                    field_default
                    for _, field_default in dataclass_field_list[required_count:]
                )
                if all(default is not None for default in defaults):
                    constructors.setdefault(
                        node.name,
                        LocalFunctionSignature(
                            parameter_names=tuple(dataclass_names),
                            required_parameter_count=required_count,
                            default_values=defaults,
                            positional_parameter_count=len(dataclass_names),
                            required_positional_count=required_count,
                        ),
                    )
        for child in node.body:
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if any(
                _decorator_target_name(decorator) == "property"
                for decorator in child.decorator_list
            ):
                continue
            arguments = child.args
            is_static_method = any(
                _decorator_target_name(decorator) == "staticmethod"
                for decorator in child.decorator_list
            )
            positional_arguments = [*arguments.posonlyargs, *arguments.args]
            parameters = (
                positional_arguments
                if is_static_method
                else positional_arguments[1:]
            )
            parameter_names = tuple(
                argument.arg
                for argument in [*parameters, *arguments.kwonlyargs]
            )
            positional_count = len(parameters)
            default_values = tuple(arguments.defaults)
            if len(default_values) > positional_count:
                continue
            keyword_defaults = tuple(
                (keyword_argument.arg, keyword_default)
                for keyword_argument, keyword_default in zip(
                    arguments.kwonlyargs, arguments.kw_defaults
                )
                if keyword_default is not None
            )
            signature = LocalFunctionSignature(
                parameter_names=parameter_names,
                required_parameter_count=positional_count - len(default_values),
                default_values=default_values,
                keyword_defaults=keyword_defaults,
                positional_parameter_count=positional_count,
                required_positional_count=positional_count - len(default_values),
                vararg_name=(
                    arguments.vararg.arg
                    if arguments.vararg is not None else None
                ),
                kwarg_name=(
                    arguments.kwarg.arg
                    if arguments.kwarg is not None else None
                ),
            )
            if child.name == "__init__":
                constructors.setdefault(node.name, signature)
            else:
                if child.name not in methods:
                    methods[child.name] = signature
                per_class_methods.setdefault(node.name, {})[child.name] = signature
    return constructors, methods, per_class_methods


def _lookup_call_signature(
    local_function_signatures: dict[str, LocalFunctionSignature],
    function_id: str,
    call_node: ast.AST | None = None,
) -> LocalFunctionSignature | None:
    scoped = _LOCAL_SIGNATURE_SCOPES.get(function_id)
    if scoped and call_node is not None:
        call_line = getattr(call_node, "lineno", None)
        if isinstance(call_line, int):
            matches = [
                (end_line - start_line, signature)
                for start_line, end_line, signature in scoped
                if start_line <= call_line <= end_line
            ]
            if matches:
                matches.sort(key=lambda item: item[0])
                return matches[0][1]
    signature = local_function_signatures.get(function_id)
    if signature is not None:
        return signature
    return _CLASS_CONSTRUCTORS.get(function_id)


def _plan_variadic_call(
    expression: ast.Call,
    signature: LocalFunctionSignature,
) -> tuple[
    list[ast.expr],
    list[ast.expr] | None,
    list[tuple[str | None, ast.expr]],
    list[tuple[str, ast.expr]],
] | None:
    fixed_count = signature.positional_parameter_count
    positional_names = list(signature.parameter_names[:fixed_count])
    kwonly_names = list(signature.parameter_names[fixed_count:])
    slots: list[ast.expr | None] = [None] * fixed_count
    expanded_positional: list[ast.expr] = []
    for argument in expression.args:
        if isinstance(argument, ast.Starred):
            if isinstance(argument.value, (ast.List, ast.Tuple)):
                expanded_positional.extend(argument.value.elts)
            else:
                expanded_positional.append(argument)
        else:
            expanded_positional.append(argument)
    varargs: list[ast.expr] = []
    position_index = 0
    for argument in expanded_positional:
        if isinstance(argument, ast.Starred):
            if position_index < fixed_count or signature.vararg_name is None:
                return None
            varargs.append(argument)
            continue
        if position_index < fixed_count:
            slots[position_index] = argument
            position_index += 1
        elif signature.vararg_name is not None:
            varargs.append(argument)
        else:
            return None
    kwonly_values: dict[str, ast.expr] = {}
    kw_items: list[tuple[str | None, ast.expr]] = []
    for keyword in expression.keywords:
        if keyword.arg is None:
            if signature.kwarg_name is not None:
                kw_items.append((None, keyword.value))
                continue
            if (isinstance(keyword.value, ast.Dict)
                    and all(isinstance(key, ast.Constant)
                            and isinstance(key.value, str)
                            for key in keyword.value.keys)):
                for key_node, value_node in zip(
                    keyword.value.keys, keyword.value.values
                ):
                    if key_node.value in positional_names:
                        slot_index = positional_names.index(key_node.value)
                        if slots[slot_index] is not None:
                            return None
                        slots[slot_index] = value_node
                    elif key_node.value in kwonly_names:
                        if key_node.value in kwonly_values:
                            return None
                        kwonly_values[key_node.value] = value_node
                    else:
                        return None
                continue
            return None
        keyword_name = keyword.arg
        if keyword_name in positional_names:
            slot_index = positional_names.index(keyword_name)
            if slots[slot_index] is not None:
                return None
            slots[slot_index] = keyword.value
        elif keyword_name in kwonly_names:
            if keyword_name in kwonly_values:
                return None
            kwonly_values[keyword_name] = keyword.value
        elif signature.kwarg_name is not None:
            kw_items.append((keyword_name, keyword.value))
        else:
            return None
    required_positional = signature.required_positional_count
    for slot_index in range(fixed_count):
        if slots[slot_index] is not None:
            continue
        if slot_index < required_positional:
            return None
        default_index = slot_index - required_positional
        if default_index < 0 or default_index >= len(signature.default_values):
            return None
        slots[slot_index] = signature.default_values[default_index]
    kwonly_defaults = dict(signature.keyword_defaults)
    kwonly_plan: list[tuple[str, ast.expr]] = []
    for kwonly_name in kwonly_names:
        if kwonly_name in kwonly_values:
            kwonly_plan.append((kwonly_name, kwonly_values[kwonly_name]))
        elif kwonly_name in kwonly_defaults:
            kwonly_plan.append((kwonly_name, kwonly_defaults[kwonly_name]))
        else:
            return None
    return [slot for slot in slots if slot is not None], (
        varargs if signature.vararg_name is not None else None
    ), kw_items, kwonly_plan


def _render_variadic_call_direct(
    expression: ast.Call,
    signature: LocalFunctionSignature,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    plan = _plan_variadic_call(expression, signature)
    if plan is None:
        return None
    fixed_exprs, vararg_exprs, kw_items, kwonly_items = plan
    rendered: list[str] = []
    for fixed_expr in fixed_exprs:
        rendered_fixed = _render_expression(fixed_expr, local_function_signatures)
        if rendered_fixed is None or _has_nesting_hazard(rendered_fixed):
            return None
        rendered.append(rendered_fixed)
    if vararg_exprs is not None:
        if any(isinstance(vararg_expr, ast.Starred) for vararg_expr in vararg_exprs):
            return None
        vararg_texts: list[str] = []
        for vararg_expr in vararg_exprs:
            rendered_vararg = _render_expression(vararg_expr, local_function_signatures)
            if rendered_vararg is None or _has_nesting_hazard(rendered_vararg):
                return None
            vararg_texts.append(rendered_vararg)
        rendered.append("[" + ", ".join(vararg_texts) + "]")
    if signature.kwarg_name is not None:
        if not kw_items:
            rendered.append("{}")
        else:
            if any(name is None for name, _ in kw_items):
                return None
            keyword_entries: list[str] = []
            for keyword_name, keyword_expr in kw_items:
                rendered_keyword = _render_expression(keyword_expr, local_function_signatures)
                if (rendered_keyword is None
                        or _has_nesting_hazard(rendered_keyword)):
                    return None
                keyword_entries.append(f"{json.dumps(keyword_name)}: {rendered_keyword}")
            rendered.append("{" + ", ".join(keyword_entries) + "}")
    for kwonly_name, kwonly_expr in kwonly_items:
        rendered_kwonly = _render_expression(kwonly_expr, local_function_signatures)
        if rendered_kwonly is None or _has_nesting_hazard(rendered_kwonly):
            return None
        rendered.append(f"{kwonly_name} as {rendered_kwonly}")
    return rendered


def _render_variadic_call_prelude(
    *,
    statement: ast.stmt,
    expression: ast.Call,
    signature: LocalFunctionSignature,
    prefix: str,
    indent: int,
    in_function: bool,
    local_function_signatures: dict[str, LocalFunctionSignature],
    prelude: list[str],
    line: int,
    col: int,
) -> list[str] | None:
    if (len(expression.args) == 1
            and isinstance(expression.args[0], ast.Starred)
            and not expression.keywords):
        star_value = expression.args[0].value
        star_prelude: list[str] = []
        star_text = None
        lowered_star = _render_expression_with_prelude(
            statement=statement, expression=star_value, prefix=prefix,
            indent=indent, in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_star is None:
            return None
        star_prelude, star_text = lowered_star
        prelude.extend(star_prelude)
        if _has_nesting_hazard(star_text):
            star_value_temp = f"__ct_arg_{line}_{col}_starval"
            prelude.append(f"{prefix}Set {star_value_temp} to {star_text}.")
            star_text = star_value_temp
        star_list_temp = f"__ct_arg_{line}_{col}_star"
        prelude.append(f"{prefix}Set {star_list_temp} to list from using {star_text}.")
        rendered_star: list[str] = []
        fixed_count = signature.positional_parameter_count
        for index in range(fixed_count):
            fixed_temp = f"__ct_arg_{line}_{col}_stf{index}"
            prelude.append(
                f"{prefix}Set {fixed_temp} to item at using {star_list_temp} and {index}."
            )
            rendered_star.append(fixed_temp)
        if signature.vararg_name is not None:
            slice_temp = f"__ct_arg_{line}_{col}_sts"
            prelude.append(
                f"{prefix}Set {slice_temp} to slice of using {star_list_temp} "
                f"and {fixed_count} and nil."
            )
            extra_temp = f"__ct_arg_{line}_{col}_stv"
            prelude.append(
                f"{prefix}Set {extra_temp} to list from using {slice_temp}."
            )
            rendered_star.append(extra_temp)
        if signature.kwarg_name is not None:
            rendered_star.append("{}")
        kwonly_defaults = dict(signature.keyword_defaults)
        for kwonly_name in signature.parameter_names[fixed_count:]:
            if kwonly_name not in kwonly_defaults:
                return None
            kwonly_lowered = _render_expression_with_prelude(
                statement=statement, expression=kwonly_defaults[kwonly_name],
                prefix=prefix, indent=indent, in_function=in_function,
                local_function_signatures=local_function_signatures,
            )
            if kwonly_lowered is None:
                return None
            kwonly_prelude, kwonly_text = kwonly_lowered
            prelude.extend(kwonly_prelude)
            rendered_star.append(f"{kwonly_name} as {kwonly_text}")
        return rendered_star
    plan = _plan_variadic_call(expression, signature)
    if plan is None:
        return None
    fixed_exprs, vararg_exprs, kw_items, kwonly_items = plan
    rendered: list[str] = []
    temp_index = 0

    def hoist(node: ast.expr) -> str | None:
        nonlocal temp_index
        lowered = _render_expression_with_prelude(
            statement=statement, expression=node, prefix=prefix, indent=indent,
            in_function=in_function, local_function_signatures=local_function_signatures,
        )
        if lowered is None:
            return None
        lowered_prelude, lowered_text = lowered
        prelude.extend(lowered_prelude)
        temp_name = f"__ct_arg_{line}_{col}_{temp_index}"
        temp_index += 1
        prelude.append(f"{prefix}Set {temp_name} to {lowered_text}.")
        return temp_name

    for fixed_expr in fixed_exprs:
        hoisted = hoist(fixed_expr)
        if hoisted is None:
            return None
        rendered.append(hoisted)
    if vararg_exprs is not None:
        vararg_temp = f"__ct_arg_{line}_{col}_{temp_index}_va"
        temp_index += 1
        if any(isinstance(vararg_expr, ast.Starred) for vararg_expr in vararg_exprs):
            prelude.append(f"{prefix}Set {vararg_temp} to [].")
            for vararg_expr in vararg_exprs:
                if isinstance(vararg_expr, ast.Starred):
                    hoisted = hoist(vararg_expr.value)
                    if hoisted is None:
                        return None
                    star_temp = f"__ct_arg_{line}_{col}_{temp_index}_vas"
                    temp_index += 1
                    prelude.append(
                        f"{prefix}Set {star_temp} to list from using {hoisted}."
                    )
                    prelude.append(
                        f"{prefix}Set {vararg_temp} to list joined using "
                        f"{vararg_temp} and {star_temp}."
                    )
                else:
                    hoisted = hoist(vararg_expr)
                    if hoisted is None:
                        return None
                    prelude.append(
                        f"{prefix}Set {vararg_temp} to list joined using "
                        f"{vararg_temp} and [{hoisted}]."
                    )
        else:
            hoisted_varargs: list[str] = []
            for vararg_expr in vararg_exprs:
                hoisted = hoist(vararg_expr)
                if hoisted is None:
                    return None
                hoisted_varargs.append(hoisted)
            prelude.append(
                f"{prefix}Set {vararg_temp} to [" + ", ".join(hoisted_varargs) + "]."
            )
        rendered.append(vararg_temp)
    if signature.kwarg_name is not None:
        if not kw_items:
            rendered.append("{}")
        else:
            chunks: list[str] = []
            pending: list[str] = []
            for keyword_name, keyword_expr in kw_items:
                hoisted = hoist(keyword_expr)
                if hoisted is None:
                    return None
                if keyword_name is None:
                    if pending:
                        chunk_temp = f"__ct_arg_{line}_{col}_{temp_index}_kwl"
                        temp_index += 1
                        prelude.append(
                            f"{prefix}Set {chunk_temp} to " + "{" + ", ".join(pending) + "}."
                        )
                        chunks.append(chunk_temp)
                        pending = []
                    chunks.append(hoisted)
                else:
                    pending.append(f"{json.dumps(keyword_name)}: {hoisted}")
            if pending:
                chunk_temp = f"__ct_arg_{line}_{col}_{temp_index}_kwl"
                temp_index += 1
                prelude.append(
                    f"{prefix}Set {chunk_temp} to " + "{" + ", ".join(pending) + "}."
                )
                chunks.append(chunk_temp)
            if len(chunks) == 1:
                rendered.append(chunks[0])
            else:
                merged_temp = f"__ct_arg_{line}_{col}_{temp_index}_kwm"
                temp_index += 1
                prelude.append(
                    f"{prefix}Set {merged_temp} to map merge all using ["
                    + ", ".join(chunks) + "]."
                )
                rendered.append(merged_temp)
    for kwonly_name, kwonly_expr in kwonly_items:
        hoisted = hoist(kwonly_expr)
        if hoisted is None:
            return None
        rendered.append(f"{kwonly_name} as {hoisted}")
    return rendered


def _apply_local_function_defaults(
    *,
    signature: LocalFunctionSignature,
    rendered_args: list[str],
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    positional_count = signature.positional_parameter_count
    if len(rendered_args) >= positional_count:
        return rendered_args
    if len(rendered_args) < signature.required_positional_count:
        return rendered_args
    expanded = list(rendered_args)
    for index in range(len(rendered_args), positional_count):
        default_index = index - signature.required_positional_count
        if default_index < 0 or default_index >= len(signature.default_values):
            return None
        rendered_default = _render_expression(
            signature.default_values[default_index],
            local_function_signatures,
        )
        if rendered_default is None:
            return None
        expanded.append(rendered_default)
    return expanded


def _apply_local_function_defaults_with_prelude(
    *,
    signature: LocalFunctionSignature,
    rendered_args: list[str],
    local_function_signatures: dict[str, LocalFunctionSignature],
    statement: ast.stmt,
    prefix: str,
    indent: int,
    in_function: bool,
    prelude: list[str],
    line: int,
    col: int,
) -> list[str] | None:
    positional_count = signature.positional_parameter_count
    if len(rendered_args) >= positional_count:
        return rendered_args
    if len(rendered_args) < signature.required_positional_count:
        return rendered_args
    expanded = list(rendered_args)
    for index in range(len(rendered_args), positional_count):
        default_index = index - signature.required_positional_count
        if default_index < 0 or default_index >= len(signature.default_values):
            return None
        lowered_default = _render_expression_with_prelude(
            statement=statement,
            expression=signature.default_values[default_index],
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_default is None:
            return None
        default_prelude, default_text = lowered_default
        prelude.extend(default_prelude)
        default_temp = f"__ct_arg_{line}_{col}_d{index}"
        prelude.append(f"{prefix}Set {default_temp} to {default_text}.")
        expanded.append(default_temp)
    return expanded


def _apply_local_keyword_defaults_with_prelude(
    *,
    signature: LocalFunctionSignature,
    rendered_args: list[str],
    provided_names: set[str],
    local_function_signatures: dict[str, LocalFunctionSignature],
    statement: ast.stmt,
    prefix: str,
    indent: int,
    in_function: bool,
    prelude: list[str],
    line: int,
    col: int,
) -> list[str] | None:
    expanded = list(rendered_args)
    if signature.positional_parameter_count and (
        len(expanded) < signature.required_positional_count
    ):
        return expanded
    positional_provided = max(0, len(rendered_args) - len(provided_names))
    for default_offset, positional_default in enumerate(signature.default_values):
        parameter_index = signature.required_positional_count + default_offset
        if parameter_index >= len(signature.parameter_names):
            break
        if parameter_index < positional_provided:
            continue
        parameter_name = signature.parameter_names[parameter_index]
        if parameter_name in provided_names:
            continue
        lowered_default = _render_expression_with_prelude(
            statement=statement,
            expression=positional_default,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_default is None:
            return None
        default_prelude, default_text = lowered_default
        prelude.extend(default_prelude)
        default_temp = f"__ct_arg_{line}_{col}_p{parameter_name}"
        prelude.append(f"{prefix}Set {default_temp} to {default_text}.")
        expanded.append(f"{parameter_name} as {default_temp}")
    for name, default in signature.keyword_defaults:
        if name in provided_names:
            continue
        lowered_default = _render_expression_with_prelude(
            statement=statement,
            expression=default,
            prefix=prefix,
            indent=indent,
            in_function=in_function,
            local_function_signatures=local_function_signatures,
        )
        if lowered_default is None:
            return None
        default_prelude, default_text = lowered_default
        prelude.extend(default_prelude)
        default_temp = f"__ct_arg_{line}_{col}_k{name}"
        prelude.append(f"{prefix}Set {default_temp} to {default_text}.")
        expanded.append(f"{name} as {default_temp}")
    return expanded


def _apply_local_keyword_defaults(
    *,
    signature: LocalFunctionSignature,
    rendered_args: list[str],
    provided_names: set[str],
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> list[str] | None:
    expanded = list(rendered_args)
    if signature.positional_parameter_count and (
        len(expanded) < signature.required_positional_count
    ):
        return expanded
    positional_provided = max(0, len(rendered_args) - len(provided_names))
    for default_offset, positional_default in enumerate(signature.default_values):
        parameter_index = signature.required_positional_count + default_offset
        if parameter_index >= len(signature.parameter_names):
            break
        if parameter_index < positional_provided:
            continue
        parameter_name = signature.parameter_names[parameter_index]
        if parameter_name in provided_names:
            continue
        rendered_default = _render_expression(
            positional_default, local_function_signatures
        )
        if rendered_default is None:
            return None
        expanded.append(f"{parameter_name} as {rendered_default}")
    for name, default in signature.keyword_defaults:
        if name in provided_names:
            continue
        rendered_default = _render_expression(default, local_function_signatures)
        if rendered_default is None:
            return None
        expanded.append(f"{name} as {rendered_default}")
    return expanded


def _render_map_key(expression: ast.expr) -> str | None:
    if not isinstance(expression, ast.Constant):
        return None
    if not isinstance(expression.value, str):
        return None
    return _json_string_literal(expression.value)


def _join_call_arguments(arguments: list[str]) -> str:
    if not arguments:
        return ""
    if len(arguments) == 1:
        return arguments[0]
    if len(arguments) == 2:
        return f"{arguments[0]}, {arguments[1]}"
    return ", ".join(arguments[:-1]) + f", and {arguments[-1]}"


def _has_binary_word_operator(rendered_expression: str) -> bool:
    phrases = (
        " plus ",
        " minus ",
        " times ",
        " divided by ",
        " is equal to ",
        " is greater than ",
        " is less than ",
    )
    return any(phrase in rendered_expression for phrase in phrases)


def _has_nesting_only(rendered_expression: str) -> bool:
    return any(phrase in rendered_expression for phrase in (" using ", " with ", " on "))


def _has_top_level_comma(rendered_expression: str) -> bool:
    depth = 0
    in_string = False
    escaped = False
    for character in rendered_expression:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "([{":
            depth += 1
        elif character in ")]}":
            depth = max(0, depth - 1)
        elif character == "," and depth == 0:
            return True
    return False


def _has_nesting_hazard(rendered_expression: str) -> bool:
    if _has_binary_word_operator(rendered_expression):
        return True
    if _has_top_level_comma(rendered_expression):
        return True
    return _has_nesting_only(rendered_expression)


def _slice_step_is_one(step: ast.expr | None) -> bool:
    if step is None:
        return True
    return isinstance(step, ast.Constant) and step.value == 1


def _slice_operand_is_simple(rendered_expression: str) -> bool:
    if " using " in rendered_expression or " on " in rendered_expression:
        return False
    return not _has_binary_word_operator(rendered_expression)


def _render_slice_expression(
    *,
    rendered_collection: str,
    slice_node: ast.Slice,
    local_function_signatures: dict[str, LocalFunctionSignature],
) -> str | None:
    if not _slice_operand_is_simple(rendered_collection):
        return None
    bounds: list[str] = []
    for bound in (slice_node.lower, slice_node.upper):
        if bound is None:
            bounds.append("nil")
            continue
        rendered_bound = _render_expression(bound, local_function_signatures)
        if rendered_bound is None or not _slice_operand_is_simple(rendered_bound):
            return None
        bounds.append(rendered_bound)
    if not _slice_step_is_one(slice_node.step):
        rendered_step = _render_expression(slice_node.step, local_function_signatures)
        if rendered_step is None or not _slice_operand_is_simple(rendered_step):
            return None
        return (
            f"slice step of using {rendered_collection} and {bounds[0]} and "
            f"{bounds[1]} and {rendered_step}"
        )
    return f"slice of using {rendered_collection} and {bounds[0]} and {bounds[1]}"


def _isinstance_helper_name_for(type_name: str) -> str | None:
    helper = _ISINSTANCE_HELPERS.get(type_name)
    if helper is not None:
        return helper
    if type_name in _BUILTIN_EXCEPTION_BASES:
        return f"__isinstance__:{type_name}"
    if (type_name in _CLASS_NAMES
            or type_name in _PROJECT_IMPORTED_CLASS_NAMES):
        return f"__isinstance__:{type_name}"
    return None


def _single_isinstance_helper(type_node: ast.expr) -> str | None:
    if isinstance(type_node, ast.Name):
        helper = _isinstance_helper_name_for(type_node.id)
        if helper is not None:
            return helper
        if type_node.id in _BUILTIN_CLASS_BASES:
            return f"__isinstance__:{type_node.id}"
        runtime_type = _RUNTIME_ISINSTANCE_TYPES.get(type_node.id)
        if runtime_type is not None:
            return f"__isinstance__:{runtime_type}"
        from_import = _FROM_IMPORTS.get(type_node.id)
        if from_import is not None:
            from_module, from_attribute = from_import
            if (from_module.split(".", 1)[0] in _TRANSLATED_MODULES
                    or from_module in {"typing", "collections.abc", "collections"}
                    or from_module.startswith("collections.abc.")):
                return f"__isinstance__:{from_module}.{from_attribute}"
        return None
    if isinstance(type_node, ast.Attribute):
        module_path = _imported_module_path(type_node)
        if module_path and "." in module_path:
            root = module_path.split(".", 1)[0]
            if (root in _TRANSLATED_MODULES
                    or root in {"typing", "collections", "abc"}
                    or module_path.startswith("collections.abc.")):
                return f"__isinstance__:{module_path}"
    return None


def _isinstance_helper_names(type_node: ast.expr) -> list[str] | None:
    if isinstance(type_node, (ast.Name, ast.Attribute)):
        helper = _single_isinstance_helper(type_node)
        return [helper] if helper is not None else None
    if isinstance(type_node, (ast.Tuple, ast.List)):
        helpers: list[str] = []
        for element in type_node.elts:
            helper = _single_isinstance_helper(element)
            if helper is None:
                return None
            helpers.append(helper)
        return helpers or None
    return None


def _join_isinstance_helpers(helpers: list[str], rendered_value: str) -> str:
    parts: list[str] = []
    for helper in helpers:
        if helper.startswith("__isinstance__:"):
            type_name = helper.split(":", 1)[1]
            parts.append(
                f"is instance of using {rendered_value} and {json.dumps(type_name)}"
            )
        else:
            parts.append(f"{helper} using {rendered_value}")
    if len(parts) == 1:
        return parts[0]
    return "check any using [" + ", ".join(parts) + "]"


def _collect_assigned_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()

    def add_target(target: ast.expr) -> None:
        if isinstance(target, ast.Name):
            names.add(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                add_target(element)
        elif isinstance(target, ast.Starred):
            add_target(target.value)

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                add_target(target)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            add_target(node.target)
        elif isinstance(node, ast.For):
            add_target(node.target)
        elif isinstance(node, ast.With):
            for item in node.items:
                if item.optional_vars is not None:
                    add_target(item.optional_vars)
        elif isinstance(node, ast.ExceptHandler):
            if node.name:
                names.add(node.name)
        elif isinstance(node, ast.NamedExpr):
            add_target(node.target)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.comprehension):
            add_target(node.target)
    return names


def _collect_scope_assigned_names(statements: list[ast.stmt]) -> set[str]:
    names: set[str] = set()

    def add_target(target: ast.expr) -> None:
        if isinstance(target, ast.Name):
            names.add(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                add_target(element)
        elif isinstance(target, ast.Starred):
            add_target(target.value)

    def visit(node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return
        if isinstance(node, ast.Assign):
            for target in node.targets:
                add_target(target)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            add_target(node.target)
        elif isinstance(node, ast.For):
            add_target(node.target)
        elif isinstance(node, ast.With):
            for item in node.items:
                if item.optional_vars is not None:
                    add_target(item.optional_vars)
        elif isinstance(node, ast.ExceptHandler):
            if node.name:
                names.add(node.name)
        elif isinstance(node, ast.NamedExpr):
            add_target(node.target)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.comprehension):
            add_target(node.target)
        for child in ast.iter_child_nodes(node):
            visit(child)

    for statement in statements:
        visit(statement)
    return names


def _builtin_callback_reference(function_id: str) -> str:
    existing = _BUILTIN_HELPER_REFS.get(function_id)
    if existing is not None:
        return existing
    arity, helper = _BUILTIN_VALUE_HELPERS[function_id]
    helper_name = f"__ctcall_{function_id}"
    helper_lines = [f"To {helper_name}:"]
    if arity == 0:
        helper_lines.append(f"  return {helper}.")
    elif arity == 1:
        helper_lines.append("  expect value as unknown.")
        helper_lines.append(f"  return {helper} using value.")
    else:
        helper_lines.append("  expect a as unknown.")
        helper_lines.append("  expect b as unknown.")
        helper_lines.append(f"  return {helper} using a and b.")
    _BUILTIN_HELPER_LINES.extend(helper_lines)
    reference = f"callback {helper_name}"
    _BUILTIN_HELPER_REFS[function_id] = reference
    return reference


def _render_string_method_call(
    method_name: str,
    receiver: str,
    rendered_args: list[str],
    receiver_is_bytes: bool = False,
) -> str | None:
    if method_name == "strip" and not rendered_args:
        return f"trim text using {receiver}"
    if method_name == "strip" and len(rendered_args) == 1:
        return f"strip chars using {receiver} and {rendered_args[0]}"
    if method_name == "lstrip" and not rendered_args:
        return f"strip start using {receiver}"
    if method_name == "lstrip" and len(rendered_args) == 1:
        return f"strip start chars using {receiver} and {rendered_args[0]}"
    if method_name == "rstrip" and not rendered_args:
        return f"strip end using {receiver}"
    if method_name == "rstrip" and len(rendered_args) == 1:
        return f"strip end chars using {receiver} and {rendered_args[0]}"
    if method_name == "split" and not rendered_args:
        return f"split whitespace using {receiver}"
    if method_name == "splitlines" and not rendered_args:
        return f"split lines using {receiver}"
    if method_name == "rfind" and len(rendered_args) == 1:
        return f"find text last using {receiver} and {rendered_args[0]}"
    predicate_helpers = {
        "isdigit": "text is digits",
        "isalpha": "text is alpha",
        "isalnum": "text is alphanumeric",
        "isspace": "text is space",
        "isnumeric": "text is numeric",
        "isdecimal": "text is decimal",
        "islower": "text is lower",
        "isupper": "text is upper",
        "isidentifier": "text is identifier",
        "isascii": "text is ascii",
    }
    if method_name in predicate_helpers and not rendered_args:
        return f"{predicate_helpers[method_name]} using {receiver}"
    if method_name == "ljust" and len(rendered_args) == 1:
        return f"pad text end using {receiver} and {rendered_args[0]}"
    if method_name == "rjust" and len(rendered_args) == 1:
        return f"pad text start using {receiver} and {rendered_args[0]}"
    if method_name == "center" and len(rendered_args) == 1:
        return f"pad text both using {receiver} and {rendered_args[0]}"
    if method_name == "zfill" and len(rendered_args) == 1:
        return f"pad text zeros using {receiver} and {rendered_args[0]}"
    if method_name == "clear" and not rendered_args:
        return f"clear container using {receiver}"
    if method_name == "extend" and len(rendered_args) == 1:
        return f"extend list using {receiver} and {rendered_args[0]}"
    if method_name == "append" and len(rendered_args) == 1:
        return f"append list item using {receiver} and {rendered_args[0]}"
    if method_name == "lower" and not rendered_args:
        return f"lowercase text using {receiver}"
    if method_name == "upper" and not rendered_args:
        return f"uppercase text using {receiver}"
    if method_name == "casefold" and not rendered_args:
        return f"lowercase text using {receiver}"
    if method_name == "startswith" and len(rendered_args) == 1:
        return f"text starts with using {receiver} and {rendered_args[0]}"
    if method_name == "endswith" and len(rendered_args) == 1:
        return f"text ends with using {receiver} and {rendered_args[0]}"
    if method_name == "split" and len(rendered_args) == 1:
        return f"split text using {receiver} and {rendered_args[0]}"
    if method_name == "split" and len(rendered_args) == 2:
        return (
            f"split text limited using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]}"
        )
    if method_name == "rsplit" and not rendered_args:
        return f"split whitespace from right using {receiver}"
    if method_name == "rsplit" and len(rendered_args) == 1:
        return f"split text from right using {receiver} and {rendered_args[0]}"
    if method_name == "rsplit" and len(rendered_args) == 2:
        return (
            f"split text from right limited using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]}"
        )
    if method_name == "partition" and len(rendered_args) == 1:
        return f"partition text using {receiver} and {rendered_args[0]}"
    if method_name == "rpartition" and len(rendered_args) == 1:
        return f"partition text from right using {receiver} and {rendered_args[0]}"
    if method_name == "replace" and len(rendered_args) == 2:
        return (
            f"replace text using {receiver} and {rendered_args[0]} and {rendered_args[1]}"
        )
    if method_name == "join" and len(rendered_args) == 1:
        helper = "join bytes" if receiver_is_bytes else "join text"
        return f"{helper} using {rendered_args[0]} and {receiver}"
    if method_name == "pop" and not rendered_args:
        return f"pop item last using {receiver}"
    if method_name == "pop" and len(rendered_args) == 1:
        return f"pop item using {receiver} and {rendered_args[0]}"
    if method_name == "pop" and len(rendered_args) == 2:
        return (
            f"pop item or using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]}"
        )
    if method_name == "find" and len(rendered_args) == 1:
        return f"find text using {receiver} and {rendered_args[0]}"
    if method_name == "find" and len(rendered_args) == 2:
        return f"find text from using {receiver} and {rendered_args[0]} and {rendered_args[1]}"
    if method_name == "find" and len(rendered_args) == 3:
        return (
            f"find text from to using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]} and {rendered_args[2]}"
        )
    if method_name == "rfind" and len(rendered_args) == 2:
        return f"find text last from using {receiver} and {rendered_args[0]} and {rendered_args[1]}"
    if method_name == "rfind" and len(rendered_args) == 3:
        return (
            f"find text last from to using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]} and {rendered_args[2]}"
        )
    if method_name == "count" and len(rendered_args) == 1:
        return f"count text using {receiver} and {rendered_args[0]}"
    if method_name == "count" and len(rendered_args) == 2:
        return f"count text from using {receiver} and {rendered_args[0]} and {rendered_args[1]}"
    if method_name == "count" and len(rendered_args) == 3:
        return (
            f"count text between using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]} and {rendered_args[2]}"
        )
    if method_name == "index" and len(rendered_args) == 1:
        return f"index of item using {receiver} and {rendered_args[0]}"
    if method_name == "index" and len(rendered_args) == 2:
        return (
            f"index of item from using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]}"
        )
    if method_name == "index" and len(rendered_args) == 3:
        return (
            f"index of item from to using {receiver} and {rendered_args[0]} "
            f"and {rendered_args[1]} and {rendered_args[2]}"
        )
    if method_name == "isprintable" and not rendered_args:
        return f"text is printable using {receiver}"
    if method_name == "removeprefix" and len(rendered_args) == 1:
        return f"strip text prefix using {receiver} and {rendered_args[0]}"
    if method_name == "removesuffix" and len(rendered_args) == 1:
        return f"strip text suffix using {receiver} and {rendered_args[0]}"
    if method_name == "format_map" and len(rendered_args) == 1:
        return f"format text map using {receiver} and {rendered_args[0]}"
    if method_name == "decode" and not rendered_args:
        return f"decode bytes using {receiver}"
    if method_name == "decode" and len(rendered_args) == 1:
        return f"decode bytes with encoding using {receiver} and {rendered_args[0]}"
    if method_name == "decode" and len(rendered_args) == 2:
        return (
            f"decode bytes with errors using {receiver}, {rendered_args[0]}, "
            f"and {rendered_args[1]}"
        )
    return None


def _statement_contains_return(statement: ast.stmt) -> bool:
    for node in ast.walk(statement):
        if isinstance(node, ast.Return):
            return True
    return False


def _add_unsupported(
    unsupported: list[UnsupportedPattern],
    statement: ast.AST,
    message: str,
) -> None:
    unsupported.append(UnsupportedPattern(line=getattr(statement, "lineno", 1), message=message))
