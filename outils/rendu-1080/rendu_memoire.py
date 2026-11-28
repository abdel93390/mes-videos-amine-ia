"""Lance rendu.py (méthode du formateur, non modifiée) en économisant la mémoire.
Usage : python3 rendu_memoire.py travail/<REF>   (mêmes entrées et sorties que amine/scripts/rendu.py)
Pourquoi : dans rendu.py, chaque calque de texte garde une VUE de l'image pleine taille (tableau float32 de 33 Mo en 1080x1920),
et jusqu'à 400 calques restent en mémoire : 13 Go. Avec le karaoké (1 400 patchs sur MYBEET), le rendu 1080 était tué sans message.
Ici, Calque garde une COPIE de la seule zone utile (quelques centaines de Ko) : même image, mémoire divisée par 50 environ."""
import sys,os,numpy as np
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
import rendu
_init=rendu.Calque.__init__
def _init_econome(self,im):
    _init(self,im)
    if getattr(self,'arr',None) is not None:self.arr=np.ascontiguousarray(self.arr).copy()
rendu.Calque.__init__=_init_econome
sys.argv=['rendu.py']+sys.argv[1:]
rendu.main()
