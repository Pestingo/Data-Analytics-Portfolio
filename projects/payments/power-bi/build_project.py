"""Create a source-controlled Power BI project from the synthetic CSV.

The model embeds the demonstration CSV in a Power Query expression so that
refreshing does not depend on an absolute file path, account or network.
"""
import base64
import hashlib
import json
from pathlib import Path
from textwrap import wrap

ROOT = Path(__file__).resolve().parent
NAME = "PaymentsQA"
MODEL = ROOT / f"{NAME}.SemanticModel"
REPORT = ROOT / f"{NAME}.Report"
BASE = "https://developer.microsoft.com/json-schemas/fabric/"

def schema(path):
    return BASE + path + "/schema.json"

def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def write_text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")

def q(name):
    return "'" + name.replace("'", "''") + "'" if not name.isidentifier() else name

def hid(name):
    return hashlib.sha1(name.encode()).hexdigest()[:20]

write_json(ROOT / f"{NAME}.pbip", {
    "$schema": schema("pbip/pbipProperties/1.0.0"), "version": "1.0",
    "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
    "settings": {"enableAutoRecovery": True},
})
write_json(MODEL / "definition.pbism", {
    "$schema": schema("item/semanticModel/definitionProperties/1.0.0"),
    "version": "4.2", "settings": {"qnaEnabled": False}
})
write_text(MODEL / "definition/database.tmdl", "database Unknown\n\tcompatibilityLevel: 1601\n\tcompatibilityMode: powerBI\n")
write_text(MODEL / "definition/model.tmdl", "model Model\n\tculture: en-ZA\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: en-ZA\n\nref table Payments\n")
columns = [
    ("Attempt ID","string","attempt_id",None),
    ("Attempt Date","dateTime","attempt_date","yyyy-mm-dd"),
    ("Month","string","month",None),
    ("Channel","string","channel",None),
    ("Payment Type","string","payment_type",None),
    ("Amount ZAR Cents","int64","amount_zar_cents","#,0"),
    ("Status","string","status",None),
    ("Response ms","int64","response_ms","#,0"),
    ("Failure Reason","string","failure_reason",None),
    ("Ledger Check","string","ledger_check",None),
]
measures = {
    "Payment Attempts": ("COUNTROWS(Payments)", "#,0", "All unique attempts, including pending"),
    "Successful Attempts": ('CALCULATE([Payment Attempts], KEEPFILTERS(Payments[Status] = "Successful"))', "#,0", "Successfully completed attempts"),
    "Failed Attempts": ('CALCULATE([Payment Attempts], KEEPFILTERS(Payments[Status] = "Failed"))', "#,0", "Failed attempts"),
    "Pending Attempts": ('CALCULATE([Payment Attempts], KEEPFILTERS(Payments[Status] = "Pending"))', "#,0", "Pending attempts, not failures"),
    "Success Rate": ("DIVIDE(COALESCE([Successful Attempts], 0), [Payment Attempts])", "0.00%", "Successful attempts divided by all attempts"),
    "Failure Rate": ("DIVIDE(COALESCE([Failed Attempts], 0), [Payment Attempts])", "0.00%", "Failed attempts divided by all attempts"),
    "Latency Breaches": ("CALCULATE([Payment Attempts], KEEPFILTERS(Payments[Response ms] > 2000))", "#,0", "Response times strictly above 2,000 ms"),
    "Latency Breach Rate": ("DIVIDE(COALESCE([Latency Breaches], 0), [Payment Attempts])", "0.00%", "Latency breaches divided by all attempts"),
    "Ledger Mismatches": ('COALESCE(CALCULATE([Payment Attempts], KEEPFILTERS(Payments[Status] = "Successful"), KEEPFILTERS(Payments[Ledger Check] = "Mismatch")), 0)', "#,0", "Successful attempts with mismatch"),
    "Ledger Mismatch Rate": ("DIVIDE([Ledger Mismatches], [Successful Attempts])", "0.00%", "Mismatches divided by successful attempts"),
    "Mean Response ms": ("AVERAGE(Payments[Response ms])", "#,0.0", "Arithmetic mean response time"),
    "Attempt Value ZAR": ("DIVIDE(SUM(Payments[Amount ZAR Cents]), 100)", '"R"#,0.00', "All attempted payment values, not settled revenue"),
}
lines = ["/// Independent simulated teaching dataset; no customer or employer records.", "table Payments", ""]
for n,(expression,fmt,desc) in measures.items():
    lines.extend([f"\t/// {desc}",f"\tmeasure {q(n)} = {expression}",f"\t\tformatString: {fmt}","\t\tdisplayFolder: Operations Measures",""])
for name, typ, source, fmt in columns:
    lines.extend([f"\tcolumn {q(name)}", f"\t\tdataType: {typ}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {source}"])
    if fmt: lines.append(f"\t\tformatString: {fmt}")
    lines.append("")
encoded = base64.b64encode((ROOT/"payment_attempts.csv").read_bytes()).decode("ascii")
chunks = wrap(encoded, 4096)
lines += ["\tpartition Payments = m","\t\tmode: import","\t\tsource =","\t\t\tlet","\t\t\t    EncodedCSV = Text.Combine({"]
lines += ["\t\t\t        "+json.dumps(chunk)+("," if i+1<len(chunks) else "") for i,chunk in enumerate(chunks)]
lines += ["\t\t\t    }),",
          '\t\t\t    Source = Csv.Document(Binary.FromText(EncodedCSV, BinaryEncoding.Base64), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
          '\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
          '\t\t\t    Types = Table.TransformColumnTypes(Headers, {{"attempt_id", type text}, {"attempt_date", type date}, {"channel", type text}, {"payment_type", type text}, {"amount_zar_cents", Int64.Type}, {"status", type text}, {"response_ms", Int64.Type}, {"failure_reason", type text}, {"ledger_check", type text}}, "en-ZA"),',
          '\t\t\t    Month = Table.AddColumn(Types, "month", each Date.ToText([attempt_date], "yyyy-MM", "en-US"), type text)',
          "\t\t\tin","\t\t\t    Month",""]
write_text(MODEL/"definition/tables/Payments.tmdl","\n".join(lines))

write_json(REPORT/"definition.pbir", {
    "$schema": schema("item/report/definitionProperties/2.0.0"),
    "version":"4.0","datasetReference":{"byPath":{"path":f"../{NAME}.SemanticModel"}}
})
DEF=REPORT/"definition"
write_json(DEF/"version.json", {"$schema":schema("item/report/definition/versionMetadata/1.0.0"),"version":"2.0.0"})
write_json(DEF/"report.json", {"$schema":schema("item/report/definition/report/3.0.0"),"themeCollection":{}})
page=hid("operations-overview")
write_json(DEF/"pages/pages.json",{"$schema":schema("item/report/definition/pagesMetadata/1.0.0"),"pageOrder":[page],"activePageName":page})
page_root=DEF/"pages"/page
write_json(page_root/"page.json",{"$schema":schema("item/report/definition/page/2.0.0"),"name":page,"displayName":"Payments QA | Overview","displayOption":"FitToPage","height":800,"width":1280})

def expr(value):
    if isinstance(value,bool): value = 'true' if value else 'false'
    elif isinstance(value,(int,float)): value = f"{value}D"
    else: value = "'" + value.replace("'","''") + "'"
    return {"expr":{"Literal":{"Value":value}}}

def projection(kind, name):
    return {"field":{kind:{"Expression":{"SourceRef":{"Entity":"Payments"}},"Property":name}},"queryRef":"Payments."+name,"nativeQueryRef":name}

next_z=0
def visual(name, typ, pos, query=None, objects=None, vco=None):
    global next_z
    next_z+=1000
    x,y,w,h=pos
    uid=hid(name)
    vis={"visualType":typ}
    if query: vis["query"]={"queryState":{role:{"projections":projs} for role,projs in query.items()}}
    if objects: vis["objects"]=objects
    if vco: vis["visualContainerObjects"]=vco
    write_json(page_root/"visuals"/uid/"visual.json",{"$schema":schema("item/report/definition/visualContainer/2.9.0"),"name":uid,"position":{"x":x,"y":y,"z":next_z,"width":w,"height":h,"tabOrder":next_z},"visual":vis})

def textbox(name, text, pos, size, color="#142B2E",bold=False):
    style={"fontFamily":"Segoe UI Semibold" if bold else "Segoe UI","fontSize":f"{size}px","color":color}
    obj={"general":[{"properties":{"paragraphs":[{"textRuns":[{"value":text,"textStyle":style}],"horizontalTextAlignment":"left"}]}}]}
    visual(name,"textbox",pos,objects=obj,vco={"background":[{"properties":{"show":expr(False)}}],"border":[{"properties":{"show":expr(False)}}],"padding":[{"properties":{k:expr(0) for k in ("top","bottom","left","right")}}]})

def title(t):
    return {"title":[{"properties":{"show":expr(True),"text":expr(t)}}]}
def card(n, pos):
    props={"value":[{"properties":{"fontSize":expr(29)},"selector":{"id":"default"}}],"label":[{"properties":{"fontSize":expr(12)},"selector":{"id":"default"}}]}
    visual(n,"cardVisual",pos,{"Data":[projection("Measure",n)]},props)
def slicer(field,pos):
    objects={"data":[{"properties":{"mode":expr("Dropdown")}}],"header":[{"properties":{"show":expr(True),"text":expr(field)}}]}
    visual("slicer-"+field,"slicer",pos,{"Values":[projection("Column",field)]},objects,vco={"padding":[{"properties":{key:expr(8) for key in ("top","bottom","left","right")}}]})
def chart(name,typ,cat,measure,pos):
    visual(name,typ,pos,{"Category":[projection("Column",cat)],"Y":[projection("Measure",measure)]},vco=title(name))
textbox("title","Payment Operations | Quality & Reliability",(24,10,1232,40),30,bold=True)
textbox("subtitle","Independent case study · 4,800 simulated attempts · Jan–Jun 2026 · Designed by Pester Mbhetse",(24,53,1232,29),15,"#576B6B")
slicer("Month",(24,84,391,78));slicer("Channel",(445,84,391,78));slicer("Payment Type",(865,84,391,78))
for i,n in enumerate(["Payment Attempts","Success Rate","Failure Rate","Latency Breach Rate","Ledger Mismatches"]):
    card(n,(24+i*248,174,232,116))
chart("Monthly failure rate","lineChart","Month","Failure Rate",(24,304,605,208))
chart("Failure rate by channel","clusteredBarChart","Channel","Failure Rate",(641,304,615,208))
chart("Latency breach rate by channel","clusteredColumnChart","Channel","Latency Breach Rate",(24,524,605,220))
chart("Failed attempts by reason","clusteredBarChart","Failure Reason","Failed Attempts",(641,524,615,220))
textbox("footer","Synthetic data only · Failure and latency rates use all attempts; mismatch rate uses successful attempts. Filter by month, channel or payment type.",(24,756,1232,31),13,"#576B6B")
write_json(ROOT/"PaymentsQA.theme.json",{"name":"Pestingo Operations","dataColors":["#087D79","#2F6286","#D7AB58","#A16646","#8FADB4","#537D39"],"background":"#F7F6EF","foreground":"#142B2E","tableAccent":"#087D79"})
theme_name = "PestingoOperations-" + hid("payments-theme")[:10] + ".json"
theme = json.loads((ROOT/"PaymentsQA.theme.json").read_text())
theme["name"] = theme_name
write_json(REPORT/"StaticResources/RegisteredResources"/theme_name, theme)
write_json(DEF/"report.json", {
    "$schema":schema("item/report/definition/report/3.0.0"),
    "themeCollection":{"customTheme":{"name":theme_name,"reportVersionAtImport":{"visual":"2.9.0","report":"3.0.0","page":"2.0.0"},"type":"RegisteredResources"}},
    "resourcePackages":[{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":theme_name,"path":theme_name,"type":"CustomTheme"}]}]
})
print("Created Power BI project and theme. Desktop runtime validation still required.")
