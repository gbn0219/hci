import requests

def post_request(data):
    url = "http://localhost:8888/HUDInterface"

    try:
        response = requests.post(url, json=data)
        print(response.text)
        
    except requests.exceptions.RequestException as e:
        print(e)