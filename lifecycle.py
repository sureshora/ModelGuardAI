"""Public-source model catalogue and lifecycle evidence. Standard library only."""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, asdict
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

AGENT = "ModelGuardAI"
MAX_BYTES = 8_000_000
MAX_REDIRECTS = 5

@dataclass(frozen=True)
class Profile:
    hosts: tuple
    catalog: tuple
    lifecycle: tuple = ()
    pattern: str = r"[A-Za-z0-9][A-Za-z0-9_.:/-]*"
    links: str = ""

# Provider-specific ID namespaces and official source paths. The catalogue
# can contain historical or preview models; discovery is never a health check.
PROVIDERS = {
    "openai": Profile(("platform.openai.com","developers.openai.com"), ("https://developers.openai.com/api/docs/models/all",), ("https://developers.openai.com/api/docs/deprecations",), r"(?:gpt|o[1-9]|text|dall-e|whisper|tts|davinci|babbage|chatgpt|omni|sora|codex|daybreak|computer-use)[A-Za-z0-9_.-]*", r"/api/docs/models/([^/?#]+)$"),
    "google": Profile(("ai.google.dev","aistudio.google.com"), ("https://aistudio.google.com/docs/models",), ("https://aistudio.google.com/docs/deprecations",), r"(?:gemini|gemma|imagen|veo|lyria|embedding|text-embedding|aqa)[A-Za-z0-9_.-]*", r"/docs/models/([^/?#]+)$"),
    "anthropic": Profile(("docs.anthropic.com","platform.claude.com"), ("https://platform.claude.com/docs/en/models/overview",), ("https://platform.claude.com/docs/en/about-claude/model-deprecations",), r"claude-[A-Za-z0-9_.-]+"),
    "groq": Profile(("console.groq.com",), ("https://console.groq.com/docs/models",), ("https://console.groq.com/docs/deprecations",), r"(?:(?:[\w.-]+/)?[\w.-]+[-.][\w.-]+|groq/compound)"),
    "mistral": Profile(("docs.mistral.ai",), ("https://docs.mistral.ai/models",), (), r"(?:mistral|ministral|codestral|devstral|pixtral|magistral|voxtral|open-mistral|open-mixtral|mixtral)[A-Za-z0-9_.-]*",r"/models/([^/?#]+)$"),
    "xai": Profile(("docs.x.ai","docs.grok.com"), ("https://docs.grok.com/developers/models",), (), r"grok-[A-Za-z0-9_.-]+"),
    "openrouter": Profile(("openrouter.ai","www.openrouter.ai"), ("https://openrouter.ai/api/v1/models",), (), r"[\w.-]+/[\w.:-]+"),
    "deepseek": Profile(("api-docs.deepseek.com",), ("https://api-docs.deepseek.com/quick_start/pricing/",), (), r"deepseek-[A-Za-z0-9_.-]+"),
    "meta": Profile(("www.llama.com","llama.com","dev.meta.ai","huggingface.co"), ("https://huggingface.co/api/models?author=meta-llama&limit=100",), (), r"meta-llama/[\w.-]+"),
    "azure": Profile(("learn.microsoft.com",), ("https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule",), ("https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule","https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models"), r"[\w.-]+"),
    "bedrock": Profile(("docs.aws.amazon.com",), ("https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html", "https://docs.aws.amazon.com/bedrock/latest/userguide/models.html"), ("https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle.html",), r"[\w-]+\.[\w.:-]+"),
    "cohere": Profile(("docs.cohere.com",), ("https://docs.cohere.com/docs/models",), ("https://docs.cohere.com/docs/deprecations",), r"(?:command|embed|rerank|aya|c4ai)[\w.-]*"),
    "alibaba": Profile(("docs.modelstudio.console.alibabacloud.com","www.alibabacloud.com"), ("https://docs.modelstudio.console.alibabacloud.com/en/model-studio/models",), ("https://www.alibabacloud.com/help/en/model-studio/product-announcements",), r"(?:qwen|qwq|qvq|wan|deepseek|glm|kimi|Moonshot)[\w.-]*"),
    "huggingface": Profile(("huggingface.co",), ("https://huggingface.co/api/models?limit=100",), (), r"[\w.-]+/[\w.-]+"),
    "ollama": Profile(("ollama.com","www.ollama.com"), ("https://ollama.com/library",), (), r"[\w.:-]+", r"/library/([\w.:-]+)$"),
    "together": Profile(("docs.together.ai","docs.together.xyz"), ("https://docs.together.ai/docs/serverless/models",), ("https://docs.together.ai/docs/deprecations",), r"[\w.-]+/[\w.:-]+"),
    "fireworks": Profile(("docs.fireworks.ai","fireworks.ai","app.fireworks.ai"), ("https://docs.fireworks.ai/guides/recommended-models",), (), r"accounts/[\w.-]+/models/[\w.-]+",r"/models/([\w.-]+/[\w.-]+)$"),
    "stability": Profile(("platform.stability.ai","docs.stability.ai","huggingface.co"), ("https://docs.stability.ai/api-reference","https://huggingface.co/api/models?author=stabilityai&limit=100"), (), r"(?:stabilityai/[\w.-]+|(?:stable|sd3|sdxl|stable-diffusion)[\w.-]*)"),
    "elevenlabs": Profile(("elevenlabs.io","www.elevenlabs.io"), ("https://elevenlabs.io/docs/overview/models/",), (), r"(?:eleven_|music_|scribe_)[\w.-]+"),
    "replicate": Profile(("replicate.com","www.replicate.com"), ("https://replicate.com/collections/official",), (), r"[\w.-]+/[\w.-]+", r"/([\w.-]+/[\w.-]+)$"),
    "perplexity": Profile(("docs.perplexity.ai",), ("https://docs.perplexity.ai/docs/agent-api/models",), (), r"(?:sonar[\w.-]*|[\w.-]+/[\w.:-]+)"),
}
# Old URLs are intentionally exercised by validation, not silently followed.
REDIRECT_PROBES = {
    "openai": "https://platform.openai.com/docs/models",
    "google": "https://ai.google.dev/gemini-api/docs/models",
    "xai": "https://docs.x.ai/docs/models",
}
ALIASES = {"microsoft":"azure","amazon":"bedrock","aws":"bedrock","qwen":"alibaba","hf":"huggingface"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def safe_url(url, hosts):
    p = urlsplit(url)
    if (p.scheme != "https" or p.hostname not in hosts or p.port not in (None,443)
            or p.username is not None or p.password is not None or p.fragment
            or any(c.isspace() or ord(c)<32 for c in url) or "\\" in url):
        raise ValueError("URL outside HTTPS provider allowlist: " + url)
    return url

@dataclass
class Source:
    requested: str
    final: str
    redirects: list
    body: str
    content_type: str
    digest: str

class PublicFetcher:
    def __init__(self, opener=None, timeout=12):
        self.opener = opener or build_opener(NoRedirect())
        self.timeout = timeout
        self.robots = {}

    def _get(self, url):
        return self.opener.open(Request(url, headers={"User-Agent": AGENT, "Accept":"text/html, text/markdown, application/json, text/plain"}), timeout=self.timeout)

    def _robots_allowed(self, url, hosts):
        p = urlsplit(url)
        origin = p.scheme + "://" + p.netloc
        if origin not in self.robots:
            # Fail closed on network errors, forbidden or ambiguous robots redirects.
            rp = RobotFileParser(origin+"/robots.txt")
            try:
                with self._get(safe_url(rp.url, hosts)) as response:
                    raw = response.read(1_000_001)
                if len(raw)>1_000_000:
                    raise ValueError("robots.txt exceeds limit")
                rp.parse(raw.decode("utf-8",errors="replace").splitlines())
            except HTTPError as exc:
                code = exc.code
                exc.close()
                if code in (404,410):
                    rp.parse(["User-agent: *","Disallow:"])
                else:
                    raise ValueError("robots.txt unavailable: HTTP "+str(code)) from exc
            self.robots[origin] = rp
        if not self.robots[origin].can_fetch(AGENT,url):
            raise ValueError("robots.txt disallows "+url)

    def fetch(self, provider, url):
        hosts = PROVIDERS[provider].hosts
        requested = url
        chain = []
        for _ in range(MAX_REDIRECTS+1):
            safe_url(url,hosts)
            self._robots_allowed(url,hosts)
            try:
                with self._get(url) as response:
                    raw = response.read(MAX_BYTES+1)
                    content_type = response.headers.get("Content-Type","").split(";")[0].lower()
                    if response.geturl() != url:
                        raise ValueError("Unexpected implicit redirect")
                if len(raw)>MAX_BYTES:
                    raise ValueError("Source exceeds size limit")
                if content_type not in ("text/html","text/plain","text/markdown","application/json","application/xhtml+xml"):
                    raise ValueError("Unsupported content type: "+content_type)
                return Source(requested,url,chain,raw.decode("utf-8",errors="replace"),content_type,hashlib.sha256(raw).hexdigest())
            except HTTPError as exc:
                code, location = exc.code, exc.headers.get("Location")
                exc.close()
                if code not in (301,302,303,307,308) or not location:
                    raise ValueError("HTTP "+str(code)+" for "+url) from exc
                dest = safe_url(urljoin(url,location),hosts)
                if dest in [requested]+chain:
                    raise ValueError("Redirect loop")
                chain.append(dest)
                url = dest
        raise ValueError("Too many redirects")

def norm(text):
    return " ".join(text.split())

class Document(HTMLParser):
    """Capture structured rows with their section; ignore navigation and scripts."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables=[]
        self.codes=[]
        self.links=[]
        self.lines=[]
        self.section=""
        self.hidden=[]
        self.tag=None
        self.buf=[]
        self.row=None
        self.table=None
        self.href=None
        self.code=None

    def handle_starttag(self, tag, attrs):
        if tag in ("script","style","nav","footer","aside","header"):
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag in ("div","br","span") and self.tag in ("td","th"):
            self.buf.append(" ")
        if tag=="table":
            self.table=[]
        elif tag=="tr":
            self.row=[]
        elif tag in ("td","th","h1","h2","h3","h4","h5","p","li"):
            if tag in ("p","li") and self.row is not None:
                return
            self.tag=tag
            self.buf=[]
        elif tag=="code":
            self.code=[]
            if self.tag in ("td","th"):
                self.buf.append("`")
        elif tag=="a":
            self.href=dict(attrs).get("href","")

    def handle_data(self, data):
        if self.hidden:
            return
        if self.tag:
            self.buf.append(data)
        if self.code is not None:
            self.code.append(data)

    def handle_endtag(self, tag):
        if self.hidden:
            if tag==self.hidden[-1]:
                self.hidden.pop()
            return
        if tag in ("div","br","span") and self.tag in ("td","th"):
            self.buf.append(" ")
        if tag=="code" and self.code is not None:
            self.codes.append((self.section,norm(" ".join(self.code))))
            self.code=None
            if self.tag in ("td","th"):
                self.buf.append("`")
        if tag=="a" and self.href is not None:
            self.links.append(self.href)
            self.href=None
        if tag==self.tag:
            value=norm("".join(self.buf))
            if tag.startswith("h"):
                self.section=value
            elif tag in ("td","th") and self.row is not None:
                self.row.append(value)
            else:
                self.lines.append((self.section,value))
            self.tag=None
        if tag=="tr" and self.row is not None and self.table is not None:
            self.table.append((self.section,self.row))
            self.row=None
        if tag=="table" and self.table is not None:
            if self.table:
                self.tables.append(self.table)
            self.table=None

def document(source):
    d=Document()
    if source.content_type in ("text/markdown","text/plain"):
        table=[]
        html_table=None
        for line in source.body.splitlines():
            if html_table is not None:
                html_table.append(line)
                if "</table>" in line:
                    sub=Document()
                    sub.section=d.section
                    sub.feed("\n".join(html_table))
                    d.tables.extend(sub.tables)
                    d.codes.extend(sub.codes)
                    html_table=None
                continue
            if line.strip().startswith("<table"):
                html_table=[line]
                continue
            if line.startswith("#"):
                d.section=re.sub(r"\s*\{#[^}]+\}\s*$","",line.lstrip("# ").strip())
            if "|" in line and line.strip().startswith("|"):
                cells=[norm(c) for c in line.strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?",c) for c in cells):
                    table.append((d.section,cells))
            else:
                if table:
                    d.tables.append(table)
                    table=[]
                d.lines.append((d.section,line.strip()))
            d.codes.extend((d.section,c) for c in re.findall(r"`([^`\n]+)`",line))
            d.links.extend(re.findall(r"\]\(([^)]+)\)",line))
        if table:
            d.tables.append(table)
    else:
        d.feed(source.body)
        d.close()
    return d

def ids(provider, value):
    profile=PROVIDERS[provider]
    # Full tokens only; never identify substrings or wildcard model families.
    candidates=re.findall(r"[A-Za-z0-9][A-Za-z0-9_.:/-]*",value.replace("`",""))
    return [c for c in candidates if re.fullmatch(profile.pattern,c) and
            c.lower() not in ("model","models","active","legacy","deprecated","retired","shutdown","none","the","api")
            and not c.endswith((".",":","/")) and len(c)<=180]

def exact_ids(provider, value):
    # Accept explicit code spans or cells containing only comma-separated IDs.
    marked=re.findall(r"`([^`]+)`",value)
    parts=marked or re.split(r"[,;\n、]",value)
    out=[]
    for part in parts:
        part=part.strip().strip("`")
        if re.fullmatch(PROVIDERS[provider].pattern,part) and part in ids(provider,part):
            out.append(part)
    return out

def parse_date(text):
    # Only complete dates; no guessing month-only, footnote ranges or timezone.
    m=re.search(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)",text)
    if m:
        try:
            return date.fromisoformat(m.group()).isoformat()
        except ValueError:
            return None
    m=re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})\s*",text)
    if m:
        try:
            month,day,year=map(int,m.groups())
            return date(year+2000 if year<100 else year,month,day).isoformat()
        except ValueError:
            return None
    m=re.search(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b",text,re.I)
    if m:
        for fmt in ("%b %d %Y","%B %d %Y"):
            try:
                return datetime.strptime(m.group().replace(",",""),fmt).date().isoformat()
            except ValueError:
                pass
    return None

@dataclass(frozen=True)
class Evidence:
    provider: str
    model: str
    status: str
    source: str
    evidence: str
    retirement_date: str = None
    replacement: str = None
    scope: str = "public documentation"
    digest: str = ""

MODEL_HEADERS = {"model","models","model id","model ids","model name","affected model","affected models","deprecated model","deprecated models","retired model","retired models","model identifier","model string","api model id","model(s)","model id(s)","api model name","api model string","model string for api","affected model or feature"}
DATE_HEADERS = {"shutdown date","retirement date","deprecation date","eol date","end of life date","end-of-life date","removal date","date of retirement","earliest shutdown date","shutdown","retirement","scheduled shutdown","end of life","removal date","deprecation date"}
STATUS_HEADERS = {"status","lifecycle","lifecycle stage","model status","model lifecycle","state","current state"}
REPLACEMENT_HEADERS = {"recommended replacement","replacement","recommended alternative","replacement model","alternative","recommended model","recommended replacements","replacement models","recommended replacement model id","recommended replacement model","recommended upgrade","listed replacement","suggested replacement"}
# A section alone is only authoritative where the lifecycle documentation
# explicitly defines its meaning; a generic 'past' date is not enough.
RETIRED_SECTIONS = {
    "openai": {"past deprecations"},
    "google": {"deprecated models","already-shutdown models","shutdown models"},
    "anthropic": {"retired models"},
    "azure": {"retired models","retired microsoft foundry models"},
}
DEPRECATED_SECTIONS = {
    "openai":{"upcoming deprecations"},
    "google":{"upcoming shutdowns","upcoming deprecations","models scheduled for shutdown"},
    "anthropic":{"deprecated models"},
    "together":{"scheduled deprecations","upcoming deprecations"},
    "groq":{"scheduled deprecations","upcoming deprecations"},
    "cohere":{"deprecated models"},
}

def extract(provider, source, lifecycle=False):
    def ev(model,status,evidence,retirement=None,replacement=None,scope="public documentation"):
        return Evidence(provider,model,status,source.final,evidence[:2500],retirement,replacement,scope,source.digest)
    results=[]
    if source.content_type=="application/json":
        data=json.loads(source.body)
        if provider=="openrouter":
            rows=data.get("data",[]) if isinstance(data,dict) else []
        elif provider in ("huggingface","meta","stability"):
            rows=data if isinstance(data,list) else []
        else:
            rows=[]
        for row in rows:
            if not isinstance(row,dict):
                continue
            model=row.get("id") or row.get("modelId")
            if isinstance(model,str) and model in exact_ids(provider,model):
                results.append(ev(model,"DISCOVERED",json.dumps({"id":model}),scope="public catalog entry; not inference availability"))
        return results
    d=document(source)
    for table in d.tables:
        if not table:
            continue
        section,head=table[0]
        headers=[norm(h).lower().replace("`","") for h in head]
        def col(names):
            return next((i for i,h in enumerate(headers) if h in names),None)
        mi,si,di,ri,vi=col(MODEL_HEADERS),col(STATUS_HEADERS),col(DATE_HEADERS-{"deprecation date"}),col(REPLACEMENT_HEADERS),col({"version","model version"})
        if provider=="mistral" and "api" in headers:
            mi=headers.index("api")
        if provider=="together":
            mi=col({"api model string","model string for api"}) if col({"api model string","model string for api"}) is not None else mi
        # DeepSeek pricing has models in a horizontal row.
        if provider=="deepseek" and headers and headers[0]=="model":
            for value in head[1:]:
                for model in exact_ids(provider,re.sub(r"\(\d+\)$","",value)):
                    results.append(ev(model,"DISCOVERED"," | ".join(head)))
        if mi is None:
            continue
        for sec,row in table[1:]:
            if len(row)!=len(headers):
                continue
            model_cell=row[mi]
            if provider=="xai":
                model_cell=re.sub(r"\s*\([<≥].*?prompt tokens\)$","",model_cell)
            models=exact_ids(provider,model_cell)
            if provider=="openai" and headers[mi]=="affected model or feature":
                residual=re.sub(r"<[^>]+>","",row[mi])
                residual=re.sub(r"`[^`]+`","",residual)
                if residual.strip(" ,;"):
                    models=[]
            if provider=="groq" and not lifecycle and not models:
                # Groq cells contain human-readable name followed by API ID.
                models=[x for x in ids(provider,row[mi]) if x==row[mi].split()[-1]] if row[mi].split() else []
            if provider=="mistral" and headers[mi]=="api":
                models=[x for x in ids(provider,row[mi]) if not x.endswith("-latest")]
            for model in models:
                # Azure retirement applies to versions, not every deployment
                # of a model family. Never merge variant-specific statuses.
                scope="public documentation"
                if provider=="azure":
                    version=row[vi].strip("`") if vi is not None else ""
                    if not re.fullmatch(r"[\w.-]+",version):
                        continue
                    model += "@"+version
                    scope="Azure model version; deployment/region exceptions may apply"
                elif provider=="bedrock":
                    scope="Bedrock model; region and deployment restrictions may apply"
                elif provider=="groq":
                    scope="Groq public tier; enterprise exceptions may apply"
                elif provider=="together":
                    scope="Together serverless inference; dedicated endpoints may differ"
                elif provider=="anthropic":
                    scope="Anthropic-operated API; hosted third parties may differ"
                elif provider=="google":
                    scope="Gemini API; dates are earliest possible; alias redirects may remain"
                status="DISCOVERED"
                row_evidence=""
                raw_status=row[si].lower().strip() if si is not None else ""
                sec=sec.lower().strip()
                if provider=="google" and ri is not None and re.search(r"(?:automatically rout|not shutting down)",row[ri],re.I):
                    status="REDIRECTED"
                elif provider=="azure" and "/retired-models" in source.final:
                    status="RETIRED"
                elif provider=="mistral" and sec=="deprecated & retired models":
                    status="DEPRECATED" if di is not None and parse_date(row[di]) else "LEGACY"
                elif raw_status in ("retired","shutdown","shut down","end-of-life","end of life","eol","decommissioned"):
                    status="RETIRED"
                elif raw_status in ("deprecated","scheduled for retirement","scheduled for shutdown"):
                    status="DEPRECATED"
                elif raw_status=="legacy":
                    status="LEGACY"
                elif raw_status=="active":
                    status="ACTIVE"
                elif lifecycle and sec in RETIRED_SECTIONS.get(provider,set()):
                    explicit_day=parse_date(row[di]) if di is not None else None
                    status="RETIRED" if explicit_day and explicit_day<=datetime.now(timezone.utc).date().isoformat() else "SCHEDULED" if explicit_day else "DEPRECATED"
                elif lifecycle and sec in DEPRECATED_SECTIONS.get(provider,set()):
                    status="DEPRECATED"
                elif lifecycle and headers[mi] in {"deprecated model","deprecated models"}:
                    status="DEPRECATED"
                    # Anthropic explicitly states actual retirements near each
                    # table. Bind only an unambiguous matching full date in the
                    # same section, never an unrelated prose sentence.
                    if provider=="anthropic" and di is not None:
                        day_in_row=parse_date(row[di])
                        for paragraph_section, paragraph in d.lines:
                            if (paragraph_section.lower().strip()==sec and
                                re.fullmatch(r"(?:This model was|These models were) retired .+\.",paragraph) and
                                day_in_row and parse_date(paragraph)==day_in_row):
                                status="RETIRED"
                                row_evidence=paragraph
                                break
                elif lifecycle and di is not None:
                    # A planned date alone is not confirmation of shutdown.
                    status="SCHEDULED" if parse_date(row[di]) else "DISCOVERED"
                day=parse_date(row[di]) if di is not None and headers[di]!="deprecation date" else None
                if status=="REDIRECTED":
                    day=None
                replacement=row[ri] if ri is not None and row[ri] not in ("","—","-") else None
                results.append(ev(model,status," | ".join(head)+" :: "+" | ".join(row)+" [section: "+sec+"] "+row_evidence,day,replacement,scope))
    if provider=="deepseek":
        # A retired underlying model may still be an accepted routing alias.
        for section,line in d.lines:
            match=re.search(r"legacy names? (.+?) (?:are|is) still accepted, but the corresponding models? (?:have|has) been retired, (?:their|its) requests are served by the ([\w.-]+) model",line,re.I)
            if match:
                for model in ids(provider,match.group(1)):
                    results.append(ev(model,"REDIRECTED",match.group(),replacement=match.group(2),scope="Accepted API alias; underlying model retired"))
    if provider=="xai":
        for section,row in [r for t in d.tables for r in t[1:]]:
            if section=="Voice Pricing" and row:
                match=re.fullmatch(r".*\((grok-[\w.-]+)\)\s*[—-]\s*Deprecated",row[0])
                if match:
                    results.append(ev(match.group(1),"DEPRECATED"," | ".join(row)))
    if provider=="elevenlabs":
        for section,line in d.lines:
            if section.lower().strip()!="deprecated models":
                continue
            for match in re.finditer(r"The `?([\w.-]+)`? model is deprecated and will be removed on ([^.]+)\.",line):
                model,when=match.groups()
                if model in exact_ids(provider,model) and parse_date(when):
                    results.append(ev(model,"DEPRECATED",match.group(),parse_date(when)))
    if not lifecycle:
        for section,code in d.codes:
            # Only strict IDs and never arbitrary API snippets.
            for model in exact_ids(provider,code):
                if provider in ("azure","bedrock") or (provider in ("ollama","replicate","huggingface") and "/" not in model):
                    continue
                results.append(ev(model,"MENTIONED",section+": "+code))
        pattern=PROVIDERS[provider].links
        if pattern:
            for href in d.links:
                u=urlsplit(urljoin(source.final,href))
                if u.hostname not in PROVIDERS[provider].hosts:
                    continue
                m=re.fullmatch(pattern,u.path)
                model=("accounts/"+m.group(1).replace("/","/models/",1)) if m and provider=="fireworks" else m.group(1) if m else ""
                if model and model in exact_ids(provider,model):
                    if provider=="replicate" and model.split("/")[0] in {"docs","collections","blog","account","explore","settings","pricing","sign-in","sign-up","enterprise","playground","changelog"}:
                        continue
                    results.append(ev(model,"MENTIONED" if provider=="mistral" else "DISCOVERED","Catalog link: "+u.path,scope="Documentation slug; verify API ID" if provider=="mistral" else "public catalogue link"))
    return results

RANK={"UNVERIFIED":0,"MENTIONED":1,"DISCOVERED":2,"ACTIVE":3,"LEGACY":4,"SCHEDULED":5,"DEPRECATED":6,"RETIRED":7,"REDIRECTED":5,"CONFLICT":8}
def resolve(evidence):
    # Conflicting explicit statuses require manual review, not a guessed retirement.
    explicit={e.status for e in evidence if e.status in {"ACTIVE","RETIRED","DEPRECATED","LEGACY","SCHEDULED"}}
    dates={e.retirement_date for e in evidence if e.retirement_date}
    best=max(evidence,key=lambda e:(RANK[e.status],bool(e.retirement_date),bool(e.replacement)))
    if ("ACTIVE" in explicit and "RETIRED" in explicit) or ("RETIRED" in explicit and any(e.status=="REDIRECTED" for e in evidence)) or len(dates)>1:
        return Evidence(best.provider,best.model,"CONFLICT",best.source,"Conflicting public lifecycle evidence; inspect observations.",scope=best.scope,digest=best.digest)
    return best

def schema(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS model_master (
      provider TEXT NOT NULL, model TEXT NOT NULL, first_seen TEXT NOT NULL,
      last_checked TEXT NOT NULL, last_seen TEXT, status TEXT NOT NULL,
      source TEXT, evidence TEXT, retirement_date TEXT, replacement TEXT,
      scope TEXT, digest TEXT, PRIMARY KEY(provider, model));
    CREATE TABLE IF NOT EXISTS lifecycle_observations (
      checked_at TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL,
      status TEXT NOT NULL, source TEXT, evidence TEXT, retirement_date TEXT,
      replacement TEXT, scope TEXT, digest TEXT);
    CREATE TABLE IF NOT EXISTS source_checks (
      checked_at TEXT, provider TEXT, requested TEXT, final TEXT, redirects TEXT,
      state TEXT, error TEXT, digest TEXT, extracted INTEGER);
    """)

def run(providers, registry, database, fetcher=None, discover=True, probes=False):
    fetcher=fetcher or PublicFetcher()
    now=datetime.now(timezone.utc).isoformat()
    checks=[]
    rows=[]
    with closing(sqlite3.connect(database)) as db, db:
        schema(db)
        for provider in providers:
            profile=PROVIDERS[provider]
            found={}
            urls=dict.fromkeys(profile.catalog+profile.lifecycle+((REDIRECT_PROBES[provider],) if probes and provider in REDIRECT_PROBES else ()))
            for url in urls:
                check=dict(provider=provider,requested=url,final=None,redirects=[],state="ERROR",error=None,digest=None,extracted=0)
                try:
                    source=fetcher.fetch(provider,url)
                    check.update(final=source.final,redirects=source.redirects,digest=source.digest)
                    evidence=extract(provider,source,url in profile.lifecycle)
                    check.update(state="PARSED" if evidence else "NO_MODEL_EVIDENCE",extracted=len(evidence))
                    for e in evidence:
                        found.setdefault(e.model,[]).append(e)
                except (OSError,ValueError,TypeError,AttributeError) as exc:
                    check["error"]=str(exc)
                checks.append(check)
                db.execute("INSERT INTO source_checks VALUES (?,?,?,?,?,?,?,?,?)",(now,provider,url,check["final"],json.dumps(check["redirects"]),check["state"],check["error"],check["digest"],check["extracted"]))
            previous={r[0]:r[1:] for r in db.execute("SELECT model,status,source,evidence,retirement_date,replacement,scope,digest,last_seen FROM model_master WHERE provider=?",(provider,))}
            targets=set(registry.get(provider,[]))|set(previous)
            if discover:
                targets.update(found)
            for model in sorted(targets):
                evid=found.get(model,[])
                old=previous.get(model)
                if evid:
                    best=resolve(evid)
                else:
                    best=Evidence(provider,model,"UNVERIFIED","","No exact model evidence extracted in this run.")
                row=asdict(best)
                row.update(checked_at=now,changed=old is not None and (old[0],old[3],old[4])!=(best.status,best.retirement_date,best.replacement))
                # Keep last documented evidence in master if source is unavailable
                # or the ID disappears; the current check still reports UNVERIFIED.
                if not evid and old:
                    row["last_documented_status"]=old[0]
                    db.execute("UPDATE model_master SET last_checked=? WHERE provider=? AND model=?",(now,provider,model))
                elif (old and RANK[old[0]]>=RANK["LEGACY"] and
                        RANK[best.status]<=RANK["DISCOVERED"]):
                    row["last_documented_status"]=old[0]
                    db.execute("UPDATE model_master SET last_checked=?,last_seen=? WHERE provider=? AND model=?",(now,now,provider,model))
                else:
                    db.execute("""INSERT INTO model_master VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                      ON CONFLICT(provider,model) DO UPDATE SET last_checked=excluded.last_checked,
                      last_seen=excluded.last_seen,status=excluded.status,source=excluded.source,
                      evidence=excluded.evidence,retirement_date=excluded.retirement_date,
                      replacement=excluded.replacement,scope=excluded.scope,digest=excluded.digest""",
                      (provider,model,now,now,now if evid else None,best.status,best.source,best.evidence,best.retirement_date,best.replacement,best.scope,best.digest))
                for e in evid or [best]:
                    db.execute("INSERT INTO lifecycle_observations VALUES (?,?,?,?,?,?,?,?,?,?)",(now,provider,model,e.status,e.source,e.evidence,e.retirement_date,e.replacement,e.scope,e.digest))
                rows.append(row)
    return {"checked_at":now,"models":rows,"sources":checks}

def registry_file(path):
    if not path:
        return {}
    with open(path,encoding="utf-8") as f:
        data=json.load(f)
    if not isinstance(data,dict) or not data:
        raise ValueError("Registry must map providers to model ID arrays")
    result={}
    for provider,models in data.items():
        provider=ALIASES.get(provider,provider)
        if provider not in PROVIDERS or not isinstance(models,list) or not models or any(not isinstance(m,str) or not m.strip() for m in models):
            raise ValueError("Invalid provider or model ID array: "+provider)
        result.setdefault(provider,[]).extend(models)
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry")
    p.add_argument("--providers",nargs="+",choices=list(PROVIDERS),help="Limit to specified provider IDs (default: registry providers or all)")
    p.add_argument("--database",default="public_models.db")
    p.add_argument("--report",default="lifecycle_report.json")
    p.add_argument("--discover",action="store_true",help="Discover new models in addition to the registry/master")
    p.add_argument("--validate-sources",action="store_true",help="Also check legacy redirect URLs; print per-source results")
    p.add_argument("--csv",help="Optional model report CSV")
    a=p.parse_args(argv)
    try:
        registry=registry_file(a.registry)
        providers=a.providers or (list(registry) if registry and not a.discover else list(PROVIDERS))
        if set(registry)-set(providers):
            raise ValueError("Registry contains providers excluded by --providers")
        report=run(providers,registry,a.database,discover=a.discover or not a.registry,probes=a.validate_sources)
        with open(a.report,"w",encoding="utf-8") as f:
            json.dump(report,f,indent=2,ensure_ascii=False)
        if a.csv:
            with open(a.csv,"w",newline="",encoding="utf-8") as f:
                keys=list(Evidence.__dataclass_fields__)+["checked_at","changed","last_documented_status"]
                writer=csv.DictWriter(f,fieldnames=keys)
                writer.writeheader()
                writer.writerows({k: ("'"+v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v) for k,v in row.items()} for row in report["models"])
        for check in report["sources"]:
            print(check["provider"],check["state"],check["extracted"],check["final"] or check["requested"],check["error"] or "")
        print("Models:",len(report["models"]),"; report:",a.report)
        if any(s["state"]!="PARSED" for s in report["sources"]) or any(m["status"] in ("UNVERIFIED","CONFLICT") for m in report["models"]):
            return 2
        return 1 if any(m["status"] in ("RETIRED","DEPRECATED","SCHEDULED","REDIRECTED") for m in report["models"]) else 0
    except (OSError,ValueError,sqlite3.Error) as exc:
        p.error(str(exc))

if __name__=="__main__":
    raise SystemExit(main())
