"""Fontes de dados do Lampião."""

import subprocess

# No Windows, sem console (pythonw no Agendador) cada git/powershell abriria uma janela de console nova:
# lento e visível. Nos demais sistemas a constante não existe e vale 0.
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
