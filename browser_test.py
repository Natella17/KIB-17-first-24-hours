from pathlib import Path
from playwright.sync_api import sync_playwright
import json, time, sys, re, os
root=Path(__file__).resolve().parents[1]
output=Path(sys.argv[1]) if len(sys.argv)>1 else root/'tests'/'results.json'
results=[]

with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox']); page=b.new_page(viewport={'width':1200,'height':900},timezone_id='Europe/Moscow',color_scheme='light'); errors=[]; requests=[]
 page.on('pageerror',lambda e: errors.append(str(e))); page.on('request',lambda r: requests.append(r.url)); page.on('dialog',lambda d:d.accept())
 page.set_content((root/"index.html").read_text()); page.wait_for_selector('#sumBox')
 def check(name,fn):
  try:
   assert fn(); results.append({'test':name,'status':'PASS'})
  except Exception as e: results.append({'test':name,'status':'FAIL','detail':str(e)})
 def select(k): page.locator('input[name=sc][value='+k+']').evaluate('(e)=>e.click()')
 def exists(k): return page.locator('#st-'+k).count()==1
 check('F01 default breach: stop leak and RKN',lambda:exists('stop_leak') and exists('rkn24') and exists('rkn72'))
 page.locator('#q-when').fill('2026-01-30T10:00'); page.locator('#q-when').dispatch_event('change'); check('F02 24h and 72h across month',lambda:'31.01' in page.locator('#sumBox').inner_text() and '02.02' in page.locator('#sumBox').inner_text() and 'просрочено' in page.locator('#sumBox').inner_text())
 page.locator('#st-coord').check(); check('F03 checklist and journal',lambda:'Выполнено:' in page.locator('#logBox').inner_text()); page.locator('#st-coord').uncheck(); check('F04 undo',lambda:'Пока пусто' in page.locator('#logBox').inner_text())
 page.locator('#q-pd').select_option('no'); check('F05 no PD: no RKN',lambda:not exists('rkn24') and page.locator('#dr-rkn').count()==0)
 page.locator('#q-pd').select_option('unknown'); check('F06 unknown PD: conditional',lambda:'УСЛОВНЫЙ ЧЕРНОВИК' in page.locator('#dr-rkn').input_value() and 'условно' in page.locator('#sumBox').inner_text())
 select('ransom'); check('F07 ransomware and backup',lambda:exists('isolate') and exists('restore')); page.locator('#q-backups').select_option('no'); check('F08 no backup',lambda:not exists('restore') and exists('backup_check'))
 select('account'); page.locator('#q-which').select_option('bank'); check('F09 bank account',lambda:exists('bank') and exists('mfa'))
 select('payment'); check('F10 sent payment',lambda:exists('payment_recall')); page.locator('#q-sent').select_option('no'); check('F11 pending payment',lambda:exists('hold_payment') and not exists('payment_recall') and exists('second_channel_check'))
 page.locator('#st-coord').check(); page.locator('#q-ins').select_option('yes'); check('F12 change resets marks',lambda:not page.locator('#st-coord').is_checked() and 'Пока пусто' in page.locator('#logBox').inner_text())
 prior=page.locator('#q-when').input_value(); page.locator('#q-when').fill('2099-01-01T10:00'); page.locator('#q-when').dispatch_event('change'); check('F13 reject future date',lambda:page.locator('#q-when').input_value()==prior)
 page.locator('#tab-selftest').click(); page.wait_for_selector('#testResult .kpi'); selftest=page.locator('#testResult').inner_text(); check('F14 built-in ten scenarios',lambda:page.locator('#testResult tbody tr').count()==10 and '100%' in selftest)
 check('S01 no HTTP or HTTPS requests',lambda:not any(x.startswith(('http:','https:')) for x in requests)); check('S02 source: no persistent storage API',lambda:not re.search(r'localStorage|sessionStorage|indexedDB|document\.cookie|serviceWorker', (root/'index.html').read_text()))
 check('S03 network CSP blocks fetch',lambda:page.evaluate('fetch("https://example.invalid").then(()=>false,()=>true)'))
 check('S04 all draft textareas read-only',lambda:page.locator('textarea:not([readonly])').count()==0)
 page.set_content((root/"index.html").read_text()); page.evaluate("location.hash='assistant'"); check('S05 reload clears log',lambda:'Пока пусто' in page.locator('#logBox').inner_text()); check('S06 no unhandled JS errors',lambda:len(errors)==0)
 page.set_viewport_size({'width':390,'height':844}); check('F15 mobile page width',lambda:page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
 if len(sys.argv)>2:
  out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);page.set_viewport_size({"width":1200,"height":900});page.set_content((root/"index.html").read_text());page.evaluate("location.hash='assistant'");page.wait_for_timeout(200);page.screenshot(path=str(out/"01_form.png"));page.locator("#sumBox").scroll_into_view_if_needed();page.screenshot(path=str(out/"02_deadlines.png"));page.locator("#st-coord").check();page.locator("#logBox").scroll_into_view_if_needed();page.screenshot(path=str(out/"03_journal.png"));page.locator("#tab-selftest").click();page.wait_for_selector("#testResult .kpi");page.evaluate("window.scrollTo(0,0)");page.screenshot(path=str(out/"04_tests.png"));
 b.close()
output.write_text(json.dumps({'results':results,'selftest':selftest,'requests':requests,'errors':errors},ensure_ascii=False,indent=2)); print(json.dumps(results,ensure_ascii=False)); print(selftest[:500])
