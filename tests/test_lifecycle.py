import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from email.message import Message
from collections import Counter
import lifecycle as m

def source(provider,body,kind="text/html",url=None):
    url=url or m.PROVIDERS[provider].catalog[0]
    return m.Source(url,url,[],body,kind,"fixture-hash")

def table(headers, rows, section="Models"):
    return "<h2>"+section+"</h2><table><tr>"+''.join("<th>"+x+"</th>" for x in headers)+"</tr>"+''.join("<tr>"+''.join("<td>"+x+"</td>" for x in row)+"</tr>" for row in rows)+"</table>"

class ExtractTests(unittest.TestCase):
    def test_21_profiles(self):
        self.assertEqual(len(m.PROVIDERS),21)
        for p,profile in m.PROVIDERS.items():
            for u in profile.catalog+profile.lifecycle:
                self.assertEqual(m.safe_url(u,profile.hosts),u)

    def test_openai_explicit_and_scope(self):
        txt=table(["Affected model","Status","Shutdown date","Recommended replacement"],[["<code>gpt-demo</code>, <code>gpt-demo-mini</code>","Deprecated","2030-01-01","gpt-next"],["gpt-old","Shut down","2020-01-01","gpt-next"]])
        out=m.extract("openai",source("openai",txt),True)
        self.assertEqual([(x.model,x.status) for x in out],[("gpt-demo","DEPRECATED"),("gpt-demo-mini","DEPRECATED"),("gpt-old","RETIRED")])
        self.assertEqual(out[0].retirement_date,"2030-01-01")
        self.assertEqual(out[0].replacement,"gpt-next")
        self.assertIn("Affected model",out[0].evidence)
    def test_openai_feature_not_global_retirement(self):
        txt="## Past deprecations\n| Affected model or feature | Shutdown date |\n| --- | --- |\n| EU endpoint for `gpt-demo` | 2020-01-01 |"
        self.assertEqual(m.extract("openai",source("openai",txt,"text/markdown"),True),[])
    def test_google_mixed_markdown_and_redirect(self):
        txt="### Deprecated models {#test}\n"+table(["Model","Shutdown date","Recommended replacement"],[["`gemini-old`","2020-01-01","gemini-new"],["`gemini-alias`","2020-01-01","automatically routes to gemini-new"]],"Deprecated models").split("</h2>")[1].replace("<table>","<table>\n").replace("</table>","\n</table>")
        out=m.extract("google",source("google",txt,"text/markdown"),True)
        self.assertEqual([x.status for x in out],["RETIRED","REDIRECTED"])
        self.assertIsNone(out[1].retirement_date)
    def test_google_earliest_date_not_retired(self):
        txt=table(["Model","Shutdown date"],[["gemini-test","2020-01-01"]],"Gemini models")
        self.assertEqual(m.extract("google",source("google",txt),True)[0].status,"SCHEDULED")
    def test_anthropic_explicit_status(self):
        txt=table(["API model name","Current state"],[["claude-demo","Retired"],["claude-new","Active"]])
        self.assertEqual([e.status for e in m.extract("anthropic",source("anthropic",txt),True)],["RETIRED","ACTIVE"])
    def test_groq_date_not_retirement(self):
        txt=table(["Deprecated Model","Shutdown Date","Recommended Replacement Model ID"],[["llama-demo","12/31/25","llama-next"]])
        out=m.extract("groq",source("groq",txt),True)[0]
        self.assertEqual((out.status,out.retirement_date),("DEPRECATED","2025-12-31"))
    def test_mistral_alias_not_retired(self):
        txt=table(["Model","Version","API","Deprecation","Retirement","Alternative"],[["Mistral","1","mistral-demo mistral-latest","2020-01-01","2020-02-01","mistral-next"]],"Deprecated & retired models")
        out=m.extract("mistral",source("mistral",txt))
        self.assertEqual([(e.model,e.status) for e in out],[("mistral-demo","DEPRECATED")])
    def test_azure_version_specific(self):
        txt=table(["Model","Version","Lifecycle","Retirement date"],[["gpt-demo","2025-01-01","Retired","2026-01-01"]])
        self.assertEqual(m.extract("azure",source("azure",txt),True)[0].model,"gpt-demo@2025-01-01")
    def test_catalog_json(self):
        for p,model in [("openrouter","org/model"),("huggingface","org/model"),("meta","meta-llama/Llama-Test")]:
            rows=[{"id":model}]
            body=json.dumps({"data":rows} if p=="openrouter" else rows)
            self.assertEqual(m.extract(p,source(p,body,"application/json"))[0].status,"DISCOVERED")
    def test_missing_not_retired(self):
        txt="<p>Retired models are documented elsewhere.</p><code>gpt-demo</code>"
        self.assertEqual(m.extract("openai",source("openai",txt))[0].status,"MENTIONED")
    def test_all_provider_catalog_fixtures(self):
        samples={"openai":"gpt-demo","google":"gemini-demo","anthropic":"claude-demo","groq":"llama-demo","mistral":"mistral-demo","xai":"grok-demo","deepseek":"deepseek-demo","bedrock":"amazon.nova-test","cohere":"command-demo","alibaba":"qwen-demo","ollama":"llama-demo","together":"org/demo","fireworks":"accounts/org/models/demo","stability":"stable-demo","elevenlabs":"eleven_demo","replicate":"org/demo","perplexity":"sonar-demo"}
        for p,mid in samples.items():
            with self.subTest(p=p):
                result=m.extract(p,source(p,table(["Model ID"],[[mid]])))
                self.assertEqual(result[0].model,mid)
                self.assertEqual(result[0].status,"DISCOVERED")
    def test_conflict(self):
        a=m.Evidence("openai","gpt-demo","ACTIVE","s","e")
        b=m.Evidence("openai","gpt-demo","RETIRED","s2","e")
        self.assertEqual(m.resolve([a,b]).status,"CONFLICT")

class FetchTests(unittest.TestCase):
    class Response(io.BytesIO):
        def __init__(self,url,body,kind="text/html"):
            super().__init__(body.encode());self.url=url;self.headers={"Content-Type":kind}
        def geturl(self):
            return self.url
    class Opener:
        def __init__(self,target,deny=False):
            self.target=target;self.calls=[];self.deny=deny
        def open(self,req,timeout):
            url=req.full_url;self.calls.append(url)
            if url.endswith("/robots.txt"):
                return FetchTests.Response(url,"User-agent: *\nDisallow: /docs" if self.deny and "developers" in url else "User-agent: *\nAllow: /","text/plain")
            if "platform.openai.com" in url:
                h=Message();h["Location"]=self.target
                raise HTTPError(url,302,"redirect",h,io.BytesIO())
            return FetchTests.Response(url,"<p>ok</p>")
    def test_allowed_redirect_checks_destination_robots(self):
        target="https://developers.openai.com/api/docs/models"
        op=self.Opener(target)
        s=m.PublicFetcher(op).fetch("openai",m.REDIRECT_PROBES["openai"])
        self.assertEqual(s.redirects,[target])
        self.assertIn("https://developers.openai.com/robots.txt",op.calls)
    def test_reject_before_request(self):
        for target in ("https://evil.example/x","http://developers.openai.com/x","https://developers.openai.com@evil.example/x","https://developers.openai.com:444/x"):
            op=self.Opener(target)
            with self.assertRaises(ValueError):
                m.PublicFetcher(op).fetch("openai",m.REDIRECT_PROBES["openai"])
            self.assertNotIn(target,op.calls)
    def test_destination_disallow(self):
        target="https://developers.openai.com/docs/models"
        op=self.Opener(target,True)
        with self.assertRaises(ValueError):
            m.PublicFetcher(op).fetch("openai",m.REDIRECT_PROBES["openai"])
        self.assertNotIn(target,op.calls)

class StoreTests(unittest.TestCase):
    def test_master_discovery_preserves_retirement_on_missing(self):
        class Fetch:
            fail=False
            def fetch(self,p,u):
                if self.fail:
                    raise OSError("offline")
                return source(p,table(["Model","Status"],[["gpt-demo","Retired"]]),url=u)
        f=Fetch()
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"test.db")
            a=m.run(["openai"],{},path,f)
            self.assertEqual(a["models"][0]["status"],"RETIRED")
            f.fail=True
            b=m.run(["openai"],{},path,f)
            self.assertEqual(b["models"][0]["status"],"UNVERIFIED")
            self.assertEqual(b["models"][0]["last_documented_status"],"RETIRED")
            with m.closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("select status from model_master").fetchone()[0],"RETIRED")
                self.assertGreater(db.execute("select count(*) from lifecycle_observations").fetchone()[0],1)
    def test_registry_only(self):
        class Fetch:
            def fetch(self,p,u):
                return source(p,table(["Model"],[["gpt-demo"]]),url=u)
        with tempfile.TemporaryDirectory() as d:
            out=m.run(["openai"],{"openai":["gpt-other"]},str(Path(d)/"db"),Fetch(),discover=False)
            self.assertEqual([e["model"] for e in out["models"]],["gpt-other"])

if __name__=="__main__":
    unittest.main()
