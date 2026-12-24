# How many rooms should a hotel overbook?

**37 in 100 bookings cancel, but only 5 leave a room empty in the final week. A simple overbooking rule refilled 2,744 empty rooms when tested on a year it had not seen.**

I analysed 118,563 real bookings at a city hotel and a resort in Portugal, with arrivals from July 2015 to August 2017.

See the [full write-up](https://nabeelyusufanalytics.shop/hotels/).

![Power BI dashboard for this project](dashboard.png)

## What I'd do with it

Overbook busy nights by the share of rooms that 9 nights in 10 lost late over the last 8 weeks. In the test, that was worth about €295k after paying for guests who had to be moved, and someone had to be moved on 1 busy night in 10.

## How it works

- `clean.py` removes bookings with no guests, no nights or impossible prices, and logs each step.
- `analyze.py` works out late cancellations, sets the overbooking rule and tests it on later nights.

## How I checked it

- The rule is tested only on nights it hadn't seen.
- I tried different costs for moving a guest. At four nights' cost instead of two, the rule still gains about €273k.

## Limits

- It covers two hotels in one country.
- The gain is what the rule would have won under stated assumptions. It isn't a forecast.

## Run it yourself

1. Download [hotels.csv](https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv) into `data/`.
2. Run:

```
pip install -r requirements.txt
python clean.py data/hotels.csv data/bookings.parquet
python analyze.py data/bookings.parquet results tableau
```

## Tools

Python (pandas, numpy), Power BI and Tableau. I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Antonio, Almeida and Nunes, "Hotel booking demand datasets", *Data in Brief* (2019), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
