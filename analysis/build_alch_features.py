# -*- coding: utf-8 -*-
"""Признаки 30 растений алхимического травника (аннотации Ponzi, BNF Lat.17848) -> нашу схему."""
import json, os
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
# (name, flower_color, leaf_shape, root_type)  None = нет данных
R=[
("Antolla_minor","yellow",None,None),
("Bortines","yellow",None,"bulb"),
("Torogas","white",None,None),
("Nigras","yellow",None,"bulb"),
("Stellaria","red",None,"tuber"),
("Bonifatia",None,"simple_broad","rhizome_segmented"),
("Betonega","red","simple_broad",None),
("Instanutia","red",None,"rhizome_segmented"),  # красные ягоды ~ red
("Canalaritas","white","palmate_lobed","forked"),
("Rena",None,"palmate_lobed",None),
("Triacho","white","simple_broad",None),
("Bososilles",None,None,"tuber"),
("Angalles",None,"simple_broad","bulb"),
("Toros","white",None,None),
("Grantia","red","simple_broad","tuber"),
("Tortorollis","red",None,None),
("Lingua_cornena",None,None,None),
("Trifolio",None,"palmate_lobed",None),
("Ariola","red","simple_broad",None),
("Superna",None,None,None),
("Faba_inversa","red",None,None),   # purple bell -> red-ish
("Paris",None,"whorled",None),      # мутовка 4 листьев
("Ciloga","red","linear",None),
("Antollas",None,"palmate_lobed",None),
("Antolla_lupanas","yellow","palmate_lobed",None),
("Cofflesanas",None,None,None),
("Cancealis",None,None,None),
("Toffanas","white","palmate_lobed","rhizome_segmented"),
("Brancha_lupina","yellow","palmate_lobed",None),
("Salsifica",None,"linear",None),
]
out=[{"name":n,"flower_color":fc,"flower_shape":None,"leaf_shape":ls,"root_type":rt} for n,fc,ls,rt in R]
json.dump(out,open(os.path.join(BASE,"analysis","alch_features.json"),"w",encoding='utf-8'),ensure_ascii=False,indent=0)
print(f"Записано {len(out)} растений с признаками (многие частичны)")
