import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import m3
m3.reset()
body = m3.lathe("body", [(0, 0), (.038, 0), (.042, .004), (.042, .095), (.040, .097),
                         (.037, .095), (.037, .010), (0, .008)], steps=48)
handle = m3.tube("handle", [(.041, 0, .078), (.062, 0, .074), (.068, 0, .050),
                            (.060, 0, .028), (.041, 0, .022)], .006, sides=12)
mug = m3.join([body, handle], "mug")
m3.material(mug, (.02, .12, .22), rough=.25, noise=.25, scale=60)
m3.unwrap(mug)
m3.bake(mug, size=1024)
m3.report()
m3.turntable("mug_sheet.png", res=384)
m3.export("mug")
