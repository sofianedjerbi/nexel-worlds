from test_e2e_hd_cover_px import set_up


def test_head(browser, server):
    g, x, y = set_up(browser, server)
    g.hour(.375, still=True)
    g.stamp(-6, -6, ["." * 13] * 9, levels=["3" * 13] * 5 + ["4" * 13] * 4)
    for dy in (0, -1):
        g.rpc("dev_teleport", x=x, y=y - 1 + dy, z=0); g.arrive(); g.rest(); g.frames(40)
        print("ROWS", g.js("""(() => { const a = HdLook.art(), c = a.sprite, d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data, o = []; for (let j = 0; j < c.height; j++) { let n = 0; for (let i = 0; i < c.width; i++) if (d[(j * c.width + i) * 4 + 3] >= 128) n++; if (n) o.push(j + ":" + n); } return JSON.stringify([a.fy, o.join(" ")]); })()"""))
        print("S", dy, g.js("JSON.stringify([HdLook.rawShare, HdLook.rawHid, HdLook.win.kind, HdLook.win.ce, HdLook.win.on, myAt && myAt.z, HdLook.art().sprite.width, HdLook.art().sprite.height])"))
