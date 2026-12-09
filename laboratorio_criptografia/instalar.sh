#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

if [[ $# -gt 1 || (${1:-} != "" && ${1:-} != "--offline") ]]; then
    echo "Uso: ./instalar.sh [--offline]" >&2
    exit 2
fi
lab_python="${LAB_PYTHON:-python3}"
if ! command -v "$lab_python" >/dev/null; then
    echo "Instale Python 3.10 ou superior antes de continuar." >&2
    exit 1
fi
if ! "$lab_python" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
    echo "É necessário Python 3.10 ou superior." >&2
    exit 1
fi
if ! "$lab_python" -c 'import tkinter; assert tkinter.Tcl().eval("info patchlevel")'; then
    echo "No Linux Mint, instale Tk e venv com: sudo apt install python3-tk python3-venv" >&2
    exit 1
fi
if ! "$lab_python" -m venv .venv; then
    echo "Falha ao criar .venv. No Linux Mint: sudo apt install python3-tk python3-venv" >&2
    exit 1
fi
if .venv/bin/python -m pip --disable-pip-version-check install --no-index --find-links wheelhouse -r requirements.txt; then
    :
elif [[ ${1:-} == "--offline" ]]; then
    echo "O wheelhouse não cobre este ambiente. Consulte README.md." >&2
    exit 1
else
    echo "Sem wheels locais compatíveis. Instalando dependências pelo índice Python…"
    .venv/bin/python -m pip --disable-pip-version-check install -r requirements.txt
fi
.venv/bin/python -c 'import tkinter, PIL, cryptography; print("Tk, Pillow e cryptography disponíveis.")'
echo "Instalação concluída. Abra a janela com ./executar.sh."
