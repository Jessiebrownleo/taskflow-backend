import requests
import base64

CLIENT_ID = "AVRVbjTEEDc4pMHimcgWRrUtfz-Bb-mcNr9czL32roGSXH8oDGJ_mdtJXjNamOa3-Tn9ecdYKxMcAS8A"
CLIENT_SECRET = "EH359wd0hdScT6tclov4wCkvS5wSm7nbYvQXLzaEP9DOBTBJ4I6FtUtBsSDDFL_EMMEhEm55M_wfUfJm"
PLAN_ID = "P-6V965819P73929024NEUU35A"
BASE_URL = "https://api-m.sandbox.paypal.com"

def get_token():
    url = f"{BASE_URL}/v1/oauth2/token"
    headers = {"Accept": "application/json", "Accept-Language": "en_US"}
    data = {"grant_type": "client_credentials"}
    response = requests.post(url, headers=headers, data=data, auth=(CLIENT_ID, CLIENT_SECRET))
    print(f"Token Response: {response.status_code}")
    if response.status_code != 200:
        print(response.text)
        return None
    return response.json()['access_token']

def check_plan(token):
    url = f"{BASE_URL}/v1/billing/plans/{PLAN_ID}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    response = requests.get(url, headers=headers)
    print(f"Plan Check URL: {url}")
    print(f"Plan Check Response: {response.status_code}")
    print(response.text)

if __name__ == "__main__":
    print("Getting token...")
    token = get_token()
    if token:
        print("Checking plan...")
        check_plan(token)
