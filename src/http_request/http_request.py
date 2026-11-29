from typing import Any, Optional
import requests


class APIRequestError(Exception):
    pass


"""
Send a GET request to the provided URL and returns the JSON payload
"""
def fetch_payload(url: str, timeout: int = 5) -> Optional[Any]:
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.RequestException as error:
        raise APIRequestError(f'Http request failed for {url}. Error: {error}')
    
    except ValueError:
        raise APIRequestError(f'Http request for {url} did not return valid json: {response.text}')
    
    except Exception as error:
        raise APIRequestError(f'Exception while processing http request to {url}. Error: {error}')