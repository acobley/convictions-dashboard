# Convictions by nationality: data analyser

Open **`dashboard.html`** in any browser. It is one self-contained file: the data and the chart library are built into it, so it works offline and can be emailed or shared on its own. To share the whole project, send `DataAnalyzer.zip`.

The data is the Ministry of Justice table *Conviction occasions on the Police National Computer by nationality of offender, 2020–2025* (`data/PNC-Convictions-by-Nationality-Data-2020-2025.ods`).

```sh
python3 analyze.py        # rebuild dashboard.html from the newest .ods in data/
./build-zip.sh            # rebuild, then pack everything into DataAnalyzer.zip
```

| File | What it is |
|---|---|
| `analyze.py` | Reads the `.ods` spreadsheet, puts the figures into the template and writes `dashboard.html`. It uses only the Python standard library. `python3 analyze.py --help` lists the options (`--ods`, `--out`, `--template`, `--no-inline`). |
| `dashboard.template.html` | The dashboard page. `analyze.py` writes the data into it and copies `lib/echarts.min.js` inline. |
| `lib/` | Apache ECharts 5.6.0 (Apache License 2.0), the chart library, and `world.js`, the country outlines for the map. |
| `tools/make_world.py` | Rebuilds `lib/world.js` from ECharts 4.9.0's `map/json/world.json`. You only need it if the outlines change. |
| `data/` | The source spreadsheet. When a newer edition comes out with the same layout, put it here and run `analyze.py`. |
| `build-zip.sh` | Rebuilds the dashboard and makes `DataAnalyzer.zip`. |

## What the figures are

They count **conviction occasions**, not people. One person can be counted several times, in one year or across years. Nationality is the first nationality recorded on the PNC, and it isn't checked. The source warns that the figures should not be used to work out or compare conviction rates between nationalities. Its full notes are at the bottom of the dashboard.

Small figures are hidden as **[c]**: more than 0 but fewer than 10, or hidden so that others can't be worked out from them. They make up 2,789 of the offence-group cells.

## The dashboard

- **Year:** All, or a single year. Clicking a year's bar on the main chart does the same, and clicking it again goes back to all years.
- **Suppressed [c]:** how to count the hidden cells.
  - **as 0** (the default) shows the published figures only. Figures by nationality are therefore a little low.
  - **spread total** takes each table's published total, subtracts the figures shown, and shares what is left evenly among that table's [c] cells (each one between 1 and 9). It's a rough estimate.
  - **as 9** counts each one at its largest possible value.

  A small ᶜ beside a number in a table means it includes [c] cells, and the tooltips say how many. The **Conviction occasions** tile always uses the published total.
- **Hide United Kingdom / Hide Unknown & Other:** take those rows out of the charts and tables. The summary tiles ignore these switches, so the UK, foreign and unknown figures always add up. *Unknown* means no nationality was found on the PNC. *Other* is the source's group for historical, territorial and non-standard nationalities.
- **Filters:** click a nationality, offence group or detailed offence in any chart or table to filter everything by it. A chip appears for each filter. Click the same thing again, click × on its chip, click **Clear filters**, or press **Esc** to clear them. Picking a detailed offence uses the detailed tables (B–H) instead of the offence-group table (A).
- **Summary tiles:** the published total for the offence and years selected, and how it splits into UK nationals, foreign nationals and Unknown & Other. When one year is selected, each tile compares it with the year before.
- **Conviction occasions per year:** stacked bars, split **by offence group**, **by nationality type**, or as **nationality type %**. Click a legend entry to hide or show that part.
- **Nationalities:** the 15 nationalities with the most conviction occasions in the selection, with the United Kingdom in blue and foreign nationals in orange. Untick **Include United Kingdom** to see only foreign nationalities, which are easier to compare without the UK bar. Unknown and Other aren't nationalities, so they aren't shown here. Click a bar or its name to filter the whole page by that nationality, including the Offences chart.
- **Map of nationalities:** one circle per nationality at its country's centre. The circle's area follows the number of conviction occasions for the years, offence, [c] setting and hide switches in use, so it changes with every filter. The UK is blue and foreign nationals are orange. Untick **Include United Kingdom** to compare the rest more easily. Scroll to zoom and drag to pan. Hover for the figure and its share of all occasions, and click a circle or country to filter the page by that nationality. Unknown and Other can't be placed on a map, and the note above the map says how many occasions that leaves out. The outlines are built into the page (`lib/world.js`, made by `tools/make_world.py` from the world map in Apache ECharts 4.9.0), so the map works offline.
- **Offence groups** and **Offences:** the seven offence groups, and the detailed offences with the most conviction occasions, for the selected nationality and years. Untick **Include United Kingdom** there to leave the UK out of both the Offences chart and the Detailed offences table. **Top 20** shows the 20 largest offences, and **All** shows every offence with any conviction occasions (the chart grows taller to fit them).
- **Offence mix by nationality:** for the 25 largest nationalities, the share of each one's conviction occasions that falls in each offence group. Darker means a larger share. This compares the offence mix within each nationality, not the sizes of the nationalities.
- **Nationalities line graph:** above the Nationalities table, one line per ticked nationality showing its conviction occasions each year for the offence group or offence selected, so choosing *Theft offences* shows each nationality's theft convictions over time. Tick or untick the box beside a nationality in the table, type a name into **Add a nationality…**, or click × on its chip to turn it on or off. Up to 8 can be drawn at once, and each keeps its colour while it's ticked. The United Kingdom and the five largest foreign nationalities are ticked to start with. **UK + top 5 foreign** goes back to them and **Clear** removes them all. When the United Kingdom is ticked, two dashed lines are added for comparison: **All other nationalities** (everyone except the UK, Unknown and Other included) and **All other nationalities without Unknown**. Both follow the hide switches. Hover over the graph to see each line's figure for that year and its share of all occasions that year (the published total for the offence selected, every nationality included). With the UK ticked its line dwarfs the others, so use **Log scale** (equal steps for each ×10) or **Indexed** to see the smaller nationalities' trends. **Indexed** draws each line as a percentage of its first year (first year = 100), so a small nationality's trend can be compared with a large one's.
- **Nationalities** and **Detailed offences** tables show each year, the total for the selection, the share, and the change from the first year to the last. Click a column title to sort by it: the first click puts the largest first, a second click reverses the order, and a third puts the usual order back. **Show all** lists every row. **Download CSV** saves the rows shown, with the [c] setting in use.

The page follows your system's light or dark setting.
