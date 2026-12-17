from playwright.sync_api import sync_playwright
errs=[]
with sync_playwright() as p:
    try:
        b=p.chromium.launch()
    except Exception as e:
        print("LAUNCH FAIL", str(e)[:300]); raise SystemExit
    pg=b.new_page(viewport={"width":1400,"height":900})
    pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://localhost:3000"); pg.wait_for_timeout(1000)
    pg.click("text=Retail sales (business)"); pg.wait_for_selector("text=quality score"); 
    pg.screenshot(path="/tmp/s_inspect.png", full_page=False)
    pg.click("nav >> text=Prepare"); pg.click("text=Apply step") # error expected? fill_missing no column
    pg.wait_for_timeout(500)
    pg.select_option("select >> nth=0","drop_duplicates"); pg.click("text=Apply step"); pg.wait_for_selector("text=Removed 15")
    pg.click("nav >> text=Explore"); pg.wait_for_timeout(500)
    pg.select_option("label:has-text('X axis') + select","region")
    pg.select_option("label:has-text('Y axis') + select","revenue")
    pg.wait_for_selector(".plot .main-svg", timeout=10000)
    pg.click("text=Pin to dashboard >> nth=0")
    pg.screenshot(path="/tmp/s_explore.png")
    pg.click("nav >> text=Dashboard"); pg.wait_for_selector(".plot .main-svg", timeout=10000)
    pg.screenshot(path="/tmp/s_dash.png")
    pg.click("nav >> text=Predict")
    pg.select_option("label:has-text('Column to predict') + select","revenue"); pg.click("text=Train model")
    pg.wait_for_selector("text=Sample test predictions", timeout=60000)
    pg.locator("main").get_by_role("button", name="Predict", exact=True).click(); pg.wait_for_selector(".pred")
    pg.screenshot(path="/tmp/s_ml.png", full_page=True)
    with pg.expect_download() as d:
        pg.click("nav >> text=Dashboard"); pg.click("text=Export HTML report")
    print("download:", d.value.suggested_filename)
    b.close()
print("console errors:", errs)
