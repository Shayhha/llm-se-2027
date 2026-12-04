# `make` succeeds only when every proof is finished (Moravia, submission).
all:
	lake build
	@if grep -n "sorry" Mst/*.lean; then echo "Proofs are not finished."; exit 1; fi
	@echo "All theorems are proved."
