test:
	python3 -m unittest discover tests -v

prepare:
	python3 -m src.dumbmemory.run prepare

judge:
	python3 -m src.dumbmemory.run validate-judge --provider real --n 100

seal:
	python3 -m src.dumbmemory.run seal

final:
	python3 -m src.dumbmemory.run run lastk --split final --workers 8
	python3 -m src.dumbmemory.run run grep --split final --workers 8
	python3 -m src.dumbmemory.run run fts5 --split final --workers 8
	python3 -m src.dumbmemory.run run vec  --split final --workers 6
	python3 -m src.dumbmemory.run run fullctx --split final --workers 4

report:
	python3 -m src.dumbmemory.run report

paper:
	python3 paper/make_paper_pdf.py

.PHONY: test prepare judge seal final report paper
