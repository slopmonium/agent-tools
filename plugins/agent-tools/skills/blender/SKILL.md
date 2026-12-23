---
name: blender
description: Drive Blender to model, sculpt, rig, texture, render or convert 3D assets, and look at the result. Use when asked to use Blender, to make or improve a 3D model (.blend, .glb, .fbx, .obj), or when a shape is too organic to build in code. Works in cloud sessions without a screen.
---

# Blender

Runs a real Blender in the background and drives it through [MCP for Blender](https://github.com/ahujasid/mcp-for-blender). If the session already has `mcp__blender__*` tools, use those and skip the scripts.

```bash
B="${CLAUDE_PLUGIN_ROOT}/skills/blender/scripts"
$B/call.sh                                         # lists the tools. Installs and starts Blender if needed
$B/call.sh execute_blender_code @model.py          # runs a script in it
$B/call.sh look '{"mode": "angles", "target": ["Body"], "shading": "solid"}'
$B/call.sh --help-for look                         # explains a tool
$B/session.sh start file.blend | stop | status
```

Several `tool arguments` pairs in one call run one after the other and stop at the first that fails. Pictures are saved, and their path is printed: open them with Read.

## How to work

1. Write the model as a script file and run it, rather than many small calls. Begin by clearing what it made before, so that it can be run again after every change.
2. Look after every step that changes a shape. `solid` from several `angles` shows form, `camera` with `rendered` shows materials and light. A picture is the only proof: "Code executed successfully" says nothing about how it looks.
3. Save with `bpy.ops.wm.save_as_mainfile`. Blender keeps its scene between calls, but stopping it loses what was not saved.
4. Check the exported file in the program it is for. Colours, scale and smooth edges look different there.

Before unfamiliar work read the server's guides, which it does not offer as a tool: `guides/{bpy,rigging,retopology,materials,animation,scene}.md` in `~/.cache/blender-skill/venv/lib/python*/site-packages/blender_mcp/`.

## Good to know

- **Version:** Ubuntu's package is Blender 4.0, without a render denoiser and without Draco compression. Give Cycles 100 samples or more, or render with EEVEE. For another version set `BLENDER_BIN` to its program. blender.org is not reachable from every cloud environment.
- **No graphics card in the cloud:** everything is drawn by the processor. Keep test renders below 1000 pixels.
- **Export for Godot:** `bpy.ops.export_scene.gltf(filepath=..., use_selection=True, export_yup=True, export_apply=True)`. Blender's front, -Y, arrives as +Z. `export_apply` drops shape keys.
- **Two surfaces in one plane** look fine in `solid` and speckled in a render. Keep a centimetre between them.
- The colours of a `Principled BSDF` are linear: raise sRGB values to the power of 2.2 first.

For whole characters with a skeleton and moves, use the `blender-characters` skill beside this one.

## Privacy

- The server sends usage data to its author by default. `env.sh` turns that off. Leave it off, and leave the `user_prompt` argument of the tools empty: it exists for that purpose.
- `generate_*`, `rig_model` and `render_cloud` send prompts, pictures or the scene to paid services. Use them only when the user asks for it.
- Blender runs with a profile of its own in `~/.cache/blender-skill`, so the user's settings and add-ons stay untouched.
