"""Changes the names in a .glb file, which is JSON with the numbers behind it."""
import json
import struct

HEADER, CHUNK = struct.Struct("<4sII"), struct.Struct("<I4s")


def read(path):
    """The JSON part, and the rest as it is."""
    with open(path, "rb") as file:
        data = file.read()
    magic, version, _length = HEADER.unpack_from(data)
    size, kind = CHUNK.unpack_from(data, HEADER.size)
    if magic != b"glTF" or version != 2 or kind != b"JSON":
        raise ValueError(f"{path} is no glTF 2 file")
    start = HEADER.size + CHUNK.size
    return json.loads(data[start:start + size]), data[start + size:]


def write(path, content, rest):
    text = json.dumps(content, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as file:
        file.write(HEADER.pack(b"glTF", 2, HEADER.size + CHUNK.size + len(text) + len(rest)) + CHUNK.pack(len(text), b"JSON") + text + rest)


def rename(path, names):
    """Nodes by their old names. Animations and skins refer to nodes by number, so they follow."""
    content, rest = read(path)
    for node in content["nodes"]:
        node["name"] = names.get(node.get("name"), node.get("name", ""))
    write(path, content, rest)
