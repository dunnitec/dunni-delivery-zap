"""Gera um HTML único por layout, para mandar por WhatsApp (sem pasta, sem servidor).

1. Junta no próprio arquivo o base.css, o dados.js e o motor.js.
2. Abre o arquivo num Chrome sem janela (--dump-dom) e guarda a página já desenhada.
   Assim ela aparece mesmo onde o JavaScript não roda (ex.: pré-visualização do iPhone);
   onde roda, o script desenha tudo de novo e a página fica interativa.

Uso: python prototipos/gerar_compartilhar.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "compartilhar"
LAYOUTS = [
    ("layout-1-loja.html", "Dunni-Delivery-Layout-1-Loja.html"),
    ("layout-2-vitrine.html", "Dunni-Delivery-Layout-2-Vitrine.html"),
    ("layout-3-rapido.html", "Dunni-Delivery-Layout-3-Cardapio-rapido.html"),
]
CHROMES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chrome",
]


def browser():
    for c in CHROMES:
        if Path(c).exists() or shutil.which(c):
            return c
    sys.exit("Chrome ou Edge não encontrado.")


def inline(html):
    read = lambda name: (HERE / name).read_text(encoding="utf-8")  # noqa: E731
    html = html.replace('<link rel="stylesheet" href="base.css">', "<style>\n" + read("base.css") + "\n</style>")
    for js in ("dados.js", "motor.js"):
        html = html.replace(f'<script src="{js}"></script>', "<script>\n" + read(js).replace("</script", "<\\/script") + "\n</script>")
    assert 'src="' not in re.sub(r'<img[^>]*>', "", html) or "googleapis" in html
    return html


def main():
    OUT.mkdir(exist_ok=True)
    exe = browser()
    with tempfile.TemporaryDirectory() as tmp:
        for src, dst in LAYOUTS:
            page = inline((HERE / src).read_text(encoding="utf-8"))
            tmp_file = Path(tmp) / dst
            tmp_file.write_text(page, encoding="utf-8")
            res = subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--window-size=1280,900",
                                  "--virtual-time-budget=4000", f"--user-data-dir={Path(tmp) / 'perfil'}", "--dump-dom",
                                  tmp_file.as_uri()], capture_output=True, timeout=120)
            dom = res.stdout.decode("utf-8")
            if "<body" not in dom:
                sys.exit(f"Falha ao desenhar {src}: {res.stderr.decode('utf-8', 'replace')[-400:]}")
            # o texto da página não pode duplicar quando o script desenha de novo: ele usa innerHTML (substitui)
            (OUT / dst).write_text("<!doctype html>\n" + dom, encoding="utf-8")
            print(f"{dst}: {len(dom) // 1024} KB")


if __name__ == "__main__":
    main()
