"""senalyth.com canlı önizlemesi: kaydırmalı 3B açılışı kare kare kaydeder,
assets/portfolio-{dark,light}.gif ve .png üretir. GitHub Actions'ta her gün çalışır."""
import asyncio, os, shutil, subprocess, sys, tempfile
from playwright.async_api import async_playwright

URL = os.environ.get("PORTFOLIO_URL", "https://senalyth.com/")
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets")
W, H, FPS = 1200, 700, 12
INIT = ("localStorage.setItem('consent',JSON.stringify({v:1,analytics:false,ts:Date.now()}));"
        "localStorage.setItem('sub_state',JSON.stringify({done:true,ts:Date.now()}));"
        "localStorage.setItem('theme','%s');")

def timeline():
    # 0 → 1 kaydırma; her bölümde kısa duraklama
    keys = [(0.0, 10), (0.31, 26), (0.31, 9), (0.61, 22), (0.61, 9), (0.9, 22), (0.9, 14)]
    out, prev = [], 0.0
    for p, n in keys:
        for i in range(n):
            t = (i + 1) / n
            e = t * t * (3 - 2 * t)
            out.append(prev + (p - prev) * e)
        prev = p
    return out

async def shoot(theme, browser, tmp):
    ctx = await browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, color_scheme=theme)
    await ctx.add_init_script(INIT % theme)
    pg = await ctx.new_page()
    await pg.goto(URL, wait_until="networkidle")
    await pg.wait_for_timeout(3200)
    await pg.screenshot(path=os.path.join(OUT, f"portfolio-{theme}.png"))
    span = await pg.evaluate("document.getElementById('stage').offsetHeight - innerHeight")
    d = os.path.join(tmp, theme); os.makedirs(d)
    for i, p in enumerate(timeline()):
        await pg.evaluate(f"window.scrollTo(0, {int(span * p)})")
        await pg.wait_for_timeout(110)
        await pg.screenshot(path=os.path.join(d, f"{i:04d}.png"))
    await ctx.close()
    gif = os.path.join(OUT, f"portfolio-{theme}.gif")
    vf = f"fps={FPS},scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(d, "%04d.png"),
                    "-vf", vf, "-loop", "0", gif], check=True)
    print(theme, os.path.getsize(gif) // 1024, "KB")

async def main():
    tmp = tempfile.mkdtemp()
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            for theme in (sys.argv[1:] or ["dark", "light"]):
                await shoot(theme, b, tmp)
            await b.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

asyncio.run(main())
