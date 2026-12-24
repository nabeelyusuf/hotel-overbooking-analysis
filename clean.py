"""Step 1: clean the Hotel Booking Demand data (Antonio, Almeida & Nunes 2019) into one tidy booking table.
usage: python clean.py raw/hotels.csv bookings.parquet
Writes the cleaned bookings plus cleaning_log.csv next to the output."""
import sys, os
import numpy as np, pandas as pd

src, out = sys.argv[1:3]
df = pd.read_csv(src, na_values=['NULL'], keep_default_na=True)
steps = []
def log(step, before, after, note=''):
    steps.append(dict(step=step, rows_removed=before - after, rows_after=after, note=note))

n0 = len(df)
steps.append(dict(step='Raw bookings in hotels.csv', rows_removed=0, rows_after=n0, note='TidyTuesday 2020-02-11 copy of the published data'))

# 1. bookings with no guests at all (0 adults, 0 children, 0 babies): not a real stay
n = len(df)
df = df[(df.adults.fillna(0) + df.children.fillna(0) + df.babies.fillna(0)) > 0]
log('No guests on the booking', n, len(df), '0 adults, 0 children and 0 babies')

# 2. zero-night bookings (day use or data errors): no room-night to sell or lose
n = len(df)
df = df[(df.stays_in_weekend_nights + df.stays_in_week_nights) > 0]
log('Zero nights booked', n, len(df), 'day use or entry errors; no room-night at stake')

# 3. impossible or extreme prices: negative rate, and the single EUR 5,400 night
n = len(df)
df = df[(df.adr >= 0) & (df.adr <= 1000)]
log('Negative or extreme nightly rate', n, len(df), 'one negative rate and one EUR 5,400 night')

df = df.copy()
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
df['month_num'] = df.arrival_date_month.map({m: i + 1 for i, m in enumerate(MONTHS)})
df['arrival'] = pd.to_datetime(dict(year=df.arrival_date_year, month=df.month_num, day=df.arrival_date_day_of_month))
df['nights'] = (df.stays_in_weekend_nights + df.stays_in_week_nights).astype(int)
df['status_date'] = pd.to_datetime(df.reservation_status_date)
df['hotel_type'] = df.hotel.map({'City Hotel': 'City hotel (Lisbon)', 'Resort Hotel': 'Resort hotel (Algarve)'})
df['value'] = df.adr * df.nights                     # room revenue the booking was worth at its nightly rate
# cancellation timing: days before arrival that the booking was cancelled (status date = date of cancellation)
df['cancel_days_before'] = np.where(df.reservation_status == 'Canceled', (df.arrival - df.status_date).dt.days, np.nan)
df['children'] = df.children.fillna(0).astype(int)
df['country'] = df.country.fillna('Unknown')

keep = ['hotel', 'hotel_type', 'is_canceled', 'reservation_status', 'lead_time', 'arrival', 'month_num', 'nights', 'adults',
        'children', 'babies', 'meal', 'country', 'market_segment', 'distribution_channel', 'is_repeated_guest',
        'previous_cancellations', 'previous_bookings_not_canceled', 'reserved_room_type', 'assigned_room_type',
        'booking_changes', 'deposit_type', 'agent', 'company', 'days_in_waiting_list', 'customer_type', 'adr',
        'required_car_parking_spaces', 'total_of_special_requests', 'status_date', 'value', 'cancel_days_before']
df[keep].reset_index(drop=True).to_parquet(out, index=False)
pd.DataFrame(steps).to_csv(os.path.join(os.path.dirname(os.path.abspath(out)), 'cleaning_log.csv'), index=False)
print(pd.DataFrame(steps).to_string())
print('statuses', df.reservation_status.value_counts().to_dict())
print('arrivals', df.arrival.min().date(), df.arrival.max().date())
