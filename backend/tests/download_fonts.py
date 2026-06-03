import urllib.request
import os

def download_fonts():
    os.makedirs("backend/tests/fonts", exist_ok=True)
    
    fonts = {
        "NotoSansDevanagari-Regular.ttf": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf",
        "NotoSansGujarati-Regular.ttf": "https://raw.githubusercontent.com/googlefonts/noto-fonts/main/hinted/ttf/NotoSansGujarati/NotoSansGujarati-Regular.ttf"
    }
    
    for name, url in fonts.items():
        dest = os.path.join("backend/tests/fonts", name)
        if not os.path.exists(dest):
            print(f"Downloading {name} from Google Fonts...")
            try:
                urllib.request.urlretrieve(url, dest)
                print(f"Downloaded: {dest}")
            except Exception as e:
                print(f"Failed to download {name}: {e}")
        else:
            print(f"Font already exists: {dest}")

if __name__ == "__main__":
    download_fonts()
