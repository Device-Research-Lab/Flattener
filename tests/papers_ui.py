from pathlib import Path
from playwright.sync_api import sync_playwright
from zipfile import ZipFile
import re,json,hashlib
root=Path('results/papers')
with sync_playwright() as pw:
 b=pw.chromium.launch()
 p=b.new_page(offline=True,viewport=dict(width=1480,height=960),device_scale_factor=.65)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(Path('results/index.html').absolute().as_uri())
 p.click('a[href="papers/index.html"]')
 for i,count in [('3740267',6),('3018769',5)]:
  p.select_option('#paper',i)
  with ZipFile(root/(i+'.zip')) as z:
   assert z.testzip() is None
   md=z.read(i+'/paper.md').decode()
   assert hashlib.sha256(z.read(i+'/original.pdf')).hexdigest()==json.load(open('manifest.json'))[i]['sha256']
   for f in re.findall(r'\]\(((?:figures|equations)/[^)]+)\)',md):assert i+'/'+f in z.namelist()
  for n in range(count):
   p.select_option('#page',str(n))
   assert p.locator('#marks button').count()==p.locator('.block').count()>0
   p.evaluate('Promise.all(Array.from(document.images,e=>e.decode()))')
   print(i,n+1,p.locator('.invalid').count())
   p.locator('#marks button').first.click()
   assert p.locator('.block.selected').count()==1
   p.locator('.block').last.click()
   assert p.locator('#marks .selected').count()==1
   p.click('#raw')
   assert p.locator('pre').text_content().strip() in md
   p.click('#render')
   if n==2 and i=='3740267':p.screenshot(path='results/two.png')
  p.check('#whole')
  p.click('#raw')
  assert p.locator('pre').text_content()==md
  p.click('#render')
  assert p.locator('.part').count()==count
  p.uncheck('#whole')
 assert not errors,errors
 b.close()
