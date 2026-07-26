import location_script
import psycopg2

import getpass

db_user = getpass.getuser()
db_url = f"postgresql://{db_user}@host.docker.internal:5432/sd_crime_db"


