import json, sys
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.error import URLError, HTTPError

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT/"config/sources.json").read_text(encoding="utf-8"))
OUT = ROOT/"public"
MAX_BYTES = 8 * 1024 * 1024
UA = "RizStream-Extension-Market/1.0"

def safe_url(url):
    try:
        p=urlparse(url); host=(p.hostname or "").lower().rstrip(".")
        return p.scheme=="https" and not p.username and not p.password and any(host==h or host.endswith("."+h) for h in CFG["allowed_hosts"])
    except Exception: return False

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_url(newurl):
            raise ValueError("Redirect target rejected by HTTPS/host policy")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def get(url):
    if not safe_url(url): raise ValueError("URL rejected by HTTPS/host policy: "+str(url))
    req=Request(url,headers={"User-Agent":UA,"Accept":"application/json"})
    opener=build_opener(SafeRedirect())
    with opener.open(req,timeout=CFG["request_timeout_seconds"]) as r:
        data=r.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES: raise ValueError("JSON response too large")
    return json.loads(data.decode("utf-8-sig"))

def repo_candidates():
    raw=get(CFG["community_index_url"])
    if not isinstance(raw,list): raise ValueError("Community index must be a JSON array")
    out=[]
    for x in CFG.get("curated_repositories",[]):
        out.append((x["url"],x.get("trust","curated")))
    for x in raw:
        if isinstance(x,str): out.append((x,"community"))
        elif isinstance(x,dict) and isinstance(x.get("url"),str):
            out.append((x["url"],"verified-community" if x.get("verified") is True else "community"))
    seen=set(); result=[]
    blocked=set(CFG.get("blocked_repositories",[]))
    for u,t in out:
        if u not in seen and u not in blocked and safe_url(u):
            seen.add(u); result.append((u,t))
    return result[:CFG["max_repositories"]]

def main():
    plugins={}; repos=[]; warnings=[]
    for repo_url,trust in repo_candidates():
        try:
            manifest=get(repo_url)
            if not isinstance(manifest,dict): raise ValueError("Manifest must be object")
            lists=manifest.get("pluginLists",[])
            if isinstance(lists,str): lists=[lists]
            if not isinstance(lists,list) or not lists: raise ValueError("Missing pluginLists")
            count=0
            for list_url in lists:
                try:
                    if not safe_url(list_url): raise ValueError("Plugin list URL rejected")
                    entries=get(list_url)
                    if not isinstance(entries,list): raise ValueError("plugins.json must be array")
                    for p in entries:
                        if not isinstance(p,dict): continue
                        needed=("name","internalName","url","version","apiVersion")
                        if any(p.get(k) in (None,"") for k in needed) or not safe_url(p["url"]): continue
                        item={
                          "id":str(p["internalName"]).strip(),"name":str(p["name"]).strip(),
                          "internalName":str(p["internalName"]).strip(),"version":str(p["version"]),
                          "apiVersion":p.get("apiVersion"),"status":p.get("status"),
                          "authors":p.get("authors",[]),"description":p.get("description",""),
                          "language":p.get("language",p.get("lang","")),"tvTypes":p.get("tvTypes",[]),
                          "iconUrl":p.get("iconUrl",""),"repository":manifest.get("name",repo_url),
                          "repositoryUrl":repo_url,"url":p["url"],
                          "fileHash":p.get("fileHash",p.get("sha256","")),"fileSize":p.get("fileSize"),
                          "sourceTrust":trust,"packageVerification":"not-downloaded"
                        }
                        key=item["id"].casefold()
                        if key not in plugins: plugins[key]=item
                        count+=1
                        if len(plugins)>=CFG["max_plugins"]: break
                except Exception as e: warnings.append({"repository":repo_url,"pluginList":str(list_url),"error":str(e)})
            repos.append({"name":manifest.get("name",repo_url),"url":repo_url,"trust":trust,"pluginCount":count})
            print("OK",repo_url,count)
        except Exception as e:
            warnings.append({"repository":repo_url,"error":str(e)})
            print("WARN",repo_url,e)
    if not repos or not plugins: raise RuntimeError("No valid repositories/plugins; refusing empty publish")
    plist=sorted(plugins.values(),key=lambda p:(p["name"].casefold(),p["id"].casefold()))
    now=datetime.now(timezone.utc).isoformat()
    catalog={"schemaVersion":1,"catalogName":CFG["catalog_name"],"owner":CFG["catalog_owner"],
             "generatedAt":now,"sourceCount":len(repos),"pluginCount":len(plist),
             "repositories":repos,"plugins":plist,"warnings":warnings}
    cs=[{k:p.get(k) for k in ["name","internalName","url","version","apiVersion","status","authors","description","language","tvTypes","iconUrl","fileHash","fileSize"]} for p in plist]
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"catalog.json").write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (OUT/"plugins.json").write_text(json.dumps(cs,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    repo={"name":CFG["catalog_name"],"description":"Community-indexed CloudStream extensions; packages remain upstream.",
          "manifestVersion":1,"pluginLists":["https://rizan3x-git.github.io/RizStream-Extension-Market/plugins.json"]}
    (OUT/"repo.json").write_text(json.dumps(repo,indent=2)+"\n",encoding="utf-8")
    (OUT/"health.json").write_text(json.dumps({"generatedAt":now,"repositoriesFetched":len(repos),
          "pluginsPublished":len(plist),"warnings":len(warnings),"status":"ok"},indent=2)+"\n",encoding="utf-8")
    (OUT/".nojekyll").write_text("",encoding="utf-8")
    print("Published",len(plist),"plugins from",len(repos),"repositories; warnings:",len(warnings))

if __name__=="__main__":
    try: main()
    except Exception as e:
        print("FATAL:",e,file=sys.stderr); sys.exit(1)
