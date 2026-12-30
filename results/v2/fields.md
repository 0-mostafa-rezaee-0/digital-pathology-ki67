# Whole area or hotspot?

Made by `python experiments/fields_study.py` from Test A. One field is a region of up to 16 tiles, about 0.5 mm wide.

| Tissue | Counted by | Fields | Nuclei | Whole area (95% interval) | Interval if cells were independent | Hotspot | Hotspot by luck alone |
|---|---|---|---|---|---|---|---|
| Bladder | truth | 10 | 10,338 | 18.3% (13.6 to 25.5) | 17.6 to 19.0 | 38.7% in Bladder_48000_78000 | 20.4% |
| Bladder | v1 | 10 | 11,167 | 20.1% (14.4 to 27.4) | 19.3 to 20.8 | 37.8% in Bladder_38000_38000 | 22.0% |
| Bladder | instanseg | 10 | 8,828 | 21.2% (14.6 to 30.3) | 20.4 to 22.1 | 41.5% in Bladder_38000_38000 | 23.6% |
| Bladder | net | 10 | 11,487 | 26.2% (18.3 to 37.9) | 25.5 to 27.1 | 54.0% in Bladder_48000_78000 | 28.4% |
| Lung | truth | 37 | 30,731 | 16.2% (14.4 to 18.2) | 15.8 to 16.6 | 46.3% in Lung_28000_20000 | 19.0% |
| Lung | v1 | 37 | 39,230 | 18.8% (16.7 to 21.1) | 18.5 to 19.2 | 31.2% in Lung_34000_32000 | 21.5% |
| Lung | instanseg | 37 | 26,453 | 21.8% (19.8 to 23.9) | 21.3 to 22.3 | 33.5% in Lung_34000_32000 | 25.2% |
| Lung | net | 37 | 38,634 | 23.1% (21.0 to 25.3) | 22.7 to 23.5 | 36.3% in Lung_34000_32000 | 26.0% |

## If a reader looks at only a few random fields

95% range of the index they would report, from the annotation:

| Tissue | 1 field | 3 fields | 5 fields | 10 fields |
|---|---|---|---|---|
| Bladder | 6.6 to 38.7 | 11.2 to 30.6 | 13.4 to 26.5 | - |
| Lung | 7.1 to 46.3 | 10.5 to 26.0 | 11.9 to 22.5 | 13.2 to 19.8 |
