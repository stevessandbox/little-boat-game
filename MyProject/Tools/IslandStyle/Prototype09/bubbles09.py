"""Bubble effects built on a lightweight (stateless) Niagara emitter.

Each preset is a copy of the engine's FountainLightweight template with its
modules reconfigured. Irregular spacing comes from one rate spawn that keeps
each bubble with some probability; a few bursts add occasional clusters.

Lightweight emitters simulate at most 8 spawn infos at once
(NiagaraStateless::MaxGpuSpawnInfos). With LOOP longer than the lifetime, at
most two rate infos and one copy of each burst overlap.
"""

import unreal as ue

TEMPLATE = "/Niagara/DefaultAssets/Templates/Systems/FountainLightweight"
LOOP = 10.0
LIFE = (7.5, 8.5)
RISE = (55, 80)   # cm/s; covers about 4.5 m, the material removes bubbles at the surface
# candidate bubbles per second, chance each is kept, cluster times, cluster size, cluster chance
PRESETS = {
    "Sparse": (3.0, 0.2, (3.0,), (3, 5), 0.5),
    "Steady": (5.0, 0.25, (1.5, 6.3), (4, 6), 0.6),
    "Lively": (8.0, 0.3, (0.8, 4.1, 7.4), (4, 7), 0.75),
}
CURVE = ((0, 0), (0.05, 0.85), (0.5, 1.1), (0.92, 1.1), (1, 0))


def nums(v):
    return "(" + ",".join(f"{x:.4f}" for x in v) + ")"


def edit(obj, prop, **fields):
    """Set top-level fields of a struct property through its text form."""
    s = obj.get_editor_property(prop)
    txt = "(" + ",".join(f"{k}={v}" for k, v in fields.items()) + ")"
    if not s.import_text(txt):
        raise RuntimeError(f"import {prop}: {txt}")
    obj.set_editor_property(prop, s)
    return obj.get_editor_property(prop).export_text()


def frange(a, b=None):
    if b is None:
        return f"(Mode=UniformConstant,Min={a},Max={a},ChannelConstantsAndRanges={nums([a])})"
    return f"(Mode=UniformRange,Min={a},Max={b},ChannelConstantsAndRanges={nums([a, b])})"


def v3(v):
    return "(X={},Y={},Z={})".format(*v)


def dist(obj, prop, text):
    s = obj.get_editor_property(prop)
    if not s.import_text(text):
        raise RuntimeError(f"import {prop}: {text}")
    obj.set_editor_property(prop, s)
    return obj.get_editor_property(prop).export_text()


def curve(t):
    for (a, va), (b, vb) in zip(CURVE, CURVE[1:]):
        if t <= b:
            return va + (vb - va) * (t - a) / (b - a)
    return CURVE[-1][1]


def spawn(body, chance):
    s = ue.NiagaraStatelessSpawnInfo()
    txt = f"({body},bEnabled=True,bSpawnProbabilityEnabled=True,SpawnProbability={frange(chance)})"
    if not s.import_text(txt):
        raise RuntimeError(txt)
    return s


def build(folder, name, material, log):
    rate, chance, clusters, (c0, c1), cchance = PRESETS[name]
    assert LIFE[1] < LOOP and 2 + len(clusters) <= 8
    path = f"{folder}/NS_Bubbles_{name}"
    system = ue.EditorAssetLibrary.duplicate_asset(TEMPLATE, path)
    em = [o for o in ue.ObjectIterator(ue.NiagaraStatelessEmitter) if o.get_path_name().startswith(path + ".")][0]
    mods = {m.get_class().get_name().replace("NiagaraStatelessModule_", ""): m for m in em.get_editor_property("modules")}
    on = {"InitializeParticle", "ShapeLocation", "AddVelocity", "SolveVelocitiesAndForces", "ApplyOwnerScaleToAttributes", "ScaleSpriteSize"}
    for k, m in mods.items():
        m.set_editor_property("module_enabled", k in on)

    m = mods["InitializeParticle"]
    log.append(dist(m, "LifetimeDistribution", frange(*LIFE)))
    log.append(dist(m, "SpriteSizeDistribution", f"(Mode=UniformRange,Min=(X=3,Y=3),Max=(X=7,Y=7),ChannelConstantsAndRanges={nums([3, 7])})"))
    # Lightweight emitters expose no particle age to materials, so growth and
    # end-of-life shrink are a size curve. Setting it from Python does not
    # rebuild the baked samples, so both are written.
    keys = ",".join(f"(Time={t},Value={v})" for t, v in CURVE)
    vals = ",".join(f"(X={curve(i / 40):.3f},Y={curve(i / 40):.3f})" for i in range(41))
    log.append(dist(mods["ScaleSpriteSize"], "ScaleDistribution",
                    f"(Mode=UniformCurve,Values=({vals}),ValuesTimeRange=(X=0,Y=1),ChannelCurves=((Keys=({keys}))))"))
    m = mods["ShapeLocation"]
    m.set_editor_property("ShapePrimitive", type(m.get_editor_property("ShapePrimitive")).SPHERE)
    log.append(str(m.get_editor_property("ShapePrimitive")))
    log.append(dist(m, "SphereRadius", frange(7.0)))
    m = mods["AddVelocity"]
    lo, hi = (-4, -4, RISE[0]), (4, 4, RISE[1])
    m.set_editor_property("VelocityType", type(m.get_editor_property("VelocityType")).LINEAR)
    log.append(str(m.get_editor_property("VelocityType")))
    log.append(dist(m, "LinearVelocityDistribution", f"(Mode=NonUniformRange,Min={v3(lo)},Max={v3(hi)},ChannelConstantsAndRanges={nums(lo + hi)})"))
    dist(m, "LinearVelocityScale", frange(1.0))
    log.append(edit(mods["ApplyOwnerScaleToAttributes"], "SystemScaleData", bScaleInitialSpriteSize="True"))

    log.append(edit(em, "emitter_state", LoopDuration=frange(LOOP), bEnableDistanceCulling="True", bMaxDistanceEnabled="True", MaxDistance=5000))
    infos = [spawn(f"Type=Rate,Rate={frange(rate)}", chance)]
    infos += [spawn(f"Type=Burst,SpawnTime={t},Amount=(Mode=UniformRange,Min={c0},Max={c1})", cchance) for t in clusters]
    em.set_editor_property("spawn_infos", infos)
    log += [i.export_text() for i in em.get_editor_property("spawn_infos")]
    em.set_editor_property("fixed_bounds", ue.Box(ue.Vector(-100, -100, -20), ue.Vector(100, 100, 750)))
    for rp in em.get_editor_property("renderer_properties"):
        rp.set_editor_property("material", material)
        rp.set_editor_property("sub_image_size", ue.Vector2D(1, 1))
    system.set_editor_property("fixed_bounds", ue.Box(ue.Vector(-100, -100, -20), ue.Vector(100, 100, 750)))
    system.set_editor_property("warmup_time", 6.0)
    em.modify()
    ue.EditorAssetLibrary.save_loaded_asset(system, False)
    return system
