# ais-site-visits

Counts vessel trips to an offshore site from public ship tracking data (AIS), and checks the
counts against an official log.

The site is an ocean disposal area off New Hampshire, where tugs brought dredged material from
Portsmouth Harbor in the winter of 2021-22. The Army Corps of Engineers published a log of every
load, so there is a real answer to compare with.

```
pip install -r requirements.txt
curl -O https://coast.noaa.gov/htdata/CMSP/AISDataHandler/2022/AIS_2022_03_22.zip
python -m ais_visits AIS_2022_03_22.zip
```

```
2022-03-22 10:37 UTC    23 min  367422430
2022-03-22 17:55 UTC    24 min  368097150 + 368197440
2 trips
```

The second trip is a tug and its scow, which both transmit but should count once. Each daily
file covers the whole US and is 200 to 300 MB.

## Results

![Loads in the log and trips found in AIS, per day](data/daily_counts.png)

On the 117 days when the local AIS receiver worked all day, the log has 146 loads and the AIS
count matched 120 of them (82%). The daily count was off by 0.44 trips on average. I had set 80%
and 0.5 as the pass marks beforehand, so it passed, but not by much.

- 33 of the 179 loads were on days when the receiver was down for part of the day. Those can't be
  checked with this data.
- For six days in late February, AIS shows 14 trips and the log has none. I don't know why.
- This counts trips. It can't show where in the site, or whether, a load was released.

## How it works

`tracks.py` streams the daily files and keeps towing and dredging vessels near the site.
`trips.py` finds each stretch of time inside the site polygon, then merges repeat crossings by
the same vessel and groups vessels that arrive within an hour of each other. `compare.py`
computes the scores and draws the figure from `data/daily_counts.csv`.

Run the tests with `pytest`.

Data: [MarineCadastre AIS](https://marinecadastre.gov/accessais/), MarineCadastre ocean disposal
sites, and the log in USACE DAMOS Contribution 217, Appendix B.
