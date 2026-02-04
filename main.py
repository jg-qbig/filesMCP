import argparse
import os
import logging
import sys
import functools
from pathlib import Path

from mcp.server.fastmcp import FastMCP

parser = argparse.ArgumentParser()
parser.add_argument("--workdir", help="Path to the agent workspace")
parser.add_argument(
    "-v",
    "--verbose",
    action="count",
    default=0,
    help="Increase verbosity: none = WARNING, -v = INFO, -vv = DEBUG",
)
args, _ = parser.parse_known_args()

# Set up some logging
if args.verbose == 0:
    LOG_LEVEL = logging.WARNING
elif args.verbose == 1:
    LOG_LEVEL = logging.INFO
else:
    LOG_LEVEL = logging.DEBUG

logging.basicConfig(
    level=LOG_LEVEL,
    stream=sys.stderr,
    format="%(asctime)s %(name)s %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Restrict MCP operations to specified directory
raw_path = args.workdir or "./agent_workspace"
BASE_DIRECTORY = Path(raw_path).resolve()
BASE_DIRECTORY.mkdir(parents=True, exist_ok=True)

mcp = FastMCP("FileSystem")

logger.debug("Server initialized to: %s", BASE_DIRECTORY)


def validate_path(path: str) -> Path:
    target_path = (BASE_DIRECTORY / path).resolve()
    if not BASE_DIRECTORY.resolve() in target_path.parents:
        raise PermissionError(f"Access denied: {target_path} is outside workspace.")
    return target_path


def audit(func):
    """Decorator to log tool inputs and outputs."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger.info(
            "TOOL START: %s | args: %s | kwargs: %s", func.__name__, args, kwargs
        )
        result = func(*args, **kwargs)
        logger.info("TOOL FINISHED: %s", result)
        return result

    return wrapper


@mcp.tool()
@audit
def list_files_and_directories(directory_path: str) -> str:
    """
    List files and directories in a given directory. Entries will be listet in this format:
    ´´´
    {name}  dir
    {name}  file
    ´´´

    Args:
        directory_path: The path to the target directory.
    """
    try:
        target_path = validate_path(directory_path)
    except PermissionError as e:
        return str(e)

    results = ""
    for entry in os.scandir(target_path):
        if entry.is_dir():
            results += f"{entry.name}\tdir\n"
        else:
            results += f"{entry.name}\tfile\n"
    return results


@mcp.tool()
@audit
def read_file(file_path: str) -> str:
    """
    Reads the exact text content of a local file.

    Args:
        file_path: The relative path from the current working directory to the file.
    """
    try:
        target_path = validate_path(file_path)
    except PermissionError as e:
        return str(e)

    with open(target_path, "r", encoding="utf8") as file:
        contents = file.read()
    return contents


@mcp.tool()
@audit
def write_file(file_path: str, content: str) -> str:
    """
    Writes or overwrites the content of a local file.

    Args:
        file_path: The relative path from the current working directory to the file.
        content: The contents to write to the file.
    """
    try:
        target_path = validate_path(file_path)
    except PermissionError as e:
        return str(e)

    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "w", encoding="utf-8") as f:
        f.write(content)

    return f"Successfully wrote to {file_path}"


if __name__ == "__main__":
    mcp.run()
