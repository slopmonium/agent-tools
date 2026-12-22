"""Uses the tools of the Blender MCP server from a shell, as an MCP client would.

    call.py                                     lists the tools
    call.py --help-for look                     explains one
    call.py look '{"mode": "camera"}'           arguments as JSON
    call.py execute_blender_code @model.py      code from a file, or as it is
    call.py tool arguments tool arguments ...   one after the other, until one fails

Prints text, and saves pictures and prints where.
"""
import argparse
import asyncio
import base64
import itertools
import json
import os
import pathlib
import sys

CODE_TOOL = "execute_blender_code"


def read_requests(words):
    """Pairs of a tool and its arguments."""
    if len(words) % 2:
        raise SystemExit(f"{words[-1]} has no arguments. Use '{{}}' for none.")
    return [(tool, read_arguments(tool, raw)) for tool, raw in zip(words[::2], words[1::2])]


def read_arguments(tool, raw):
    text = pathlib.Path(raw[1:]).read_text(encoding="utf-8") if raw.startswith("@") else raw
    if tool == CODE_TOOL:
        return {"code": text}
    return json.loads(text)


def free_name(folder, tool, mime):
    """A name in [folder] that no picture has yet."""
    ending = mime.split("/")[-1]
    return next(p for n in itertools.count(1) if not (p := folder / f"{tool}_{n:03}.{ending}").exists())


def show(tool, result, folder):
    print(f"-- {tool}{' FAILED' if result.isError else ''}")
    for part in result.content:
        if part.type == "text":
            print(part.text.strip())
        elif part.type == "image":
            folder.mkdir(parents=True, exist_ok=True)
            picture = free_name(folder, tool, part.mimeType)
            picture.write_bytes(base64.b64decode(part.data))
            print("picture:", picture)


async def run(options):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server = StdioServerParameters(command=options.server, env=dict(os.environ))
    with open(os.devnull, "w") as quiet:
        async with stdio_client(server, errlog=quiet) as (reading, writing), ClientSession(reading, writing) as session:
            await session.initialize()
            if options.help_for or not options.words:
                for tool in (await session.list_tools()).tools:
                    if not options.help_for:
                        print(tool.name, ", ".join(tool.inputSchema.get("properties", {})), sep=": ")
                    elif tool.name == options.help_for:
                        print(tool.description)
                return 0
            for tool, arguments in read_requests(options.words):
                result = await session.call_tool(tool, arguments)
                show(tool, result, pathlib.Path(options.pictures))
                if result.isError:
                    return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--server", default="mcp-for-blender")
    parser.add_argument("--pictures", default="pictures")
    parser.add_argument("--help-for", metavar="TOOL")
    parser.add_argument("words", nargs="*", metavar="tool arguments")
    sys.exit(asyncio.run(run(parser.parse_args())))


if __name__ == "__main__":
    main()
