"""T5 : recherche seule, sans modèle de langage.

    python scripts\\t5_recherche.py "ma question" [TP7]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.retrieve import Retriever  # noqa: E402

if len(sys.argv) < 2:
    sys.exit('usage : python scripts\\t5_recherche.py "ma question" [TP7]')

question = sys.argv[1]
tp = sys.argv[2] if len(sys.argv) > 2 else None
hits = Retriever().search(question, k=4, tp=tp)

print(f"question : {question}" + (f"  (filtre {tp.upper()})" if tp else ""))
if not hits:
    print("  aucun passage : index vide, ou aucun document pour ce filtre")
for h in hits:
    apercu = " ".join(h.texte.split())[:90]
    print(f"  {h.score:.2f}  {h.source} | {h.section}\n        {apercu}")
