"""Download a DHS report PDF (<30MB), convert to layout text, delete the PDF. Usage: pdf.py SURVEYID [title-substring]"""
import os, sys, subprocess, requests
from lib import pubs, UA
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports"); os.makedirs(D, exist_ok=True)
sv = sys.argv[1]; want = sys.argv[2] if len(sys.argv) > 2 else "Final Report"
for p in pubs(sv):
    if want.lower() in p["PublicationTitle"].lower():
        size = int(p.get("PublicationSize") or 0)
        txt = os.path.join(D, f"{sv}_{os.path.basename(p['PublicationURL'])}.txt")
        if os.path.exists(txt): print(txt); break
        if size > 30e6: print("TOO BIG", size, p["PublicationURL"]); continue
        pdfdir = os.path.join(D, "dl_" + sv); os.makedirs(pdfdir, exist_ok=True)
        pdf = os.path.join(pdfdir, "r.pdf")
        r = requests.get(p["PublicationURL"], headers=UA, timeout=300); r.raise_for_status()
        open(pdf, "wb").write(r.content)
        subprocess.run(["pdftotext", "-layout", pdf, txt], check=True)
        os.remove(pdf); os.rmdir(pdfdir)
        print(txt, p["PublicationURL"]); break
