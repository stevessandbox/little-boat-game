"""Authoring data for the Prototype 11 fish. The builder turns each entry into
a data asset. Keys match the C++ property names; distances are in cm."""


def linear(c):
    return tuple(round(v ** 2.2, 4) for v in c)


COLOURS = ("BackColor", "BodyColor", "BellyColor", "MarkColor", "FinColor", "FinTipColor")


def look(cols, bands=0.0, band_w=0.35, stripe=0.0, spots=0.0, slant=0.0, mark_from=0.15, mark_to=0.75, **kw):
    return dict(vectors=dict(zip(COLOURS, cols)),
                scalars=dict(BandCount=bands, BandWidth=band_w, StripeWidth=stripe, SpotAmount=spots, BandSlant=slant,
                             MarkStart=mark_from, MarkEnd=mark_to, **kw))


LOOKS = {
    "Buttonfish_Tangerine": look([(.95, .42, .08), (1, .58, .12), (1, .85, .55), (1, .97, .9), (1, .55, .1), (.25, .15, .2)], bands=4.5, band_w=.3, mark_from=.2),
    "Buttonfish_Lemon": look([(.95, .75, .1), (1, .88, .2), (1, .97, .7), (.2, .35, .9), (.3, .5, 1), (.95, .95, 1)], bands=3.0, band_w=.25, slant=.6, mark_from=.25, mark_to=.5),
    "Buttonfish_Berry": look([(.6, .15, .6), (.95, .35, .7), (1, .8, .85), (1, .9, .4), (1, .6, .3), (1, .9, .5)], spots=.8),
    "Sailfin_Cobalt": look([(.08, .15, .55), (.15, .4, .95), (.55, .8, 1), (.05, .08, .25), (.2, .5, 1), (1, .85, .15)], bands=3.5, band_w=.26, slant=-.7, mark_from=.12, mark_to=.8),
    "Sailfin_Sunburst": look([(.95, .6, .05), (1, .82, .15), (1, .95, .7), (.95, .35, .2), (1, .75, .2), (.2, .3, .8)], stripe=.12, bands=0.0, spots=.0),
    "Sailfin_Lagoon": look([(.05, .45, .45), (.2, .8, .65), (.85, 1, .9), (.55, .2, .75), (.6, .35, .9), (1, .6, .7)], bands=7.0, band_w=.3, slant=.8),
    "Snapjaw_Reef": look([(.3, .32, .22), (.62, .55, .35), (.95, .9, .75), (.3, .22, .15), (.7, .5, .25), (.9, .4, .2)], bands=9.0, band_w=.4, spots=.5, slant=.4, mark_from=.24),
    "Snapjaw_Coral": look([(.65, .15, .15), (.95, .35, .28), (1, .8, .7), (.45, .75, 1), (.9, .3, .3), (.3, .2, .5)], spots=.9, mark_from=.1),
    "Glimmer_Silver": look([(.15, .45, .7), (.75, .9, .95), (1, 1, 1), (.1, .8, 1), (.8, .9, 1), (1, .85, .3)], stripe=.1, FillAmount=3.5),
    "Glimmer_Gold": look([(.85, .5, .1), (1, .85, .35), (1, 1, .85), (1, 1, 1), (1, .7, .2), (1, .95, .6)], stripe=.1, FillAmount=4.0),
    # Unused in the map: shows recolouring for another environment.
    "Buttonfish_Swamp": look([(.25, .3, .12), (.5, .52, .25), (.85, .8, .55), (.25, .22, .12), (.55, .45, .2), (.8, .6, .3)], bands=6.0, spots=.4),
}

MOVEMENT = {
    "Darting": dict(CruiseSpeed=70, BurstSpeed=230, Acceleration=320, TurnRate=150, TurnResponse=5.0, MaxPitch=30, Bank=20,
                    DepthPreference=0.65, DepthWander=0.15, FloorClearance=12, SurfaceClearance=35,
                    BurstAmount=0.7, BurstPeriod=2.6, TailBeat=3.2, TailSwing=1.0),
    "Cruising": dict(CruiseSpeed=85, BurstSpeed=240, Acceleration=160, TurnRate=80, TurnResponse=2.5, MaxPitch=20, Bank=14,
                     DepthPreference=0.45, DepthWander=0.15, FloorClearance=18, SurfaceClearance=40,
                     BurstAmount=0.15, BurstPeriod=6.0, TailBeat=1.6, TailSwing=0.8),
    "Prowling": dict(CruiseSpeed=110, BurstSpeed=420, Acceleration=380, TurnRate=70, TurnResponse=2.2, MaxPitch=18, Bank=18,
                     DepthPreference=0.5, DepthWander=0.12, FloorClearance=20, SurfaceClearance=45,
                     BurstAmount=0.1, BurstPeriod=8.0, TailBeat=1.1, TailSwing=0.9),
    "Shoaling": dict(CruiseSpeed=130, BurstSpeed=380, Acceleration=350, TurnRate=75, TurnResponse=2.0, MaxPitch=15, Bank=25,
                     DepthPreference=0.45, DepthWander=0.12, FloorClearance=15, SurfaceClearance=40,
                     BurstAmount=0.1, BurstPeriod=5.0, TailBeat=4.5, TailSwing=1.0),
}

BEHAVIOUR = {
    "Shy": dict(Curiosity=0.75, LingerTime=(2.0, 6.0), BoatAwareness=650, ReactionDelay=(0.05, 0.4), CalmDownTime=4.0,
                ShelterChance=0.9, ShelterRange=700, PredatorAwareness=450),
    "Calm": dict(Curiosity=0.4, LingerTime=(1.5, 4.0), BoatAwareness=550, ReactionDelay=(0.3, 1.0), CalmDownTime=3.0,
                 ShelterChance=0.25, ShelterRange=800, PredatorAwareness=350),
    "Hunter": dict(Curiosity=0.1, LingerTime=(1.0, 3.0), BoatAwareness=600, ReactionDelay=(0.4, 0.9), CalmDownTime=3.5,
                   ShelterChance=0.0, ShelterRange=0, PredatorAwareness=0,
                   bHunts=True, PreyTags=["SmallPrey", "Shoal"], HuntRange=1400, HuntInterval=(110.0, 200.0),
                   HuntPatience=9.0, CatchChance=0.6, FeedDuration=1.6),
    "Shoal": dict(Curiosity=0.1, LingerTime=(0.5, 1.5), BoatAwareness=800, ReactionDelay=(0.1, 0.35), CalmDownTime=4.5,
                  ShelterChance=0.3, ShelterRange=1200, PredatorAwareness=550,
                  bSchools=True, Spacing=36, Subgroups=3, SpreadRange=(0.75, 1.4), SplitInterval=(14.0, 30.0), SplitDuration=(5.0, 9.0)),
}

HABITAT = {
    "CoralGarden": dict(DepthRange=(120, 500), CoralAffinity=1.0, WeedAffinity=0.2, RockAffinity=0.3, OpenAffinity=0.0, DefaultRadius=500),
    "ReefEdge": dict(DepthRange=(150, 900), CoralAffinity=0.6, WeedAffinity=0.8, RockAffinity=0.6, OpenAffinity=0.4, DefaultRadius=800),
    "OpenWater": dict(DepthRange=(150, 1200), CoralAffinity=0.0, WeedAffinity=0.2, RockAffinity=0.1, OpenAffinity=1.0, DefaultRadius=1100),
    "Patrol": dict(DepthRange=(220, 1400), CoralAffinity=0.3, WeedAffinity=0.4, RockAffinity=0.4, OpenAffinity=0.8, DefaultRadius=1400),
}

SPECIES = {
    "Buttonfish": dict(Length=48, SizeVariation=0.15, Looks=["Tangerine", "Lemon", "Berry"], Tags=["SmallPrey"],
                       Movement="Darting", Behaviour="Shy", Habitat="CoralGarden", bCastShadow=True),
    "Sailfin": dict(Length=85, SizeVariation=0.15, Looks=["Cobalt", "Sunburst", "Lagoon"], Tags=["MediumPrey"],
                    Movement="Cruising", Behaviour="Calm", Habitat="ReefEdge", bCastShadow=True),
    "Snapjaw": dict(Length=165, SizeVariation=0.1, Looks=["Reef", "Coral"], Tags=["Predator"],
                    Movement="Prowling", Behaviour="Hunter", Habitat="Patrol", bCastShadow=True),
    "Glimmer": dict(Length=30, SizeVariation=0.15, Looks=["Silver", "Gold"], Tags=["Shoal"],
                    Movement="Shoaling", Behaviour="Shoal", Habitat="OpenWater", bCastShadow=False),
}
