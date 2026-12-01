"""Conservative official-source event importer.
Reads JSON-LD Schema.org Event objects from configured official pages and RSS/Atom feeds.
Dates are never guessed. New scraped events are inserted as needs_review/draft unless the
source adapter explicitly marks them official_verified. Review is a deliberate safeguard.
"""
import os,json,re,hashlib
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from urllib.parse import urljoin
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from supabase import create_client

BASE=os.path.dirname(os.path.dirname(__file__))
SOURCES=os.path.join(BASE,"scripts","sources.json")
ALLOWED={"輔具","長照","遠距醫療","智慧醫療","綜合醫療"}

def get(url):
 req=Request(url,headers={"User-Agent":"CAREEXPO-ExhibitionIndexer/1.0 (official event listing; contact site owner for removal)"})
 with urlopen(req,timeout=30) as r:return r.read(),r.geturl()

def iso_date(v):
 if not v:return None
 try:
  if isinstance(v,dict):v=v.get("@value")
  return datetime.fromisoformat(str(v).replace("Z","+00:00")).date().isoformat()
 except Exception:return None

def flatten_jsonld(obj):
 if isinstance(obj,list):
  for x in obj:yield from flatten_jsonld(x)
 elif isinstance(obj,dict):
  typ=obj.get("@type",[])
  if isinstance(typ,str):typ=[typ]
  if any(t.lower()=="event" for t in typ):yield obj
  for k,v in obj.items():
   if k in ("@graph","mainEntity","event"):yield from flatten_jsonld(v)
   elif isinstance(v,(dict,list)):yield from flatten_jsonld(v)

def parse_html(source):
 raw,final=get(source["url"])
 soup=BeautifulSoup(raw,"html.parser")
 seen=set()
 for script in soup.select('script[type="application/ld+json"]'):
  try:data=json.loads(script.string or script.get_text())
  except Exception:continue
  for ev in flatten_jsonld(data):
   name=ev.get("name")
   start=iso_date(ev.get("startDate"));end=iso_date(ev.get("endDate")) or start
   loc=ev.get("location") or {}
   if isinstance(loc,list):loc=loc[0] if loc else {}
   address=loc.get("address") or {}
   if isinstance(address,str):venue=address
   else:venue=", ".join(x for x in [address.get("addressLocality"),address.get("addressRegion"),address.get("streetAddress")] if x)
   url=ev.get("url") or final
   if isinstance(url,dict):url=url.get("@id") or url.get("@value")
   if not name or not start or not end or not url or end<start:continue
   key=(str(name),start,str(url))
   if key in seen:continue
   seen.add(key)
   yield {
    "source_id":source["id"],"source_item_id":hashlib.sha256("|".join(key).encode()).hexdigest(),
    "title":str(name)[:500],"country":source.get("country"),"city":source.get("city"),
    "region":source.get("region","國外"),"category":source.get("category") if source.get("category") in ALLOWED else "綜合醫療",
    "start_date":start,"end_date":end,"venue":venue or source.get("venue"),
    "description":re.sub(r"\\s+"," ",str(ev.get("description","")))[:1800],
    "official_url":url,"source_url":final,"verification_status":"official_verified" if source.get("auto_publish") else "needs_review",
    "publication_status":"published" if source.get("auto_publish") else "draft","last_seen_at":datetime.now(timezone.utc).isoformat()
   }

def parse_feed(source):
 raw,final=get(source["feed_url"]);root=ET.fromstring(raw)
 items=root.findall(".//item") or [e for e in root.iter() if e.tag.split("}")[-1]=="entry"]
 for item in items:
  def val(*names):
   for el in item.iter():
    if el.tag.split("}")[-1] in names and el.text:return el.text.strip()
   return ""
  title=val("title");link=val("link","guid","id")
  for el in item.iter():
   if el.tag.split("}")[-1]=="link":link=el.attrib.get("href",link)
  # Only accept explicitly structured event date fields; ordinary publication dates are not event dates.
  start=iso_date(val("startDate","start_date"));end=iso_date(val("endDate","end_date")) or start
  if not title or not link or not start or not end or end<start:continue
  key=link
  yield {"source_id":source["id"],"source_item_id":hashlib.sha256(key.encode()).hexdigest(),
   "title":title,"country":source.get("country"),"city":source.get("city"),"region":source.get("region","國外"),
   "category":source.get("category") if source.get("category") in ALLOWED else "綜合醫療",
   "start_date":start,"end_date":end,"venue":source.get("venue"),"description":val("description","summary")[:1800],
   "official_url":link,"source_url":final,"verification_status":"official_verified" if source.get("auto_publish") else "needs_review",
   "publication_status":"published" if source.get("auto_publish") else "draft",
   "last_seen_at":datetime.now(timezone.utc).isoformat()}

def main():
 client=create_client(os.environ["SUPABASE_URL"],os.environ["SUPABASE_SERVICE_ROLE_KEY"])
 with open(SOURCES,encoding="utf-8") as f:sources=json.load(f)
 total=0
 for source in sources:
  try:
   rows=list(parse_feed(source) if source.get("feed_url") else parse_html(source))
   for row in rows:
    client.table("exhibitions").upsert(row,on_conflict="source_id,source_item_id").execute();total+=1
   print(f"{source['id']}: {len(rows)} records (draft for review)")
  except Exception as e:print(f"ERROR {source.get('id')}: {e}")
 print(f"Imported/updated {total} records.")
if __name__=="__main__":main()
