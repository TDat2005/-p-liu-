import requests
import re

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}
html = requests.get('https://owobot.com/captcha', headers=headers).text
js_files = re.findall(r'href="(.*?\.js)"', html)
js_files += re.findall(r'src="(.*?\.js)"', html)
print('Found JS files:', len(js_files))

found = False
for js in js_files:
    if not js.startswith('http'):
        js = 'https://owobot.com' + js
    try:
        js_text = requests.get(js, headers=headers).text
        if 'hcaptcha' in js_text.lower():
            print('Found hcaptcha in', js)
            found = True
        if 'turnstile' in js_text.lower():
            print('Found turnstile in', js)
            found = True
        if 'recaptcha' in js_text.lower():
            print('Found recaptcha in', js)
            found = True
        
        # Also print any UUID-like strings that might be sitekeys
        sitekeys = re.findall(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}', js_text)
        if sitekeys:
            print('Found possible sitekeys in', js, ':', set(sitekeys))
    except Exception as e:
        print('Error fetching', js, e)
        
if not found:
    print("No captcha provider found in JS files!")
