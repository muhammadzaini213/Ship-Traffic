# AI Usage Disclosure

| Tool | Use | Parts assisted | Human review |
|---|---|---|---|
| GitHub Copilot cloud agent | Used to generate the initial repository scaffold | Folder structure, documentation templates, initial modules, and initial notebooks | TODO_DITELAAH_DAN_DIVERIFIKASI_ANGGOTA |
| Claude Code (Anthropic) | Programming and writing assistant in the terminal | Including notebooks 04–06 and the feature functions in `src/features.py`, the labelling tool's reference panel, the full notebook builder, label consistency checks, the README, the user guide PDF, the process and rationale PDF (`docs/proses/`), the presentation deck (`docs/presentasi/`), the labeller agreement script (`scripts/kesepakatan_pelabel.py`), the draft of proposal sections 1–2 including source research (`docs/proposal.md`), the draft written report (`docs/laporan.md`), extra Colab notebook cells (Introduction, Comparative Analysis, Conclusions, confusion matrix), draft **Finding** and **Result** sentences in notebooks 01–06 based on the notebooks' output figures, and the English translation of the repository and website (TODO_LENGKAPI_DAFTAR_BAGIAN) | TODO_DITELAAH_DAN_DIVERIFIKASI_ANGGOTA |

The core Otsu (`src/otsu.py`) and CFAR (`src/cfar.py`) algorithms were written by the students. Ground truth labelling was done manually by group members; AI only helped check label consistency (for example duplicate points), and every label change was decided by the labeller. Finding sentences drafted by AI must be reread, checked against the figures/tables, and edited by members before submission.
