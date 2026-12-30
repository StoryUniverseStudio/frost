"""Rebuilds Frost.blend. Run from the repository folder:
    blender -b --factory-startup --python-exit-code 1 -P source/build.py

The materials use no pictures. Change the settings in LOOKS. Don't edit the .blend file by hand.
"""
import bpy, os
NAME = 'Frost'
#        name: colour, sparkle, how icy it is
LOOKS = {'Frost': ((.880, .895, .905), .5, .10),
         'Hard frost': ((.800, .830, .850), .3, .70)}
ATTRIBUTES = ('cavity',)
SIZES = ()
SETTINGS = (('Colour', 'Color', (.88, .895, .905, 1)), ('Sparkle', 'Float', .5), ('Ice', 'Float', .15))


class Shade:   # short names for shader nodes
    def __init__(self, t): self.t, self.n = t, 0
    def N(self, kind, **k):
        n = self.t.nodes.new(kind); n.location = ((self.n % 14) * 190, -(self.n // 14) * 330); self.n += 1; [setattr(n, a, b) for a, b in k.items()]; return n
    def put(self, v, s): self.t.links.new(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
    def m(self, op, *a, clamp=False):
        n = self.N('ShaderNodeMath', operation=op, use_clamp=clamp); [self.put(v, n.inputs[i]) for i, v in enumerate(a)]; return n.outputs[0]
    def add(self, *a): return a[0] if len(a) == 1 else self.m('ADD', a[0], self.add(*a[1:]))
    def mul(self, *a): return a[0] if len(a) == 1 else self.m('MULTIPLY', a[0], self.mul(*a[1:]))
    def cl(self, v): return self.m('ADD', v, 0., clamp=True)
    def ramp(self, v, a, b, lo=0., hi=1.): n = self.N('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); [self.put(x, n.inputs[i]) for i, x in enumerate((v, a, b, lo, hi))]; return n.outputs[0]
    def at(self, p, scale): n = self.N('ShaderNodeVectorMath', operation='MULTIPLY'); self.put(p, n.inputs[0]); n.inputs[1].default_value = scale if isinstance(scale, tuple) else (scale,) * 3; return n.outputs[0]
    def noise(self, p, scale, detail=3., rough=.55): n = self.N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; self.put(self.at(p, scale), n.inputs['Vector']); return n.outputs[0]
    def cells(self, p, scale, feature='F1'): n = self.N('ShaderNodeTexVoronoi', feature=feature); n.inputs['Scale'].default_value = 1.; self.put(self.at(p, scale), n.inputs['Vector']); return n
    def mix(self, f, a, b, kind='MIX'):
        n = self.N('ShaderNodeMix', data_type='RGBA', blend_type=kind); self.put(f, n.inputs[0]); c = [s for s in n.inputs if s.type == 'RGBA']; [self.put(v if hasattr(v, 'links') else (*v, 1.), s) for v, s in zip((a, b), c)]; return next(o for o in n.outputs if o.type == 'RGBA')


def group():
    g = bpy.data.node_groups.new(NAME, 'ShaderNodeTree'); I = g.interface
    for n, t, d in SETTINGS:
        s = I.new_socket(n, in_out='INPUT', socket_type='NodeSocket' + t); s.default_value = d
        if t == 'Float' and isinstance(d, float) and d <= 1 and n not in SIZES: s.min_value, s.max_value, s.subtype = 0., 1., 'FACTOR'
        if n in SIZES: s.subtype = 'DISTANCE'; s.min_value = .0001
    for n, t in (('Colour', 'Color'), ('Roughness', 'Float'), ('Normal', 'Vector'), ('Glow', 'Float')): I.new_socket(n, in_out='OUTPUT', socket_type='NodeSocket' + t)
    q = Shade(g); gi = q.N('NodeGroupInput').outputs; out = q.N('NodeGroupOutput'); at = {a: q.N('ShaderNodeAttribute', attribute_name=a).outputs['Fac'] for a in ATTRIBUTES}
    uv = q.N('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; ob = q.N('ShaderNodeObjectInfo').outputs['Random']; off = q.N('ShaderNodeVectorMath', operation='SCALE'); off.inputs[0].default_value = (13.7, 5.9, 3.1); q.put(ob, off.inputs['Scale']); j = q.N('ShaderNodeVectorMath', operation='ADD'); q.put(uv, j.inputs[0]); q.put(off.outputs[0], j.inputs[1]); p = j.outputs[0]
    part = lambda a, b: q.mul(q.add(a, -.5), b); mid, fine, wide = q.noise(p, 90., 4., .6), q.noise(p, 700., 3.), q.noise(p, 12., 3.)
    # crystals: tiny facets that catch the light, over soft snowy lumps. Icy patches are smoother and darker
    icy = q.cl(q.add(q.mul(gi['Ice'], 1.2), part(wide, 1.2), q.mul(at['cavity'], .3), -.1)); facet = q.cells(p, 2600.); f = q.N('ShaderNodeSeparateColor'); q.put(facet.outputs['Color'], f.inputs[0]); glint = q.mul(q.ramp(f.outputs[0], .90, .99), gi['Sparkle'], q.add(1., q.mul(icy, -.7)))
    col = q.mix(q.mul(icy, .45), gi['Colour'], (.62, .68, .72)); col = q.mix(q.mul(part(mid, .5), 1.), col, (.96, .97, .98)); rough = q.cl(q.add(.85, q.mul(icy, -.50), q.mul(glint, -.60)))
    high = q.add(q.mul(q.noise(p, 520., 4., .7), .00080, q.add(1., q.mul(icy, -.75))), q.mul(f.outputs[1], .00018), q.mul(mid, .0012)); bump = q.N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.; bump.inputs['Distance'].default_value = 1.; q.put(high, bump.inputs['Height'])
    for i, s in enumerate((col, rough, bump.outputs[0], q.add(.75, q.mul(icy, -.2)))): q.put(s, out.inputs[i])
    return g


def vec(q, v): n = q.N('ShaderNodeCombineColor'); [q.put(v, n.inputs[i]) for i in range(3)]; return n.outputs[0]


def build():
    g = group()
    for name, vals in LOOKS.items():
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; bs = t.nodes['Principled BSDF']; n = t.nodes.new('ShaderNodeGroup'); n.node_tree = g; n.name = n.label = NAME; n.location = (-320, 200); m.diffuse_color = (*vals[0], 1)
        for s, w in zip(n.inputs, vals): s.default_value = (*w, 1) if isinstance(w, tuple) else w
        for s, d in zip(n.outputs, ('Base Color', 'Roughness', 'Normal', 'Subsurface Weight')): t.links.new(s, bs.inputs[d])
        bs.inputs['Subsurface Scale'].default_value = .004; bs.inputs['Subsurface Radius'].default_value = (.85, .95, 1.)
        m.asset_mark(); m.use_fake_user = True


if __name__ == '__main__':
    HERE = os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True); build(); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get('OUT', os.path.dirname(HERE)), NAME + '.blend'), compress=True)
