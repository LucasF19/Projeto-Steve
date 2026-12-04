"""Assistir o Steve vivendo na casa e tomando decisões sozinho.

    python mundo.py                 cérebro de verdade (precisa do Ollama rodando)
    python mundo.py --demo          cérebro de mentira, só para ver a casa funcionando
    python mundo.py --intervalo 60  segundos de pausa entre uma atividade e outra
    python mundo.py --rapido        o dia passa em 2 minutos em vez de seguir o relógio
"""
import argparse

from vida.app import main

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Assistir o Steve vivendo na casa.")
    p.add_argument("--demo", action="store_true", help="usa um cérebro de demonstração (sem Ollama)")
    p.add_argument("--intervalo", type=float, default=20.0, help="pausa entre atividades, em segundos")
    p.add_argument("--rapido", action="store_true", help="acelera o relógio da casa")
    a = p.parse_args()
    main(demo=a.demo, intervalo=a.intervalo, tempo_rapido=a.rapido)
