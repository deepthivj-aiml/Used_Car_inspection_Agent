from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

options = Options()
options.add_argument("--headless=new")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--window-size=1440,1200")
options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

driver = webdriver.Chrome(options=options)
try:
    driver.get("https://www.google.com")
    search_box = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.NAME, "q")))
    search_box.clear()
    search_box.send_keys('"used Tesla Model Y" 2022 "California" mileage under 60000 budget under $32000 "for sale" site:carvana.com OR site:autotrader.com OR site:cars.com OR site:cargurus.com')
    search_box.submit()
    WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'div')))
    driver.execute_script('window.scrollTo(0,800)')
    blocks = driver.find_elements(By.CSS_SELECTOR, 'div.g')
    print('g blocks', len(blocks))
    for i, block in enumerate(blocks[:10], 1):
        title = '<no title>'
        href = '<no href>'
        try:
            title = block.find_element(By.CSS_SELECTOR, 'h3').text
        except Exception:
            pass
        try:
            href = block.find_element(By.CSS_SELECTOR, 'a[href]').get_attribute('href')
        except Exception:
            pass
        text = block.text.replace('\n', ' ')
        print(i, repr(title), repr(href), repr(text[:200]))
    if blocks:
        print('--- raw html snippet ---')
        print(blocks[0].get_attribute('outerHTML')[:1600])
    html = driver.page_source
    print('title:', driver.title)
    snippet = html[:3200].replace('\n', ' ')
    print('source snippet:', snippet)
    import re
    urls = re.findall(r'href="/url\?q=([^\"]+)"', html)
    print('url count', len(urls))
    h3s = re.findall(r'<h3[^>]*>(.*?)</h3>', html, flags=re.S)
    print('h3 count', len(h3s))
finally:
    driver.quit()
