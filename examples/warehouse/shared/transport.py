from urllib.request import urlopen


def fetch(url):
    return urlopen(url, timeout=5)
