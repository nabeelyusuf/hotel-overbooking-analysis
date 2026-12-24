"""Step 2: every number and table the page, the Tableau workbook and the Power BI report use.
usage: python analyze.py bookings.parquet <site_data_dir> <tableau_data_dir>

Definitions (also on the page):
- cancelled: is_canceled = 1 (status Canceled or No-Show).
- late loss: a no-show, or a cancellation made 7 days or less before arrival. Rooms cancelled earlier than that are
  assumed to go back on sale in time; a room lost inside the last week usually stays empty.
- on the books a week out: every booking except those cancelled more than 7 days before arrival.
- nightly late-loss rate: for one hotel and one night, late-lost room-nights / room-nights on the books a week out.
- safe overbooking level: the 10th percentile of the nightly late-loss rate for that hotel and calendar month,
  i.e. a rate that 9 nights in 10 at least reached.
"""
import sys, os, json
import numpy as np, pandas as pd

src, site_dir, tab_dir = sys.argv[1:4]
os.makedirs(site_dir, exist_ok=True); os.makedirs(tab_dir, exist_ok=True)
df = pd.read_parquet(src)
LATE_DAYS = 7
WALK_COST_NIGHTS = 2.0          # assumption: walking a guest costs two nights at that night's rate (room elsewhere + taxi + goodwill)
MONTHS_COVERED = 26             # arrivals 1 Jul 2015 to 31 Aug 2017
PER_YEAR = 12 / MONTHS_COVERED
HOTELS = {'City Hotel': 'City hotel', 'Resort Hotel': 'Resort hotel'}
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
BANDS = [(-1, 7, '0–7 days'), (7, 30, '8–30 days'), (30, 90, '31–90 days'), (90, 180, '91–180 days'), (180, 10_000, '181+ days')]
SEGS = ['Online TA', 'Offline TA/TO', 'Groups', 'Direct', 'Corporate']
SEG_NAME = {'Online TA': 'Online travel agent', 'Offline TA/TO': 'Offline agent / tour operator', 'Groups': 'Group',
            'Direct': 'Direct', 'Corporate': 'Corporate', 'Complementary': 'Complimentary', 'Aviation': 'Aviation', 'Undefined': 'Undefined'}
COUNTRY = {'PRT': 'Portugal', 'GBR': 'United Kingdom', 'FRA': 'France', 'ESP': 'Spain', 'DEU': 'Germany', 'ITA': 'Italy',
           'IRL': 'Ireland', 'BEL': 'Belgium', 'BRA': 'Brazil', 'NLD': 'Netherlands', 'USA': 'United States', 'CHE': 'Switzerland',
           'CN': 'China', 'CHN': 'China', 'AUT': 'Austria', 'SWE': 'Sweden', 'POL': 'Poland', 'ISR': 'Israel', 'RUS': 'Russia',
           'NOR': 'Norway', 'ROU': 'Romania', 'FIN': 'Finland', 'DNK': 'Denmark', 'AUS': 'Australia', 'AGO': 'Angola',
           'LUX': 'Luxembourg', 'MAR': 'Morocco', 'TUR': 'Turkey', 'HUN': 'Hungary', 'ARG': 'Argentina', 'JPN': 'Japan',
           'CZE': 'Czechia', 'IND': 'India', 'KOR': 'South Korea', 'GRC': 'Greece', 'DZA': 'Algeria', 'SRB': 'Serbia',
           'HRV': 'Croatia', 'MEX': 'Mexico', 'EST': 'Estonia', 'IRN': 'Iran', 'LTU': 'Lithuania', 'ZAF': 'South Africa',
           'BGR': 'Bulgaria', 'NZL': 'New Zealand', 'COL': 'Colombia', 'UKR': 'Ukraine', 'MOZ': 'Mozambique', 'CHL': 'Chile',
           'SVK': 'Slovakia', 'SVN': 'Slovenia', 'THA': 'Thailand', 'LVA': 'Latvia', 'ISL': 'Iceland', 'CYP': 'Cyprus',
           'SAU': 'Saudi Arabia', 'TWN': 'Taiwan', 'ARE': 'United Arab Emirates', 'NGA': 'Nigeria', 'SGP': 'Singapore',
           'TUN': 'Tunisia', 'EGY': 'Egypt', 'PHL': 'Philippines', 'LBN': 'Lebanon', 'MYS': 'Malaysia', 'IDN': 'Indonesia',
           'CPV': 'Cape Verde', 'PER': 'Peru', 'VEN': 'Venezuela', 'URY': 'Uruguay', 'ECU': 'Ecuador', 'BLR': 'Belarus',
           'KAZ': 'Kazakhstan', 'GEO': 'Georgia', 'BIH': 'Bosnia and Herzegovina', 'MLT': 'Malta', 'JOR': 'Jordan',
           'IRQ': 'Iraq', 'CMR': 'Cameroon', 'PAK': 'Pakistan', 'QAT': 'Qatar', 'KWT': 'Kuwait', 'OMN': 'Oman', 'GIB': 'Gibraltar',
           'AZE': 'Azerbaijan', 'ALB': 'Albania', 'MKD': 'North Macedonia', 'CUB': 'Cuba', 'BGD': 'Bangladesh', 'VNM': 'Vietnam',
           'HKG': 'Hong Kong', 'MAC': 'Macao', 'ARM': 'Armenia', 'AND': 'Andorra', 'DOM': 'Dominican Republic', 'CRI': 'Costa Rica',
           'PRI': 'Puerto Rico', 'LKA': 'Sri Lanka', 'SEN': 'Senegal', 'KEN': 'Kenya', 'GNB': 'Guinea-Bissau', 'STP': 'Sao Tome and Principe',
           'MNE': 'Montenegro', 'BOL': 'Bolivia', 'PAN': 'Panama', 'TJK': 'Tajikistan', 'UZB': 'Uzbekistan', 'JEY': 'Jersey'}

def band(lt):
    for lo, hi, name in BANDS:
        if lo < lt <= hi:
            return name
df['lead_band'] = df.lead_time.map(band)
df['segment'] = df.market_segment.map(SEG_NAME)
df['hotel_s'] = df.hotel.map(HOTELS)
df['late'] = ((df.reservation_status == 'No-Show') | (df.cancel_days_before <= LATE_DAYS)).astype(int)
df['no_show'] = (df.reservation_status == 'No-Show').astype(int)
df['early_cancel'] = ((df.reservation_status == 'Canceled') & (df.cancel_days_before > LATE_DAYS)).astype(int)
df['country_name'] = df.country.map(COUNTRY).fillna(df.country)
n = len(df)
S = {}
S['bookings'] = n
S['first_arrival'], S['last_arrival'] = str(df.arrival.min().date()), str(df.arrival.max().date())
S['cancel_rate'] = float(df.is_canceled.mean())
S['cancelled'] = int(df.is_canceled.sum())
S['no_shows'] = int(df.no_show.sum())
S['no_show_rate'] = float(df.no_show.mean())
S['late_rate'] = float(df.late.mean())
S['late'] = int(df.late.sum())
S['by_hotel'] = {HOTELS[h]: dict(bookings=int(len(g)), cancel_rate=float(g.is_canceled.mean()), late_rate=float(g.late.mean()),
                                 adr=float(g.adr.mean()), no_show_rate=float(g.no_show.mean()))
                 for h, g in df.groupby('hotel')}

# ---------------------------------------------------------------- money
v = df.value
S['money'] = dict(
    booked_total=float(v.sum()), checked_out=float(v[df.reservation_status == 'Check-Out'].sum()),
    cancelled_value=float(v[df.reservation_status == 'Canceled'].sum()), no_show_value=float(v[df.no_show == 1].sum()),
    late_value=float(v[df.late == 1].sum()), early_value=float(v[df.early_cancel == 1].sum()),
    nonrefund_cancel_value=float(v[(df.is_canceled == 1) & (df.deposit_type == 'Non Refund')].sum()))
M = S['money']
M['lost_all_value'] = M['cancelled_value'] + M['no_show_value']
M['lost_all_share'] = M['lost_all_value'] / M['booked_total']
M['lost_all_per_year'] = M['lost_all_value'] * PER_YEAR
M['late_per_year'] = M['late_value'] * PER_YEAR
M['late_value_share_of_lost'] = M['late_value'] / M['lost_all_value']
by_h = df.groupby('hotel_s').apply(lambda g: pd.Series(dict(
    lost_value=g.value[g.is_canceled == 1].sum(), late_value=g.value[g.late == 1].sum(), booked=g.value.sum())), include_groups=False)
S['money_by_hotel'] = {h: {k: float(x) for k, x in r.items()} for h, r in by_h.iterrows()}

# ---------------------------------------------------------------- when cancellations happen
c = df[df.reservation_status == 'Canceled']
tbins = [(-1, 0, 'On the day'), (0, 7, '1–7 days'), (7, 30, '8–30 days'), (30, 90, '31–90 days'), (90, 180, '91–180 days'), (180, 10_000, '181+ days')]
timing = pd.DataFrame([dict(when=name, order=i, cancellations=int(((c.cancel_days_before > lo) & (c.cancel_days_before <= hi)).sum()))
                       for i, (lo, hi, name) in enumerate(tbins)])
timing['share'] = timing.cancellations / timing.cancellations.sum()
timing.to_csv(os.path.join(site_dir, 'timing.csv'), index=False)
S['cancel_median_days'] = float(c.cancel_days_before.median())
S['cancel_within_7_share'] = float((c.cancel_days_before <= LATE_DAYS).mean())

# ---------------------------------------------------------------- who cancels
def rates(g):
    return pd.Series(dict(bookings=len(g), cancel_rate=g.is_canceled.mean(), late_rate=g.late.mean()))
lead = df.groupby(['hotel_s', 'lead_band']).apply(rates, include_groups=False).reset_index()
lead['order'] = lead.lead_band.map({b[2]: i for i, b in enumerate(BANDS)})
lead.sort_values(['hotel_s', 'order']).to_csv(os.path.join(site_dir, 'lead_time.csv'), index=False)

dep = df.groupby('deposit_type').apply(rates, include_groups=False).reset_index()
dep.to_csv(os.path.join(site_dir, 'deposit_types.csv'), index=False)
nr = df[df.deposit_type == 'Non Refund']
S['nonrefund'] = dict(bookings=int(len(nr)), cancel_rate=float(nr.is_canceled.mean()),
                      portugal_share=float((nr.country == 'PRT').mean()), city_share=float((nr.hotel == 'City Hotel').mean()),
                      group_or_offline_share=float(nr.market_segment.isin(['Groups', 'Offline TA/TO']).mean()),
                      agents_all_cancelled=int((nr.groupby('agent').is_canceled.mean() == 1).sum()))
seg = df[df.market_segment.isin(SEGS)].groupby(['segment', 'deposit_type']).apply(rates, include_groups=False).reset_index()
seg.to_csv(os.path.join(site_dir, 'segments.csv'), index=False)

nd = df[df.deposit_type == 'No Deposit']
S['no_deposit'] = dict(bookings=int(len(nd)), cancel_rate=float(nd.is_canceled.mean()), cancelled=int(nd.is_canceled.sum()))
ctry = nd.groupby(['country', 'country_name']).apply(rates, include_groups=False).reset_index()
ctry = ctry[ctry.bookings >= 1000].sort_values('bookings', ascending=False)
ctry.to_csv(os.path.join(site_dir, 'countries.csv'), index=False)
uk = nd[nd.country == 'GBR']
S['uk'] = dict(bookings=int(len(uk)), cancel_rate=float(uk.is_canceled.mean()), rank_by_volume=int(list(ctry.country).index('GBR') + 1),
               late_rate=float(uk.late.mean()), share_of_foreign=float(len(uk) / (nd.country != 'PRT').sum()))
S['portugal_nd_cancel'] = float(nd[nd.country == 'PRT'].is_canceled.mean())
S['seasons'] = df.groupby(['hotel_s', 'month_num']).is_canceled.mean().unstack(0).round(4).rename(index=dict(enumerate(MON, 1))).to_dict()

# previous cancellations look predictive but leak: in 2015 every such booking was itself cancelled
pc = nd[nd.previous_cancellations >= 1]
S['prev_cancel'] = dict(bookings=int(len(pc)), cancel_rate=float(pc.is_canceled.mean()),
                        by_year={int(y): float(r) for y, r in pc.groupby(pc.arrival.dt.year).is_canceled.mean().items()},
                        n_by_year={int(y): int(r) for y, r in pc.groupby(pc.arrival.dt.year).size().items()})

# ---------------------------------------------------------------- deposit decision grid (No Deposit bookings only)
grid = nd[nd.market_segment.isin(SEGS)].groupby(['segment', 'lead_band']).apply(
    lambda g: pd.Series(dict(bookings=len(g), cancelled=int(g.is_canceled.sum()), cancel_rate=g.is_canceled.mean(),
                             late_rate=g.late.mean(), avg_value=g.value.mean())), include_groups=False).reset_index()
grid['seg_order'] = grid.segment.map({SEG_NAME[s]: i for i, s in enumerate(SEGS)})
grid['band_order'] = grid.lead_band.map({b[2]: i for i, b in enumerate(BANDS)})
grid = grid.sort_values(['seg_order', 'band_order'])
grid.to_csv(os.path.join(site_dir, 'deposit_grid.csv'), index=False)

rule = (nd.market_segment == 'Online TA') & (nd.lead_time > 90)
R = nd[rule]
S['rule'] = dict(
    text='Online travel agent bookings made more than 90 days before arrival',
    bookings=int(len(R)), share_of_nd_bookings=float(len(R) / len(nd)),
    cancel_rate=float(R.is_canceled.mean()), cancelled=int(R.is_canceled.sum()),
    share_of_nd_cancellations=float(R.is_canceled.sum() / nd.is_canceled.sum()),
    rest_cancel_rate=float(nd[~rule].is_canceled.mean()),
    cancelled_value=float(R.value[R.is_canceled == 1].sum()),
    first_night_kept=float(R.adr[R.is_canceled == 1].sum()),
    first_night_kept_per_year=float(R.adr[R.is_canceled == 1].sum() * PER_YEAR),
    stayers_asked=int((R.is_canceled == 0).sum()),
    avg_first_night=float(R.adr.mean()),
    by_year={int(y): float(r) for y, r in R.groupby(R.arrival.dt.year).is_canceled.mean().items()},
    by_hotel={HOTELS[h]: float(r) for h, r in R.groupby('hotel').is_canceled.mean().items()})
ota = nd[nd.market_segment == 'Online TA']
S['ota_by_year'] = {int(y): float(r) for y, r in ota.groupby(ota.arrival.dt.year).is_canceled.mean().items()}
S['ota_short_cancel'] = float(ota[ota.lead_time <= 7].is_canceled.mean())

# ---------------------------------------------------------------- nights: who is on the books a week out, and who goes missing
on = df[~((df.reservation_status == 'Canceled') & (df.cancel_days_before > LATE_DAYS))].copy()
rep = on.loc[on.index.repeat(on.nights), ['hotel_s', 'arrival', 'late', 'adr']].copy()
rep['night'] = rep.arrival + pd.to_timedelta(rep.groupby(level=0).cumcount(), unit='D')
nights = rep.groupby(['hotel_s', 'night']).agg(on_books=('late', 'size'), late_lost=('late', 'sum'), adr=('adr', 'mean')).reset_index()
# first two weeks lack guests who arrived before 1 Jul 2015; nights after 31 Aug 2017 lack later arrivals
nights = nights[(nights.night >= '2015-07-15') & (nights.night <= '2017-08-31')].copy()
nights['rate'] = nights.late_lost / nights.on_books
nights['month_num'] = nights.night.dt.month
nights['month'] = nights.month_num.map(dict(enumerate(MON, 1)))
nights['period'] = np.where(nights.night < '2016-09-01', 'Set the rule (Jul 2015–Aug 2016)', 'Test it (Sep 2016–Aug 2017)')

def month_table(nn):
    t = nn.groupby(['hotel_s', 'month_num']).agg(nights=('rate', 'size'), mean_rate=('rate', 'mean'), p10=('rate', lambda s: s.quantile(.1)),
                                                 p50=('rate', 'median'), p90=('rate', lambda s: s.quantile(.9)),
                                                 on_books=('on_books', 'median'), adr=('adr', 'mean')).reset_index()
    return t
mt = month_table(nights)
mt['month'] = mt.month_num.map(dict(enumerate(MON, 1)))
mt['overbook_rooms_per_100'] = (mt.p10 * 100).round(1)
mt['overbook_rooms'] = np.floor(mt.p10 * mt.on_books).astype(int)
mon_cancel = df.groupby(['hotel_s', 'month_num']).agg(cancel_rate=('is_canceled', 'mean'), bookings=('is_canceled', 'size')).reset_index()
mt = mt.merge(mon_cancel, on=['hotel_s', 'month_num'])
mt.to_csv(os.path.join(site_dir, 'monthly.csv'), index=False)
S['overbook'] = {h: dict(p10_min=float(g.p10.min()), p10_max=float(g.p10.max()), month_min=g.loc[g.p10.idxmin(), 'month'],
                         month_max=g.loc[g.p10.idxmax(), 'month'], p10_median=float(g.p10.median()),
                         mean_rate=float(nights[nights.hotel_s == h].rate.mean()), median_on_books=float(nights[nights.hotel_s == h].on_books.median()),
                         rooms_min=int(g.overbook_rooms.min()), rooms_max=int(g.overbook_rooms.max()))
                 for h, g in mt.groupby('hotel_s')}

# ---------------------------------------------------------------- backtest: decide the level before seeing the night, test on Sep 2016-Aug 2017
# Each policy sets an overbooking allowance a week before the night, using only data available by then, and is scored
# on the busier half of nights (rooms on the books at or above the hotel's median night in Jul 2015-Aug 2016), where
# the hotel is assumed full: every overbooked room is either resold (a late loss frees a room) or a walked guest.
WINDOW = 56
train = nights[nights.night < '2016-09-01']
tr = month_table(train)[['hotel_s', 'month_num', 'p10']].rename(columns={'p10': 'last_year_p10'})
busy_line = train.groupby('hotel_s').on_books.median().rename('busy_line')
S['busy_line'] = {h: float(x) for h, x in busy_line.items()}
parts = []
for h, g in nights.groupby('hotel_s'):
    g = g.set_index('night').sort_index()
    roll_p10, roll_mean = [], []
    for d in g.index:
        win = g.rate[(g.index > d - pd.Timedelta(days=WINDOW + LATE_DAYS)) & (g.index <= d - pd.Timedelta(days=LATE_DAYS))]
        roll_p10.append(win.quantile(.1) if len(win) >= 28 else np.nan); roll_mean.append(win.mean() if len(win) >= 28 else np.nan)
    g['roll_p10'], g['roll_mean'] = roll_p10, roll_mean
    parts.append(g.reset_index())
allr = pd.concat(parts)
test = allr[allr.night >= '2016-09-01'].merge(tr, on=['hotel_s', 'month_num']).merge(busy_line, on='hotel_s')
test['busy'] = test.on_books >= test.busy_line
test['headline'] = S['cancel_rate']
POLICIES = [('Rolling 9-in-10 level (last 8 weeks)', 'roll_p10'), ("Last year's 9-in-10 level for the month", 'last_year_p10'),
            ('Rolling average late loss (last 8 weeks)', 'roll_mean'), ('Headline cancellation rate (37%)', 'headline')]
bt = []
for name, col in POLICIES:
    t = test[test.busy].copy()
    t['ob'] = np.floor(t[col] * t.on_books)
    t['recovered'] = np.minimum(t.ob, t.late_lost)
    t['walked'] = np.maximum(0, t.ob - t.late_lost)
    t['rev'] = t.recovered * t.adr
    t['walk_cost'] = t.walked * t.adr * WALK_COST_NIGHTS
    for h, g in list(t.groupby('hotel_s')) + [('Both hotels', t)]:
        bt.append(dict(policy=name, hotel=h, busy_nights=int(len(g)), rooms_overbooked=int(g.ob.sum()), rooms_resold=int(g.recovered.sum()),
                       guests_walked=int(g.walked.sum()), nights_with_walk=int((g.walked > 0).sum()),
                       share_nights_walk=float((g.walked > 0).mean()), revenue_recovered=float(g.rev.sum()),
                       walk_cost=float(g.walk_cost.sum()), net=float(g.rev.sum() - g.walk_cost.sum()),
                       net_if_walk_costs_4_nights=float(g.rev.sum() - 2 * g.walk_cost.sum()),
                       late_lost_rooms=int(g.late_lost.sum()), late_lost_value=float((g.late_lost * g.adr).sum())))
bt = pd.DataFrame(bt)
bt['policy_order'] = bt.policy.map({p[0]: i + 1 for i, p in enumerate(POLICIES)})
bt.to_csv(os.path.join(site_dir, 'backtest.csv'), index=False)
S['backtest'] = {f'{r.policy}|{r.hotel}': {k: float(getattr(r, k)) for k in bt.columns if k not in ('policy', 'hotel')} for r in bt.itertuples()}
S['window_days'] = WINDOW
S['walk_cost_nights'] = WALK_COST_NIGHTS
S['late_days'] = LATE_DAYS
S['per_year'] = PER_YEAR
# year-on-year drift that broke the static rule
S['city_busy_late'] = {p: float(g.rate.mean()) for p, g in nights[(nights.hotel_s == 'City hotel') & (nights.on_books >= busy_line['City hotel'])].groupby(nights.night >= '2016-09-01')}
rb = allr[['hotel_s', 'night', 'roll_p10']].copy(); rb['night'] = rb.night.dt.strftime('%Y-%m-%d')

nights_out = nights[['hotel_s', 'night', 'month', 'month_num', 'on_books', 'late_lost', 'rate', 'adr', 'period']].copy()
nights_out['night'] = nights_out.night.dt.strftime('%Y-%m-%d')
nights_out = nights_out.merge(rb, on=['hotel_s', 'night'], how='left')
nights_out['roll_p10'] = nights_out.roll_p10.round(5)
nights_out['rate'] = nights_out.rate.round(5); nights_out['adr'] = nights_out.adr.round(2)
nights_out.rename(columns={'hotel_s': 'hotel'}).to_csv(os.path.join(site_dir, 'nights.csv'), index=False)

# ---------------------------------------------------------------- tableau / power bi tables
nights_out.rename(columns={'hotel_s': 'hotel'}).to_csv(os.path.join(tab_dir, 'nights.csv'), index=False)
cube = df.copy()
cube['arrival_month'] = cube.arrival.dt.to_period('M').dt.to_timestamp().dt.strftime('%Y-%m-%d')
cube['segment'] = cube.segment.where(cube.market_segment.isin(SEGS), 'Other')
cube = cube.groupby(['hotel_s', 'arrival_month', 'month_num', 'segment', 'lead_band', 'deposit_type'], as_index=False).agg(
    bookings=('is_canceled', 'size'), cancelled=('is_canceled', 'sum'), late_lost=('late', 'sum'), no_shows=('no_show', 'sum'),
    booked_value=('value', 'sum'), cancelled_value=('value', lambda s: float(s[df.loc[s.index, 'is_canceled'] == 1].sum())),
    late_value=('value', lambda s: float(s[df.loc[s.index, 'late'] == 1].sum())),
    first_night_cancelled=('adr', lambda s: float(s[df.loc[s.index, 'is_canceled'] == 1].sum())))
for col in ['booked_value', 'cancelled_value', 'late_value', 'first_night_cancelled']:
    cube[col] = cube[col].round(2)
cube['band_order'] = cube.lead_band.map({b[2]: i + 1 for i, b in enumerate(BANDS)}).astype(int)
cube['month'] = cube.month_num.map(dict(enumerate(MON, 1)))
cube.rename(columns={'hotel_s': 'hotel'}).to_csv(os.path.join(tab_dir, 'bookings_cube.csv'), index=False)
c2 = nd.groupby(['country', 'country_name'], as_index=False).agg(bookings=('is_canceled', 'size'), cancelled=('is_canceled', 'sum'),
                                                                late_lost=('late', 'sum'))
c2 = c2[c2.bookings >= 300].sort_values('bookings', ascending=False)
c2['is_uk'] = np.where(c2.country == 'GBR', 'United Kingdom', np.where(c2.country == 'PRT', 'Portugal (home market)', 'Other countries'))
c2.to_csv(os.path.join(tab_dir, 'countries.csv'), index=False)
mt.rename(columns={'hotel_s': 'hotel'}).to_csv(os.path.join(tab_dir, 'monthly.csv'), index=False)
bt.to_csv(os.path.join(tab_dir, 'backtest.csv'), index=False)
pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(src)), 'cleaning_log.csv')).to_csv(os.path.join(site_dir, 'cleaning.csv'), index=False)
# check: the cube must add back up to the booking table
assert cube.bookings.sum() == n and cube.cancelled.sum() == S['cancelled'] and cube.late_lost.sum() == S['late']
assert abs(cube.booked_value.sum() - M['booked_total']) < 5

json.dump(S, open(os.path.join(site_dir, 'summary.json'), 'w'), indent=1, default=float)
print(json.dumps({k: S[k] for k in ['cancel_rate', 'late_rate', 'no_show_rate', 'money', 'overbook', 'backtest', 'rule', 'uk', 'nonrefund',
                                     'cancel_median_days', 'cancel_within_7_share', 'busy_line', 'city_busy_late', 'ota_by_year', 'prev_cancel', 'by_hotel']}, indent=1, default=float))
print(mt[['hotel_s', 'month', 'p10', 'mean_rate', 'p50', 'on_books', 'overbook_rooms', 'cancel_rate']].round(3).to_string())
print(bt.drop(columns=['policy_order']).round(3).to_string())
print(grid.round(3).to_string())
print(ctry.round(3).to_string())
