import boto3
from dotenv import load_dotenv
import logging

logging.basicConfig()
logger = logging.getLogger(__name__)

INDEX_NAME = 'sdpd_index'

load_dotenv()

client = boto3.client('location', boto3.session.Session().region_name)

def fetch_coordinate(location: str) -> tuple:
    '''
    fetch_coordinate -> function to get geolocation coordinates for a particular location using AWS Location Service. Atmost 200 characters are allowed
    Params:
        - location : str -> Name of location for which coordinates needs to be fetched
    rType: tuple -> coordinates in the form of latitude and longitude. e.g. (10.123, 32.542)
    '''

    try:
        if len(location) > 200:
            logger.warning(f'WARNING ! Only 200 characters are allowed for AWS Location Service. Taking only first 200 characters from {len(location)} characters.')
            location = location[:200]
        response = client.search_place_index_for_text(
            IndexName=INDEX_NAME,
            MaxResults=1,
            Text=location
        )
        lat, lon = response['Results'][0]['Place']['Geometry']['Point'][0], response['Results'][0]['Place']['Geometry']['Point'][1]
        return round(lat, 2), round(lon, 2)
    except Exception:
        logger.warning(f'Error ! Unable to find coordinate for Location = {location}')
        return None, None
    
def fetch_location(latitude: float, longitude: float) -> str:
    '''
    fetch_location -> function to get geolocation address for a particular location using AWS Location Service
    Params:
        - longitude: float -> Longitude value in float
        - latitude: float -> Latitude value in float
    rType: str -> Address/Name of a place in string. e.g. Central Park, New York, NY, United States
    '''

    try:
        response = client.search_place_index_for_position(
            IndexName=INDEX_NAME,
            MaxResults=1,
            Position=[
                longitude,
                latitude
            ]
        )
        return response['Results'][0]['Place']['Label']
    except Exception as e:
        logger.warning(f'Error ! Unable to find place for Lat = {latitude}\tLon = {longitude}')
        print("Error Message:", e.response['Error']['Message'])
        return ''

print(fetch_coordinate('Fort William, Kolkata, India'))
print(fetch_location(22.5481974, 88.3340079))
    
    
