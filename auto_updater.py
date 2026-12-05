"""Atualizador automático do Supercopa Pixel para Windows (build PyInstaller)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from tkinter import messagebox

RELEASE_API = "https://api.github.com/repos/weslleyzinqq1/supercopa-pixel/releases/latest"
USER_AGENT = "SupercopaPixel-Updater/1"


def _version_tuple(value):
    parts = str(value).strip().lstrip("v").split(".")
    try:
        return tuple(int(part) for part in parts[:3])
    except (TypeError, ValueError):
        return (0, 0, 0)


def schedule_auto_update(root, current_version):
    """Consulta a release estável em segundo plano e oferece instalação ao jogador."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return

    def worker():
        try:
            request = urllib.request.Request(
                RELEASE_API, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
            )
            with urllib.request.urlopen(request, timeout=12) as response:
                release = json.loads(response.read().decode("utf-8"))

            latest = release.get("tag_name", "").lstrip("v")
            if not latest or _version_tuple(latest) <= _version_tuple(current_version):
                return

            assets = release.get("assets", [])
            asset = next((item for item in assets if item.get("name", "").startswith("SupercopaPixel-Windows-") and item.get("name", "").endswith(".zip")), None)
            if not asset or not asset.get("browser_download_url"):
                return

            def ask_and_install():
                if not root.winfo_exists():
                    return
                if not messagebox.askyesno(
                    "Atualização disponível",
                    f"Supercopa Pixel {latest} está disponível!\n\n"
                    "Deseja baixar e instalar agora? O jogo será fechado e reaberto automaticamente.",
                    parent=root,
                ):
                    return
                threading.Thread(target=download_and_apply, args=(asset, latest), daemon=True).start()

            def download_and_apply(selected_asset, version):
                temp_root = Path(tempfile.mkdtemp(prefix="SupercopaPixelUpdate_"))
                archive = temp_root / selected_asset["name"]
                try:
                    req = urllib.request.Request(selected_asset["browser_download_url"], headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(req, timeout=90) as response, archive.open("wb") as output:
                        while True:
                            chunk = response.read(1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)

                    expected_size = int(selected_asset.get("size") or 0)
                    if expected_size and archive.stat().st_size != expected_size:
                        raise RuntimeError("O download ficou incompleto. Tente novamente.")
                    digest = selected_asset.get("digest") or ""
                    if digest.startswith("sha256:"):
                        actual = hashlib.sha256(archive.read_bytes()).hexdigest()
                        if actual.lower() != digest.split(":", 1)[1].lower():
                            raise RuntimeError("A verificação de integridade da atualização falhou.")

                    install_dir = Path(sys.executable).resolve().parent
                    exe = install_dir / "SupercopaPixel.exe"
                    if not exe.exists():
                        raise RuntimeError("Não encontrei SupercopaPixel.exe na pasta de instalação.")

                    ps1 = temp_root / "aplicar_atualizacao.ps1"
                    log = temp_root / "atualizacao.log"
                    script = r"""
param([string]$Archive,[string]$Target,[string]$Exe,[int]$ParentPid,[string]$Log)
$ErrorActionPreference = 'Stop'
try {
  while (Get-Process -Id $ParentPid -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 500 }
  $stage = Join-Path $env:TEMP ('SupercopaPixelStage_' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Path $stage | Out-Null
  Expand-Archive -LiteralPath $Archive -DestinationPath $stage -Force
  if (-not (Test-Path (Join-Path $stage 'SupercopaPixel.exe'))) {
    throw 'O pacote não contém SupercopaPixel.exe na raiz.'
  }
  Copy-Item -Path (Join-Path $stage '*') -Destination $Target -Recurse -Force
  Remove-Item $stage -Recurse -Force
  Start-Process -FilePath $Exe -WorkingDirectory $Target
  Remove-Item (Split-Path $Archive -Parent) -Recurse -Force -ErrorAction SilentlyContinue
} catch {
  $_ | Out-String | Set-Content -LiteralPath $Log -Encoding UTF8
}
"""
                    ps1.write_text(script, encoding="utf-8")
                    subprocess.Popen(
                        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                         "-File", str(ps1), "-Archive", str(archive), "-Target", str(install_dir),
                         "-Exe", str(exe), "-ParentPid", str(os.getpid()), "-Log", str(log)],
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        close_fds=True,
                    )
                    root.after(0, root.destroy)
                except Exception as exc:
                    try:
                        root.after(0, lambda error=str(exc): messagebox.showerror(
                            "Falha na atualização", f"Não foi possível instalar a versão {version}.\n\n{error}", parent=root
                        ))
                    except Exception:
                        pass

            root.after(0, ask_and_install)
        except Exception:
            # Falha de rede ou ausência de release não impede o jogo de iniciar.
            return

    threading.Thread(target=worker, daemon=True).start()
