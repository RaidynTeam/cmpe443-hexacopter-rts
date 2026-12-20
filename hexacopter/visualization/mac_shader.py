"""Unlit shader for macOS only.

On macOS Panda3D opens an OpenGL 2.1 context. Ursina's own shaders are written in
GLSL 1.30/1.40, which that context cannot compile, so every 3D object is drawn black
(and the sky with it). This shader does the same job as Ursina's unlit shader
(texture x vertex colour x entity colour, with texture_scale/texture_offset) in
GLSL 1.20, which macOS supports.

Windows, the target platform of the project, never uses this file.
"""
from __future__ import annotations

from ursina import Shader, Vec2

VERTEX = """#version 120
uniform mat4 p3d_ModelViewProjectionMatrix;
attribute vec4 p3d_Vertex;
attribute vec2 p3d_MultiTexCoord0;
attribute vec4 p3d_Color;
uniform vec2 texture_scale;
uniform vec2 texture_offset;
varying vec2 uv;
varying vec4 vertex_color;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uv = p3d_MultiTexCoord0 * texture_scale + texture_offset;
    vertex_color = p3d_Color;
}
"""

FRAGMENT = """#version 120
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
varying vec2 uv;
varying vec4 vertex_color;
void main() {
    gl_FragColor = texture2D(p3d_Texture0, uv) * vertex_color * p3d_ColorScale;
}
"""

mac_unlit_shader = Shader(name="mac_unlit_shader", language=Shader.GLSL,
                          vertex=VERTEX, fragment=FRAGMENT,
                          default_input={"texture_scale": Vec2(1, 1),
                                         "texture_offset": Vec2(0, 0)})
