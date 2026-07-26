import pandas as pd

import numpy as np

import os

from sqlalchemy import create_engine
import getpass

from location_script import fetch_coordinate, fetch_location

import json

# 2026 CALL_TYPE not all filled out yet 
#calls_url = "https://seshat.datasd.org/police_calls_for_service/pd_calls_for_service_2026_datasd.csv"
calls_url = "https://seshat.datasd.org/police_calls_for_service/pd_calls_for_service_2025_datasd.csv"
call_type_url = "https://seshat.datasd.org/police_calls_for_service/pd_cfs_calltypes_datasd.csv"
disposition_url = "https://seshat.datasd.org/police_calls_for_service/pd_dispo_codes_datasd.csv"

offense_2025_url = "https://seshat.datasd.org/police_nibrs/pd_nibrs_2025_datasd.csv"


calls_df = pd.read_csv(calls_url)
#calls_df['CALL_TYPE'] = calls_df['CALL_TYPE'].astype(object)


types_df = pd.read_csv(call_type_url)
types_df.drop(types_df.filter(regex="Unname"),axis=1,inplace=True)
types_df.columns = types_df.columns.str.upper()

disp_df = pd.read_csv(disposition_url)
disp_df.columns = disp_df.columns.str.upper()
disp_df = disp_df.rename(columns={'DISPO_CODE':'DISPOSITION'})
disp_df = disp_df.rename(columns={'DESCRIPTION':'DISP_DESCRIPTION'})

offense_df = pd.read_csv(offense_2025_url)


# Just calls with disposition and call type translated
merged_calls_df = calls_df.merge(types_df, on='CALL_TYPE', how='left').merge(disp_df, on="DISPOSITION",how='left')


address_columns = ['ADDRESS_NUMBER_PRIMARY', 'ADDRESS_DIR_PRIMARY', 'ADDRESS_ROAD_PRIMARY', 'ADDRESS_SFX_PRIMARY']
for col in address_columns:
    merged_calls_df[col] = merged_calls_df[col].fillna('').astype(str)

clean_number = np.where(
    merged_calls_df['ADDRESS_NUMBER_PRIMARY'].astype(str) == '0',
    "",                                                            # IF TRUE: Replace with empty string
    merged_calls_df['ADDRESS_NUMBER_PRIMARY'].astype(str) + " "    # IF FALSE: Keep the number and add a space
)

merged_calls_df['FULL_ADDRESS'] = (
    clean_number + 
    merged_calls_df['ADDRESS_DIR_PRIMARY'].fillna('') + " " +
    merged_calls_df['ADDRESS_ROAD_PRIMARY'].fillna('') + " " +
    merged_calls_df['ADDRESS_SFX_PRIMARY'].fillna('')
).str.replace(r'\s+', ' ', regex=True).str.strip() + ", San Diego, CA"

merged_calls_df['FULL_ADDRESS'] = merged_calls_df['FULL_ADDRESS'].str.replace(r'\s+', ' ', regex=True).str.strip()
merged_calls_df["FULL_ADDRESS"] = merged_calls_df['FULL_ADDRESS'].astype(str)

CACHE_FILE = "address_cache.json"

if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r") as f:
        address_cache = json.load(f)
else:
    address_cache = {}

unique_addresses = merged_calls_df['FULL_ADDRESS'].dropna().unique()
print(f"Geocoding {len(unique_addresses)} unique addresses")

for i, address in enumerate(unique_addresses): 
    if len(address.strip())<5:
        continue
    if address in address_cache:
        continue

    lat, lon = fetch_coordinate(address)
    address_cache[address] = [lat, lon]

    if i % 50 == 0:
        with open(CACHE_FILE, "w") as f: 
            json.dump(address_cache, f)
        print(f"Progress saved: {i}/{len(unique_addresses)} processed.")

with open(CACHE_FILE, "w") as f:
        json.dump(address_cache, f)

print("All addresses processed!")




# Map the dictionary to addresses
merged_calls_df['LATITUDE'] = merged_calls_df['FULL_ADDRESS'].map(lambda x: address_cache.get(x, (None, None))[0])
merged_calls_df['LONGITUDE'] = merged_calls_df['FULL_ADDRESS'].map(lambda x: address_cache.get(x, (None, None))[1])


merged_calls_df.columns = merged_calls_df.columns.str.lower()

db_user = os.getenv("DB_USER") or getpass.getuser()
print("Username: ", db_user)

if db_user == 'root':
    db_user = 'zeremukanova'


#db_url = f"postgresql://{db_user}@localhost:5432/sd_crime_db"

db_url = f"postgresql://{db_user}@host.docker.internal:5432/sd_crime_db"
engine = create_engine(db_url)

print("Username: ", db_user)

print ("Connecting to db...")

merged_calls_df.to_sql(
    name = "calls_for_service_2025",
    con=engine, 
    if_exists="replace",
    index=False
)

offense_df.to_sql(
    name = "confirmed_offenses_2025",
    con=engine,
    if_exists="replace",
    index=False
)