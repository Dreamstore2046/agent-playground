"""Optional browser smoke test. Run after generating work/review.html."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    chrome=Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    browser=pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None)
    page=browser.new_page(viewport={"width":1280,"height":920})
    page.set_default_timeout(5000)
    page.goto(Path("work/review.html").resolve().as_uri())
    page.wait_for_function("document.querySelector('video').readyState>=2")
    page.locator("#issues button").first.click()
    page.wait_for_function("document.querySelector('#counter').textContent.startsWith('F 20 ')")
    page.locator("#query").fill("落日")
    page.locator("#events button").click()
    page.wait_for_function("document.querySelector('video').currentTime===2 && !document.querySelector('video').seeking")
    page.locator("#query").fill("")
    page.screenshot(path="work/review.png",full_page=True)
    page.locator("#revs button").last.click()
    page.wait_for_function("document.querySelector('video').currentTime===2 && !document.querySelector('video').seeking")
    assert page.locator("#rank").inner_text()=="0 项提示"
    page.locator("#next").click()
    assert "F 49 " in page.locator("#counter").inner_text()
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    browser.close()
    print("browser checks passed")
